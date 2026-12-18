#!/usr/bin/env python3
"""Kamerakopf folgt einer Person; mit --fahren fährt das Auto hinterher. Version 5 (16.12.2026): Wiedererkennung per Aussehen, begrenzte Suche.

Fahren:  python kamera_folgen.py --fahren        (in /konfig Motoren, Servos, Kamera und Ultraschall einschalten)
  - lenkt so, dass der Kamerakopf wieder nach vorn schaut; steht die Person weit seitlich, dreht er erst auf der Stelle
  - fährt vorwärts, solange die Person im Bild kleiner als ZIEL_GROESSE ist (= weiter weg), nie rückwärts
  - Ultraschall vorn: unter 40 cm Stopp, darunter bis 120 cm langsamer; ohne frischen Messwert kein Vorwärts
  - links/rechts unter 15 cm: nicht in diese Richtung lenken; Protect Car am Pi ist zusätzlich an
  - Person verloren / unsicher / keine Verbindung → Auto steht (Totmann am Pi nach 0,5 s)

Erkennung mit neuronalen Netzen (OpenCV DNN, läuft auf der CPU, kein Internet nötig):
  - YOLOX-S  (Personen, ganzer Körper)    modelle/object_detection_yolox_2022nov.onnx
  - YuNet    (Gesichter)                  modelle/face_detection_yunet_2023mar.onnx
  Beide aus dem OpenCV Model Zoo (github.com/opencv/opencv_zoo, Apache 2.0 / MIT).
Ablauf:
  1. Eine Person muss BESTAETIGEN_S Sekunden lang erkannt werden, erst dann wird sie verfolgt.
  2. Verfolgt wird die Person (Körper); ist ihr Gesicht zu sehen, wird auf das Gesicht gezielt.
  3. Verliert er die Person, dreht er in die Richtung weiter, in die sie sich zuletzt bewegt hat, und sucht dort.
  4. Servo: schnelle, aber weiche Bewegung (Tempo- und Beschleunigungsgrenze, Latenz wird herausgerechnet).

Benötigt:  pip install "opencv-python<5" requests numpy
Aufruf:    python kamera_folgen.py                  (--schwenk-umkehren / --neige-umkehren, wenn falsche Richtung)
Fenster:   gelb = wird geprüft (Balken), grün = wird verfolgt, blau = sucht, Q = Ende (Kamera fährt in die Mitte).
"""
import argparse
import json
import math
import os
import threading
import time

import cv2
import numpy as np
import requests

MODELLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelle")
YOLOX_DATEI = os.path.join(MODELLE, "object_detection_yolox_2022nov.onnx")
YUNET_DATEI = os.path.join(MODELLE, "face_detection_yunet_2023mar.onnx")

# ---------- Erkennung ----------
PERSON_SICHER = 0.55       # Mindest-Sicherheit Person (0..1)
GESICHT_SICHER = 0.8       # Mindest-Sicherheit Gesicht
BESTAETIGEN_S = 2.0        # so lange muss eine Person ununterbrochen erkannt werden, bis sie verfolgt wird
LUECKE_S = 0.4             # kurze Aussetzer beim Bestätigen sind erlaubt
NAEHE = 0.25               # "dieselbe Person": Abstand höchstens 25 % der Bildbreite (bezogen auf den letzten Ort)
GLAETTUNG = 0.5            # Positionsglättung 0..1 (kleiner = ruhiger, aber träger)

# ---------- Verlieren / Suchen (Version 5, 16.12.) ----------
# Stufe 1 "verloren": WIEDERFINDEN_S lang wird NUR dieselbe Person akzeptiert (Aussehen = Farben von Kleidung/Körper).
#   Erst schaut der Kopf dorthin, wo sie verschwunden ist, dann schwenkt er hin und her; das Auto dreht höchstens
#   SUCH_DREHUNGEN kurze Stöße in die letzte Richtung.
# Stufe 2 "suchen": jede Person, aber wieder BESTAETIGEN_S prüfen. Kopf schwenkt, Auto dreht höchstens SUCH_DREHUNGEN
#   Stöße, danach bleibt es stehen (kein endloses Im-Kreis-Drehen).
VERLOREN_NACH_S = 0.5      # so lange ohne Treffer → Person gilt als verloren
WIEDERFINDEN_S = 12.0      # so lange wird nur dieselbe Person gesucht
DORT_SCHAUEN_S = 1.5       # erst so lange dorthin schauen, wo sie verschwunden ist
SUCH_GRAD_S = 90.0         # Schwenktempo beim Suchen
SUCH_PUNKTE = 5            # Blickpunkte auf der Diagonale rechts unten → links oben
SUCH_HALTEN_S = 0.45      # an jedem Suchpunkt so lange stillhalten (Erkennung braucht ein scharfes Bild)
AEHNLICH_FOLGEN = 0.55     # Aussehens-Unterschied (0 = gleich … 1 = ganz anders), bis zu dem beim Folgen akzeptiert wird
AEHNLICH_WIEDER = 0.42     # strenger: so ähnlich muss eine Person sein, um als "dieselbe" wiedererkannt zu werden
ORT_GRAD = 25.0            # beim Folgen: Kandidat höchstens so weit (Grad) vom letzten Ort entfernt
MITTE_NACH_S = 30.0        # so lange niemand da → Kopf fährt langsam in die Mitte und bleibt dort

# ---------- Servo ----------
BLICKWINKEL_GRAD = (54, 41)  # Bildwinkel der OV5647 (waagrecht, senkrecht)
TOTZONE = 0.05             # innerhalb ±5 % der Bildmitte nicht nachführen …
TOTZONE_AUS = 0.08         # … erst ab 8 % wieder (kein Hin-und-her an der Grenze)
ANTEIL = 12.0              # Grad/s pro Grad Restweg (nur kurz vor dem Ziel wirksam, sonst gilt das Bremsweg-Profil)
MAX_GRAD_S = 500.0         # Höchsttempo des Kopfes (SG90 schafft ca. 500 Grad/s)
MAX_BESCHL = 5000.0        # Grad/s² – Anfahren/Abbremsen ohne Ruck
TAKT_S = 0.02              # Servobefehl alle 20 ms (50 Hz = Servo-Takt)
LATENZ_S = 0.25            # Alter eines Bildes beim Auswerten. Pendelt er: erhöhen; zögert er: senken.


