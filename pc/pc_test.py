#!/usr/bin/env python3
"""Testet die PC-Schnittstelle des Autos Schritt für Schritt.

Benötigt:  pip install requests
Aufruf:    python pc_test.py                      Status, Bild, Kamerakopf, Fehlerfälle (Auto fährt NICHT)
           python pc_test.py --fahren             zusätzlich kurze Fahrtests (Auto aufbocken!)
           python pc_test.py --pi 192.168.1.30 --schluessel geheim
"""
import argparse
import time

import requests

ergebnisse = []


def pruefen(name, ok, info=""):
    ergebnisse.append((name, ok))
    print(f"[{'OK ' if ok else 'FEHLER'}] {name}" + (f"  – {info}" if info else ""))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pi", default="192.168.1.30")
    p.add_argument("--schluessel", default="")
    p.add_argument("--fahren", action="store_true", help="auch Motoren testen (Räder müssen frei drehen)")
    a = p.parse_args()

    url = f"http://{a.pi}"
    s = requests.Session()
    if a.schluessel:
        s.headers["X-Schluessel"] = a.schluessel

    def befehl(**daten):
        r = s.post(f"{url}/api/pc/befehl", json=daten, timeout=3)
        return r.status_code, r.json()

    # 1. Verbindung und Status
    try:
        r = s.get(f"{url}/api/pc/status", timeout=3)
    except requests.RequestException as fehler:
        raise SystemExit(f"Auto nicht erreichbar unter {url}: {fehler}")
    pruefen("Status abrufen", r.ok, f"HTTP {r.status_code}")
    if not r.ok:
        raise SystemExit(r.text)
    status = r.json()
    aktiv = status.get("aktiv", {})
    print("   aktiv:", aktiv)
    print("   Abstände:", status.get("abstand"))
    print("   Servos:", status.get("servos"))

    # 2. Bild
    pruefen("Seite /stream", s.get(f"{url}/stream", timeout=3).ok)
    if aktiv.get("kamera"):
        t = time.monotonic()
        r = s.get(f"{url}/stream.jpg", timeout=10)
        jpg = r.ok and r.content[:2] == b"\xff\xd8"
        pruefen("Einzelbild /stream.jpg", jpg, f"{len(r.content) // 1024} kB in {time.monotonic() - t:.1f} s")
        if jpg:
            with open("test_bild.jpg", "wb") as f:
                f.write(r.content)
            print("   gespeichert als test_bild.jpg")
        r = s.get(f"{url}/stream.mjpg", stream=True, timeout=10)
        teil = next(r.iter_content(4096), b"")
        r.close()
        pruefen("Livestream /stream.mjpg", r.ok and b"--bild" in teil)
    else:
        print("[--] Kamera ist in /konfig aus, Bildtests übersprungen")

    # 3. Kamerakopf
    if aktiv.get("servos"):
        for name, daten, erwartet in [
            ("Kamera Mitte", {"typ": "kamera_mitte"}, {"schwenk": 90, "neige": 90}),
            ("Kamera Winkel schwenk 60", {"typ": "kamera_winkel", "schwenk": 60}, {"schwenk": 60}),
            ("Kamera Winkel neige 120", {"typ": "kamera_winkel", "neige": 120}, {"neige": 120}),
            ("Kamera Position x=0,5", {"typ": "kamera", "x": 0.5, "y": 0}, None),
            ("Kamera Mitte", {"typ": "kamera_mitte"}, {"schwenk": 90, "neige": 90}),
        ]:
            code, antwort = befehl(**daten)
            servos = antwort.get("servos", {})
            ok = code == 200 and (erwartet is None or all(servos.get(k) == v for k, v in erwartet.items()))
            pruefen(name, ok, f"Servos {servos}")
            time.sleep(1)
    else:
        print("[--] Servos sind in /konfig aus, Kameratests übersprungen")

    # 4. Fehlerfälle (dürfen nichts bewegen)
    code, antwort = befehl(typ="gibtsnicht")
    pruefen("unbekannter Befehl → 400", code == 400, antwort.get("fehler", ""))
    code, antwort = befehl(typ="fahren", x="abc")
    pruefen("ungültiger Wert → 400", code == 400, antwort.get("fehler", ""))
    code, _ = befehl(typ="stopp")
    pruefen("Stopp", code == 200)

    # 5. Fahren (nur mit --fahren)
    if a.fahren:
        if not aktiv.get("motoren"):
            print("[--] Motoren sind in /konfig aus, Fahrtests übersprungen")
        else:
            input("\nACHTUNG: Die Räder drehen gleich. Auto aufbocken und Enter drücken …")
            for name, x, y in [("vorwärts", 0, 1), ("rückwärts", 0, -1), ("links drehen", -1, 0), ("rechts drehen", 1, 0)]:
                ende = time.monotonic() + 1.0
                while time.monotonic() < ende:          # alle 0,1 s wiederholen (Totmann 0,5 s)
                    code, antwort = befehl(typ="fahren", x=x, y=y, tempo=0.3, schutz=False)
                    time.sleep(0.1)
                pruefen(f"Fahren {name}", code == 200, f"Motoren {antwort.get('motoren')}")
                befehl(typ="stopp")
                time.sleep(0.5)
            # Totmann: einmal senden, dann 1 s nichts → Motoren müssen von selbst aus sein
            befehl(typ="fahren", x=0, y=1, tempo=0.3, schutz=False)
            time.sleep(1.0)
            motoren = s.get(f"{url}/api/pc/status", timeout=3).json().get("motoren", {})
            pruefen("Totmann (Motoren nach 1 s aus)", all(v == 0 for v in motoren.values()), f"{motoren}")
            befehl(typ="stopp")

    fehler = [n for n, ok in ergebnisse if not ok]
    print(f"\n{len(ergebnisse) - len(fehler)} von {len(ergebnisse)} Tests OK" + (f", Fehler: {', '.join(fehler)}" if fehler else ""))


if __name__ == "__main__":
    main()
