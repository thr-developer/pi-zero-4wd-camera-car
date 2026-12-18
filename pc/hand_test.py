#!/usr/bin/env python3
"""Handerkennung + Gesten am Livebild vom Pi (nur Anzeige, das Auto fährt nicht). Version 1 (16.12.2026).

Start:  python hand_test.py            (andere IP: --pi 192.168.1.xx)
Ende:   Q im Fenster

Ablauf je Bild:
  1. Handfläche finden   – MediaPipe Palm Detection (OpenCV Model Zoo, 192×192)
  2. 21 Fingerpunkte     – MediaPipe Handpose (224×224, Ausschnitt um die Handfläche, gedreht wie die Hand)
  3. Geste bestimmen     – welche Finger gestreckt sind (Abstände, unabhängig von der Drehung der Hand)
  4. Bewegung            – Handmitte über 0,6 s: Wischen links/rechts/hoch/runter
Eine Geste gilt erst, wenn sie STABIL_BILDER Bilder lang gleich erkannt wurde.
Links/rechts = im Kamerabild (die Kamera schaut dich an → gespiegelt zu deiner Sicht).
"""
import argparse
import collections
import math
import os
import time

import cv2
import numpy as np
import requests

from kamera_folgen import Livebild

MODELLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelle")
PALM_DATEI = os.path.join(MODELLE, "palm_detection_mediapipe_2023feb.onnx")
HAND_DATEI = os.path.join(MODELLE, "handpose_estimation_mediapipe_2023feb.onnx")

PALM_SICHER = 0.4          # Mindest-Sicherheit Handfläche (0,5 übersah Hände auf Abstand/von unten)
HAND_SICHER = 0.5          # Mindest-Sicherheit Fingerpunkte
STABIL_BILDER = 4          # so viele Bilder hintereinander gleiche Geste → gilt
WISCH_S = 0.6              # Zeitfenster für Wischbewegung
WISCH_ANTEIL = 0.25        # Hand muss sich in WISCH_S um 25 % der Bildbreite bewegen

FINGER = {"Daumen": (2, 3, 4), "Zeige": (6, 7, 8), "Mittel": (10, 11, 12), "Ring": (14, 15, 16), "Klein": (18, 19, 20)}
VERBINDUNGEN = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12),
                (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (0, 17), (17, 18), (18, 19), (19, 20)]


def _anker():
    """SSD-Anker der Palm Detection: 24×24 Felder × 2 (Schritt 8) + 12×12 × 6 (Schritt 16) = 2016."""
    a = []
    for n, je in ((24, 2), (12, 6)):
        for y in range(n):
            for x in range(n):
                a += [((x + 0.5) / n, (y + 0.5) / n)] * je
    return np.array(a, np.float32)


class Handflaeche:
    GROESSE = 192

    def __init__(self):
        self.netz = cv2.dnn.readNet(PALM_DATEI)
        self.anker = _anker()

    def finden(self, bild):
        """→ Liste von (Rechteck x1,y1,x2,y2, 7 Punkte der Handfläche, Sicherheit) in Bildpixeln."""
        h, w = bild.shape[:2]
        f = self.GROESSE / max(h, w)
        nh, nw = int(h * f), int(w * f)
        oben, links = (self.GROESSE - nh) // 2, (self.GROESSE - nw) // 2
        eingabe = np.zeros((self.GROESSE, self.GROESSE, 3), np.uint8)
        eingabe[oben:oben + nh, links:links + nw] = cv2.resize(bild, (nw, nh))
        blob = cv2.cvtColor(eingabe, cv2.COLOR_BGR2RGB).astype(np.float32)[None] / 255.0   # NHWC
        self.netz.setInput(blob)
        aus = self.netz.forward(self.netz.getUnconnectedOutLayersNames())
        roh = next(o for o in aus if o.shape[-1] == 18)[0]
        sicher = 1 / (1 + np.exp(-next(o for o in aus if o.shape[-1] == 1)[0, :, 0].astype(np.float64)))
        auswahl = np.where(sicher > PALM_SICHER)[0]
        if not len(auswahl):
            return []
        g = float(self.GROESSE)
        mitte = roh[auswahl, :2] / g + self.anker[auswahl]
        groesse = roh[auswahl, 2:4] / g
        boxen = np.concatenate([mitte - groesse / 2, mitte + groesse / 2], 1) * g
        punkte = (roh[auswahl, 4:].reshape(-1, 7, 2) / g + self.anker[auswahl, None]) * g
        verschub = np.array([links, oben], np.float32)
        boxen = (boxen.reshape(-1, 2, 2) - verschub).reshape(-1, 4) / f
        punkte = (punkte - verschub) / f
        xywh = [[b[0], b[1], b[2] - b[0], b[3] - b[1]] for b in boxen.tolist()]
        idx = np.array(cv2.dnn.NMSBoxes(xywh, sicher[auswahl].tolist(), PALM_SICHER, 0.3)).flatten()
        return [(boxen[i], punkte[i], float(sicher[auswahl][i])) for i in idx]