# =====================================================================
class Livebild:
    """Liest den MJPEG-Strom in einem eigenen Thread, damit immer das neueste Bild ausgewertet wird."""

    def __init__(self, url):
        self.url, self.bild, self.nr, self.laeuft = url, None, 0, True
        threading.Thread(target=self._lesen, daemon=True).start()

    def _lesen(self):
        while self.laeuft:
            video = cv2.VideoCapture(self.url)
            video.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            while self.laeuft and video.isOpened():
                ok, b = video.read()
                if not ok:
                    break
                self.bild, self.nr = b, self.nr + 1
            video.release()
            if self.laeuft:
                print("Livebild unterbrochen, verbinde neu …")
                time.sleep(1)


class Personen:
    """YOLOX-S (COCO, Klasse 0 = Person), Auswertung wie im OpenCV Model Zoo.
    Eingabe 416 statt 640: gemessen 0,24 s statt 0,51 s je Bild auf diesem PC. Läuft in einem eigenen Thread,
    damit die schnelle Gesichtserkennung nicht warten muss."""
    GROESSE = 416

    def __init__(self):
        self.netz = cv2.dnn.readNet(YOLOX_DATEI)
        gitter, schritte = [], []
        for s in (8, 16, 32):
            n = self.GROESSE // s
            xv, yv = np.meshgrid(np.arange(n), np.arange(n))
            gitter.append(np.stack((xv, yv), 2).reshape(1, -1, 2))
            schritte.append(np.full((1, n * n, 1), s))
        self.gitter = np.concatenate(gitter, 1)
        self.schritte = np.concatenate(schritte, 1)

    def finden(self, bild):
        h, w = bild.shape[:2]
        f = min(self.GROESSE / h, self.GROESSE / w)
        eingabe = np.full((self.GROESSE, self.GROESSE, 3), 114, np.uint8)
        eingabe[:int(h * f), :int(w * f)] = cv2.resize(bild, (int(w * f), int(h * f)))
        blob = cv2.dnn.blobFromImage(eingabe)                # BGR, 0–255, wie beim Training
        self.netz.setInput(blob)
        aus = self.netz.forward()[0]
        aus[:, :2] = (aus[:, :2] + self.gitter[0]) * self.schritte[0]
        aus[:, 2:4] = np.exp(aus[:, 2:4]) * self.schritte[0]
        sicher = aus[:, 4] * aus[:, 5]                       # Objekt × Klasse "Person"
        auswahl = sicher > PERSON_SICHER
        if not auswahl.any():
            return []
        k, s = aus[auswahl], sicher[auswahl]
        boxen = np.stack([k[:, 0] - k[:, 2] / 2, k[:, 1] - k[:, 3] / 2, k[:, 2], k[:, 3]], 1) / f
        idx = cv2.dnn.NMSBoxes(boxen.tolist(), s.tolist(), PERSON_SICHER, 0.45)
        return [(tuple(int(v) for v in boxen[i]), float(s[i])) for i in np.array(idx).flatten()]


class PersonenImHintergrund:
    """Rechnet YOLOX im eigenen Thread immer auf dem neuesten Bild. ergebnis = (Personen, Zeitpunkt des Bildes)."""

    def __init__(self, livebild, breite):
        self.live, self.breite = livebild, breite
        self.netz = Personen()
        self.ergebnis, self.laeuft = ([], 0.0), True
        threading.Thread(target=self._rechnen, daemon=True).start()

    def _rechnen(self):
        nr = -1
        while self.laeuft:
            if self.live.bild is None or self.live.nr == nr:
                time.sleep(0.005)
                continue
            nr, bild, t = self.live.nr, self.live.bild, time.monotonic()
            h, w = bild.shape[:2]
            f = self.breite / w
            personen = self.netz.finden(cv2.resize(bild, (self.breite, int(h * f))))
            self.ergebnis = (personen, t)

    def aktuell(self, max_alter_s=0.8):
        personen, t = self.ergebnis
        return personen if time.monotonic() - t <= max_alter_s else []


class Gesichter:
    def __init__(self):
        self.netz = cv2.FaceDetectorYN.create(YUNET_DATEI, "", (320, 320), GESICHT_SICHER, 0.3, 50)

    def finden(self, bild):
        h, w = bild.shape[:2]
        self.netz.setInputSize((w, h))
        _, treffer = self.netz.detect(bild)
        if treffer is None:
            return []
        return [(tuple(int(v) for v in t[:4]), float(t[-1])) for t in treffer]


def _mitte(r):
    return r[0] + r[2] / 2, r[1] + r[3] / 2


def _innen(punkt, r, rand=0.1):
    x, y = punkt
    return r[0] - rand * r[2] <= x <= r[0] + r[2] * (1 + rand) and r[1] - rand * r[3] <= y <= r[1] + r[3] * (1 + rand)


