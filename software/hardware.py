# SPDX-License-Identifier: GPL-3.0-only
"""Ansteuerung der Hardware. Jede Baugruppe (Motoren, Servos, Abstandsmesser, Kamera) lässt sich aktivieren und
deaktivieren. Deaktiviert: keine GPIO-Zugriffe, Befehle werden ignoriert, keine Messwerte.
Aktiviert läuft ein Teil echt, sobald alle seine Pins gesetzt sind, sonst simuliert. GPIO über gpiozero."""
import os
import random
import time

from gpio_pins import gpio_of

try:
    from gpiozero import DistanceSensor, Motor, PWMOutputDevice
    GPIOZERO = True
except ImportError:          # z. B. auf dem PC beim Entwickeln
    GPIOZERO = False

GRUPPEN = ("motoren", "servos", "ultraschall", "kamera")
RAEDER = ("vorn_links", "vorn_rechts", "hinten_links", "hinten_rechts")


def _pins_gesetzt(*pins):
    return all(isinstance(p, int) and p > 0 for p in pins)


class Teil:
    """Gemeinsame Grundlage: aktiv/inaktiv, GPIO-Objekt öffnen und wieder freigeben."""

    def __init__(self, name, cfg):
        self.name, self.cfg = name, cfg
        self.aktiv = False
        self.echt = None

    def _oeffnen(self):          # in den Unterklassen
        return None

    def aktivieren(self, an):
        if an and not self.aktiv:
            self.aktiv = True
            if GPIOZERO:
                try:
                    self.echt = self._oeffnen()
                except Exception as fehler:      # z. B. Pin belegt: dann simuliert weiter
                    print(f"[Hardware] {self.name}: {fehler}", flush=True)
                    self.echt = None
        elif not an and self.aktiv:
            self._ruhe()
            if self.echt:
                self.echt.close()
            self.echt = None
            self.aktiv = False

    def _ruhe(self):
        pass


DROSSEL = {"wert": 1.0}   # Obergrenze der Motorleistung 0..1 (Konfig-Programm), gilt für alle Motoren


class MotorKanal(Teil):
    """Ein TT-Motor an einem L298N-Kanal. wert -1..1 (Vorzeichen = Richtung)."""

    def __init__(self, name, cfg):
        super().__init__(name, cfg)
        self.wert = 0.0
        self.umkehren = bool(cfg.get("umkehren", False))
        self.rad = cfg.get("rad")      # welches Rad dieser Motor antreibt; None = nicht zugeordnet (fährt nicht)

    def _oeffnen(self):
        c = self.cfg
        if _pins_gesetzt(c["en"], c["in1"], c["in2"]):
            # Start: IN1 und IN2 aus → Motor steht (EN darf an sein, ohne IN-Signal dreht nichts)
            return Motor(forward=gpio_of(c["in1"]), backward=gpio_of(c["in2"]), enable=gpio_of(c["en"]), pwm=True)
        return None

    def _ruhe(self):
        self.setzen(0)

    def setzen(self, wert):
        if not self.aktiv:
            self.wert = 0.0
            return
        self.wert = max(-1.0, min(1.0, float(wert)))
        if self.echt:
            w = (-self.wert if self.umkehren else self.wert) * DROSSEL["wert"]
            if w > 0:
                self.echt.forward(w)
            elif w < 0:
                self.echt.backward(-w)
            else:
                self.echt.stop()


