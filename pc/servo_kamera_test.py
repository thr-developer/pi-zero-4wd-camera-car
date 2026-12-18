#!/usr/bin/env python3
"""Servo-Test für die Kamera (17.12.2026): Kopf fährt wie bei der Suche diagonal von links unten nach rechts oben
und zurück, erst langsam, dann schneller. Nach jedem Schritt wird geprüft, ob noch ein Kamerabild kommt und ob der
Pi neue I2C-Fehler der Kamera meldet. Beim ersten Ausfall: sofort Stopp und Ausgabe, bei welcher Stellung.

Start:  python servo_kamera_test.py [--pi 192.168.1.30] [--durchgaenge 6]
"""
import argparse
import json
import os
import subprocess
import time

import numpy as np
import requests


def i2c_fehler(pi):
    try:
        r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", f"pi@{pi}",
                            "dmesg | grep -c 'i2c read error'"], capture_output=True, text=True, timeout=15)
        return int(r.stdout.strip() or 0)
    except (subprocess.SubprocessError, ValueError):
        return None


def bild_ok(url):
    try:
        r = requests.get(f"{url}/stream.jpg", timeout=4)
        return r.status_code == 200 and len(r.content) > 5000
    except requests.RequestException:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pi", default="192.168.1.30")
    ap.add_argument("--durchgaenge", type=int, default=6)
    a = ap.parse_args()
    url = f"http://{a.pi}"
    s = requests.Session()
    st = s.get(f"{url}/api/pc/status", timeout=3).json()
    e = st["servo_einstellungen"]
    lo = (e["schwenk"]["min_grad"], e["neige"]["min_grad"])
    hi = (e["schwenk"]["max_grad"], e["neige"]["max_grad"])
    mitte = (e["schwenk"]["mitte_grad"], e["neige"]["mitte_grad"])
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kalibrierung.json"), encoding="utf-8") as f:
            richtung = json.load(f)["richtung"]
    except (OSError, ValueError, KeyError):
        richtung = [-1, 1]
    # Richtung −1: größerer Schwenkwinkel = Kamera schaut nach LINKS; Neigen +1: kleinerer Winkel = nach UNTEN
    links, rechts = (hi[0], lo[0]) if richtung[0] < 0 else (lo[0], hi[0])
    unten, oben = (lo[1], hi[1]) if richtung[1] > 0 else (hi[1], lo[1])
    print(f"Anschläge schwenk {lo[0]}–{hi[0]}, neige {lo[1]}–{hi[1]}; links unten = ({links}, {unten}), "
          f"rechts oben = ({rechts}, {oben})")

    fehler_start = i2c_fehler(a.pi)
    if not bild_ok(url):
        print("Schon vor dem Test kein Kamerabild – Abbruch.")
        return
    print(f"Start: Bild ok, I2C-Fehler bisher {fehler_start}")
    schritte = 9
    for d in range(a.durchgaenge):
        pause = max(0.15, 0.8 - d * 0.13)        # von langsam (0,8 s je Schritt) bis schnell (0,15 s)
        hin = [(links + (rechts - links) * k / (schritte - 1), unten + (oben - unten) * k / (schritte - 1))
               for k in range(schritte)]
        for nr, (sw, ne) in enumerate(hin + hin[::-1][1:]):
            s.post(f"{url}/api/pc/befehl", json={"typ": "kamera_winkel", "schwenk": round(sw, 1),
                                                   "neige": round(ne, 1)}, timeout=2)
            time.sleep(pause)
            if not bild_ok(url):
                f = i2c_fehler(a.pi)
                print(f"!!! KAMERA AUSGEFALLEN: Durchgang {d + 1}, Schritt {nr + 1}, schwenk {sw:.0f}° neige {ne:.0f}°, "
                      f"Schritttempo {pause:.2f} s, I2C-Fehler jetzt {f} (vorher {fehler_start})")
                s.post(f"{url}/api/pc/befehl", json={"typ": "kamera_winkel", "schwenk": round(sw, 1),
                                                       "neige": round(ne, 1)}, timeout=2)   # Kopf bleibt stehen
                return
        f = i2c_fehler(a.pi)
        print(f"Durchgang {d + 1}/{a.durchgaenge} ok (Schritt {pause:.2f} s), I2C-Fehler {f}", flush=True)
        if f is not None and fehler_start is not None and f > fehler_start:
            print("!!! Neue I2C-Fehler, obwohl das Bild noch kommt – Stopp.")
            return
    s.post(f"{url}/api/pc/befehl", json={"typ": "kamera_winkel", "schwenk": mitte[0], "neige": mitte[1]}, timeout=2)
    print("Test bestanden: Kamera blieb bei allen Durchgängen stabil.")


if __name__ == "__main__":
    main()
