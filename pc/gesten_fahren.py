#!/usr/bin/env python3
"""Gestensteuerung: das Auto reagiert auf Handbewegungen. Version 1 (16.12.2026).

Start nur Anzeige:  python gesten_fahren.py
Start mit Fahren:   python gesten_fahren.py --fahren     (in /konfig Motoren, Kamera und Ultraschall einschalten)
Ende:               Q im Fenster (Auto hält an)

Gesten (Kamera schaut dich an, Kopf steht auf dem Nullpunkt):
  "Komm her"  Hand bewegt sich zu dir hin (wird im Bild schnell kleiner)  → fährt KOMM_S lang vorwärts zu dir
  "Fahr weg"  Hand bewegt sich zum Auto hin (wird im Bild schnell größer) → fährt WEG_S lang rückwärts
  Kreis       nur Zeigefinger gestreckt, Fingerspitze kreist             → dreht auf der Stelle, solange du kreist
              im Uhrzeigersinn (aus DEINER Sicht) → Auto dreht rechts herum, gegen den Uhrzeigersinn → links herum
  Faust       sofort anhalten
Sicherheit: Protect Car am Pi an (blockiert vor/zurück an Wänden), vorn/hinten zusätzlich Abstand prüfen,
Totmann am Pi (500 ms) – reißt die Verbindung ab, bleibt das Auto stehen.
"""
import argparse
import collections
import math
import threading
import time

import cv2
import numpy as np
import requests

from kamera_folgen import Livebild, VOR_MIN, DREH_LEISTUNG
from hand_test import Handflaeche, Handpunkte, VERBINDUNGEN, gestreckt

# ---------- Erkennung ----------
GROESSE_S = 0.5            # Zeitfenster für "Hand wird kleiner/größer"
GROESSE_FAKTOR = 1.45      # so stark muss sich die Handgröße im Zeitfenster ändern (45 %; 35 % löste zu oft aus)
MAX_VERSCHIEBUNG = 0.15    # Hand darf sich dabei höchstens 15 % der Bildbreite seitlich/hoch/runter bewegen
HAND_RUHE_S = 0.4          # Hand muss so lange schon sichtbar sein (beim Auftauchen springt die Größe)
KREIS_S = 1.5              # Zeitfenster für den Finger-Kreis
KREIS_GRAD = 270.0         # so viel Grad muss die Fingerspitze im Zeitfenster umlaufen
LUECKE_S = 0.4             # so lange darf die Zeigefinger-Erkennung beim Kreisen aussetzen
KREIS_RADIUS = 0.025       # Mindest-Kreisradius (Anteil der Bildbreite) – kleiner ist Zittern
FAUST_S = 0.7              # Faust so lange halten → Stopp
SPERRE_S = 1.0            # nach "Komm her"/"Fahr weg" so lange keine neue Größen-Geste

# ---------- Fahren ----------
KOMM_S = 2.5               # so lange vorwärts
WEG_S = 1.5                # so lange rückwärts
KREIS_NACHLAUF_S = 0.4     # so lange nach dem letzten erkannten Kreisen weiterdrehen
STOPP_VORN_CM = 35.0       # vorn näher → nicht vorwärts
STOPP_HINTEN_CM = 25.0     # hinten näher → nicht rückwärts
FAHR_TAKT_S = 0.1


def handgroesse(p):
    """Größe der Handfläche (Pixel): Handgelenk–Mittelfinger-Ansatz und Zeigefinger- bis Kleinfinger-Ansatz.
    Ändert sich nicht, wenn die Finger gebeugt werden – nur mit dem Abstand zur Kamera."""
    return (np.linalg.norm(p[0] - p[9]) + np.linalg.norm(p[5] - p[17])) / 2