class Handpunkte:
    GROESSE = 224

    def __init__(self):
        self.netz = cv2.dnn.readNet(HAND_DATEI)
        self.namen = sorted(self.netz.getUnconnectedOutLayersNames())

    def finden(self, bild, box, punkte):
        """Ausschnitt um die Handfläche (gedreht, sodass die Finger nach oben zeigen) → 21 Punkte in Bildpixeln."""
        handgelenk, mittelfinger = punkte[0], punkte[2]
        winkel = math.atan2(mittelfinger[1] - handgelenk[1], mittelfinger[0] - handgelenk[0]) + math.pi / 2
        b, h = box[2] - box[0], box[3] - box[1]
        seite = max(b, h) * 2.6
        richtung = np.array([math.sin(winkel), -math.cos(winkel)])          # zeigt zu den Fingern
        mitte = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]) + richtung * 0.5 * max(b, h)
        M = cv2.getRotationMatrix2D(tuple(mitte), math.degrees(winkel), self.GROESSE / seite)
        M[:, 2] += self.GROESSE / 2 - mitte
        aus_bild = cv2.warpAffine(bild, M, (self.GROESSE, self.GROESSE), borderValue=(0, 0, 0))
        blob = cv2.cvtColor(aus_bild, cv2.COLOR_BGR2RGB).astype(np.float32)[None] / 255.0
        self.netz.setInput(blob)
        aus = dict(zip(self.namen, self.netz.forward(self.namen)))
        werte = [aus[n] for n in self.namen]
        lm = next(v for v in werte if v.size == 63).reshape(21, 3)[:, :2]
        # 3D-Punkte in Metern (Ausgabe "Identity_3"): unabhängig von Blickwinkel und Abstand der Kamera
        self.welt = aus[self.namen[-1]].reshape(21, 3).astype(np.float32) if aus[self.namen[-1]].size == 63 else None
        einzel = [float(v.flatten()[0]) for v in werte if v.size == 1]
        sicher = einzel[0] if einzel else 1.0
        rechts = einzel[1] if len(einzel) > 1 else 0.5
        if sicher < HAND_SICHER:
            return None, sicher, rechts
        Mi = cv2.invertAffineTransform(M)
        pts = (np.hstack([lm, np.ones((21, 1))]) @ Mi.T).astype(np.float32)
        return pts, sicher, rechts


def gestreckt(p):
    """Welche Finger sind gestreckt? Spitze weiter vom Handgelenk entfernt als das Mittelgelenk (Daumen: vom
    Kleinfinger-Ansatz aus) → funktioniert, egal wie die Hand gedreht ist."""
    d = lambda a, b: float(np.linalg.norm(p[a] - p[b]))
    ergebnis = {}
    for name, (basis, mitte, spitze) in FINGER.items():
        bezug = 17 if name == "Daumen" else 0
        ergebnis[name] = d(spitze, bezug) > d(mitte, bezug) * (1.15 if name == "Daumen" else 1.1)
    return ergebnis


