#!/usr/bin/env python3
"""Roboter mit drei Modi: Suchen → Gesten → Verfolgen. Version 1 (16.12.2026).

Start nur Anzeige:  python roboter_modi.py            (Kopf bewegt sich, Auto fährt nicht)
Start mit Fahren:   python roboter_modi.py --fahren   (in /konfig Motoren, Servos, Kamera, Ultraschall einschalten)
Ende:               Q im Fenster (Auto hält an, Kopf auf Nullpunkt)

MODI
 1. SUCHEN   Auto fährt langsam herum (fahren/schauen im Wechsel, weicht Hindernissen aus), Kopf sucht.
             Person 2 s sicher erkannt → GESTEN.
 2. GESTEN   Auto steht, Kopf folgt der Person, Hand wird ausgewertet (14 Gesten, siehe unten).
             Person verloren → nach GESTEN_VERLOREN_S zurück zu SUCHEN.
 3. FOLGEN   (an mit Daumen hoch, aus mit Daumen runter) Auto folgt der Person wie kamera_folgen.py.
             Gesten nur, wenn das Auto steht UND die Person STILL_S lang stillsteht – und dann nur
             Daumen runter (aus) und Faust (Stopp). Beim Gehen wird die Hand nicht ausgewertet.

GESTEN ("links/rechts" = aus DEINER Sicht; das Auto fährt/dreht dorthin, wohin du zeigst oder wischst)
  Faust (0,7 s halten)         Stopp (in allen Modi)
  Hand zu dir hin              Komm her: fährt vorwärts
  Hand zum Auto hin            Fahr weg: fährt rückwärts
  Zeigefinger kreisen          dreht auf der Stelle (Uhrzeigersinn → rechts herum), solange du kreist
  Daumen hoch                  Verfolgen an
  Daumen runter                Verfolgen aus
  Zeigefinger zeigt seitlich   ca. 90° dorthin drehen
  Wischen seitlich             kurze Kurve dorthin
  Victory (2 Finger)           Foto speichern (Ordner fotos/)
  3 Finger                     Tempo langsam ↔ normal
  Zeigefinger + kleiner Finger ca. 180° wenden
  Winken (hin und her)         Tschüss: Person loslassen, 10 s nicht mehr beachten, zurück zu SUCHEN
"""
import argparse
import collections
import json
import math
import os
import random
import threading
import time

import cv2
import numpy as np
import requests

import kamera_folgen as kf
from kamera_folgen import (Livebild, PersonenImHintergrund, Gesichter, Ziel, Kopf, kalibrieren, fahrbefehl,
                           motorwerte, aussehen, unterschied, VOR_MIN, VOR_MAX, DREH_LEISTUNG, LENK_ANTEIL,
                           BLICKWINKEL_GRAD, LATENZ_S, DORT_SCHAUEN_S, ABSTAND_ALT_S, AEHNLICH_WIEDER)
from hand_test import Handflaeche, Handpunkte, VERBINDUNGEN, gestreckt
from gesten_fahren import handgroesse, kreis_umlauf

FOTOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fotos")

# ---------- Modi ----------
GESTEN_VERLOREN_S = 4.0    # Gesten-Modus: Person so lange weg → Suchen
OHNE_PERSON_S = 3.0        # Gesten/Folgen: so lange gar keine Person (Zustand "suchen") → Suchen
STILL_S = 1.0              # Folgen: Person + Auto so lange ruhig → Gesten erlaubt
STILL_ORT_GRAD = 6.0       # "ruhig": Ort der Person schwankt höchstens so viel …
STILL_GROESSE = 0.12       # … und ihre Größe höchstens 12 %
IGNORIEREN_S = 10.0        # nach "Tschüss" diese Person so lange nicht beachten

# ---------- Suchen (Herumfahren) ----------
WANDER_FAHR_S = 2.0        # nach jedem Umschauen (Kopf-Raster) so lange weiterfahren
HINDERNIS_CM = 50.0        # vorn näher → wegdrehen
FREI_CM = 80.0             # wegdrehen bis vorn so viel frei ist
SUCH_DREH_S = 0.5          # nach jeder Diagonale so lange auf der Stelle weiterdrehen (ca. 60°, ANNAHME – einmessen)
SUCH_DREH_RICHTUNG = 1.0   # immer in dieselbe Richtung (+1 = rechts herum)
SUCH_DREHUNGEN_RUNDE = 6   # so viele Diagonalen+Drehungen ≈ eine Umdrehung, dann zufällig woanders hin
ZUFALL_DREH_S = (0.2, 1.2) # zufällig so lange in eine zufällige Richtung drehen …
ZUFALL_FAHR_S = (2.0, 4.0) # … und dann zufällig so lange vorwärts fahren (weicht Hindernissen aus)

# ---------- Gesten ----------
HALTEN_S = 0.7             # Handstellung so lange halten (Mehrheit im Fenster)
MEHRHEIT_BILDER = 6        # Mehrheitsentscheid über die letzten 6 Hand-Bilder …
MEHRHEIT_MIN = 3           # … mindestens 3 davon (und ≥ 75 % im Fenster) müssen dieselbe Stellung zeigen
FAUST_S = 0.7
FINGER_KNICK_GRAD = 70.0   # Summe der zwei Fingergelenk-Knicke darunter → Finger gilt als gestreckt
HAND_OBEN_ANTEIL = 0.55    # Hand zählt nur, wenn sie in den oberen 55 % des Körpers ist (erhoben, nicht hängend)
RUHIG_ANTEIL = 0.06        # beim Halten darf sich die Hand höchstens 6 % der Bildbreite bewegen
SPERRE_S = 1.0             # nach jeder Geste so lange keine neue (außer Kreis/Faust)
GROESSE_S, GROESSE_FAKTOR, MAX_VERSCHIEBUNG, HAND_RUHE_S = 0.5, 1.45, 0.15, 0.4
KREIS_S, KREIS_GRAD, KREIS_LUECKE_S, KREIS_NACHLAUF_S = 1.5, 270.0, 0.4, 0.4
WISCH_S, WISCH_ANTEIL, WISCH_WARTEN_S = 0.6, 0.25, 0.5
WINK_S, WINK_UMKEHR, WINK_AMPL = 1.6, 3, 0.05   # Winken: 3 Richtungswechsel mit je ≥ 5 % Ausschlag in 1,6 s