def nur_zeigefinger(p):
    """Zeigefinger gestreckt; Daumen egal, höchstens ein weiterer Finger (beim Kreisen flackert die Erkennung –
    gemessen: 01000, 11000, 01100 wechseln sich ab)."""
    f = gestreckt(p)
    return f["Zeige"] and (f["Mittel"] + f["Ring"] + f["Klein"]) <= 1 and not (f["Mittel"] and f["Ring"])


def kreis_umlauf(punkte):
    """Summe der Winkeländerung (Grad) der Fingerspitze um ihren Mittelpunkt. + = im Bild im Uhrzeigersinn."""
    xy = np.array([(x, y) for _, x, y in punkte])
    mitte = xy.mean(0)
    radius = np.linalg.norm(xy - mitte, axis=1).mean()
    if radius < KREIS_RADIUS:
        return 0.0
    w = np.unwrap(np.arctan2(xy[:, 1] - mitte[1], xy[:, 0] - mitte[0]))
    return math.degrees(w[-1] - w[0])        # Bild-y zeigt nach unten → positiv = im Uhrzeigersinn im Bild


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pi", default="192.168.1.30")
    ap.add_argument("--fahren", action="store_true", help="Auto wirklich fahren lassen")
    ap.add_argument("--debug", action="store_true", help="je Bild Finger/Kreis-Werte ausgeben")
    a = ap.parse_args()
    url = f"http://{a.pi}"
    s = requests.Session()
    try:
        status = s.get(f"{url}/api/pc/status", timeout=3).json()
    except requests.RequestException:
        raise SystemExit(f"Pi unter {url} nicht erreichbar.")
    if a.fahren:
        for g in ("motoren", "ultraschall"):
            if not status.get("aktiv", {}).get(g):
                raise SystemExit(f"Zum Fahren in /konfig '{g}' einschalten.")
    try:
        s.post(f"{url}/api/pc/befehl", json={"typ": "kamera_mitte"}, timeout=2)   # Kamera schaut geradeaus
    except requests.RequestException:
        pass

    # Gemeinsamer Fahrauftrag: (x, y, bis_zeit, Name). Der Fahr-Thread sendet ihn alle 0,1 s (Totmann).
    auftrag = {"x": 0.0, "y": 0.0, "bis": 0.0, "name": "steht", "abstand": {}, "laeuft": True}

    def fahren_takt():
        sf, stand = requests.Session(), True
        while auftrag["laeuft"]:
            time.sleep(FAHR_TAKT_S)
            jetzt, ab = time.monotonic(), auftrag["abstand"]
            x, y = (auftrag["x"], auftrag["y"]) if jetzt < auftrag["bis"] else (0.0, 0.0)
            if y > 0 and (ab.get("vorn") is None or ab["vorn"] < STOPP_VORN_CM):
                y, auftrag["name"] = 0.0, "steht (vorn zu nah)"
            if y < 0 and (ab.get("hinten") is None or ab["hinten"] < STOPP_HINTEN_CM):
                y, auftrag["name"] = 0.0, "steht (hinten zu nah)"
            try:
                if a.fahren and (x or y):
                    r = sf.post(f"{url}/api/pc/befehl", json={"typ": "fahren", "x": round(x, 2), "y": round(y, 2),
                                                             "tempo": 1.0, "schutz": True}, timeout=0.3)
                    stand = False
                else:
                    if not stand and a.fahren:
                        sf.post(f"{url}/api/pc/befehl", json={"typ": "stopp"}, timeout=0.3)
                        stand = True
                    r = sf.get(f"{url}/api/pc/status", timeout=0.3)
                d = r.json()
                if "abstand" in d:
                    auftrag["abstand"] = d["abstand"]
            except requests.RequestException:
                auftrag["abstand"] = {}            # keine Werte → vor/zurück gesperrt

    def befehl(name, x, y, dauer):
        if auftrag["name"] != name or time.monotonic() > auftrag["bis"]:
            print(f"[Geste] {name}", flush=True)
        auftrag.update(x=x, y=y, bis=time.monotonic() + dauer, name=name, letzte=name)

    threading.Thread(target=fahren_takt, daemon=True).start()
    live = Livebild(f"{url}/stream.mjpg")
    palm, hand = Handflaeche(), Handpunkte()
    groessen = collections.deque()          # (Zeit, Handgröße)
    spitze = collections.deque()            # (Zeit, x, y) der Zeigefingerspitze, Anteil der Bildbreite
    sperre_bis, letzte_nr, fps, faust_seit = 0.0, -1, 0.0, None
    letzte_pts, letzte_zeit, hand_seit = None, 0.0, None
    print("Läuft." + ("" if a.fahren else " (nur Anzeige – zum Fahren --fahren)") + " Q im Fenster = Ende.")
    try:
        while True:
            if live.bild is None or live.nr == letzte_nr:
                if cv2.waitKey(5) & 0xFF == ord("q"):
                    break
                continue
            letzte_nr, bild, t0 = live.nr, live.bild.copy(), time.monotonic()
            h, w = bild.shape[:2]

            pts = None
            gefunden = palm.finden(bild)[:1]
            if not gefunden and letzte_pts is not None and t0 - letzte_zeit < 0.4:
                # Handfläche nicht gefunden (Bewegungsunschärfe beim Kreisen) → Ausschnitt aus den letzten
                # Fingerpunkten bilden (so verfolgt MediaPipe die Hand auch)
                fl = letzte_pts[[0, 1, 2, 5, 9, 13, 17]]
                box = np.array([*fl.min(0), *fl.max(0)])
                gefunden = [(box, np.array([letzte_pts[0], letzte_pts[0], letzte_pts[9]]), 1.0)]
            for box, punkte, _ in gefunden:
                pts, _, _ = hand.finden(bild, box, punkte)
            if pts is not None:
                letzte_pts, letzte_zeit = pts, t0
                hand_seit = hand_seit or t0
            elif t0 - letzte_zeit > 0.4:
                hand_seit = None
            if pts is None:
                faust_seit = None
                groessen.clear()
                if spitze and t0 - spitze[-1][0] > LUECKE_S:
                    spitze.clear()
            else:
                for i, j in VERBINDUNGEN:
                    cv2.line(bild, tuple(int(v) for v in pts[i]), tuple(int(v) for v in pts[j]), (0, 255, 0), 2)
                f = gestreckt(pts)
                if a.debug:
                    print(f"[dbg] {t0:.2f} Finger={''.join('1' if v else '0' for v in f.values())} "
                          f"Spitze=({pts[8][0] / w:.3f},{pts[8][1] / w:.3f}) Punkte={len(spitze)} "
                          f"Umlauf={kreis_umlauf(spitze) if len(spitze) >= 6 else 0:.0f}", flush=True)

                # Faust = anhalten – aber nur, wenn sie FAUST_S lang gehalten wird (beim Herwinken krümmen sich die
                # Finger kurz, das darf nicht als Stopp zählen)
                faust_seit = (faust_seit or t0) if sum(f.values()) == 0 else None
                if faust_seit:
                    if t0 - faust_seit >= FAUST_S and auftrag["bis"] > t0:
                        befehl("Faust – Stopp", 0.0, 0.0, 0.0)
                    spitze.clear()

                # Finger-Kreis
                elif nur_zeigefinger(pts):
                    groessen.clear()
                    spitze.append((t0, pts[8][0] / w, pts[8][1] / w))
                    while t0 - spitze[0][0] > KREIS_S:
                        spitze.popleft()
                    for q in spitze:
                        cv2.circle(bild, (int(q[1] * w), int(q[2] * w)), 3, (255, 0, 255), -1)
                    umlauf = kreis_umlauf(spitze) if len(spitze) >= 6 else 0.0
                    # schon am Drehen: in GLEICHER Richtung reicht die Hälfte; Richtungswechsel braucht den vollen Wert
                    gleich = auftrag["name"].startswith("Kreis") and auftrag["bis"] > t0 and \
                        (umlauf < 0) == ("rechts" in auftrag["name"])
                    if abs(umlauf) >= KREIS_GRAD or (gleich and abs(umlauf) >= KREIS_GRAD * 0.5):
                        # im Bild im Uhrzeigersinn = aus deiner Sicht gegen den Uhrzeigersinn (Kamera schaut dich an)
                        x = -DREH_LEISTUNG if umlauf > 0 else DREH_LEISTUNG
                        befehl("Kreis → dreht " + ("rechts" if x > 0 else "links") + " herum", x, 0.0,
                               KREIS_NACHLAUF_S)

                # Komm her / Fahr weg: Handgröße ändert sich schnell
                else:
                    if spitze and t0 - spitze[-1][0] > LUECKE_S:   # kurzes Flackern löscht den Kreis nicht
                        spitze.clear()
                    if spitze:                                   # gerade am Kreisen → keine Größen-Geste
                        groessen.clear()
                    else:
                        mitte = pts[[0, 5, 9, 13, 17]].mean(0) / w
                        groessen.append((t0, handgroesse(pts), mitte[0], mitte[1]))
                    while groessen and t0 - groessen[0][0] > GROESSE_S:
                        groessen.popleft()
                    if len(groessen) >= 4 and t0 > sperre_bis and t0 - hand_seit > HAND_RUHE_S:
                        g = np.array([x[1] for x in groessen])
                        verh, verh_k = g[-1] / max(1.0, g.min()), g[-1] / max(1.0, g.max())
                        # Bedingungen gegen Fehlauslöser:
                        #  - Hand bleibt ungefähr an der Stelle (seitliches Wischen ändert durch Drehen auch die Größe)
                        #  - Größe ändert sich gleichmäßig in eine Richtung (nicht ein einzelner Messausreißer)
                        weg = max(np.ptp([x[2] for x in groessen]), np.ptp([x[3] for x in groessen]))
                        d = np.diff(g)
                        gleichmaessig = max((d > 0).mean(), (d < 0).mean()) >= 0.7
                        if weg > MAX_VERSCHIEBUNG or not gleichmaessig:
                            pass
                        elif verh >= GROESSE_FAKTOR:
                            befehl("Fahr weg", 0.0, -VOR_MIN, WEG_S)
                            sperre_bis = t0 + SPERRE_S
                            groessen.clear()
                        elif verh_k <= 1 / GROESSE_FAKTOR:
                            befehl("Komm her", 0.0, VOR_MIN, KOMM_S)
                            sperre_bis = t0 + SPERRE_S
                            groessen.clear()

            # ---- Anzeige ----
            fps = 0.8 * fps + 0.2 / max(1e-3, time.monotonic() - t0)
            aktiv = auftrag["name"] if auftrag["bis"] > t0 else "steht"
            ab = auftrag["abstand"]
            cv2.putText(bild, f"{'FAHREN' if a.fahren else 'nur Anzeige'}: {aktiv}", (8, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            cv2.putText(bild, f"letzte Geste: {auftrag.get('letzte', '-')}", (8, 56),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            for i, t in enumerate(("Hand zu dir = komm her", "Hand zum Auto = fahr weg",
                                   "Zeigefinger kreisen = drehen", "Faust halten = Stopp")):
                cv2.putText(bild, t, (w - 260, 22 + 20 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)
            cv2.putText(bild, f"vorn {ab.get('vorn', '-')}  hinten {ab.get('hinten', '-')}  | {fps:.0f} Bilder/s",
                        (8, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.imshow("Gestensteuerung", bild)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        auftrag["laeuft"] = False
        live.laeuft = False
        time.sleep(0.15)
        try:
            s.post(f"{url}/api/pc/befehl", json={"typ": "stopp"}, timeout=1)
        except requests.RequestException:
            pass
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