def aussehen(bild, r, nur_gesicht=False):
    """Farb-Fingerabdruck einer Person: Farbton/Sättigung-Histogramm (HSV) vom Körper ohne Rand. Ist nur ein Gesicht
    bekannt, wird die Kleidung darunter genommen. None, wenn zu wenig im Bild ist."""
    h, w = bild.shape[:2]
    x, y, b, hh = r
    if nur_gesicht:                                  # Oberkörper unter dem Gesicht
        x, y, b, hh = x - 0.5 * b, y + 1.3 * hh, 2.0 * b, 2.0 * hh
    else:                                            # Körper ohne Kopf und ohne Rand (Hintergrund)
        x, y, b, hh = x + 0.2 * b, y + 0.15 * hh, 0.6 * b, 0.7 * hh
    x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(w, int(x + b)), min(h, int(y + hh))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    hsv = cv2.cvtColor(bild[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    maske = cv2.inRange(hsv, (0, 0, 25), (180, 255, 245))          # sehr dunkel/überbelichtet weglassen
    farbe = cv2.calcHist([hsv], [0, 1], maske, [12, 6], [0, 180, 0, 256]).flatten()
    hell = cv2.calcHist([hsv], [2], None, [4], [0, 256]).flatten()   # grobe Helligkeit (auch schwarze Kleidung)
    hist = np.concatenate([farbe / max(1.0, farbe.sum()), hell / max(1.0, hell.sum()) * 0.3]).astype(np.float32)
    hist = cv2.GaussianBlur(hist.reshape(1, -1), (1, 3), 0).flatten()  # Nachbarfächer: unempfindlicher gegen Licht
    s = hist.sum()
    return hist / s if s > 0 else None


def unterschied(a, b):
    """0 = gleiches Aussehen … 1 = ganz anders. Unbekannt → 0,5 (neutral)."""
    if a is None or b is None:
        return 0.5
    return float(cv2.compareHist(a, b, cv2.HISTCMP_BHATTACHARYYA))


class Ziel:
    """Zustände: "suchen" → "pruefen" (Kandidat, BESTAETIGEN_S lang) → "folgen" → bei Verlust "verloren"
    (nur dieselbe Person, WIEDERFINDEN_S lang) → wieder "suchen" (jede Person).
    Dieselbe Person = ähnliches Aussehen + (beim Folgen) ungefähr gleicher Ort. Der Ort wird in Kopfwinkeln gerechnet
    (Kopfwinkel zur Bildzeit + Versatz im Bild), damit er stimmt, auch wenn sich Kopf oder Auto drehen."""

    def __init__(self):
        self.zustand = "suchen"
        self.rechteck = None       # Körper (oder Gesicht, wenn kein Körper)
        self.gesicht = None
        self.pos = None            # geglätteter Zielpunkt (Pixel)
        self.ort = None            # Ort der Person in Kopfwinkeln (schwenk)
        self.vorlage = None        # Aussehen der verfolgten Person
        self.seit = 0.0            # Beginn der Prüfung
        self.zuletzt = 0.0         # letzter Treffer
        self.verloren_seit = 0.0
        self.abweichung_aus = None  # Aussehens-Unterschied des letzten Treffers (Anzeige)

    def fortschritt(self, jetzt):
        return min(1.0, (jetzt - self.seit) / BESTAETIGEN_S) if self.zustand == "pruefen" else 0.0

    def aktualisieren(self, personen, gesichter, bild, jetzt, ort_von):
        """ort_von(punkt) → Ort in Kopfwinkeln."""
        # Kandidaten: Personen; Gesichter ohne Körper (z. B. nah vor der Kamera) zählen auch als Person
        kandidaten = [(r, aussehen(bild, r)) for r, _ in personen]
        kandidaten += [(g, aussehen(bild, g, nur_gesicht=True)) for g, _ in gesichter
                       if not any(_innen(_mitte(g), p) for p, _ in kandidaten)]

        r = aus = None
        if kandidaten:
            if self.zustand == "folgen":
                # dieselbe Person: nah am letzten Ort UND ähnliches Aussehen; Bewertung aus beidem
                passend = []
                for k, a in kandidaten:
                    d_ort = abs(ort_von(_mitte(k)) - self.ort) if self.ort is not None else 0.0
                    d_aus = unterschied(a, self.vorlage)
                    if d_ort < ORT_GRAD and d_aus < AEHNLICH_FOLGEN:
                        passend.append((d_ort / ORT_GRAD + d_aus, k, a, d_aus))
                if passend:
                    _, r, aus, self.abweichung_aus = min(passend, key=lambda p: p[0])
            elif self.zustand == "verloren":
                # nur wiedererkennen, wenn das Aussehen deutlich passt – egal wo im Bild
                besten = min(((unterschied(a, self.vorlage), k, a) for k, a in kandidaten), key=lambda p: p[0])
                if besten[0] < AEHNLICH_WIEDER:
                    self.abweichung_aus, r, aus = besten
            else:
                if self.rechteck is not None and self.zustand == "pruefen":
                    # beim Prüfen bei demselben Kandidaten bleiben (Ort + Aussehen)
                    passend = [(abs(ort_von(_mitte(k)) - self.ort) / ORT_GRAD + unterschied(a, self.vorlage), k, a)
                               for k, a in kandidaten]
                    passend = [p for p in passend if p[0] < 1.0 + AEHNLICH_FOLGEN]
                    if passend:
                        _, r, aus = min(passend, key=lambda p: p[0])
                if r is None:
                    r, aus = max(kandidaten, key=lambda ka: ka[0][2] * ka[0][3])
                    if self.zustand == "pruefen":
                        self.seit, self.vorlage = jetzt, None    # andere Person → Prüfung neu beginnen

        if r is None:
            if self.zustand == "pruefen" and jetzt - self.zuletzt > LUECKE_S:
                self.__init__()
            elif self.zustand == "folgen" and jetzt - self.zuletzt > VERLOREN_NACH_S:
                self.zustand, self.verloren_seit = "verloren", jetzt
                print("Person verloren – suche dieselbe Person")
            elif self.zustand == "verloren" and jetzt - self.verloren_seit > WIEDERFINDEN_S:
                print("Dieselbe Person nicht wiedergefunden – suche jede Person")
                self.__init__()
            return

        # Gesicht innerhalb dieser Person? Dann auf das Gesicht zielen, sonst oberes Viertel des Körpers
        self.gesicht = next((g for g, _ in gesichter if _innen(_mitte(g), r)), None)
        punkt = _mitte(self.gesicht) if self.gesicht else (r[0] + r[2] / 2, r[1] + r[3] * 0.2)

        if self.zustand == "suchen":
            self.zustand, self.seit = "pruefen", jetzt
        elif self.zustand == "pruefen" and jetzt - self.seit >= BESTAETIGEN_S:
            self.zustand = "folgen"
            print("Person bestätigt – verfolge")
        elif self.zustand == "verloren":
            self.zustand, self.pos = "folgen", None
            print(f"Dieselbe Person wiedergefunden (Aussehen-Unterschied {self.abweichung_aus:.2f})")
        # Aussehen lernen: beim Prüfen schnell, beim Folgen langsam (Licht ändert sich), sonst nichts verlernen
        if aus is not None:
            if self.vorlage is None:
                self.vorlage = aus
            else:
                f = 0.3 if self.zustand == "pruefen" else 0.05
                self.vorlage = (1 - f) * self.vorlage + f * aus
        self.rechteck, self.zuletzt = r, jetzt
        self.ort = ort_von(punkt)
        self.pos = punkt if self.pos is None else (self.pos[0] + GLAETTUNG * (punkt[0] - self.pos[0]),
                                                   self.pos[1] + GLAETTUNG * (punkt[1] - self.pos[1]))


class Kopf:
    """Weiche, schnelle Servobewegung: Sollwert → Tempo mit Grenzen für Tempo und Beschleunigung."""

    def __init__(self, schwenk, neige, einstellungen=None):
        """einstellungen = servo_einstellungen aus /api/pc/status (Anschläge, Nullpunkt, Tempo von /konfig/servos)."""
        e = einstellungen or {}
        n = ("schwenk", "neige")
        self.lo = [float(e.get(k, {}).get("min_grad", 0)) for k in n]
        self.hi = [float(e.get(k, {}).get("max_grad", 180)) for k in n]
        self.mitte = [float(e.get(k, {}).get("mitte_grad", 90)) for k in n]
        # Tempo-Drossel vom Pi: schneller als dort eingestellt rechnen wäre sinnlos (der Pi bremst ohnehin)
        self.max_tempo = [min(MAX_GRAD_S, float(e.get(k, {}).get("max_grad_s", 0)) or MAX_GRAD_S) for k in n]
        self.winkel = [float(schwenk), float(neige)]
        self.tempo = [0.0, 0.0]
        self.nachfuehren = [False, False]
        self.verlauf = []
        self.richtung = [0.0, 0.0]   # zuletzt gedrehte Richtung beim Folgen (−1/0/+1)

    def winkel_um(self, zeitpunkt):
        for t, w0, w1 in reversed(self.verlauf):
            if t <= zeitpunkt:
                return [w0, w1]
        return list(self.verlauf[0][1:]) if self.verlauf else list(self.winkel)

    def merken(self, jetzt):
        self.verlauf.append((jetzt, *self.winkel))
        while self.verlauf and jetzt - self.verlauf[0][0] > 1.0:
            self.verlauf.pop(0)

    def _bewegen(self, soll_tempo, dt):
        for i in range(2):
            soll = max(-self.max_tempo[i], min(self.max_tempo[i], soll_tempo[i]))
            d = max(-MAX_BESCHL * dt, min(MAX_BESCHL * dt, soll - self.tempo[i]))
            self.tempo[i] += d
            neu = self.winkel[i] + self.tempo[i] * dt
            if not self.lo[i] <= neu <= self.hi[i]:
                self.tempo[i] = 0.0
            self.winkel[i] = max(self.lo[i], min(self.hi[i], neu))

    def folgen(self, zielwinkel, dt):
        """Direkt auf den Zielwinkel zufahren: so schnell wie möglich, aber rechtzeitig bremsen (Bremsweg-Profil).
        Schneller als ein P-Regler, weil er nicht beim Näherkommen immer langsamer wird, und ohne Überschwingen."""
        soll = [0.0, 0.0]
        for i in range(2):
            rest = zielwinkel[i] - self.winkel[i]
            if abs(rest) > TOTZONE_AUS * BLICKWINKEL_GRAD[i]:
                self.nachfuehren[i] = True
            elif abs(rest) < TOTZONE * BLICKWINKEL_GRAD[i]:
                self.nachfuehren[i] = False
            if self.nachfuehren[i]:
                # höchstes Tempo, bei dem er mit MAX_BESCHL noch genau am Ziel zum Stehen kommt (80 % Reserve)
                soll[i] = math.copysign(min(self.max_tempo[i], math.sqrt(2 * MAX_BESCHL * 0.8 * abs(rest)), ANTEIL * abs(rest) + 30), rest)
        self._bewegen(soll, dt)
        for i in range(2):
            if abs(self.tempo[i]) > 15:          # merkt sich, wohin die Person zuletzt "gezogen" hat
                self.richtung[i] = math.copysign(1.0, self.tempo[i])

    def pendeln(self, dt, bild_richtung):
        """Suchmuster in Zeilen: unten rechts → links, Mitte links → rechts, oben rechts → links (endet links oben).
        bild_richtung = Kalibrierung (welcher Winkel ist rechts/unten). self.wenden = 2, wenn das Muster fertig ist."""
        # Version 2 (16.12.): Raster aus Blickpunkten, an jedem kurz STILLHALTEN. Beim Durchschwenken war das Bild
        # verwischt und die Personenerkennung (ca. 0,25 s je Bild) kam nicht mit → Person wurde übersehen.
        # Spalten im Abstand von ca. 2/3 Bildwinkel (überlappend), 3 Zeilen (unten, Mitte, oben), Schlangenlinie.
        if not getattr(self, "punkte", None):
            s_lo, s_hi = max(self.lo[0], self.mitte[0] - 70), min(self.hi[0], self.mitte[0] + 70)
            n_lo, n_hi = max(self.lo[1], self.mitte[1] - 20), min(self.hi[1], self.mitte[1] + 30)
            # Version 3 (16.12., Wunsch): EINMAL diagonal von rechts unten nach links oben, immer gleich.
            # Findet er dabei niemanden, dreht das Auto weiter (macht roboter_modi.py) und die Diagonale beginnt neu.
            rechts, links = (s_hi, s_lo) if bild_richtung[0] > 0 else (s_lo, s_hi)
            unten, oben = (n_lo, n_hi) if bild_richtung[1] > 0 else (n_hi, n_lo)
            self.punkte = [(float(rechts + (links - rechts) * k / (SUCH_PUNKTE - 1)),
                            float(unten + (oben - unten) * k / (SUCH_PUNKTE - 1))) for k in range(SUCH_PUNKTE)]
            self.punkt_nr, self.halten_bis = 0, 0.0
        ziel = self.punkte[self.punkt_nr]
        rest = [ziel[i] - self.winkel[i] for i in range(2)]
        if max(abs(r) for r in rest) < 3.5:                  # > Totzone von folgen(), sonst kommt er nie an
            if not self.halten_bis:
                self.halten_bis = SUCH_HALTEN_S              # stillhalten, damit die Erkennung ein scharfes Bild hat
            self.halten_bis -= dt
            if self.halten_bis <= 0:
                self.halten_bis = 0.0
                self.punkt_nr += 1
                if self.punkt_nr >= len(self.punkte):
                    self.wenden, self.punkt_nr = 2, 0       # einmal komplett abgesucht → von vorn
            return self.halten(dt)
        self.folgen(ziel, dt)                               # schnell und ohne Überschwingen zum nächsten Punkt

    def pendeln_neu(self):
        self.punkte, self.wenden = None, 0

    def hinschauen(self, schwenk, dt):
        """Kopf (schnell) auf einen Schwenkwinkel, Neigen bleibt."""
        self.folgen((max(self.lo[0], min(self.hi[0], schwenk)), self.winkel[1]), dt)

    def halten(self, dt):
        self._bewegen([0.0, 0.0], dt)

    def zur_mitte(self, dt):
        self._bewegen([max(-30, min(30, 2 * (self.mitte[i] - self.winkel[i]))) for i in range(2)], dt)


# =====================================================================
# Fahren (nur mit --fahren). Die HC-SR04 messen langsam und manchmal gar nicht → vorsichtig:
# Tempo begrenzt, großer Bremsweg, ohne frische Messung kein Vorwärts, nie rückwärts, Protect Car am Pi zusätzlich an.
FAHR_TAKT_S = 0.1          # alle 0,1 s ein Fahrbefehl (Totmann am Pi: 0,5 s)
TEMPO_MAX = 0.45           # höchstes Tempo (0..1), wird zusätzlich durch die Drossel am Pi begrenzt
ZIEL_GROESSE = 0.75        # so groß (Anteil der Bildhöhe) soll die Person sein → Abstand ca. 1,5–2 m. ANNAHME
GROESSE_BEREICH = 0.35     # ab ZIEL_GROESSE − 0,35 fährt er mit vollem Tempo
LENK_VOLL_GRAD = 35.0      # steht die Person so weit seitlich (Kopfwinkel), lenkt er voll
LENK_TOTZONE_GRAD = 8.0    # darunter wird nicht gelenkt
NUR_DREHEN_GRAD = 45.0     # steht die Person weiter seitlich, dreht er erst auf der Stelle
STOPP_CM = 40.0            # vorn näher → kein Vorwärts
BREMS_CM = 80.0            # zwischen STOPP_CM und STOPP_CM + BREMS_CM wird langsamer gefahren
SEITE_CM = 8.0             # links/rechts näher → nicht in diese Richtung lenken (15 cm sperrte das Drehen an Wänden)
ABSTAND_ALT_S = 0.6        # Abstandswerte älter → anhalten (Verbindung oder Sensor hängt)
LENKEN_UMKEHREN = False    # Lenkrichtung noch NICHT am Auto geprüft – falls er wegdreht: --lenken-umkehren


DREH_TAKT_S = (0.6, 0.5)   # Drehen auf der Stelle in Stößen: 0,6 s drehen, 0,5 s Pause → Kamera/Erkennung kommen mit
KREIS_TAKT_S = (0.3, 0.6)  # Suche im Kreis: 0,3 s drehen, 0,6 s schauen → langsame Drehung, scharfe Bilder
SUCH_KREIS_S = 40.0        # so lange im Kreis drehen (ca. 1–2 Umdrehungen, am Auto prüfen), dann stehen bleiben
DREH_START_GRAD = 12.0     # im Stand erst ab so viel Grad seitlich auf der Stelle drehen …
DREH_ENDE_GRAD = 4.0       # … und bis unter so viel Grad weiterdrehen
DREH_FEIN_GRAD = 25.0      # näher am Ziel: kurze Stöße
DREH_FEIN_TAKT_S = (0.2, 0.3)
DREH_MAX_S = 8.0          # beim Folgen so lange nur gedreht, ohne je vorwärts zu fahren → Person neu bestätigen


def _gesperrt(x, ab):
    """Seite zu nah → nicht in diese Richtung drehen."""
    seite = "links" if x < 0 else "rechts"
    return ab.get(seite) is not None and ab[seite] < SEITE_CM


def such_drehen(geteilt, kopf, jetzt):
    """Suchlauf des Autos: erst wenn der Kopf einmal ganz hin und her geschwenkt hat, in Stößen in die Richtung
    drehen, in der die Person verschwunden ist. Höchstens SUCH_DREHUNGEN Stöße → nie endlos im Kreis."""
    s = geteilt["suche"]
    if not s["aktiv"]:
        return 0.0, 0.0, "steht (keine Person)"
    if not s.get("kreis_seit"):
        if getattr(kopf, "wenden", 0) < 2:
            return 0.0, 0.0, "sucht (Kopf sucht rechts unten → links oben)"
        s["kreis_seit"] = jetzt                        # Kopf hat nichts gefunden → ganzes Auto dreht im Kreis
        print("[Suche] Kopf hat nichts gefunden – Auto dreht langsam im Kreis", flush=True)
    if jetzt - s["kreis_seit"] > SUCH_KREIS_S:
        s["aktiv"], s["kreis_seit"] = False, 0.0
        print(f"[Suche] {SUCH_KREIS_S:.0f} s im Kreis ohne Erfolg – bleibe stehen", flush=True)
        return 0.0, 0.0, "steht (Suche beendet)"
    # langsam = kurze Stöße mit Pausen (dauerhaft wenig Leistung reicht den Motoren nicht zum Drehen)
    if (jetzt - s["kreis_seit"]) % sum(KREIS_TAKT_S) > KREIS_TAKT_S[0]:
        return 0.0, 0.0, "sucht (Kreis, schaut)"
    x = s["richtung"]
    if _gesperrt(x, geteilt["abstand"]):
        return 0.0, 0.0, "steht (Suche: Seite zu nah)"
    return x, 0.0, "sucht (dreht im Kreis)"


def fahrbefehl(geteilt, kopf, richtung):
    """Gibt (x, y, Grund) zurück. x = lenken −1..1 (rechts +), y = vor 0..1."""
    jetzt = time.monotonic()
    if geteilt["zustand"] in ("verloren", "suchen"):
        return such_drehen(geteilt, kopf, jetzt)
    if geteilt["zustand"] != "folgen":
        return 0.0, 0.0, "steht (prüft Person)"
    if jetzt - geteilt.get("groesse_zeit", 0) > 0.5 or geteilt.get("groesse") is None:
        return 0.0, 0.0, "steht (Person unsicher)"
    if jetzt - geteilt["abstand_zeit"] > ABSTAND_ALT_S:
        return 0.0, 0.0, "steht (keine Abstandswerte)"
    ab = geteilt["abstand"]

    # Lenken: wohin schaut der Kopf? Person rechts vom Auto → positiv
    peilung = (kopf.winkel[0] - kopf.mitte[0]) * richtung[0]     # vom Nullpunkt aus
    x = 0.0
    if abs(peilung) > LENK_TOTZONE_GRAD:
        x = max(-1.0, min(1.0, (abs(peilung) - LENK_TOTZONE_GRAD) / (LENK_VOLL_GRAD - LENK_TOTZONE_GRAD)))
        x = math.copysign(x, peilung) * (-1 if LENKEN_UMKEHREN else 1)
    if x < 0 and ab.get("links") is not None and ab["links"] < SEITE_CM:
        x = 0.0
    if x > 0 and ab.get("rechts") is not None and ab["rechts"] < SEITE_CM:
        x = 0.0

    # Vorwärts: je kleiner die Person im Bild, desto schneller. Zu nah → stehen (nie rückwärts).
    y = max(0.0, min(1.0, (ZIEL_GROESSE - geteilt["groesse"]) / GROESSE_BEREICH))
    if abs(peilung) > NUR_DREHEN_GRAD:
        y = 0.0                                              # erst zur Person drehen
    else:
        y *= 1.0 - abs(peilung) / NUR_DREHEN_GRAD * 0.6      # schräg → langsamer
    grund = "faehrt" if y > 0 else ("dreht" if x else "steht (nah genug)")
    if x:
        geteilt["dreh_richtung"] = math.copysign(1.0, x)
    # Drehen auf der Stelle: in Stößen (unscharfe Bilder beim Drehen, Erkennung hinkt nach) und nicht endlos
    # Hysterese gegen Hin-und-her-Pendeln (16.12. gemessen: rechts/links/rechts im Stand): auf der Stelle erst ab
    # DREH_START_GRAD drehen, dann bis unter DREH_ENDE_GRAD weiter; nah am Ziel nur kurze Stöße (kein Überdrehen).
    if y == 0 and x:
        if not geteilt.get("dreht_stand") and abs(peilung) < DREH_START_GRAD:
            x, grund = 0.0, "steht (Person fast mittig)"
        elif abs(peilung) < DREH_ENDE_GRAD:
            x, grund = 0.0, "steht (ausgerichtet)"
        geteilt["dreht_stand"] = bool(x)
    else:
        geteilt["dreht_stand"] = False
    if y == 0 and x:
        takt = DREH_TAKT_S if abs(peilung) > DREH_FEIN_GRAD else DREH_FEIN_TAKT_S
        geteilt["dreh_s"] = geteilt.get("dreh_s", 0.0) + FAHR_TAKT_S
        if geteilt["dreh_s"] > DREH_MAX_S:
            geteilt["dreh_s"], geteilt["neu_pruefen"] = 0.0, True
            return 0.0, 0.0, "steht (dreht zu lange – Person neu prüfen)"
        if jetzt % sum(takt) > takt[0]:
            x, grund = 0.0, "dreht (Pause)"
    elif y > 0:
        geteilt["dreh_s"] = 0.0

    vorn = ab.get("vorn")
    if y > 0:
        if vorn is None:
            y, grund = 0.0, "steht (vorn kein Messwert)"
        elif vorn < STOPP_CM:
            y, grund = 0.0, f"steht (Hindernis vorn {vorn:.0f} cm)"
        else:
            y *= min(1.0, (vorn - STOPP_CM) / BREMS_CM)
    return x, y, grund


# Gemessen am 16.12.: bei Drossel 90 % brauchte Drehen ~0,6. Seit Drossel 65 % (gegen Kamera-Störungen) entsprechend
# höher: 0,6 × 90/65 ≈ 0,83. Bei anderer Drossel anpassen.
VOR_MIN, VOR_MAX = 0.6, 0.85     # Motorleistung vorwärts (kleiner bleibt das Auto stehen)
DREH_LEISTUNG = 0.85             # Drehen auf der Stelle
LENK_ANTEIL = 0.35               # Lenkanteil beim Vorwärtsfahren


def motorwerte(x, y):
    """Wandelt x/y (0..1) in echte Motorwerte um, die das Auto auch wirklich bewegen."""
    if y > 0:
        return x * LENK_ANTEIL, VOR_MIN + (VOR_MAX - VOR_MIN) * y
    if x:
        return math.copysign(DREH_LEISTUNG, x), 0.0
    return 0.0, 0.0


def kalibrieren(s, url, kopf):
    """Beim Start messen, in welche Richtung Schwenken/Neigen das Bild schiebt (16.12.: nach Umbau war Schwenken
    plötzlich andersherum, der Kopf lief dadurch von der Person weg). Kopf je ±10° bewegen, Bildverschiebung mit
    ORB-Merkmalen messen. Gibt richtung (schwenk, neige) zurück: +1/−1, wie im Programm verwendet."""
    orb, bf = cv2.ORB_create(1500), cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

    def bild():
        r = s.get(f"{url}/stream.jpg", timeout=5)
        return cv2.cvtColor(cv2.resize(cv2.imdecode(np.frombuffer(r.content, np.uint8), 1), (640, 480)), cv2.COLOR_BGR2GRAY)

    def stellen(w):
        s.post(f"{url}/api/pc/befehl", json={"typ": "kamera_winkel", "schwenk": w[0], "neige": w[1]}, timeout=2)
        time.sleep(1.0)

    def verschiebung(a, b):
        ka, da = orb.detectAndCompute(a, None)
        kb, db = orb.detectAndCompute(b, None)
        if da is None or db is None:
            return None
        m = sorted(bf.match(da, db), key=lambda m: m.distance)[:200]
        if len(m) < 20:
            return None
        return (float(np.median([kb[x.trainIdx].pt[0] - ka[x.queryIdx].pt[0] for x in m])),
                float(np.median([kb[x.trainIdx].pt[1] - ka[x.queryIdx].pt[1] for x in m])))

    # Nicht messbar (z. B. Kamera vor weißer Wand) → zuletzt gemessene Richtung aus der Datei nehmen, nicht +1
    # (16.12.: Fallback +1 war bei Schwenken falsch → Kopf lief weg, Auto drehte im Folgen-Modus nur noch im Kreis).
    datei = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kalibrierung.json")
    try:
        with open(datei, encoding="utf-8") as f:
            ergebnis = list(json.load(f)["richtung"])
    except (OSError, ValueError, KeyError):
        ergebnis = [-1, 1]                          # am 16.12. mehrfach so gemessen
    gemessen = False
    for i, name in enumerate(("Schwenken", "Neigen")):
        hub = 10.0 if kopf.mitte[i] + 10 <= kopf.hi[i] else -10.0
        try:
            stellen(kopf.mitte)
            a = bild()
            ziel = list(kopf.mitte)
            ziel[i] += hub
            stellen(ziel)
            b = bild()
            d = verschiebung(a, b)
        except requests.RequestException:
            d = None
        if d is None or abs(d[i]) < 15:
            print(f"Kalibrieren {name}: nicht messbar (zu wenig Struktur im Bild) – nehme zuletzt gemessene "
                  f"Richtung {ergebnis[i]:+d}")
            continue
        gemessen = True
        v = d[i] * (1 if hub > 0 else -1)          # Bildverschiebung je Grad mehr
        # Schwenken: Person rechts (dx>0) → Kopf muss so drehen, dass das Bild nach links wandert.
        # Neigen: im Programm wird −richtung·dy addiert → richtung = Vorzeichen der Bildverschiebung.
        ergebnis[i] = (-1 if v > 0 else 1) if i == 0 else (1 if v > 0 else -1)
        print(f"Kalibrieren {name}: +1° schiebt das Bild {v / abs(hub):+.1f} px → Richtung {ergebnis[i]:+d}")
    try:
        stellen(kopf.mitte)
    except requests.RequestException:
        pass
    kopf.winkel = list(kopf.mitte)
    if gemessen:
        try:
            with open(datei, "w", encoding="utf-8") as f:
                json.dump({"richtung": ergebnis, "datum": time.strftime("%Y-%m-%d %H:%M")}, f)
        except OSError:
            pass
    return tuple(ergebnis)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pi", default="192.168.1.30")
    p.add_argument("--schluessel", default="")
    p.add_argument("--schwenk-umkehren", action="store_true", help="Schwenken dreht in die falsche Richtung")
    p.add_argument("--neige-umkehren", action="store_true", help="Neigen dreht in die falsche Richtung")
    p.add_argument("--fahren", action="store_true", help="Auto fährt der Person nach (ohne: nur Kamerakopf)")
    p.add_argument("--lenken-umkehren", action="store_true", help="Auto lenkt in die falsche Richtung")
    a = p.parse_args()
    global LENKEN_UMKEHREN
    if a.lenken_umkehren:
        LENKEN_UMKEHREN = not LENKEN_UMKEHREN

    for datei in (YOLOX_DATEI, YUNET_DATEI):
        if not os.path.isfile(datei):
            raise SystemExit(f"Modell fehlt: {datei}\nSiehe Kopf dieser Datei (Ordner 'modelle').")

    url = f"http://{a.pi}"
    s = requests.Session()
    if a.schluessel:
        s.headers["X-Schluessel"] = a.schluessel
    try:
        status = s.get(f"{url}/api/pc/status", timeout=3).json()
    except requests.RequestException as fehler:
        raise SystemExit(f"Auto nicht erreichbar: {fehler}")
    if not status.get("aktiv", {}).get("servos") or not status.get("aktiv", {}).get("kamera"):
        raise SystemExit("Kamera und Servos in /konfig einschalten.")

    kopf = Kopf(status["servos"].get("schwenk", 90), status["servos"].get("neige", 90), status.get("servo_einstellungen"))
    if "servo_einstellungen" not in status:
        print("Hinweis: Pi-Software ohne servo_einstellungen – rechne mit 0–180°, Mitte 90°.")
    else:
        print(f"Servo-Einstellungen vom Pi: Anschläge {kopf.lo}–{kopf.hi}, Nullpunkt {kopf.mitte}, Tempo {kopf.max_tempo} °/s")
    richtung = kalibrieren(s, url, kopf)
    if a.schwenk_umkehren:
        richtung = (-richtung[0], richtung[1])
    if a.neige_umkehren:
        richtung = (richtung[0], -richtung[1])
    geteilt = {"zustand": "suchen", "abweichung": None, "letzte_person": time.monotonic(), "laeuft": True,
               "ort": None, "verloren_seit": 0.0, "neu_pruefen": False,
               "suche": {"aktiv": False, "kreis_seit": 0.0, "richtung": 1.0}}
    if a.fahren:
        for g in ("motoren", "ultraschall"):
            if not status.get("aktiv", {}).get(g):
                raise SystemExit(f"Zum Fahren in /konfig '{g}' einschalten.")
    geteilt.update(abstand={}, abstand_zeit=0.0, groesse=None, fahrt="steht")

    def sitzung():
        neu = requests.Session()
        neu.headers.update(s.headers)
        return neu

    def servo_senden():
        """Eigener Thread: schickt immer den NEUESTEN Winkel, so schnell das WLAN es schafft.
        (Vorher wartete die Berechnung auf jede Antwort – bei langsamem WLAN wurde der Kopf dadurch langsam.)"""
        sv, gesendet = sitzung(), None
        while geteilt["laeuft"]:
            ziel = [round(w, 1) for w in kopf.winkel]
            if ziel == gesendet:
                time.sleep(0.005)
                continue
            try:
                sv.post(f"{url}/api/pc/befehl", json={"typ": "kamera_winkel", "schwenk": ziel[0], "neige": ziel[1]},
                        timeout=0.3)
                gesendet = ziel
            except requests.RequestException:
                time.sleep(0.05)

    def fahren_takt():
        """Eigener Thread, alle 0,1 s: Fahrbefehl berechnen und senden (auch nötig für den Totmann am Pi)."""
        sf, stand = sitzung(), True
        while geteilt["laeuft"]:
            time.sleep(FAHR_TAKT_S)
            x, y, grund = fahrbefehl(geteilt, kopf, richtung)
            geteilt["fahrt"] = grund
            if grund != geteilt.get("fahrt_log") or time.monotonic() - geteilt.get("log_zeit", 0) > 1.0:
                geteilt["fahrt_log"], geteilt["log_zeit"] = grund, time.monotonic()
                print(f"[Fahren] {grund}  x={x:+.2f} y={y:.2f}  Zustand={geteilt['zustand']}  "
                      f"Größe={geteilt.get('groesse')}  Kopf={kopf.winkel[0]:.0f}  Abstand={geteilt['abstand']}", flush=True)
            try:
                if a.fahren and y > 0 or (a.fahren and x != 0):
                    mx, my = motorwerte(x, y)
                    r = sf.post(f"{url}/api/pc/befehl", json={"typ": "fahren", "x": round(mx, 2), "y": round(my, 2),
                                                             "tempo": 1.0, "schutz": True}, timeout=0.3)
                    stand = False
                else:
                    if not stand and a.fahren:
                        sf.post(f"{url}/api/pc/befehl", json={"typ": "stopp"}, timeout=0.3)
                        stand = True
                    r = sf.get(f"{url}/api/pc/status", timeout=0.3)
                d = r.json()
                if "abstand" in d:
                    geteilt["abstand"], geteilt["abstand_zeit"] = d["abstand"], time.monotonic()
            except requests.RequestException:
                pass          # keine Antwort → Abstände veralten → fahrbefehl() hält an; Pi-Totmann stoppt ohnehin

    def servo_takt():
        """Eigener Thread: gleichmäßig alle 20 ms ein feiner Schritt (nur Berechnung, Senden macht servo_senden)."""
        vorher = time.monotonic()
        while geteilt["laeuft"]:
            time.sleep(TAKT_S)
            jetzt = time.monotonic()
            dt, vorher = min(0.1, jetzt - vorher), jetzt
            z, ab = geteilt["zustand"], geteilt["abweichung"]
            if z == "folgen" and ab is not None:
                # Wo stand der Kopf, als das Bild aufgenommen wurde? + Abweichung im Bild = wo die Person jetzt ist
                frueher = kopf.winkel_um(ab[2] - LATENZ_S)
                kopf.folgen(tuple(min(kopf.hi[i], max(kopf.lo[i], frueher[i] + ab[i])) for i in range(2)), dt)
            elif z in ("verloren", "suchen") and geteilt["suche"]["aktiv"] and geteilt["suche"].get("kreis_seit"):
                kopf.zur_mitte(dt)                            # Auto dreht im Kreis: Kopf schaut geradeaus
            elif z == "verloren" and jetzt - geteilt["verloren_seit"] < DORT_SCHAUEN_S and geteilt["ort"] is not None:
                # 1. dorthin schauen, wo die Person verschwunden ist (etwas weiter in ihre Richtung)
                kopf.hinschauen(geteilt["ort"] + kopf.richtung[0] * 12, dt)
            elif z in ("verloren", "suchen") and jetzt - geteilt["letzte_person"] < MITTE_NACH_S:
                kopf.pendeln(dt, richtung)                   # 2. rechts unten → links oben absuchen
            elif z in ("verloren", "suchen"):
                kopf.zur_mitte(dt)
            else:
                kopf.halten(dt)
            kopf.merken(jetzt)

    for f in (servo_takt, servo_senden, fahren_takt):
        threading.Thread(target=f, daemon=True).start()
    live = Livebild(f"{url}/stream.mjpg")
    breite = 640                                          # Arbeits- und Anzeigebreite
    personen_netz, gesichter_netz, ziel = PersonenImHintergrund(live, breite), Gesichter(), Ziel()
    letzte_nr, fps = -1, 0.0
    print("Läuft. Q im Fenster = Ende.")

    try:
        while True:
            if live.bild is None or live.nr == letzte_nr:
                if cv2.waitKey(5) & 0xFF == ord("q"):
                    break
                continue
            letzte_nr, bild, t0 = live.nr, live.bild, time.monotonic()
            h, w = bild.shape[:2]
            bild = cv2.resize(bild, (breite, int(h * breite / w)))
            h, w = bild.shape[:2]

            personen = personen_netz.aktuell()             # aus dem Hintergrund-Thread (ca. 4 pro Sekunde)
            gesichter = gesichter_netz.finden(bild)        # jedes Bild (ca. 0,03 s)
            jetzt = time.monotonic()
            if geteilt["neu_pruefen"]:
                geteilt["neu_pruefen"] = False
                print("Dreht zu lange ohne näherzukommen – Person wird neu geprüft")
                ziel.__init__()
            frueher = kopf.winkel_um(t0 - LATENZ_S)

            def ort_von(p, frueher=frueher):
                return frueher[0] + richtung[0] * (p[0] / w - 0.5) * BLICKWINKEL_GRAD[0]

            vorher = ziel.zustand
            ziel.aktualisieren(personen, gesichter, bild, jetzt, ort_von)
            if ziel.zustand != vorher:
                su = geteilt["suche"]
                if ziel.zustand == "verloren":
                    geteilt["verloren_seit"] = jetzt
                    # Suchrichtung fürs Auto: dort, wo die Person zuletzt war (rechts vom Auto → +)
                    seite = (ziel.ort - kopf.mitte[0]) * richtung[0] if ziel.ort is not None else 0.0
                    su.update(aktiv=True, kreis_seit=0.0,
                              richtung=math.copysign(1.0, seite) if abs(seite) > 5
                              else geteilt.get("dreh_richtung", 1.0))
                    kopf.pendeln_neu()
                elif ziel.zustand == "folgen":
                    su["aktiv"] = False                      # beim Prüfen nicht: verschwindet der Kandidat, geht die Suche weiter
                elif ziel.zustand == "suchen" and vorher == "verloren":
                    kopf.pendeln_neu()                       # Suchlauf geht weiter, jetzt für jede Person
            geteilt["ort"] = ziel.ort
            geteilt["zustand"] = ziel.zustand
            if ziel.zustand == "folgen" and ziel.pos:
                geteilt["letzte_person"] = jetzt
                # Größe der Person im Bild (Anteil der Bildhöhe) = Maß für die Entfernung.
                # Nur Gesicht sichtbar → Gesichtshöhe × 7 (ungefähre Körperhöhe). ANNAHME, am Auto ausprobieren.
                if ziel.rechteck and ziel.gesicht != ziel.rechteck and ziel.rechteck in [r for r, _ in personen]:
                    geteilt["groesse"] = ziel.rechteck[3] / h
                elif ziel.gesicht:
                    geteilt["groesse"] = min(1.0, ziel.gesicht[3] * 7 / h)
                geteilt["groesse_zeit"] = jetzt
                dx = (ziel.pos[0] / w - 0.5) * BLICKWINKEL_GRAD[0]
                dy = (ziel.pos[1] / h - 0.5) * BLICKWINKEL_GRAD[1]
                geteilt["abweichung"] = (richtung[0] * dx, -richtung[1] * dy, t0)
            elif ziel.zustand != "verloren":
                geteilt["abweichung"] = None

            # ---- Anzeige ----
            for r, sc in personen:
                cv2.rectangle(bild, (r[0], r[1]), (r[0] + r[2], r[1] + r[3]), (0, 140, 255), 1)
            for r, sc in gesichter:
                cv2.rectangle(bild, (r[0], r[1]), (r[0] + r[2], r[1] + r[3]), (255, 140, 0), 1)
            farbe = {"pruefen": (0, 255, 255), "folgen": (0, 255, 0), "verloren": (255, 0, 0)}.get(ziel.zustand)
            if farbe and ziel.rechteck:
                x, y, b, hh = ziel.rechteck
                cv2.rectangle(bild, (x, y), (x + b, y + hh), farbe, 2)
                if ziel.zustand == "pruefen":
                    cv2.rectangle(bild, (x, y - 8), (x + int(b * ziel.fortschritt(jetzt)), y - 3), farbe, -1)
            if ziel.pos and ziel.zustand == "folgen":
                cv2.circle(bild, (int(ziel.pos[0]), int(ziel.pos[1])), 5, (0, 255, 0), -1)
            cv2.drawMarker(bild, (w // 2, h // 2), (0, 0, 255), cv2.MARKER_CROSS, 24, 1)
            fps = 0.8 * fps + 0.2 / max(1e-3, time.monotonic() - t0)
            text = {"suchen": "sucht", "pruefen": "prueft", "folgen": "folgt", "verloren": "sucht dieselbe Person"}
            cv2.putText(bild, f"{text[ziel.zustand]} | schwenk {kopf.winkel[0]:.0f} neige {kopf.winkel[1]:.0f} | "
                        f"{fps:.0f} Bilder/s", (8, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
            ab = geteilt["abstand"]
            abst = "  ".join(f"{n[0].upper()} {ab[n]:.0f}" if ab.get(n) is not None else f"{n[0].upper()} -"
                             for n in ("vorn", "hinten", "links", "rechts"))
            cv2.putText(bild, f"{'FAHREN' if a.fahren else 'nur Kamera'}: {geteilt['fahrt']} | cm {abst}", (8, 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255) if a.fahren else (200, 200, 200), 1)
            cv2.imshow("Kamera folgt", bild)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        geteilt["laeuft"] = False
        live.laeuft = False
        personen_netz.laeuft = False
        time.sleep(0.15)
        try:
            s.post(f"{url}/api/pc/befehl", json={"typ": "stopp"}, timeout=1)
            s.post(f"{url}/api/pc/befehl", json={"typ": "kamera_mitte"}, timeout=1)
        except requests.RequestException:
            pass
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
