# SPDX-License-Identifier: GPL-3.0-only
"""Ansteuerung der Hardware. Jede Baugruppe (Motoren, Servos, Abstandsmesser, Kamera) lässt sich aktivieren und
deaktivieren. Deaktiviert: keine GPIO-Zugriffe, Befehle werden ignoriert, keine Messwerte.
Aktiviert läuft ein Teil echt, sobald alle seine Pins gesetzt sind, sonst simuliert. GPIO über gpiozero."""
import math
import os
import random
import threading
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
    """180°-Servo (SG92R, Positionsservo). Der Puls legt den Winkel fest: 500 µs = 0°, 2400 µs = 180° (SG92R-Datenblatt).
    Das Signal bleibt an, damit der Servo die Position hält. Beim Aktivieren (Dienststart oder Schalter) fährt der Servo
    sofort auf mitte_grad (90°). Winkelgrenzen min_grad/max_grad stehen in config.toml."""

    PULS_MIN_US, PULS_MAX_US = 500, 2400     # Puls für 0° und 180°
    SCHRITT_MIN, SCHRITT_MAX = 1, 30         # Pfeil-Schritt in Grad

    def __init__(self, name, cfg):
        super().__init__(name, cfg)
        self.min_grad = max(0, min(180, int(cfg.get("min_grad", 0))))
        self.max_grad = max(self.min_grad, min(180, int(cfg.get("max_grad", 180))))
        self.mitte_grad = max(self.min_grad, min(self.max_grad, int(cfg.get("mitte_grad", 90))))
        self.schritt_grad = max(self.SCHRITT_MIN, min(self.SCHRITT_MAX, int(cfg.get("schritt_grad", 5))))
        self.umkehren = bool(cfg.get("umkehren", False))
        # Höchsttempo in Grad pro Sekunde (0 = ungebremst). Einstellbar auf /konfig/servos (2026-12-16).
        self.max_grad_s = max(0, min(self.TEMPO_MAX, int(cfg.get("max_grad_s", 0))))
        self.winkel = float(self.mitte_grad)   # tatsächlich gesendeter Winkel
        self.ziel = self.winkel                # gewünschter Winkel (bei Tempobegrenzung fährt winkel langsam hin)
        self.signal = False        # läuft gerade ein Puls?
        self._rampe = None

    TEMPO_MAX = 600                # Grad pro Sekunde, Obergrenze der Einstellung
    TAKT_S = 0.02                  # Rampe: alle 20 ms ein Schritt (= ein Servo-Puls)

    def grenzen(self, min_grad=None, max_grad=None, mitte_grad=None):
        """Anschläge und Nullpunkt (Mitte) neu setzen. Immer 0 ≤ min ≤ mitte ≤ max ≤ 180."""
        lo = self.min_grad if min_grad is None else int(round(float(min_grad)))
        hi = self.max_grad if max_grad is None else int(round(float(max_grad)))
        mi = self.mitte_grad if mitte_grad is None else int(round(float(mitte_grad)))
        lo, hi = max(0, min(180, lo)), max(0, min(180, hi))
        if lo > hi:
            raise ValueError("unterer Anschlag größer als oberer")
        if not lo <= mi <= hi:
            raise ValueError(f"Nullpunkt {mi}° liegt außerhalb der Anschläge {lo}–{hi}°")
        self.min_grad, self.max_grad, self.mitte_grad = lo, hi, mi
        if self.aktiv:
            self.setzen(self.ziel)     # liegt der Servo jetzt außerhalb, fährt er an den Anschlag

    def _rampe_laufen(self):
        while self.aktiv and self.signal and self.max_grad_s > 0 and abs(self.ziel - self.winkel) > 0.05:
            schritt = self.max_grad_s * self.TAKT_S
            d = self.ziel - self.winkel
            self.winkel = self.ziel if abs(d) <= schritt else self.winkel + math.copysign(schritt, d)
            self._senden()
            time.sleep(self.TAKT_S)
        self._rampe = None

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

    def aktivieren(self, an):
        """Beim Aktivieren (Dienststart oder Schalter) sofort die Mittelstellung anfahren (Nutzer 2026-12-14)."""
        war_aktiv = self.aktiv
        super().aktivieren(an)
        if an and not war_aktiv:
            self.winkel = self.ziel = float(self.mitte_grad)
            self._senden()

    def puls_us(self, winkel=None):
        w = self.winkel if winkel is None else winkel
        return round(self.PULS_MIN_US + (self.PULS_MAX_US - self.PULS_MIN_US) * w / 180.0)

    def _senden(self):
        self.signal = True
        if self.echt:
            self.echt.value = self.puls_us() / 20000.0

    def aus(self):
        """Signal aus: der Servo hält die Position nicht mehr (nur beim Deaktivieren/Beenden nötig)."""
        self.signal = False
        if self.echt:
            self.echt.value = 0

    def _ruhe(self):
        self.aus()

    def setzen(self, winkel):
        """Winkel in Grad anfahren (begrenzt auf min_grad … max_grad)."""
        if not self.aktiv:
            return
        neu = max(self.min_grad, min(self.max_grad, float(winkel)))
        self.ziel = neu
        if self.max_grad_s > 0 and self.signal:
            # Tempo gedrosselt: ein Hintergrund-Thread fährt winkel in kleinen Schritten zum Ziel
            if self._rampe is None:
                self._rampe = threading.Thread(target=self._rampe_laufen, daemon=True)
                self._rampe.start()
            return
        if self.signal and self.puls_us(neu) == self.puls_us():
            self.winkel = neu            # gleicher Puls: nichts neu schreiben
            return
        self.winkel = neu
        self._senden()

    def schritt(self, richtung):
        """Ein Pfeil-Schritt: schritt_grad Grad in Richtung (+ = rechts/oben), mit Umkehren."""
        r = (richtung > 0) - (richtung < 0)
        self.setzen(self.ziel + (-r if self.umkehren else r) * self.schritt_grad)

    def verschieben(self, grad):
        """Joystick: um grad Grad weiter (+ = rechts/oben), mit Umkehren."""
        self.setzen(self.ziel + (-grad if self.umkehren else grad))

    def mitte(self):
        self.setzen(self.mitte_grad)

    def daten(self):
        return {"pin": self.cfg["pin"], "winkel": round(self.ziel), "min_grad": self.min_grad, "max_grad": self.max_grad,
                "mitte_grad": self.mitte_grad, "schritt_grad": self.schritt_grad, "umkehren": self.umkehren,
                "max_grad_s": self.max_grad_s, "signal": self.signal}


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
