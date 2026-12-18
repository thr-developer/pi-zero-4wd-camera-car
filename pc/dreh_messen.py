#!/usr/bin/env python3
"""Misst, wie weit sich das Auto bei einem Drehstoß dreht (Kamera als Messgerät). Version 1 (16.12.2026).

Kopf steht auf dem Nullpunkt, Auto dreht einen Stoß mit fester Leistung; aus der Verschiebung des Bildes
(ORB-Merkmale, Median) wird der Drehwinkel berechnet: Grad = Pixel / (Bildbreite / Bildwinkel).
Start:  python dreh_messen.py            (Auto braucht ringsum ca. 30 cm Platz, Wand mit Struktur im Blick)
Ergebnis wird in dreh_modell.json gespeichert und von roboter_modi.py zum Ausrichten benutzt.
"""
import argparse
import json
import os
import time

import cv2
import numpy as np
import requests

BLICKWINKEL = 54.0
DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dreh_modell.json")


def bild(url):
    b = cv2.imdecode(np.frombuffer(requests.get(f"{url}/stream.jpg", timeout=5).content, np.uint8), 1)
    return cv2.cvtColor(cv2.resize(b, (640, int(b.shape[0] * 640 / b.shape[1]))), cv2.COLOR_BGR2GRAY)


def verschiebung(a, b):
    orb = cv2.ORB_create(1500)
    ka, da = orb.detectAndCompute(a, None)
    kb, db = orb.detectAndCompute(b, None)
    if da is None or db is None:
        return None
    m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, db), key=lambda m: m.distance)[:300]
    if len(m) < 25:
        return None
    return float(np.median([kb[x.trainIdx].pt[0] - ka[x.queryIdx].pt[0] for x in m]))


def stoss(s, url, x, dauer):
    ende = time.monotonic() + dauer
    while time.monotonic() < ende:
        s.post(f"{url}/api/pc/befehl", json={"typ": "fahren", "x": x, "y": 0.0, "tempo": 1.0, "schutz": True}, timeout=0.5)
        time.sleep(0.05)
    s.post(f"{url}/api/pc/befehl", json={"typ": "stopp"}, timeout=0.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pi", default="192.168.1.30")
    ap.add_argument("--leistung", type=float, default=0.85)
    a = ap.parse_args()
    url = f"http://{a.pi}"
    s = requests.Session()
    s.post(f"{url}/api/pc/befehl", json={"typ": "kamera_mitte"}, timeout=2)
    time.sleep(1.0)
    px_je_grad = 640 / BLICKWINKEL
    werte = []
    for dauer in (0.3, 0.45, 0.6, 0.8):
        for richtung in (1, -1):
            vorher = bild(url)
            stoss(s, url, richtung * a.leistung, dauer)
            time.sleep(0.8)                                # ausrollen lassen, Bild beruhigen
            nachher = bild(url)
            d = verschiebung(vorher, nachher)
            grad = None if d is None else -d / px_je_grad * richtung   # Auto dreht rechts → Bild wandert links
            werte.append((dauer, richtung, grad))
            print(f"Stoß {dauer:.2f} s {'rechts' if richtung > 0 else 'links '}: "
                  + ("nicht messbar" if grad is None else f"{grad:5.1f}°"), flush=True)
    gut = [(d, g) for d, _, g in werte if g is not None and g > 0]
    if len(gut) >= 3:
        # Modell: Grad = steigung * (Dauer − totzeit)   (Totzeit = Anfahrrampe + Haftreibung)
        dd, gg = np.array([x[0] for x in gut]), np.array([x[1] for x in gut])
        steigung, achse = np.polyfit(dd, gg, 1)
        totzeit = -achse / steigung if steigung > 0 else 0.0
        modell = {"leistung": a.leistung, "grad_je_s": float(steigung), "totzeit_s": float(totzeit),
                  "messwerte": werte, "datum": time.strftime("%Y-%m-%d %H:%M")}
        with open(DATEI, "w", encoding="utf-8") as f:
            json.dump(modell, f, indent=1)
        print(f"Modell: Grad = {steigung:.0f} °/s × (Dauer − {totzeit:.2f} s)  → gespeichert in {DATEI}")
    else:
        print("Zu wenige Messwerte – Kamera auf eine Wand mit Struktur richten und nochmal.")


if __name__ == "__main__":
    main()
