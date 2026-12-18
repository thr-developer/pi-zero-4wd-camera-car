#!/usr/bin/env python3
"""PC-Seite: Livebild vom Auto holen und Befehle schicken (Grundlage für die Personenverfolgung).

Benötigt:  pip install opencv-python requests
Aufruf:    python pc_verbindung.py --pi 192.168.1.30
           python pc_verbindung.py --pi 192.168.1.30 --test     (Kamerakopf kurz links/rechts, kein Fahren)

Im Fenster:  W/S = vor/zurück, A/D = lenken, Leertaste = Stopp, C = Kamera Mitte, Q = Ende.
Hier kommt später die Personenerkennung hinein: in auswerten() aus dem Bild x/y berechnen.
"""
import argparse
import threading
import time

import cv2
import requests


class Auto:
    """Befehle an den Pi. Fahren muss mindestens alle 0,5 s wiederholt werden (Totmann), das macht der Sende-Thread."""

    def __init__(self, pi, schluessel=""):
        self.url = f"http://{pi}"
        self.s = requests.Session()
        if schluessel:
            self.s.headers["X-Schluessel"] = schluessel
        self.fahrt = None              # (x, y, tempo) oder None = stehen
        self.status = {}
        threading.Thread(target=self._senden, daemon=True).start()

    def befehl(self, **daten):
        try:
            r = self.s.post(f"{self.url}/api/pc/befehl", json=daten, timeout=1)
            antwort = r.json()
            if r.ok:
                self.status = antwort
            else:
                print("Fehler:", antwort.get("fehler"))
            return antwort
        except requests.RequestException as fehler:
            print("keine Verbindung:", fehler)
            return None

    def fahren(self, x, y, tempo=0.5):
        self.fahrt = (x, y, tempo)

    def stopp(self):
        self.fahrt = None
        self.befehl(typ="stopp")

    def kamera(self, x, y):
        self.befehl(typ="kamera", x=x, y=y)

    def _senden(self):
        while True:
            if self.fahrt:
                x, y, tempo = self.fahrt
                self.befehl(typ="fahren", x=x, y=y, tempo=tempo, schutz=True)
            time.sleep(0.1)


def auswerten(bild):
    """Platzhalter für die Personenerkennung: gibt (x, y) zurück oder None. Noch nicht umgesetzt."""
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pi", default="192.168.1.30", help="IP oder Name des Autos")
    p.add_argument("--schluessel", default="")
    p.add_argument("--test", action="store_true", help="nur Kamerakopf kurz bewegen und Status zeigen")
    a = p.parse_args()
    auto = Auto(a.pi, a.schluessel)

    if a.test:
        for x in (-0.5, 0.5, 0):
            print(auto.befehl(typ="kamera", x=x, y=0))
            time.sleep(1)
        return

    video = cv2.VideoCapture(f"http://{a.pi}/stream.mjpg")
    if not video.isOpened():
        raise SystemExit("Kein Livebild. Ist die Kamera in /konfig eingeschaltet?")
    tempo = 0.5
    try:
        while True:
            ok, bild = video.read()
            if not ok:
                print("Bild verloren, verbinde neu …")
                video.release(); time.sleep(1)
                video = cv2.VideoCapture(f"http://{a.pi}/stream.mjpg")
                continue
            cv2.imshow("Auto", bild)
            taste = cv2.waitKey(1) & 0xFF
            if taste == ord("q"):
                break
            if taste == ord("w"):
                auto.fahren(0, 1, tempo)
            elif taste == ord("s"):
                auto.fahren(0, -1, tempo)
            elif taste == ord("a"):
                auto.fahren(-1, 0, tempo)
            elif taste == ord("d"):
                auto.fahren(1, 0, tempo)
            elif taste == ord(" "):
                auto.stopp()
            elif taste == ord("c"):
                auto.befehl(typ="kamera_mitte")
    finally:
        auto.stopp()
        video.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