# ---------- Aktionen ----------
DREH_GRAD_S = 120.0        # ANNAHME: so viel Grad/s dreht das Auto auf der Stelle (am Auto einmessen!)
KOMM_S, WEG_S, KURVE_S = 2.5, 1.5, 1.5
GESTEN_AKTIV = {"hand_hoch", "daumen_hoch", "daumen_runter", "kreis"}
KREIS_UMDREHUNGEN = 5
NACH_KREIS_S = 15.0        # nach den Umdrehungen so lange nicht in den Suchmodus fallen (erst dieselbe Person suchen)
STOPP_S = 2.0             # Faust: so lange stehen (auch im Folgen-Modus)
STOPP_VORN_CM, STOPP_HINTEN_CM = 35.0, 25.0


# =====================================================================
def gestreckt3d(w):
    """Gestreckte Finger aus den 3D-Punkten (Meter) über die Gelenkwinkel – sieht von unten genauso aus wie von
    vorn (16.12.: Kamera am Boden schaut schräg hoch, die 2D-Abstände im Bild stimmten dann nicht mehr).
    Finger gestreckt = Knick zwischen Grund-/Mittelglied und Mittelglied/Spitze klein."""
    def knick(a, b, c):
        u, v = w[b] - w[a], w[c] - w[b]
        return math.degrees(math.acos(max(-1.0, min(1.0, float(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9))))))
    erg = {}
    for name, (mcp, pip, dip, tip) in {"Zeige": (5, 6, 7, 8), "Mittel": (9, 10, 11, 12),
                                       "Ring": (13, 14, 15, 16), "Klein": (17, 18, 19, 20)}.items():
        erg[name] = knick(mcp, pip, dip) + knick(pip, dip, tip) < FINGER_KNICK_GRAD
    # Daumen: Spitze weit vom Zeigefinger-Ansatz weg und Daumen wenig geknickt
    erg["Daumen"] = (np.linalg.norm(w[4] - w[5]) > 1.15 * np.linalg.norm(w[3] - w[5])
                     and knick(2, 3, 4) < 40)
    return erg


def handstellung(p, w3=None):
    """Statische Handstellung aus den 21 Punkten (w3 = 3D-Punkte, wenn vorhanden → perspektivunabhängig)."""
    f = gestreckt3d(w3) if w3 is not None else gestreckt(p)
    D, Z, M, R, K = (f[n] for n in ("Daumen", "Zeige", "Mittel", "Ring", "Klein"))
    n = D + Z + M + R + K
    if n == 0:
        return "faust"
    if D and not (Z or M or R or K):
        hand = np.linalg.norm(p[0] - p[9])
        if p[4][1] < p[0][1] - 0.5 * hand:
            return "daumen_hoch"
        if p[4][1] > p[0][1] + 0.5 * hand:
            return "daumen_runter"
        return None
    if Z and K and not M and not R:
        return "rock"
    if Z and M and R and not K:
        return "drei"
    if Z and M and not R and not K:
        return "victory"
    if Z and not (M or R or K):
        dx, dy = p[8] - p[5]
        if abs(dx) > 1.5 * abs(dy):
            return "zeigt_bild_rechts" if dx > 0 else "zeigt_bild_links"
        return "zeigefinger"            # nach oben/unten: für den Kreis
    if n >= 4:
        return "offen"
    return None


def kreis_finger(p, w3=None):
    """Für den Kreis: Zeigefinger gestreckt, höchstens ein weiterer (flackert beim Kreisen), Daumen egal."""
    f = gestreckt3d(w3) if w3 is not None else gestreckt(p)
    return f["Zeige"] and (f["Mittel"] + f["Ring"] + f["Klein"]) <= 1