class HardwarePWM:
    """Servo-Signal aus dem PWM-Baustein des Pi (ruhig, ohne Zittern). Braucht in config.txt
    dtoverlay=pwm-2chan,pin=12,func=4,pin2=13,func2=4 → GPIO12 = Kanal 0, GPIO13 = Kanal 1.
    Gleiche Schnittstelle wie PWMOutputDevice: .value 0..1 (Tastgrad), .close(). Start: Tastgrad 0 = kein Puls."""

    KANAL = {12: 0, 13: 1}
    PERIODE_NS = 20_000_000      # 50 Hz

    def __init__(self, gpio):
        if gpio not in self.KANAL:
            raise ValueError(f"GPIO{gpio} hat kein Hardware-PWM")
        chip = "/sys/class/pwm/pwmchip0"
        if not os.path.isdir(chip):
            raise OSError("kein Hardware-PWM (Zeile in config.txt fehlt)")
        self.pfad = f"{chip}/pwm{self.KANAL[gpio]}"
        if not os.path.isdir(self.pfad):
            self._schreiben(f"{chip}/export", self.KANAL[gpio])
        for _ in range(50):          # udev setzt die Rechte kurz nach dem Export
            if os.access(f"{self.pfad}/enable", os.W_OK):
                break
            time.sleep(0.02)
        self._schreiben(f"{self.pfad}/duty_cycle", 0)
        self._schreiben(f"{self.pfad}/period", self.PERIODE_NS)
        self._schreiben(f"{self.pfad}/enable", 0)    # aus = Kanal aus (wie das alte Programm), kein Puls
        self._wert = 0.0
        self.an_seit = None      # Zeitpunkt des Einschaltens: der erste Puls beginnt hier, dann alle 20 ms

    @staticmethod
    def _schreiben(datei, wert):
        with open(datei, "w") as f:
            f.write(str(wert))

    def _luecke(self):
        """Nie mitten in einen Puls schalten (sonst entsteht ein angeschnittener, kürzerer Puls = anderer Befehl):
        warten, bis der laufende Puls sicher vorbei ist (Pulse ≤ 1,65 ms, Fenster 2,6 bis 19 ms der Periode)."""
        if self.an_seit is not None:
            phase = (time.monotonic() - self.an_seit) % 0.02
            if phase < 0.0026 or phase > 0.019:
                time.sleep((0.0026 - phase) % 0.02)

    @property
    def value(self):
        return self._wert

    @value.setter
    def value(self, v):
        v = max(0.0, min(1.0, float(v)))
        if v == self._wert:
            return
        # Ausgleich (Nutzer 2026-12-09, „zuerst immer noch einmal die Bewegung oben“): Der PWM-Baustein übernimmt einen
        # neuen Pulswert vermutlich erst zum nächsten Takt; beim Einschalten kam so zuerst der alte Wert des vorigen
        # Drucks. Darum: aus = erst Pulswert 0 übernehmen lassen (einen Takt laufen), dann abschalten; an = mit 0
        # einschalten, den neuen Wert in der Lücke schreiben, erster echter Puls einen Takt später (an_seit).
        if v == 0:                                   # aus: Pulswert 0 in der Lücke, einen Takt warten, dann abschalten
            self._luecke()
            self._schreiben(f"{self.pfad}/duty_cycle", 0)
            phase = (time.monotonic() - self.an_seit) % 0.02
            time.sleep(0.02 - phase + 0.0026)        # nächster Takt läuft sicher mit 0 (kein Puls)
            self._schreiben(f"{self.pfad}/enable", 0)
            self.an_seit = None
        elif self.an_seit is None:                   # an: mit 0 einschalten, neuer Wert ab dem zweiten Takt
            self._schreiben(f"{self.pfad}/duty_cycle", 0)
            self._schreiben(f"{self.pfad}/enable", 1)
            t0 = time.monotonic()
            time.sleep(0.003)                        # Puls-Fenster des ersten Takts (mit 0) vorbei
            self._schreiben(f"{self.pfad}/duty_cycle", int(v * self.PERIODE_NS))
            self.an_seit = t0 + 0.02                 # erster echter Puls, dann alle 20 ms
        else:                                        # Richtungswechsel im Lauf: zwischen zwei Pulsen umstellen
            self._luecke()
            self._schreiben(f"{self.pfad}/duty_cycle", int(v * self.PERIODE_NS))
        self._wert = v

    def close(self):
        try:
            self._schreiben(f"{self.pfad}/duty_cycle", 0)
            self._schreiben(f"{self.pfad}/enable", 0)
        except OSError:
            pass


