# SPDX-License-Identifier: GPL-3.0-only
"""Kamerabild (OV5647) als MJPEG-Strom für die Steuerseite.
Die Kamera läuft nur, solange jemand zuschaut, und geht 5 s nach dem letzten Zuschauer aus (Strom, Wärme).
picamera2 wird erst beim ersten Zuschauer geladen (braucht viel Speicher).
drehen = Bild um 180° (Kamera auf dem Kopf eingebaut), macht der Sensor selbst, kostet keine Rechenzeit.
Neustart (Nutzer 2026-12-09): kommt 2 s lang kein Bild (z. B. Wackler am Flachbandkabel), schließt der Wächter die
Kamera und öffnet sie neu; klappt das nicht, versucht er es alle 2 s wieder. Von Hand: Baugruppe Kamera aus und
wieder ein (Schalter in den Einstellungen)."""
import io
import threading
import time

# 14.12.2026: schärferes Bild bei gleichen 15 Bildern/s. Gemessen auf dem Zero 2 W (Hardware-MJPEG-Encoder):
# vorher 640x480 mit Standard-Bitrate = 17 kB/Bild (2,1 Mbit/s); jetzt 1296x972 (Sensor-Modus, gleicher Bildwinkel) mit
# 12 Mbit/s = 47 kB/Bild (5,8 Mbit/s), weiter 15 Bilder/s. Bei schwachem WLAN BITRATE senken (z. B. 8_000_000).
BREITE, HOEHE, BILDER_PRO_S = 1296, 972, 15
BITRATE = 12_000_000
NACHLAUF_S = 5.0
KEIN_BILD_S = 2.0           # so lange ohne neues Bild → Kamera neu starten


class _Ausgabe(io.BufferedIOBase):
    """Der JPEG-Encoder schreibt jedes fertige Bild hierher."""

    def __init__(self, kamera):
        self.k = kamera

    def write(self, daten):
        with self.k.neu:
            self.k.bild, self.k.nr = bytes(daten), self.k.nr + 1
            self.k.letztes_bild = time.monotonic()
            self.k.neu.notify_all()
        return len(daten)