class Gesten:
    """Wertet die Hand Bild für Bild aus. update() gibt ein Ereignis zurück (oder None):
    ("faust"), ("komm"), ("weg"), ("kreis", ±1), ("daumen_hoch") … ("winken"), ("wisch", ±1), ("zeigt", ±1).
    ±1 = Richtung im BILD (+1 = Bild rechts). Bild rechts = aus deiner Sicht links (Kamera schaut dich an)."""

    def __init__(self):
        self.zuruecksetzen()
        self.sperre_bis = 0.0

    def zuruecksetzen(self):
        self.stellungen, self.gemeldet = collections.deque(), None
        self.groessen = collections.deque()
        self.spitze = collections.deque()
        self.wege = collections.deque()             # (t, x) Handmitte für Wischen/Winken
        self.wisch_kandidat = None                  # (Zeit, Richtung, x-Start)
        self.hand_seit = None

    def keine_hand(self, t):
        if self.hand_seit and t - self.hand_seit > 0:
            self.zuruecksetzen()

    def update(self, p, t, w, nur=None, ruhig=RUHIG_ANTEIL, w3=None, hoch=False):
        """nur = Menge erlaubter Ereignisse (None = alle). ruhig = erlaubte Handbewegung beim Halten.
        hoch = Hand ist über dem Kopf (offene Hand + hoch = Geste "hand_hoch")."""
        erlaubt = lambda e: nur is None or e in nur
        self.hand_seit = self.hand_seit or t
        mitte = p[[0, 5, 9, 13, 17]].mean(0) / w
        st = roh = handstellung(p, w3)
        if roh == "offen" and hoch:
            st = roh = "hand_hoch"

        # --- Haltegesten: Mehrheitsentscheid im Zeitfenster ---
        # (16.12. gemessen: die Erkennung flackert zwischen Stellungen, z. B. drei/victory/offen; "ununterbrochen
        # gleich" kam deshalb fast nie zustande. Jetzt reicht: ≥ 75 % der Bilder (mind. 4) im Fenster zeigen dieselbe Stellung.)
        # Version 2 (16.12. abends): Fenster über die letzten MEHRHEIT_BILDER Hand-Bilder (nicht über Zeit) – bei nur
        # 3–5 Hand-Bildern pro Sekunde kamen im 0,85-s-Fenster kaum 4 Bilder zusammen, Gesten lösten deshalb nie aus.
        self.stellungen.append((t, st, mitte))
        # Fenster: alle Bilder der letzten 1,0 s, aber immer mindestens die letzten 4 (bis 1,8 s alt).
        # Bei wenig Bildern/s also 4 Bilder, bei vielen entsprechend mehr – Anteil gleicher Stellung ≥ 75 %.
        while self.stellungen and (t - self.stellungen[0][0] > 1.8 or
                                   (len(self.stellungen) > 4 and t - self.stellungen[0][0] > 1.0)):
            self.stellungen.popleft()
        zaehl = collections.Counter(x[1] for x in self.stellungen)
        st_mehr, n_mehr = zaehl.most_common(1)[0]
        ortspanne = max(np.ptp([x[2][0] for x in self.stellungen]), np.ptp([x[2][1] for x in self.stellungen]))
        stabil = (len(self.stellungen) >= 4 and n_mehr >= max(MEHRHEIT_MIN, math.ceil(0.75 * len(self.stellungen)))
                  and ortspanne <= ruhig * 3)
        if self.gemeldet and zaehl.get(self.gemeldet, 0) / len(self.stellungen) < 0.3:
            self.gemeldet = None                         # Stellung aufgegeben → darf wieder gemeldet werden
        spanne = t - self.stellungen[0][0]
        st = st_mehr if stabil else None
        if st == "faust" and spanne >= HALTEN_S - 0.2 and self.gemeldet != "faust" and erlaubt("faust"):
            self.gemeldet = "faust"
            return ("faust",)
        halte = {"hand_hoch", "daumen_hoch", "daumen_runter", "rock", "drei", "victory", "zeigt_bild_rechts", "zeigt_bild_links"}
        if st in halte and spanne >= HALTEN_S - 0.3 and self.gemeldet != st and t > self.sperre_bis:
            self.gemeldet = st
            if st.startswith("zeigt"):
                e = ("zeigt", 1 if st.endswith("rechts") else -1)
            else:
                e = (st,)
            if erlaubt(e[0]):
                self.sperre_bis = t + SPERRE_S
                return e

        # --- Kreis (Zeigefinger kreist) ---
        if kreis_finger(p, w3):
            self.spitze.append((t, p[8][0] / w, p[8][1] / w))
        while self.spitze and t - self.spitze[0][0] > KREIS_S:
            self.spitze.popleft()
        if self.spitze and t - self.spitze[-1][0] > KREIS_LUECKE_S:
            self.spitze.clear()
        if len(self.spitze) >= 6 and erlaubt("kreis"):
            u = kreis_umlauf(self.spitze)
            if abs(u) >= KREIS_GRAD:
                return ("kreis", 1 if u > 0 else -1)      # +1 = im Bild im Uhrzeigersinn
        kreist = len(self.spitze) >= 3

        # --- Komm her / Fahr weg (Größe) ---
        if not kreist and roh != "faust":
            self.groessen.append((t, handgroesse(p), mitte[0], mitte[1]))
        else:
            self.groessen.clear()
        while self.groessen and t - self.groessen[0][0] > GROESSE_S:
            self.groessen.popleft()
        if len(self.groessen) >= 4 and t > self.sperre_bis and t - self.hand_seit > HAND_RUHE_S:
            g = np.array([x[1] for x in self.groessen])
            weg = max(np.ptp([x[2] for x in self.groessen]), np.ptp([x[3] for x in self.groessen]))
            d = np.diff(g)
            gleichm = max((d > 0).mean(), (d < 0).mean()) >= 0.7
            if weg <= MAX_VERSCHIEBUNG and gleichm:
                if g[-1] / max(1.0, g.min()) >= GROESSE_FAKTOR and erlaubt("weg"):
                    self.groessen.clear()
                    self.sperre_bis = t + SPERRE_S
                    return ("weg",)
                if g[-1] / max(1.0, g.max()) <= 1 / GROESSE_FAKTOR and erlaubt("komm"):
                    self.groessen.clear()
                    self.sperre_bis = t + SPERRE_S
                    return ("komm",)

        # --- Winken / Wischen (offene Hand bewegt sich seitlich) ---
        if roh in ("offen", "drei", "hand_hoch") and not kreist:          # offene Hand flackert beim Winken oft zu "drei"
            self.wege.append((t, mitte[0]))
        while self.wege and t - self.wege[0][0] > WINK_S:
            self.wege.popleft()
        if len(self.wege) >= 5:
            xs = [x for _, x in self.wege]
            umkehr, richtung, extrem = 0, 0, xs[0]
            for x in xs[1:]:
                if richtung == 0:
                    if abs(x - extrem) > WINK_AMPL:
                        richtung, extrem = math.copysign(1, x - extrem), x
                elif (x - extrem) * richtung > 0:
                    extrem = x                                  # weiter in dieselbe Richtung
                elif abs(x - extrem) > WINK_AMPL:
                    umkehr, richtung, extrem = umkehr + 1, -richtung, x
            if umkehr >= WINK_UMKEHR and t > self.sperre_bis and erlaubt("winken"):
                self.wege.clear()
                self.wisch_kandidat = None
                self.sperre_bis = t + SPERRE_S * 2
                return ("winken",)
            # Wischen: schnelle Bewegung in eine Richtung – erst melden, wenn danach WISCH_WARTEN_S kein Zurück kommt
            jung = [(tt, x) for tt, x in self.wege if t - tt <= WISCH_S]
            if self.wisch_kandidat is None and len(jung) >= 3 and abs(jung[-1][1] - jung[0][1]) > WISCH_ANTEIL \
                    and t > self.sperre_bis:
                self.wisch_kandidat = (t, 1 if jung[-1][1] > jung[0][1] else -1, jung[-1][1])
        if self.wisch_kandidat:
            t1, r, x1 = self.wisch_kandidat
            zurueck = self.wege and (self.wege[-1][1] - x1) * r < -WINK_AMPL
            if zurueck:
                self.wisch_kandidat = None                # geht zurück → war Winken, kein Wischen
            elif t - t1 >= WISCH_WARTEN_S:
                self.wisch_kandidat = None
                if erlaubt("wisch"):
                    self.sperre_bis = t + SPERRE_S
                    return ("wisch", r)
        return None