class ServoKanal(Teil):
    """360°-Servo (Dauerlauf, keine Rückmeldung). Kein Signal = steht. Bewegung mit festem Puls symmetrisch um
    1500 µs: rechts/oben = 1500 + ausschlag_plus, links/unten = 1500 − ausschlag_minus (Test des Nutzers 2026-12-07:
    1400/1600 µs je 1 s lief sauber hin und zurück). Nach jeder Bewegung ist der Puls aus.
    Kein 0-Punkt, keine Positionsschätzung, keine Grenzen (Nutzer 2026-12-09)."""

    MITTE_US = 1500
    AUSSCHLAG_MIN, AUSSCHLAG_MAX = 20, 150
    ZEIT_MIN = 20                      # ms Impulsdauer eines Pfeil-Schritts = 1 Puls (fest, Nutzer 2026-12-09)
    PULS_S = 0.02                      # ein Servo-Puls je 20 ms
    BREMS_PULSE = 5                    # Bremsen (Test): nach dem Pfeil-Schritt 5 Stopp-Pulse (100 ms) mit MITTE_US, dann aus
    # Pause vor der Bremse (Nutzer 2026-12-09): nach dem Antriebspuls so lange kein Signal (Servo läuft nach), dann Bremse
    PAUSE_MIN, PAUSE_MAX, PAUSE_SCHRITT = 0, 1000, 20  # ms (bis 1000: Nutzer 2026-12-09)
    TOTMANN = 0.3    # s ohne neuen Befehl → Signal aus (gilt nicht während einer zeitgesteuerten Fahrt)

    def __init__(self, name, cfg):
        super().__init__(name, cfg)
        alt = int(cfg.get("ausschlag_us", 100))   # früher ein Wert für beide Richtungen
        # je Richtung eigener Ausschlag, damit beide gleich schnell laufen (Nutzer: unten braucht mehr als oben)
        self.ausschlag_minus_us = max(self.AUSSCHLAG_MIN, min(self.AUSSCHLAG_MAX, int(cfg.get("ausschlag_minus_us", alt))))
        self.ausschlag_plus_us = max(self.AUSSCHLAG_MIN, min(self.AUSSCHLAG_MAX, int(cfg.get("ausschlag_plus_us", alt))))
        # Impulsdauer fest am Minimum: ein Pfeil-Schritt = 1 Puls (20 ms), nicht mehr einstellbar (Nutzer 2026-12-09)
        self.zeit_ms = self.ZEIT_MIN
        self.umkehren = bool(cfg.get("umkehren", False))
        self.bremsen = bool(cfg.get("bremsen", True))           # Standard an (Nutzer 2026-12-09: "bremsen mit 2 impulsen als standard")
        self.brems_pause_ms = self.pause_runden(cfg.get("brems_pause_ms", 40))
        # mit Bremsen so viele Antriebspulse (1–5) vor Pause und Bremse, Standard 2 (Nutzer 2026-12-09)
        self.brems_antrieb = max(1, min(5, int(cfg.get("brems_antrieb", 2))))
        self.richtung = 0          # -1, 0, 1; 0 = kein Signal
        self.letzter = 0.0
        self.fahrt_bis = 0.0       # Ende einer zeitgesteuerten Fahrt (Totmann ruht bis dahin)

    @classmethod
    def pause_runden(cls, ms):
        """Pause vor der Bremse auf 20-ms-Schritte, 0 … 1000 ms."""
        ms = max(cls.PAUSE_MIN, min(cls.PAUSE_MAX, int(round(float(ms)))))
        return int(ms / cls.PAUSE_SCHRITT + 0.5) * cls.PAUSE_SCHRITT

    def an_seit(self):
        """Zeitpunkt, ab dem die Pulse laufen (Hardware-PWM), sonst None."""
        return getattr(self.echt, "an_seit", None)

    def _oeffnen(self):
        if _pins_gesetzt(self.cfg["pin"]):
            # 50 Hz, Tastgrad 0 = kein Puls: beim Start bewegt sich nichts. Hardware-PWM bevorzugt, sonst Software-PWM.
            gpio = gpio_of(self.cfg["pin"])
            try:
                return HardwarePWM(gpio)
            except (OSError, ValueError) as grund:
                print(f"[Hardware] {self.name}: Software-PWM ({grund})", flush=True)
                return PWMOutputDevice(gpio, frequency=50, initial_value=0)
        return None

    def _puls(self, us):
        if self.echt:
            self.echt.value = (us / 20000.0) if us else 0

    def aus(self):
        self.richtung, self.fahrt_bis = 0, 0.0
        self._puls(None)

    def _ruhe(self):
        self.aus()

    def bewegen(self, richtung, jetzt, dauer=None):
        """richtung -1/0/1 (+ = rechts/oben). dauer = zeitgesteuerte Fahrt in s, sonst wiederholen (Totmann)."""
        if not self.aktiv:
            return
        r = (richtung > 0) - (richtung < 0)
        self.richtung, self.letzter = r, jetzt
        self.fahrt_bis = jetzt + dauer if (r and dauer) else 0.0
        if r == 0:
            self._puls(None)
        else:
            self._puls(self._puls_us(r))

    def _puls_us(self, r):
        """Pulsbreite in µs für Richtung r (+ = rechts/oben): 1500 ± Ausschlag dieser Richtung, mit Umkehren."""
        us = r * (self.ausschlag_plus_us if r > 0 else self.ausschlag_minus_us)
        return self.MITTE_US + (-us if self.umkehren else us)

    def stopp_puls(self, jetzt=None, dauer=None):
        """Bremsen: Puls auf MITTE_US (Stillstand) statt Signal aus. Mit dauer: Sicherungs-Ende neu (Takt schaltet
        spätestens dann ab, auch wenn das Signal vorher aus war)."""
        if jetzt is not None and dauer:
            self.fahrt_bis = jetzt + dauer
        self._puls(self.MITTE_US)

    def takt(self, jetzt):
        """Alle 20 ms: Fahrtende und Totmann prüfen (Signal aus, wenn keine Befehle mehr kommen)."""
        if not self.richtung and not self.fahrt_bis:
            return
        if self.fahrt_bis:
            if jetzt >= self.fahrt_bis:
                self.aus()
        elif jetzt - self.letzter > self.TOTMANN:
            self.aus()

    def daten(self):
        return {"pin": self.cfg["pin"], "mitte_us": self.MITTE_US, "ausschlag_minus_us": self.ausschlag_minus_us, "ausschlag_plus_us": self.ausschlag_plus_us,
                "umkehren": self.umkehren, "bremsen": self.bremsen, "brems_pause_ms": self.brems_pause_ms,
                "brems_antrieb": self.brems_antrieb}