class Kamera:
    def __init__(self, drehen=False, bild_abstand=lambda: 0.0):
        self.drehen = bool(drehen)
        self.bild_abstand = bild_abstand    # Mindestabstand der Bilder in s, None = gerade keins senden (Funk knapp)
        self.neu = threading.Condition()
        self.bild, self.nr = None, 0
        self.zuschauer = 0
        self.cam = None
        self.an = False             # bleibt beim Neustart (Drehen umgestellt) an, damit die Zuschauer verbunden bleiben
        self.fehler = None
        self._sperre = threading.Lock()
        self._aus_nr = 0
        self.letztes_bild = 0.0
        self.neustarts = 0          # Zähler seit Programmstart (nur fürs Protokoll)
        self._waechter_laeuft = False
        # Bild-Wächter der Steuerseite (Nutzer 2026-12-09): je Verbindung (id aus ?t=) der Zeitpunkt, zu dem das
        # letzte Bild abgenommen wurde. Hängt die Verbindung, bleibt er stehen; die Seite fragt nach und verbindet neu.
        self.gesendet = {}

    def lebt(self, sid, grenze_s):
        """True, wenn über die Verbindung sid in den letzten grenze_s Sekunden ein Bild hinausging."""
        t = self.gesendet.get(str(sid))
        return t is not None and time.monotonic() - t <= grenze_s

    def _starten(self):
        if self.cam:
            return
        self.letztes_bild = time.monotonic() + 3.0   # fürs erste Bild 5 s Zeit geben (Start dauert länger)
        if not self._waechter_laeuft:
            self._waechter_laeuft = True
            threading.Thread(target=self._waechter, daemon=True).start()
        from libcamera import Transform
        from picamera2 import Picamera2
        from picamera2.encoders import MJPEGEncoder
        from picamera2.outputs import FileOutput
        cam = Picamera2()
        try:
            cam.configure(cam.create_video_configuration(
                main={"size": (BREITE, HOEHE)}, controls={"FrameRate": BILDER_PRO_S},
                transform=Transform(hflip=self.drehen, vflip=self.drehen)))
            cam.start_recording(MJPEGEncoder(bitrate=BITRATE), FileOutput(_Ausgabe(self)))
        except Exception:
            cam.close()
            raise
        self.cam, self.an, self.fehler = cam, True, None
        print(f"[Kamera] an ({BREITE}x{HOEHE}, {BILDER_PRO_S} Bilder/s{', 180° gedreht' if self.drehen else ''})", flush=True)

    def _zu(self):
        if self.cam:
            try:
                self.cam.stop_recording()
                self.cam.close()
            except Exception as grund:
                print(f"[Kamera] Ausschalten: {grund}", flush=True)
            self.cam = None

    def _aus(self):
        self._aus_nr += 1
        if self.cam:
            self._zu()
            print("[Kamera] aus", flush=True)
        self.an = False
        with self.neu:
            self.neu.notify_all()

    def aus(self):
        with self._sperre:
            self._aus()

    def einstellen(self, drehen):
        """Drehen umstellen. Läuft die Kamera, startet sie damit neu; die Zuschauer bleiben verbunden."""
        with self._sperre:
            drehen = bool(drehen)
            if drehen == self.drehen:
                return
            self.drehen = drehen
            if self.cam:
                self._zu()
                try:
                    self._starten()
                except Exception:
                    self._aus()
                    raise

    def _neu_starten(self, grund):
        """Kamera schließen und neu öffnen (unter _sperre aufrufen). Zuschauer bleiben verbunden."""
        self.neustarts += 1
        print(f"[Kamera] Neustart Nr. {self.neustarts}: {grund}", flush=True)
        self._zu()
        try:
            self._starten()
            return True
        except Exception as fehler:
            self.fehler = str(fehler)
            self.letztes_bild = time.monotonic()  # nächster Versuch in KEIN_BILD_S
            print(f"[Kamera] Neustart fehlgeschlagen: {fehler}", flush=True)
            return False

    def neu_starten(self, grund):
        """Knopf „Kamera neu“ (Nutzer 2026-12-09): läuft die Kamera, schließen und neu öffnen; Zuschauer bleiben
        verbunden. Ist sie aus, nichts tun (einschalten nur über den Schalter bzw. das Verbinden der Seite)."""
        with self._sperre:
            if not self.an:
                return False
            return self._neu_starten(grund)

    def _waechter(self):
        """Läuft, solange die Kamera an sein soll. Kein neues Bild seit KEIN_BILD_S → neu starten."""
        while True:
            time.sleep(0.5)
            with self._sperre:
                if not self.an:
                    self._waechter_laeuft = False   # unter der Sperre: ein neuer Start sieht das sofort
                    return
                if time.monotonic() - self.letztes_bild > KEIN_BILD_S:
                    self._neu_starten(f"{KEIN_BILD_S:.0f} s kein Bild")

    def _spaeter_aus(self, nr):
        time.sleep(NACHLAUF_S)
        with self._sperre:
            if nr == self._aus_nr and not self.zuschauer:
                self._aus()

    def strom(self, laeuft, sid=None):
        """Erzeugt den MJPEG-Strom (multipart/x-mixed-replace). laeuft() = Baugruppe Kamera noch aktiv?
        sid = Kennung der Verbindung für den Bild-Wächter der Seite."""
        sid = str(sid)
        self.gesendet[sid] = time.monotonic() + 5.0     # Start: 5 s Luft
        with self._sperre:
            try:
                self._starten()
            except Exception as grund:
                self.gesendet.pop(sid, None)
                self.fehler = str(grund)
                print(f"[Kamera] Start fehlgeschlagen: {grund}", flush=True)
                raise
            self.zuschauer += 1
        try:
            nr, zuletzt = self.nr, 0.0
            while laeuft() and self.an:
                abstand = self.bild_abstand()
                if abstand is None or time.monotonic() - zuletzt < abstand:
                    time.sleep(0.02)                       # Bilder auslassen, danach mit dem neuesten weiter
                    continue
                with self.neu:
                    self.neu.wait_for(lambda: self.nr != nr or not self.an, timeout=2)
                    if self.nr == nr:
                        continue
                    nr, bild = self.nr, self.bild
                zuletzt = time.monotonic()
                yield (b"--bild\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(bild)).encode() +
                       b"\r\n\r\n" + bild + b"\r\n")
                self.gesendet[sid] = time.monotonic()      # Bild wurde abgenommen (Verbindung lebt)
        finally:
            self.gesendet.pop(sid, None)
            with self._sperre:
                self.zuschauer -= 1
                self._aus_nr += 1
                nr_aus = self._aus_nr
            threading.Thread(target=self._spaeter_aus, args=(nr_aus,), daemon=True).start()
