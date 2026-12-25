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
        # Linker Joystick: Winkeltempo am Anschlag in Grad pro Sekunde (10–180, einstellbar auf /konfig/servos)
        self.daumen = {"tempo_grad_s": 60}
        self._daumen_letzt = {}    # Servo → Zeitpunkt des letzten Joystick-Befehls
        self._schutz_fahrt = None  # Protect Car: (x, y, tempo) der laufenden Fahrt, die der Wächter überwacht
        # Maximale Geschwindigkeit 0..1 (Steuerseite → Einstellungen, seit 17.12. auf dem Pi gespeichert): gilt für
        # JEDEN Fahrbefehl – Webseite, PC-Programm, API. Ein höheres "tempo" wird auf diesen Wert gekürzt.
        self.max_tempo = 1.0
        self.lock = threading.Lock()
        self._soll = {}            # Motor → Sollwert für die Anfahr-Rampe
        self.fahrer = None         # Verbindung, die zuletzt gefahren ist
        self._knapp_bis = 0.0      # bis dahin weniger Bilder senden (Fahrbefehl kam verspätet)
        self._luecke_seit = None   # Totmann hat angehalten: Zeitpunkt des letzten Fahrbefehls davor
        self.funk = {"verspaetet": 0, "totmann": 0, "laengste_ms": 0}   # seit Programmstart, in /api/status
        threading.Thread(target=self._waechter, daemon=True).start()
        threading.Thread(target=self._rampe, daemon=True).start()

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

    # Funk knapp (2026-12-25): Fahrbefehle kommen alle 100 ms. Bleibt beim Fahren einer aus, pausiert das Kamerabild,
    # damit der Funkkanal für die Steuerung frei wird; danach einige Sekunden nur etwa halb so viele Bilder.
    UEBERFAELLIG_S = 0.2
    VERSPAETET_S = 0.3
    KNAPP_S = 5.0
    KNAPP_ABSTAND_S = 0.12

    def bild_abstand(self):
        """Mindestabstand der Kamerabilder in Sekunden; None = gerade kein Bild senden."""
        jetzt = time.monotonic()
        if any(list(self._soll.values())) and jetzt - self.letzter_befehl > self.UEBERFAELLIG_S:
            return None
        return self.KNAPP_ABSTAND_S if jetzt < self._knapp_bis else 0.0

    def _luecke_pruefen(self, jetzt):
        """Bei jedem Fahrbefehl (self.lock gehalten): kam er während der Fahrt verspätet? Zählen und protokollieren."""
        seit, self._luecke_seit = self._luecke_seit, None
        if seit is None and any(self._soll.values()):
            seit = self.letzter_befehl
        if seit is None or jetzt - seit <= self.VERSPAETET_S:
            return
        ms = round((jetzt - seit) * 1000)
        self._knapp_bis = jetzt + self.KNAPP_S
        self.funk["verspaetet"] += 1
        self.funk["laengste_ms"] = max(self.funk["laengste_ms"], ms)
        print(f"[Funk] Fahrbefehl kam erst nach {ms} ms", flush=True)

    def verbindung_weg(self, quelle):
        """Verbindung beendet: anhalten, wenn das Auto zuletzt über sie gefahren ist. Eine alte, tote Verbindung
        oder eine zweite offene Seite hält das Auto nicht mehr an (der Totmann gilt immer)."""
        with self.lock:
            if self.fahrer is not quelle:
                return
            self.fahrer = None
            if any(self._soll.values()):
                print("[Funk] Verbindung beim Fahren beendet, Motoren aus", flush=True)
        self.stopp()

    def fahren(self, x, y, tempo, schutz=False, quelle=None):
        """x = lenken (-1 links … 1 rechts), y = fahren (-1 zurück … 1 vor), tempo 0..1. Panzerlenkung, siehe mischen().
        schutz = Protect Car: vor/zurück wird gesperrt, wenn der Sensor in Fahrtrichtung <= SCHUTZ_CM meldet."""
        x, y, tempo = (max(-1.0, min(1.0, float(v))) for v in (x, y, tempo))
        tempo = max(0.0, min(tempo, self.max_tempo))      # nie schneller als die eingestellte Maximalgeschwindigkeit
        # Protect Car prüft auch der Wächter alle 20 ms, nicht nur bei jedem Fahrbefehl (Nutzer 10.12. "Schneller messen")
        self._schutz_fahrt = (x, y, tempo) if schutz and y else None
        if schutz:
            y = self._schutz(y)
        with self.lock:
            jetzt = time.monotonic()
            self._luecke_pruefen(jetzt)
            self.letzter_befehl, self.fahrer = jetzt, quelle
            self._motoren_setzen(x, y, tempo)

    # Sanftes Anfahren (2026-12-16): schlagartiges Anlaufen der TT-Motoren erzeugt Stromspitzen, die die Kamera stören
    # (I2C-Fehler, Kamera fällt aus). Mehr Leistung steigt deshalb in ANFAHR_S von 0 auf 100 %; weniger Leistung und
    # Stopp wirken sofort (Sicherheit). Richtungswechsel: erst sofort auf 0, dann sanft in die neue Richtung.
    ANFAHR_S = 0.3
    RAMPE_TAKT_S = 0.02

    def _motoren_setzen(self, x, y, tempo):
        """Mischen und an die Räder geben (Aufrufer hält self.lock). Setzt nur den Sollwert, die Rampe fährt hin."""
        links, rechts = self.mischen(x, y, tempo)
        links, rechts = links * tempo, rechts * tempo
        for m in self.hw.motoren.values():
            if m.rad:                              # nicht zugeordnete Motoren stehen
                soll = links if m.rad.endswith("links") else rechts
                self._soll[m] = soll
                if soll * m.wert < 0:              # Richtungswechsel: erst anhalten
                    m.setzen(0)
                elif abs(soll) <= abs(m.wert):     # langsamer werden: sofort
                    m.setzen(soll)

    def _rampe(self):
        schritt = self.RAMPE_TAKT_S / self.ANFAHR_S
        while True:
            time.sleep(self.RAMPE_TAKT_S)
            with self.lock:
                for m, soll in list(self._soll.items()):
                    ist = m.wert
                    if ist == soll:
                        continue
                    m.setzen(soll if abs(soll - ist) <= schritt else ist + math.copysign(schritt, soll - ist))

    def _soll_loeschen(self):
        self._soll.clear()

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
            self._soll.clear()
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
            self._luecke_seit = None
            self._soll.clear()
            self.hw.alle_motoren_aus()

    def aktivieren(self, gruppe, an):
        with self.lock:
            self.hw.aktivieren(gruppe, an)

    def kamera(self, x, y):
        """Steuerseite, linker Daumen-Punkt (Nutzer 2026-12-14): Auslenkung = Winkel, sofort. Der Daumen steht für die
        Servo-Position: Mitte = mitte_grad, x/y = +1 (Anschlag rechts/oben) = max_grad, −1 = min_grad, dazwischen linear
        (10 % nach oben = 10 % des Wegs von der Mitte bis max_grad). x → Drehen, y → Neigen. Mit „umkehren“ gespiegelt.
        Loslassen fährt beide Servos zurück auf die Mitte (kamera_halt)."""
        for name, v in (("schwenk", float(x)), ("neige", float(y))):
            s = self.hw.servos.get(name)
            if not (s and s.aktiv):
                continue
            v = max(-1.0, min(1.0, v))
            if s.umkehren:
                v = -v
            ziel = s.mitte_grad + v * ((s.max_grad - s.mitte_grad) if v > 0 else (s.mitte_grad - s.min_grad))
            with self.lock:
                s.setzen(ziel)

    def kamera_halt(self):
        """Daumen losgelassen: beide Servos fahren zurück auf mitte_grad (90°)."""
        with self.lock:
            for s in self.hw.servos.values():
                s.mitte()
    def servo(self, name, richtung):
        """Kalibrierung: Servo bewegen, solange wiederholt wird (alle 100 ms ein Schritt)."""
        self.servo_schritt(name, richtung)

    def servo_schritt(self, name, richtung):
        """Pfeil gedrückt: Servo um schritt_grad Grad drehen (+ = rechts/oben). Gibt den neuen Winkel zurück."""
        s = self.hw.servos[name]
        with self.lock:
            s.schritt(richtung)
            print(f"[Servo] {name} Schritt {'+' if richtung > 0 else '-'}: {s.winkel:.0f}° ({s.puls_us()} µs)", flush=True)
            return s.winkel

    def servo_mitte(self, name):
        with self.lock:
            self.hw.servos[name].mitte()

    def servos_aus(self):
        """Stopp: Positionsservos halten ihren Winkel, nur die Joystick-Zeitmessung wird zurückgesetzt."""
        self._daumen_letzt.clear()

    def _waechter(self):
        """Kommt kein Fahrbefehl mehr (Verbindung weg, Taste losgelassen), Motoren aus."""
        while True:
            time.sleep(0.02)
            jetzt = time.monotonic()
            with self.lock:
                if time.monotonic() - self.letzter_befehl > self.totmann and any(
                        m.wert for m in self.hw.motoren.values()):
                    if any(self._soll.values()):
                        self._luecke_seit = self.letzter_befehl
                        self.funk["totmann"] += 1
                        print(f"[Funk] Totmann: {self.totmann * 1000:.0f} ms kein Fahrbefehl, Motoren aus", flush=True)
                    self._soll.clear()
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
            "max_tempo": round(self.max_tempo, 2),
            "funk": dict(self.funk),
        }