# =====================================================================
class Steuerhand:
    """Es gibt immer nur EINE Steuerhand.
    - Noch keine: die größte Hand bei der Person wird die Steuerhand (gesperrt).
    - Gesperrt: nur noch die Hand, die dort ist, wo die Steuerhand zuletzt war (Suchradius wächst mit der Zeit),
      UND die gleiche Seite hat (links/rechts laut Handmodell). Die andere Hand wird ignoriert.
    - Steuerhand FREIGABE_S lang nicht gesehen → frei, die nächste Hand darf übernehmen.
    Gesucht wird im Ausschnitt um die Person im vollen Kamerabild (1296 px): so wird die Hand auch auf
    2–3 m noch groß genug für die Handflächen-Erkennung (im ganzen Bild wäre sie nur wenige Pixel groß)."""
    FREIGABE_S = 2.5

    def __init__(self):
        self.palm, self.hand = Handflaeche(), Handpunkte()
        self.mitte, self.rechts, self.pts_voll, self.zuletzt, self.welt = None, 0.5, None, 0.0, None

    def gesperrt(self, jetzt):
        return self.mitte is not None and jetzt - self.zuletzt < self.FREIGABE_S

    def finden(self, voll, f, person, jetzt):
        """voll = Kamerabild in voller Größe, f = Arbeitsbreite/volle Breite, person = Rechteck (Arbeitsbild).
        → 21 Punkte im Arbeitsbild oder None."""
        H, W = voll.shape[:2]
        x0, y0, x1, y1 = 0, 0, W, H
        if person:
            x, y, b, hh = (v / f for v in person)
            if hh < 2.0 * b:                            # nur ein Gesicht bekannt → Körper darunter dazunehmen
                x, y, b, hh = x - b, y, 3 * b, 5 * hh
            x0, x1 = max(0, int(x - 0.9 * b)), min(W, int(x + b + 0.9 * b))
            y0, y1 = max(0, int(y - 0.4 * hh)), min(H, int(y + hh))
            if x1 - x0 < 40 or y1 - y0 < 40:
                x0, y0, x1, y1 = 0, 0, W, H
        kandidaten = [(box + [x0, y0, x0, y0], punkte + [x0, y0]) for box, punkte, _ in
                      self.palm.finden(voll[y0:y1, x0:x1])]
        gesperrt = self.gesperrt(jetzt)
        if gesperrt:
            radius = (0.25 + 0.5 * (jetzt - self.zuletzt)) * W
            mitte_k = lambda k: np.array([(k[0][0] + k[0][2]) / 2, (k[0][1] + k[0][3]) / 2])
            kandidaten = sorted((k for k in kandidaten if np.linalg.norm(mitte_k(k) - self.mitte) < radius),
                                key=lambda k: np.linalg.norm(mitte_k(k) - self.mitte))
            if not kandidaten and self.pts_voll is not None and jetzt - self.zuletzt < 0.4:
                p = self.pts_voll                       # Handfläche verwischt → aus den letzten Punkten weiter
                fl = p[[0, 1, 2, 5, 9, 13, 17]]
                kandidaten = [(np.array([*fl.min(0), *fl.max(0)]), np.array([p[0], p[0], p[9]]))]
        else:
            kandidaten = sorted(kandidaten, key=lambda k: -(k[0][2] - k[0][0]) * (k[0][3] - k[0][1]))
        for box, punkte in kandidaten[:2]:
            pts, _, rechts = self.hand.finden(voll, box, punkte)
            if pts is None:
                continue
            sicher_neu, sicher_alt = abs(rechts - 0.5) > 0.3, abs(self.rechts - 0.5) > 0.3
            if gesperrt and sicher_neu and sicher_alt and (rechts > 0.5) != (self.rechts > 0.5):
                continue                                # andere Hand → ignorieren
            if not gesperrt:
                print(f"  [Hand] Steuerhand: {'rechte' if rechts > 0.5 else 'linke'} (laut Modell)", flush=True)
                self.rechts = rechts
            self.rechts = 0.8 * self.rechts + 0.2 * rechts
            self.pts_voll, self.zuletzt, self.welt = pts, jetzt, self.hand.welt
            self.mitte = pts[[0, 5, 9, 13, 17]].mean(0)
            return pts * f
        return None


# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pi", default="192.168.1.30")
    ap.add_argument("--fahren", action="store_true", help="Auto wirklich fahren lassen")
    a = ap.parse_args()
    url = f"http://{a.pi}"
    s = requests.Session()
    try:
        status = s.get(f"{url}/api/pc/status", timeout=3).json()
    except requests.RequestException as fehler:
        raise SystemExit(f"Auto nicht erreichbar: {fehler}")
    aktiv = status.get("aktiv", {})
    if not aktiv.get("servos") or not aktiv.get("kamera"):
        raise SystemExit("Kamera und Servos in /konfig einschalten.")
    if a.fahren and not (aktiv.get("motoren") and aktiv.get("ultraschall")):
        raise SystemExit("Zum Fahren in /konfig Motoren und Ultraschall einschalten.")

    # Folgen wendiger (16.12.: fuhr große Kreise): steht die Person mehr als 15° seitlich, dreht er zuerst auf
    # der Stelle zu ihr hin und fährt erst dann los; beim Fahren stärker lenken; kürzere Drehpausen.
    kf.NUR_DREHEN_GRAD = 15.0
    kf.LENK_TOTZONE_GRAD = 4.0
    kf.LENK_VOLL_GRAD = 15.0
    kf.LENK_ANTEIL = 0.6
    kf.DREH_TAKT_S = (0.5, 0.15)
    # Mehr Abstand (16.12.: war zu nah): Person soll nur noch halb so hoch wie das Bild sein (vorher 75 %)
    kf.ZIEL_GROESSE = 0.5
    kf.GROESSE_BEREICH = 0.25
    kf.STOPP_CM = 60.0
    kopf = Kopf(status["servos"].get("schwenk", 90), status["servos"].get("neige", 90), status.get("servo_einstellungen"))
    if status.get("max_tempo") is not None and status["max_tempo"] < 1.0:
        print(f"Hinweis: Maximale Geschwindigkeit auf dem Auto = {status['max_tempo'] * 100:.0f} % – alle Fahrbefehle "
              f"werden darauf gekürzt. Ist sie sehr klein, kommt das Auto evtl. nicht mehr vom Fleck.", flush=True)
    richtung = kalibrieren(s, url, kopf)
    os.makedirs(FOTOS, exist_ok=True)

    g = {"modus": "suchen", "zustand": "suchen", "abweichung": None, "letzte_person": time.monotonic(),
         "laeuft": True, "ort": None, "verloren_seit": 0.0, "neu_pruefen": False,
         "suche": {"aktiv": False, "kreis_seit": 0.0, "richtung": 1.0},
         "abstand": {}, "abstand_zeit": 0.0, "groesse": None, "fahrt": "steht",
         "auftrag": {"mx": 0.0, "my": 0.0, "bis": 0.0, "name": ""}, "bewegt_bis": 0.0,
         "wander": {"start": time.monotonic(), "dreht": False, "seite": 1.0, "zufall": time.monotonic() + 8, "zufall_bis": 0.0},
         "langsam": False, "meldung": "", "meldung_bis": 0.0, "kreis_bis": 0.0}

    def melden(text):
        print(f"[{g['modus'].upper()}] {text}", flush=True)
        g["meldung"], g["meldung_bis"] = text, time.monotonic() + 2.5

    def auftrag(name, mx, my, dauer):
        g["auftrag"] = {"mx": mx, "my": my, "bis": time.monotonic() + dauer, "name": name}

    def modus_wechseln(neu, grund=""):
        if g["modus"] != neu:
            g["modus"] = neu
            print(f"=== Modus {neu.upper()} {('(' + grund + ')') if grund else ''}", flush=True)
            g["meldung"], g["meldung_bis"] = f"Modus {neu.upper()}", time.monotonic() + 2.5
            g["auftrag"]["bis"] = 0.0
            if neu == "suchen":
                kopf.pendeln_neu()
                g["wander"]["start"] = time.monotonic()

    # ---------- Fahren ----------
    def wandern(jetzt):
        """Suchmodus: fahren/schauen im Wechsel, vor Hindernissen wegdrehen, ab und zu zufällig drehen."""
        w, ab = g["wander"], g["abstand"]
        if g["zustand"] == "pruefen":
            return 0.0, 0.0, "steht (prüft Person)"
        if jetzt - g["abstand_zeit"] > ABSTAND_ALT_S:
            return 0.0, 0.0, "steht (keine Abstandswerte)"
        # Immer gleich (Wunsch 16.12.): Auto steht, Kopf EINMAL diagonal rechts unten → links oben.
        # Nichts gefunden → Auto dreht ein Stück (immer gleiche Richtung) → Diagonale von vorn.
        # Nach einer ganzen Umdrehung (SUCH_DREHUNGEN_RUNDE) fährt es ein Stück vor, damit es woanders sucht.
        if w.get("dreh_bis"):
            if jetzt < w["dreh_bis"]:
                return SUCH_DREH_RICHTUNG * DREH_LEISTUNG, 0.0, f"sucht (dreht weiter {w['drehungen']})"
            w["dreh_bis"] = 0.0
            kopf.pendeln_neu()
        if not w.get("fahr_bis"):
            if getattr(kopf, "wenden", 0) < 2:
                return 0.0, 0.0, "sucht (Kopf diagonal rechts unten → links oben)"
            w["drehungen"] = w.get("drehungen", 0) + 1
            if w["drehungen"] < SUCH_DREHUNGEN_RUNDE:
                w["dreh_bis"] = jetzt + SUCH_DREH_S
                kopf.wenden = 0
                return SUCH_DREH_RICHTUNG * DREH_LEISTUNG, 0.0, f"sucht (dreht weiter {w['drehungen']})"
            # eine Runde ohne Erfolg → ZUFÄLLIG woanders hin: zufällige Richtung, zufällig weit, dann weitersuchen
            w["drehungen"] = 0
            w["zufall_dreh_bis"] = jetzt + random.uniform(*ZUFALL_DREH_S)
            w["seite"] = random.choice((-1.0, 1.0))
            w["fahr_bis"] = w["zufall_dreh_bis"] + random.uniform(*ZUFALL_FAHR_S)
            print(f"[SUCHEN] niemand gefunden – fahre zufällig woanders hin", flush=True)
        if jetzt < w.get("zufall_dreh_bis", 0):
            return w["seite"] * DREH_LEISTUNG, 0.0, "sucht (dreht in zufällige Richtung)"
        if jetzt > w["fahr_bis"]:
            w["fahr_bis"] = 0.0
            kopf.pendeln_neu()
            return 0.0, 0.0, "sucht (Kopf diagonal rechts unten → links oben)"
        vorn = ab.get("vorn")
        if w["dreht"]:
            if vorn is not None and vorn > FREI_CM:
                w["dreht"] = False
            else:
                return w["seite"] * DREH_LEISTUNG, 0.0, "sucht (dreht vom Hindernis weg)"
        if vorn is None or vorn < HINDERNIS_CM:
            links, rechts = ab.get("links") or 0, ab.get("rechts") or 0
            w["dreht"], w["seite"] = True, 1.0 if rechts >= links else -1.0
            return w["seite"] * DREH_LEISTUNG, 0.0, "sucht (Hindernis vorn)"
        return 0.0, VOR_MIN, "sucht (fährt ein Stück weiter)"

    def fahren_takt():
        sf, stand = requests.Session(), True
        while g["laeuft"]:
            time.sleep(kf.FAHR_TAKT_S)
            jetzt, ab, af = time.monotonic(), g["abstand"], g["auftrag"]
            if jetzt < af["bis"]:                                    # Gesten-Auftrag hat Vorrang
                mx, my, grund = af["mx"], af["my"], af["name"]
            elif g["modus"] == "suchen":
                mx, my, grund = wandern(jetzt)
            elif g["modus"] == "folgen":
                x, y, grund = fahrbefehl(g, kopf, richtung)
                mx, my = motorwerte(x, y)
            else:
                # Gesten-Modus (17.12.: Ausrichten mit dem Auto entfernt): Auto steht, nur die Kamera folgt der Person
                mx, my, grund = 0.0, 0.0, "steht (Kamera schaut dich an)"
            if my > 0 and (ab.get("vorn") is None or ab["vorn"] < STOPP_VORN_CM):
                my, grund = 0.0, "steht (vorn zu nah)"
            if my < 0 and (ab.get("hinten") is None or ab["hinten"] < STOPP_HINTEN_CM):
                my, grund = 0.0, "steht (hinten zu nah)"
            if g["langsam"] and my:
                my = math.copysign(VOR_MIN, my)
            if mx or my:
                g["bewegt_bis"] = jetzt + 0.3
            if grund != g["fahrt"]:
                print(f"  [Fahren] {grund}  mx={mx:+.2f} my={my:+.2f}", flush=True)
            g["fahrt"] = grund
            try:
                if a.fahren and (mx or my):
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
                    g["abstand"], g["abstand_zeit"] = d["abstand"], time.monotonic()
            except requests.RequestException:
                pass

    # ---------- Kopf ----------
    def servo_takt():
        vorher = time.monotonic()
        while g["laeuft"]:
            time.sleep(kf.TAKT_S)
            jetzt = time.monotonic()
            dt, vorher = min(0.1, jetzt - vorher), jetzt
            z, ab = g["zustand"], g["abweichung"]
            if jetzt < g["kreis_bis"]:
                kopf.folgen(tuple(kopf.mitte), dt)              # Umdrehungen: Kopf geradeaus
            elif z in ("folgen", "pruefen") and ab is not None:
                frueher = kopf.winkel_um(ab[2] - LATENZ_S)
                kopf.folgen(tuple(min(kopf.hi[i], max(kopf.lo[i], frueher[i] + ab[i])) for i in range(2)), dt)
            elif g["modus"] == "folgen" and g["suche"]["aktiv"] and g["suche"].get("kreis_seit"):
                kopf.zur_mitte(dt)
            elif z == "verloren" and jetzt - g["verloren_seit"] < DORT_SCHAUEN_S and g["ort"] is not None:
                kopf.hinschauen(g["ort"] + kopf.richtung[0] * 12, dt)
            elif g["modus"] == "suchen" and g["wander"].get("fahr_bis"):
                kopf.folgen(tuple(kopf.mitte), dt)            # Auto fährt: Kopf schaut nach vorn
            elif z in ("verloren", "suchen"):
                kopf.pendeln(dt, richtung)
            else:
                kopf.halten(dt)
            kopf.merken(jetzt)

    def servo_senden():
        sv, gesendet = requests.Session(), None
        while g["laeuft"]:
            ziel = [round(x, 1) for x in kopf.winkel]
            if ziel == gesendet:
                time.sleep(0.005)
                continue
            try:
                sv.post(f"{url}/api/pc/befehl", json={"typ": "kamera_winkel", "schwenk": ziel[0], "neige": ziel[1]},
                        timeout=0.3)
                gesendet = ziel
            except requests.RequestException:
                time.sleep(0.05)

    for f in (servo_takt, servo_senden, fahren_takt):
        threading.Thread(target=f, daemon=True).start()

    live = Livebild(f"{url}/stream.mjpg")
    breite = 640
    personen_netz, gesichter_netz, ziel = PersonenImHintergrund(live, breite), Gesichter(), Ziel()
    steuerhand = Steuerhand()
    gesten = Gesten()
    still = collections.deque()                 # (t, Ort, Größe) der Person
    ignorieren = None                           # (Aussehen, bis)
    ohne_person_seit = None
    letzte_nr, fps = -1, 0.0
    print("Läuft." + ("" if a.fahren else " (nur Anzeige – zum Fahren --fahren)") + " Q im Fenster = Ende.")

    try:
        while True:
            if live.bild is None or live.nr == letzte_nr:
                if cv2.waitKey(5) & 0xFF == ord("q"):
                    break
                continue
            letzte_nr, bild, t0 = live.nr, live.bild, time.monotonic()
            h0, w0 = bild.shape[:2]
            bild = cv2.resize(bild, (breite, int(h0 * breite / w0)))
            h, w = bild.shape[:2]
            jetzt = time.monotonic()

            # ---------- Person ----------
            personen = personen_netz.aktuell()
            gesichter = gesichter_netz.finden(bild)
            if ignorieren and jetzt < ignorieren[1] and ziel.zustand in ("suchen", "pruefen"):
                personen = [(r, sc) for r, sc in personen if unterschied(aussehen(bild, r), ignorieren[0]) >= AEHNLICH_WIEDER]
                gesichter = [] if not personen else gesichter
            if g["neu_pruefen"]:
                g["neu_pruefen"] = False
                ziel.__init__()
            frueher = kopf.winkel_um(t0 - LATENZ_S)

            def ort_von(p, frueher=frueher):
                return frueher[0] + richtung[0] * (p[0] / w - 0.5) * BLICKWINKEL_GRAD[0]

            vorher = ziel.zustand
            ziel.aktualisieren(personen, gesichter, bild, jetzt, ort_von)
            if ziel.zustand != vorher:
                su = g["suche"]
                if ziel.zustand == "verloren":
                    g["verloren_seit"] = jetzt
                    seite = (ziel.ort - kopf.mitte[0]) * richtung[0] if ziel.ort is not None else 0.0
                    su.update(aktiv=g["modus"] == "folgen", kreis_seit=0.0,
                              richtung=math.copysign(1.0, seite) if abs(seite) > 5 else 1.0)
                    kopf.pendeln_neu()
                elif ziel.zustand == "folgen":
                    su["aktiv"] = False
            g["ort"], g["zustand"] = ziel.ort, ziel.zustand

            if ziel.zustand in ("folgen", "pruefen") and ziel.pos:
                if ziel.zustand == "folgen":
                    g["letzte_person"] = jetzt
                    if ziel.rechteck and ziel.rechteck in [r for r, _ in personen]:
                        g["groesse"] = ziel.rechteck[3] / h
                    elif ziel.gesicht:
                        g["groesse"] = min(1.0, ziel.gesicht[3] * 7 / h)
                    g["groesse_zeit"] = jetzt
                    still.append((jetzt, ziel.ort, g["groesse"] or 0.0))
                dx = (ziel.pos[0] / w - 0.5) * BLICKWINKEL_GRAD[0]
                dy = (ziel.pos[1] / h - 0.5) * BLICKWINKEL_GRAD[1]
                g["abweichung"] = (richtung[0] * dx, -richtung[1] * dy, t0)
            elif ziel.zustand != "verloren":
                g["abweichung"] = None
            while still and jetzt - still[0][0] > STILL_S:
                still.popleft()

            # ---------- Moduswechsel ----------
            im_kreis = jetzt < g["kreis_bis"] + NACH_KREIS_S
            if jetzt < g["kreis_bis"] and ziel.zustand == "verloren":
                ziel.verloren_seit = jetzt            # während der Umdrehungen zählt die Wiederfinden-Zeit nicht
                g["verloren_seit"] = jetzt
            ohne_person_seit = (ohne_person_seit or jetzt) if ziel.zustand == "suchen" and not im_kreis else None
            if im_kreis and g["modus"] == "gesten":
                pass                                   # nach dem Kreis: erst dieselbe Person suchen, nicht wegfahren
            elif g["modus"] == "suchen" and ziel.zustand == "folgen":
                modus_wechseln("gesten", "Person gefunden")
                gesten.zuruecksetzen()
            elif g["modus"] == "gesten" and ziel.zustand == "verloren" and jetzt - g["verloren_seit"] > GESTEN_VERLOREN_S:
                ziel.__init__()
                modus_wechseln("suchen", "Person verloren")
            elif g["modus"] in ("gesten", "folgen") and ohne_person_seit and jetzt - ohne_person_seit > OHNE_PERSON_S:
                modus_wechseln("suchen", "keine Person mehr")

            # ---------- Hand / Gesten ----------
            pts = None
            # auch kurz "verloren" weiter auswerten: die erhobene Hand verdeckt oft das Gesicht → Person kurz weg
            if g["modus"] in ("gesten", "folgen") and ziel.zustand in ("folgen", "verloren") and ziel.rechteck:
                auto_steht = jetzt > g["bewegt_bis"]
                person_still = len(still) >= 3 and still[-1][0] - still[0][0] >= STILL_S * 0.8 and \
                    max(x[1] for x in still) - min(x[1] for x in still) <= STILL_ORT_GRAD and \
                    max(x[2] for x in still) - min(x[2] for x in still) <= STILL_GROESSE * max(0.1, still[-1][2])
                # Ab 16.12. abends nur noch diese Gesten (Wunsch): Hand hoch (Stopp), Daumen hoch (Folgen an),
                # Daumen runter (Folgen aus), Zeigefinger-Kreis (5 Umdrehungen, danach Person mit der Kamera suchen).
                pruefen = True
                if g["modus"] == "folgen":
                    nur = {"daumen_runter", "hand_hoch"}          # Ausschalten geht immer, auch beim Fahren
                elif g["auftrag"]["bis"] > jetzt:
                    nur = {"hand_hoch"}                           # während einer Aktion nur Stopp
                elif not auto_steht:
                    nur = {"hand_hoch", "daumen_hoch", "daumen_runter"}   # Haltegesten ja, Kreis erst im Stand
                else:
                    nur = GESTEN_AKTIV
                if pruefen:
                    pts = steuerhand.finden(live.bild, breite / w0, ziel.rechteck, jetzt)
                g["stat_bilder"] = g.get("stat_bilder", 0) + 1
                # Hängende Hand (unter der Hüfte) darf nicht als FAUST zählen (16.12.: Folgen ging sonst sofort aus).
                # Andere Gesten bleiben erlaubt – von unten gesehen wirkt die Hand oft tiefer, als sie ist.
                if pts is not None and ziel.rechteck and ziel.rechteck[3] > 2.0 * ziel.rechteck[2]:
                    if pts[[0, 5, 9, 13, 17], 1].mean() > ziel.rechteck[1] + HAND_OBEN_ANTEIL * ziel.rechteck[3] \
                            and handstellung(pts, steuerhand.welt) == "faust":
                        pts = None
                if pts is not None:
                    g["stat_hand"] = g.get("stat_hand", 0) + 1
                if jetzt - g.get("stat_zeit", 0) > 5:
                    if g.get("stat_zeit"):
                        print(f"  [Statistik] {fps:.1f} Bilder/s, Hand in {g.get('stat_hand', 0)} von "
                              f"{g.get('stat_bilder', 0)} Bildern", flush=True)
                    g["stat_zeit"], g["stat_bilder"], g["stat_hand"] = jetzt, 0, 0
                if pts is None:
                    if jetzt - steuerhand.zuletzt > 1.0:      # kurze Aussetzer nicht gleich alles vergessen
                        gesten.keine_hand(jetzt)
                else:
                    # beim Folgen bewegt sich das Bild (Auto/Kopf/Person) → Hand darf beim Halten mehr wandern
                    # Hand über dem Kopf? (Körperrahmen: oberste 15 %; nur Gesicht bekannt: über dem Gesicht)
                    x_, y_, b_, h_ = ziel.rechteck
                    kopf_oben = y_ + (0.15 * h_ if h_ > 2.0 * b_ else 0.0)
                    hoch = pts[[0, 5, 9, 13, 17], 1].mean() < kopf_oben
                    e = gesten.update(pts, jetzt, w, nur, ruhig=0.2 if g["modus"] == "folgen" else RUHIG_ANTEIL,
                                      w3=steuerhand.welt, hoch=hoch)
                    st = handstellung(pts, steuerhand.welt)
                    st = "hand_hoch" if st == "offen" and hoch else st
                    if st != g.get("log_stellung"):
                        g["log_stellung"] = st
                        print(f"  [Hand] Stellung {st}", flush=True)
                    if e:
                        # ----- Aktionen -----
                        art = e[0]
                        vor = VOR_MIN if g["langsam"] else VOR_MAX
                        if art in ("faust", "hand_hoch"):
                            auftrag("Stopp", 0.0, 0.0, STOPP_S)
                            g["kreis_bis"] = 0.0
                            melden("Hand hoch → Stopp")
                            if g["modus"] == "folgen":
                                modus_wechseln("gesten", "Hand hoch")    # Stopp beendet auch das Verfolgen
                        elif art == "komm":
                            auftrag("Komm her", 0.0, vor, KOMM_S)
                            melden("Komm her")
                        elif art == "weg":
                            auftrag("Fahr weg", 0.0, -vor, WEG_S)
                            melden("Fahr weg")
                        elif art == "kreis":
                            # 5 ganze Umdrehungen (Richtung wie dein Kreis aus deiner Sicht), danach wiederfinden und
                            # dieselbe Person mit der Kamera wiederfinden (das Auto dreht danach nicht nach)
                            mx = DREH_LEISTUNG if e[1] < 0 else -DREH_LEISTUNG
                            dauer = KREIS_UMDREHUNGEN * 360.0 / DREH_GRAD_S
                            auftrag(f"{KREIS_UMDREHUNGEN} Umdrehungen " + ("rechts" if mx > 0 else "links") + " herum",
                                    mx, 0.0, dauer)
                            g["kreis_bis"] = jetzt + dauer
                            melden(g["auftrag"]["name"] + f" (ca. {dauer:.0f} s)")
                        elif art == "daumen_hoch":
                            modus_wechseln("folgen", "Daumen hoch")
                        elif art == "daumen_runter":
                            if g["modus"] == "folgen":
                                modus_wechseln("gesten", "Daumen runter")
                        elif art == "zeigt":
                            mx = DREH_LEISTUNG if e[1] > 0 else -DREH_LEISTUNG      # dorthin, wohin du zeigst
                            auftrag("dreht 90° " + ("rechts" if mx > 0 else "links"), mx, 0.0, 90 / DREH_GRAD_S)
                            melden(g["auftrag"]["name"] + " (wohin du zeigst)")
                        elif art == "wisch":
                            x = 1.0 if e[1] > 0 else -1.0
                            mx_k, my_k = motorwerte(x, 0.5)
                            auftrag("Kurve " + ("rechts" if x > 0 else "links"), mx_k, my_k, KURVE_S)
                            melden(g["auftrag"]["name"] + " (wohin du wischst)")
                        elif art == "victory":
                            datei = os.path.join(FOTOS, time.strftime("foto_%Y%m%d_%H%M%S.jpg"))
                            cv2.imwrite(datei, live.bild)
                            melden(f"Foto gespeichert: {os.path.basename(datei)}")
                        elif art == "drei":
                            g["langsam"] = not g["langsam"]
                            melden("Tempo " + ("langsam" if g["langsam"] else "normal"))
                        elif art == "rock":
                            auftrag("wendet 180°", DREH_LEISTUNG, 0.0, 180 / DREH_GRAD_S)
                            melden("wendet 180°")
                        elif art == "winken":
                            melden("Tschüss – suche jemand anderen")
                            ignorieren = (ziel.vorlage, jetzt + IGNORIEREN_S)
                            ziel.__init__()
                            modus_wechseln("suchen", "Winken")
            else:
                gesten.keine_hand(jetzt)

            # ---------- Anzeige ----------
            for r, sc in personen:
                cv2.rectangle(bild, (r[0], r[1]), (r[0] + r[2], r[1] + r[3]), (0, 140, 255), 1)
            farbe = {"pruefen": (0, 255, 255), "folgen": (0, 255, 0), "verloren": (255, 0, 0)}.get(ziel.zustand)
            if farbe and ziel.rechteck:
                x, y, b, hh = ziel.rechteck
                cv2.rectangle(bild, (x, y), (x + b, y + hh), farbe, 2)
            if pts is not None:
                for i, j in VERBINDUNGEN:
                    cv2.line(bild, tuple(int(v) for v in pts[i]), tuple(int(v) for v in pts[j]), (0, 255, 0), 2)
            fps = 0.8 * fps + 0.2 / max(1e-3, time.monotonic() - t0)
            mfarbe = {"suchen": (0, 200, 255), "gesten": (0, 255, 0), "folgen": (255, 0, 255)}[g["modus"]]
            cv2.putText(bild, f"MODUS {g['modus'].upper()}{' (langsam)' if g['langsam'] else ''}", (8, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, mfarbe, 2)
            cv2.putText(bild, f"{'FAHREN' if a.fahren else 'nur Anzeige'}: {g['fahrt']}", (8, 52),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
            if jetzt < g["meldung_bis"]:
                cv2.putText(bild, g["meldung"], (8, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            ab = g["abstand"]
            abst = "  ".join(f"{n[0].upper()} {ab[n]:.0f}" if ab.get(n) is not None else f"{n[0].upper()} -"
                             for n in ("vorn", "hinten", "links", "rechts"))
            cv2.putText(bild, f"cm {abst} | {fps:.0f} Bilder/s", (8, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                        (255, 255, 255), 1)
            cv2.imshow("Roboter", bild)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        g["laeuft"] = False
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
