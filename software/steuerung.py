# SPDX-License-Identifier: GPL-3.0-only
"""Fahrlogik: Befehle aus der Oberfläche in Motor- und Servowerte umsetzen, Totmann-Abschaltung."""
import collections
import math
import threading
import time


class Steuerung:
    def __init__(self, hardware, totmann_ms):
        self.hw = hardware
        self.totmann = totmann_ms / 1000.0
        self.letzter_befehl = 0.0
        self.test_nr = 0
        self.servo_nr = 0          # jede neue Servo-Aktion erhöht ihn → laufende Fahrt endet
        self._schritt_bis = {}     # Servo → Ende des laufenden Schritts (Pfeil)
        # Linker Joystick (Nutzer 2026-12-09): ein Wert abstand_ms = kürzester Abstand zwischen zwei Schritten (Anschlag),
        # 500–4000 ms auf /konfig/servos. Erste 10 % frei, direkt danach 4 × abstand_ms, Kurve siehe kamera().
        self.daumen = {"abstand_ms": 1000}
        self._daumen_letzt = {}    # Servo → Zeitpunkt des letzten Joystick-Schritts
        self._daumen_richt = {}    # Servo → Richtung des letzten Joystick-Schritts (Wechsel = nächster Schritt sofort)
        self._schutz_fahrt = None  # Protect Car: (x, y, tempo) der laufenden Fahrt, die der Wächter überwacht
        self.lock = threading.Lock()
        threading.Thread(target=self._waechter, daemon=True).start()

    @staticmethod
    def mischen(x, y, tempo):
        """Joystick → (links, rechts) je −1..1, Panzerlenkung (Nutzer 2026-12-09 „je schneller, desto weniger blockieren
        bei 45°; blockieren gewollt bei 90°/270°“ – „Auf der Stelle drehen“).
        Außenseite wie bisher: |y| + |x|, höchstens 1. Innenseite = Außenseite × f(Winkel w, Tempo s):
        w = 0° geradeaus (vor oder zurück) … 90° quer; s = Auslenkung × Max-Tempo.
        f fällt linear von 1 (0°) auf 0 beim Kipp-Winkel w0 und dann bis 90° auf −1 (auf der Stelle drehen).
        w0 = 45° + 40° · s: langsam 45° (wie bisher), volle Fahrt 85°. Rückwärts gespiegelt. 40° = ANNAHME."""
        r = min(1.0, math.hypot(x, y))
        if r < 1e-6:
            return 0.0, 0.0
        aussen = min(1.0, abs(x) + abs(y))
        w = math.degrees(math.atan2(abs(x), abs(y)))
        w0 = 45.0 + 40.0 * r * tempo
        f = 1.0 - w / w0 if w <= w0 else -(w - w0) / (90.0 - w0)
        innen = aussen * f
        if y >= 0:                                  # vorwärts: rechts lenken (x > 0) → links außen
            return (aussen, innen) if x >= 0 else (innen, aussen)
        return (-innen, -aussen) if x >= 0 else (-aussen, -innen)   # rückwärts wie bisher: x > 0 → rechts außen

    SCHUTZ_CM = 8.0     # Protect Car (Nutzer 2026-12-10): Mindestabstand; 5 → 8 nach Wandtest ("abstände erhöhen")
    # "der abstand folgt aus der geschwindigkeit" (Nutzer 2026-12-10): Stoppabstand = SCHUTZ_CM + v · SCHUTZ_T.
    # v = Annäherung an die Wand in cm/s, gemessen am Sensor selbst (Abstandsänderung über ca. 0,3 s).
    # SCHUTZ_T = Reaktion (Messung ca. 0,1 s) + Nachrollen nach dem Abschalten. 0,3 s = ANNAHME, am Auto ausmessen.
    SCHUTZ_T = 0.3
    SCHUTZ_MAX_CM = 55.0  # höchstens; 21 → 55 nach Wandtest 10.12. (gemessen bis 146 cm/s → 8 + 146 · 0,3 ≈ 52 cm)
    SCHUTZ_HYST_CM = 3.0  # gesperrt bleibt gesperrt, bis die Wand um so viel weiter weg ist als die Grenze beim Sperren
    SCHUTZ_FENSTER_S = 0.3

    def fahren(self, x, y, tempo, schutz=False):
        """x = lenken (-1 links … 1 rechts), y = fahren (-1 zurück … 1 vor), tempo 0..1. Panzerlenkung, siehe mischen().
        schutz = Protect Car: vor/zurück wird gesperrt, wenn der Sensor in Fahrtrichtung <= SCHUTZ_CM meldet."""
        x, y, tempo = (max(-1.0, min(1.0, float(v))) for v in (x, y, tempo))
        # Protect Car prüft auch der Wächter alle 20 ms, nicht nur bei jedem Fahrbefehl (Nutzer 10.12. "Schneller messen")
        self._schutz_fahrt = (x, y, tempo) if schutz and y else None
        if schutz:
            y = self._schutz(y)
        with self.lock:
            self.letzter_befehl = time.monotonic()
            self._motoren_setzen(x, y, tempo)

    def _motoren_setzen(self, x, y, tempo):
        """Mischen und an die Räder geben (Aufrufer hält self.lock)."""
        links, rechts = self.mischen(x, y, tempo)
        links, rechts = links * tempo, rechts * tempo
        for m in self.hw.motoren.values():
            if m.rad:                              # nicht zugeordnete Motoren stehen
                m.setzen(links if m.rad.endswith("links") else rechts)

    def _schutz(self, y):
        """Protect Car: Vorwärtsanteil weg, wenn vorn <= SCHUTZ_CM; Rückwärtsanteil weg, wenn hinten <= SCHUTZ_CM.
        Lenken (auf der Stelle drehen) bleibt möglich, wegfahren auch. Kein Messwert (Sensor aus/kein Echo) = keine Sperre."""
        if y == 0:
            return y
        seite = "vorn" if y > 0 else "hinten"
        sensor = self.hw.sensoren.get(seite)
        cm = sensor.abstand_cm() if sensor else None
        v = self._annaeherung(seite, cm)
        grenze = min(self.SCHUTZ_MAX_CM, self.SCHUTZ_CM + v * self.SCHUTZ_T)
        # Sperre halten (Wandtest 10.12.): nach dem Stopp ist die Annäherung 0, die Grenze fiel auf den Mindestabstand
        # und das Auto fuhr wieder an die Wand. Jetzt gilt die Grenze vom Moment des Sperrens, bis die Wand weiter weg ist.
        if not hasattr(self, "_schutz_sperre"):
            self._schutz_sperre = {}
        gehalten = self._schutz_sperre.get(seite)
        if gehalten is not None:
            grenze = max(grenze, gehalten + self.SCHUTZ_HYST_CM)
            gesperrt = cm is None or cm <= grenze        # Messung weg ganz nah an der Wand: gesperrt lassen
        else:
            gesperrt = cm is not None and cm <= grenze
        if gesperrt and gehalten is None:
            self._schutz_sperre[seite] = grenze
        elif not gesperrt:
            self._schutz_sperre.pop(seite, None)
        if not hasattr(self, "_schutz_meldung"):
            self._schutz_meldung = {}
        if gesperrt != self._schutz_meldung.get(seite, False):      # nur Wechsel ins Log, nicht jede Nachricht
            self._schutz_meldung[seite] = gesperrt
            print(f"[Protect Car] {seite} {'gesperrt' if gesperrt else 'frei'} ({cm} cm, Annäherung {v:.0f} cm/s, "
                  f"Grenze {grenze:.1f} cm)", flush=True)
        return 0.0 if gesperrt else y

    def _annaeherung(self, seite, cm):
        """Wie schnell kommt die Wand auf dieser Seite näher (cm/s, >= 0)? Aus den Messwerten der letzten ~0,3 s."""
        if not hasattr(self, "_schutz_verlauf"):
            self._schutz_verlauf = {}
        verlauf = self._schutz_verlauf.setdefault(seite, collections.deque())
        jetzt = time.monotonic()
        if cm is None:
            verlauf.clear()
            return 0.0
        verlauf.append((jetzt, cm))
        while len(verlauf) > 2 and jetzt - verlauf[1][0] >= self.SCHUTZ_FENSTER_S:
            verlauf.popleft()                       # ältester Punkt bleibt ca. SCHUTZ_FENSTER_S zurück
        (t0, d0), (t1, d1) = verlauf[0], verlauf[-1]
        if t1 - t0 < 0.1 or t1 - t0 > 1.0:         # zu kurz oder Lücke (keine Fahrt in diese Richtung)
            if t1 - t0 > 1.0:
                verlauf.clear(); verlauf.append((jetzt, cm))
            return 0.0
        return max(0.0, (d0 - d1) / (t1 - t0))

    def motortest(self, motor, wert):
        """Nur ein Motor dreht (Einzelrad-Test), die anderen stehen. Totmann gilt wie beim Fahren."""
        if motor not in self.hw.motoren:
            raise ValueError(f"unbekannter Motor {motor!r}")
        with self.lock:
            self.letzter_befehl = time.monotonic()
            for name, m in self.hw.motoren.items():
                m.setzen(wert if name == motor else 0)

    def radtest(self, kanal, sekunden=5.0, wert=1.0):
        """Konfig-Programm: nur dieser Motor dreht sekunden lang vorwärts. Ein neuer Test oder stopp() bricht ab."""
        if kanal not in self.hw.motoren:
            raise ValueError(f"unbekannter Motor {kanal!r}")
        rad = kanal
        self.test_nr += 1
        nr, ende = self.test_nr, time.monotonic() + sekunden

        def laufen():
            while self.test_nr == nr and time.monotonic() < ende:
                self.motortest(rad, wert)
                time.sleep(0.1)
            if self.test_nr == nr:
                self.stopp()
        threading.Thread(target=laufen, daemon=True).start()

    def zuordnen(self, kanaele):
        self.test_nr += 1
        with self.lock:
            self.hw.zuordnen(kanaele)

    def stopp(self):
        self.test_nr += 1          # laufenden Radtest abbrechen
        with self.lock:
            self.hw.alle_motoren_aus()

    def aktivieren(self, gruppe, an):
        with self.lock:
            self.hw.aktivieren(gruppe, an)

    def kamera(self, x, y):
        """Steuerseite, linker Daumen-Punkt (Nutzer 2026-12-07): solange gedrückt, ein Schritt nach dem anderen mit den
        Einstellungen aus /konfig/servos (Impulsdauer, Ausschlag je Richtung). x → Drehen, y → Neigen.
        Läuft noch ein Schritt, wird der Befehl ignoriert; die Seite schickt alle 50 ms.
        Takt nach Auslenkung (Nutzer 2026-12-09, ein Wert): erste 10 % frei; erster Schritt sofort, der nächste erst
        nach dem Abstand. Schritte je Sekunde steigen quadratisch: u = (Auslenkung − 0,1) / 0,9,
        Abstand = abstand_ms / (0,25 + 0,75 · u²) → direkt nach 10 % 4 × abstand_ms, bei Anschlag abstand_ms.
        Keine Grenze der Schrittzahl (Nutzer 2026-12-09 "Nein, Grenze weg")."""
        jetzt = time.monotonic()
        for name, v in (("schwenk", float(x)), ("neige", float(y))):
            s = self.hw.servos.get(name)
            if not (s and s.aktiv and abs(v) > 0.1):
                self._daumen_letzt.pop(name, None)      # zurück in die freien 10 %: nächster Schritt wieder sofort
                self._daumen_richt.pop(name, None)
                continue
            r = 1 if v > 0 else -1
            if self._daumen_richt.get(name, r) != r:    # Richtung gewechselt: nächster Schritt sofort
                self._daumen_letzt.pop(name, None)
            self._daumen_richt[name] = r
            u = (min(1.0, abs(v)) - 0.1) / 0.9
            abstand = self.daumen["abstand_ms"] / 1000.0 / (0.25 + 0.75 * u * u)
            if jetzt - self._daumen_letzt.get(name, -1e9) < abstand:
                continue
            if self.servo_schritt(name, v):
                self._daumen_letzt[name] = jetzt

    def kamera_halt(self):
        """Daumen losgelassen: keine neuen Schritte mehr. Ein laufender Schritt läuft mit Bremse fertig
        (Nutzer 2026-12-09 "Ja, fertig bremsen"; vorher wurde er mitten im Ablauf abgeschnitten, oft ohne Bremse).
        Servos ohne laufenden Schritt sofort aus. Sofort-Abbruch weiter mit dem Stopp-Knopf (servos_aus)."""
        self._daumen_letzt.clear()
        self._daumen_richt.clear()
        jetzt = time.monotonic()
        with self.lock:
            for name, s in self.hw.servos.items():
                if jetzt >= self._schritt_bis.get(name, 0.0):
                    s.aus()

    def servo(self, name, richtung):
        """Kalibrierung: Servo bewegen, solange wiederholt wird (Totmann 0,3 s)."""
        s = self.hw.servos[name]
        self.servo_nr += 1
        with self.lock:
            s.bewegen(richtung, time.monotonic())

    def servo_schritt(self, name, richtung):
        """Pfeil gedrückt: genau 1 Puls (20 ms, zeit_ms fest) in diese Richtung, danach Signal aus.
        Läuft noch ein Schritt dieses Servos, wird der neue ignoriert (sonst würde der alte abgeschnitten).
        Gibt die Zahl der Pulse zurück (0 = nicht gestartet, weil noch ein Schritt läuft)."""
        s, jetzt = self.hw.servos[name], time.monotonic()
        if jetzt < self._schritt_bis.get(name, 0.0):
            return 0
        r = 1 if richtung > 0 else -1
        pulse = s.brems_antrieb if s.bremsen else round(s.zeit_ms / 1000.0 / s.PULS_S)   # Test: mit Bremsen 1–5 Pulse
        # Bremsen (Test, Nutzer 2026-12-07): nach den Pulsen noch BREMS_PULSE Stopp-Pulse (MITTE_US), dann aus.
        # Pause vor der Bremse (Nutzer 2026-12-09): dazwischen pause_s ohne Signal, der Servo läuft so lange nach.
        bremse = s.BREMS_PULSE if s.bremsen else 0
        pause_s = s.brems_pause_ms / 1000.0 if bremse else 0.0
        self._schritt_bis[name] = jetzt + (pulse + bremse) * s.PULS_S + pause_s + 0.05
        # Abbruch nur durch Halt/Stopp (servo_nr), nicht durch einen Schritt des anderen Servos
        nr = self.servo_nr

        def warten_bis(t):
            while (rest := t - time.monotonic()) > 0:
                time.sleep(rest)

        def abbruch(wo):
            """Abbruch durch Stopp/Halt ins Protokoll (Nutzer 2026-12-09), sonst unsichtbar."""
            print(f"[Servo] {name} Schritt {'+' if r > 0 else '-'} ABGEBROCHEN {wo}, "
                  f"{(time.monotonic() - jetzt) * 1000:.0f} ms nach dem Druck", flush=True)

        def laufen():
            with self.lock:
                if self.servo_nr != nr:
                    return abbruch("vor dem Start")
                s.bewegen(r, time.monotonic(), dauer=(pulse + bremse) * s.PULS_S + pause_s + 0.1)   # Sicherung: Takt schaltet spätestens dann ab
                start = s.an_seit() or time.monotonic()
                us = s._puls_us(r)
            # umschalten und abschalten nur in der Lücke nach einem Puls (Pulse beginnen bei start + k·20 ms)
            warten_bis(start + (pulse - 1) * s.PULS_S + 0.010)
            if bremse and pause_s:
                with self.lock:                      # Antrieb aus, Servo läuft nach
                    if self.servo_nr != nr:
                        return abbruch("im Antrieb, ohne Bremse")
                    s.aus()
                warten_bis(start + pulse * s.PULS_S + pause_s)
                with self.lock:                      # Bremse: Stopp-Pulse ab jetzt, Sicherungs-Ende neu
                    if self.servo_nr != nr:
                        return abbruch("in der Pause, ohne Bremse")
                    s.stopp_puls(time.monotonic(), bremse * s.PULS_S + 0.1)
                    b_start = s.an_seit() or time.monotonic()
                warten_bis(b_start + (bremse - 1) * s.PULS_S + 0.010)
            elif bremse:
                with self.lock:
                    if self.servo_nr != nr:
                        return abbruch("im Antrieb, ohne Bremse")
                    s.stopp_puls()
                warten_bis(start + (pulse + bremse - 1) * s.PULS_S + 0.010)
            with self.lock:
                if self.servo_nr == nr:
                    s.aus()
                    aus = time.monotonic()
                    print(f"[Servo] {name} Schritt {'+' if r > 0 else '-'}: {us} µs × {pulse} Puls(e)"
                          f"{f', Pause {s.brems_pause_ms} ms' if pause_s else ''}"
                          f"{f', dann Bremsen {bremse} × {s.MITTE_US} µs' if bremse else ''}, "
                          f"Signal an {(start - jetzt) * 1000:.1f} ms nach dem Druck, aus nach {(aus - start) * 1000:.1f} ms",
                          flush=True)
                else:
                    abbruch("in der Bremse" if bremse else "im Antrieb")
        threading.Thread(target=laufen, daemon=True).start()
        return pulse

    def servos_aus(self):
        self.servo_nr += 1         # laufende Fahrt abbrechen
        with self.lock:
            for s in self.hw.servos.values():
                s.aus()

    def _waechter(self):
        """Kommt kein Fahrbefehl mehr (Verbindung weg, Taste losgelassen), Motoren aus."""
        while True:
            time.sleep(0.02)
            jetzt = time.monotonic()
            with self.lock:
                for s in self.hw.servos.values():   # Fahrtende und Totmann der Servos
                    s.takt(jetzt)
                if time.monotonic() - self.letzter_befehl > self.totmann and any(
                        m.wert for m in self.hw.motoren.values()):
                    self.hw.alle_motoren_aus()
                    self._schutz_fahrt = None
                elif self._schutz_fahrt and self._schutz(self._schutz_fahrt[1]) == 0.0:
                    x, _, tempo = self._schutz_fahrt          # Wand erreicht: vor/zurück sofort weg, Lenken bleibt
                    self._schutz_fahrt = None
                    self._motoren_setzen(x, 0.0, tempo)

    def status(self):
        return {
            "typ": "status",
            "motoren": {m.rad: round(m.wert, 2) for m in self.hw.motoren.values() if m.rad},
            "abstand": {n: s.abstand_cm() for n, s in self.hw.sensoren.items()},
            "aktiv": self.hw.aktiv(),
            "simuliert": self.hw.simuliert(),
        }