class Ultraschall(Teil):
    def _oeffnen(self):
        if _pins_gesetzt(self.cfg["trig"], self.cfg["echo"]):
            # partial=True: Lesen blockiert nie. Ohne Echo (Sensor fehlt/defekt) blieb .distance sonst endlos hängen
            # und legte den ganzen Dienst lahm (Test 2026-12-10, nur vorderer HC angeschlossen).
            return DistanceSensor(echo=gpio_of(self.cfg["echo"]), trigger=gpio_of(self.cfg["trig"]), max_distance=2, partial=True,
                                  queue_len=3)   # Median aus 3 statt 9 Messungen: reagiert nach ca. 0,1 s (Protect Car, 10.12.)
        return None

    def abstand_cm(self):
        if not self.aktiv:
            return None
        if self.echt:
            cm = round(self.echt.distance * 100, 1)
            return cm if cm > 0 else None      # 0 = noch kein Echo gemessen → kein Wert statt "Hindernis bei 0"
        return round(random.uniform(20, 150), 1)   # Simulation


class Hardware:
    def __init__(self, cfg, aktiv):
        self.motoren = {n: MotorKanal(n, c) for n, c in cfg["motoren"].items()}
        self.servos = {n: ServoKanal(n, c) for n, c in cfg["servos"].items()}
        self.sensoren = {n: Ultraschall(n, c) for n, c in cfg["ultraschall"].items()}
        self.kamera_aktiv = False          # Kamera hat noch keine Hardware-Ansteuerung, nur der Schalter
        for gruppe in GRUPPEN:
            self.aktivieren(gruppe, aktiv.get(gruppe, False))

    def zuordnen(self, kanaele):
        """Zuordnung je Motor ändern: {kanal: {"rad": "vorn_links" oder None, "umkehren": bool}}. Pins bleiben."""
        for kanal, z in kanaele.items():
            m = self.motoren[kanal]
            m.setzen(0)
            m.rad, m.umkehren = (z.get("rad") or None), bool(z.get("umkehren", False))

    def _teile(self, gruppe):
        return {"motoren": self.motoren, "servos": self.servos, "ultraschall": self.sensoren}.get(gruppe, {})

    def aktivieren(self, gruppe, an):
        if gruppe not in GRUPPEN:
            raise ValueError(f"unbekannte Gruppe {gruppe!r}")
        if gruppe == "kamera":
            self.kamera_aktiv = bool(an)
        for t in self._teile(gruppe).values():
            t.aktivieren(bool(an))

    def aktiv(self):
        return {g: (self.kamera_aktiv if g == "kamera" else all(t.aktiv for t in self._teile(g).values()))
                for g in GRUPPEN}

    def simuliert(self):
        """Namen aller aktiven Teile, die (noch) ohne Pins laufen."""
        teile = [*self.motoren.values(), *self.servos.values(), *self.sensoren.values()]
        return [t.name for t in teile if t.aktiv and t.echt is None]

    def alle_motoren_aus(self):
        for m in self.motoren.values():
            m.setzen(0)