def geste(p):
    f = gestreckt(p)
    n = sum(f.values())
    if n == 0:
        return "Faust"
    if n == 5:
        return "offene Hand"
    if f["Daumen"] and n == 1:
        oben = p[4][1] < p[0][1] - 0.5 * np.linalg.norm(p[0] - p[9])
        unten = p[4][1] > p[0][1] + 0.5 * np.linalg.norm(p[0] - p[9])
        return "Daumen hoch" if oben else ("Daumen runter" if unten else "Daumen")
    if f["Zeige"] and n == 1 or f["Zeige"] and f["Daumen"] and n == 2:
        dx, dy = p[8] - p[5]
        if abs(dx) > abs(dy):
            return "zeigt rechts (im Bild)" if dx > 0 else "zeigt links (im Bild)"
        return "zeigt hoch" if dy < 0 else "zeigt runter"
    if f["Zeige"] and f["Mittel"] and n == 2:
        return "Victory (2 Finger)"
    return f"{n} Finger"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pi", default="192.168.1.30")
    a = ap.parse_args()
    url = f"http://{a.pi}"
    try:
        requests.get(f"{url}/api/pc/status", timeout=3)
    except requests.RequestException:
        raise SystemExit(f"Pi unter {url} nicht erreichbar.")

    live = Livebild(f"{url}/stream.mjpg")
    palm, hand = Handflaeche(), Handpunkte()
    verlauf = collections.deque()            # (Zeit, Handmitte x, y)
    kandidat, anzahl, gueltig = None, 0, None
    wisch_text, wisch_bis, letzte_nr, fps = "", 0.0, -1, 0.0
    print("Läuft. Q im Fenster = Ende.")
    while True:
        if live.bild is None or live.nr == letzte_nr:
            if cv2.waitKey(5) & 0xFF == ord("q"):
                break
            continue
        letzte_nr, bild, t0 = live.nr, live.bild.copy(), time.monotonic()
        h, w = bild.shape[:2]

        erkannt = None
        for box, punkte, s in palm.finden(bild)[:1]:              # erst einmal nur eine Hand
            pts, sicher, rechts = hand.finden(bild, box, punkte)
            cv2.rectangle(bild, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), (255, 140, 0), 1)
            if pts is None:
                continue
            erkannt = geste(pts)
            for i, j in VERBINDUNGEN:
                cv2.line(bild, tuple(int(v) for v in pts[i]), tuple(int(v) for v in pts[j]), (0, 255, 0), 2)
            for q in pts:
                cv2.circle(bild, (int(q[0]), int(q[1])), 3, (0, 0, 255), -1)
            mitte = pts[[0, 5, 9, 13, 17]].mean(0)
            verlauf.append((t0, mitte[0] / w, mitte[1] / h))
            cv2.putText(bild, f"{'rechte' if rechts > 0.5 else 'linke'} Hand {sicher:.2f}",
                        (int(box[0]), max(15, int(box[1]) - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 140, 0), 1)

        # Geste erst nach STABIL_BILDER gleichen Bildern gültig
        anzahl = anzahl + 1 if erkannt == kandidat else 1
        kandidat = erkannt
        if anzahl >= STABIL_BILDER and gueltig != kandidat:
            gueltig = kandidat
            if gueltig:
                print(f"Geste: {gueltig}", flush=True)

        # Wischen: Handmitte bewegt sich schnell
        while verlauf and t0 - verlauf[0][0] > WISCH_S:
            verlauf.popleft()
        if len(verlauf) >= 3 and t0 > wisch_bis:          # nach einem Wischen 1 s Pause (keine Mehrfachmeldung)
            dx, dy = verlauf[-1][1] - verlauf[0][1], verlauf[-1][2] - verlauf[0][2]
            if max(abs(dx), abs(dy)) > WISCH_ANTEIL:
                if abs(dx) > abs(dy):
                    wisch_text = "Wischen nach rechts (im Bild)" if dx > 0 else "Wischen nach links (im Bild)"
                else:
                    wisch_text = "Wischen nach unten" if dy > 0 else "Wischen nach oben"
                wisch_bis = t0 + 1.0
                print(wisch_text, flush=True)
                verlauf.clear()

        fps = 0.8 * fps + 0.2 / max(1e-3, time.monotonic() - t0)
        cv2.putText(bild, f"Geste: {gueltig or '-'}", (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        if t0 < wisch_bis:
            cv2.putText(bild, wisch_text, (8, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
        cv2.putText(bild, f"{fps:.0f} Bilder/s", (8, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.imshow("Hand-Test", bild)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    live.laeuft = False
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
