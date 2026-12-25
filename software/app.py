#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Modellauto-Steuerung: Webserver (Flask) mit WebSocket (flask-sock) für die Steueroberfläche.

Entwickeln:  python3 app.py --port 8080
Auf dem Pi:  gunicorn -w 1 -k gthread --threads 8 -b 0.0.0.0:80 app:app
(genau EIN Worker, weil die Hardware nur einmal angesteuert werden darf)
"""
import argparse
import ipaddress
import json
import os
import socket
import threading
import time
import tomllib

from flask import Flask, Response, jsonify, redirect, render_template, request
from flask_sock import Sock

from hardware import DROSSEL, GRUPPEN, RAEDER, Hardware
from kamera import Kamera
from steuerung import Steuerung
import funk
import wlan
import pc_schnittstelle

BASIS = os.path.dirname(os.path.abspath(__file__))
with open(os.environ.get("AUTO_CONFIG", os.path.join(BASIS, "config.toml")), "rb") as f:
    CONFIG = tomllib.load(f)

app = Flask(__name__)
sock = Sock(app)

# Einstellungen (Konfig-Programm /konfig): aktive Baugruppen und die vier Motoren.
# Jeder Motor hat feste Pins (EN/IN1/IN2 aus config.toml); im Konfig-Programm wird nur gewählt, welches Rad er
# antreibt (oder keins) und ob er umgekehrt dreht. Gespeichert in zustand/konfig.json (bleibt beim Überspielen).
ZUSTAND = os.environ.get("AUTO_ZUSTAND", os.path.join(BASIS, "zustand"))
KONFIG_DATEI = os.path.join(ZUSTAND, "konfig.json")
PIN_FELDER = ("en", "in1", "in2")
# Motor 1–4 = Kanäle der beiden L298N, Pins aus den config.toml-Abschnitten (Startzuordnung = Abschnittsname)
KANAELE = {"motor1": ("vorn_links", "L298N 2 A"), "motor2": ("hinten_links", "L298N 2 B"),
           "motor3": ("vorn_rechts", "L298N 1 A"), "motor4": ("hinten_rechts", "L298N 1 B")}


def _daumen_runden(ms):
    """Joystick-Tempo am Anschlag in Grad pro Sekunde: 5er-Schritte, 10 … 180."""
    v = max(10, min(180, int(round(float(ms)))))
    return int(v / 5 + 0.5) * 5


def _max_tempo_runden(p):
    """Maximale Geschwindigkeit in Prozent: 5er-Schritte, 10 … 100 (wie der Regler auf der Steuerseite)."""
    v = max(10, min(100, int(round(float(p)))))
    return int(v / 5 + 0.5) * 5


SERVO_FELDER = ("schritt_grad", "umkehren", "min_grad", "max_grad", "mitte_grad", "max_grad_s")


def _konfig_laden():
    k = {"aktiv": {g: bool(CONFIG.get("aktiv", {}).get(g, False)) for g in GRUPPEN},
         "kanaele": {}, "servos": {n: {"schritt_grad": 5, "umkehren": False}
                                     for n in CONFIG["servos"]}, "drossel": int(CONFIG.get("drossel", {}).get("prozent", 90)),
         "kamera": {"drehen": False}, "daumen": {"tempo_grad_s": 60}, "max_tempo": 100}
    for kanal, (abschnitt, treiber) in KANAELE.items():
        c = CONFIG["motoren"][abschnitt]
        k["kanaele"][kanal] = {**{p: c[p] for p in PIN_FELDER}, "treiber": treiber,
                               "rad": abschnitt, "umkehren": bool(c.get("umkehren", False))}
    try:
        with open(KONFIG_DATEI, encoding="utf-8") as f:
            gespeichert = json.load(f)
    except (OSError, ValueError):
        return k
    k["aktiv"].update({g: bool(v) for g, v in gespeichert.get("aktiv", {}).items() if g in GRUPPEN})
    for n, z in gespeichert.get("servos", {}).items():
        if n in k["servos"]:
            # alte 360°-Felder (Ausschlag, Bremsen) verwerfen; Anschläge/Nullpunkt/Tempo seit 2026-12-16 auf der Webseite
            k["servos"][n].update({f: z[f] for f in SERVO_FELDER if f in z})
    if "drossel" in gespeichert:
        k["drossel"] = max(10, min(100, int(gespeichert["drossel"])))
    if "max_tempo" in gespeichert:
        k["max_tempo"] = _max_tempo_runden(gespeichert["max_tempo"])
    k["kamera"]["drehen"] = bool(gespeichert.get("kamera", {}).get("drehen", False))
    for f, z in gespeichert.get("daumen", {}).items():
        if f in k["daumen"]:
            k["daumen"][f] = _daumen_runden(z)
    for kanal, z in gespeichert.get("kanaele", {}).items():
        if kanal in k["kanaele"]:
            k["kanaele"][kanal]["rad"] = z.get("rad") if z.get("rad") in RAEDER else None
            k["kanaele"][kanal]["umkehren"] = bool(z.get("umkehren", False))
    # alter Stand (bis 7.12.2026): Pins je Rad → Rad dem Motor mit denselben Pins zuordnen
    for rad, m in gespeichert.get("motoren", {}).items():
        for z in k["kanaele"].values():
            if rad in RAEDER and all(z[p] == m.get(p) for p in PIN_FELDER):
                z["rad"], z["umkehren"] = rad, bool(m.get("umkehren", False))
    return k


_SPEICHER_SPERRE = threading.Lock()


def _konfig_speichern():
    # Sperre: mehrere Anfragen gleichzeitig (z. B. Servo-Halt) dürfen sich die Zwischendatei nicht wegnehmen
    with _SPEICHER_SPERRE:
        os.makedirs(ZUSTAND, exist_ok=True)
        with open(KONFIG_DATEI + ".neu", "w", encoding="utf-8") as f:
            json.dump(KONFIG, f, indent=1)
        os.replace(KONFIG_DATEI + ".neu", KONFIG_DATEI)


KONFIG = _konfig_laden()
DROSSEL["wert"] = KONFIG["drossel"] / 100
steuerung = Steuerung(Hardware({**CONFIG, "motoren": KONFIG["kanaele"],
                                "servos": {n: {**CONFIG["servos"][n], **KONFIG["servos"][n]} for n in CONFIG["servos"]}},
                               KONFIG["aktiv"]),
                      CONFIG["sicherheit"]["totmann_ms"])
steuerung.daumen.update(KONFIG["daumen"])
steuerung.max_tempo = KONFIG["max_tempo"] / 100
STATUS_INTERVALL = 0.2   # s, Statusmeldung an die Oberfläche
kamera = Kamera(drehen=KONFIG["kamera"]["drehen"], bild_abstand=steuerung.bild_abstand)
# PC-Schnittstelle (2026-12-16): Livebild /stream, Befehle /api/pc/befehl – siehe pc_schnittstelle.py
pc_schnittstelle.einrichten(app, steuerung, kamera, KONFIG, CONFIG)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/kamera.mjpg")
def kamera_strom():
    """Kamerabild als MJPEG (für <img>). Nur wenn die Baugruppe Kamera aktiv ist."""
    if not KONFIG["aktiv"]["kamera"]:
        return jsonify(fehler="Kamera ist deaktiviert"), 409
    funk.bild(request.environ)
    strom = kamera.strom(lambda: KONFIG["aktiv"]["kamera"], request.args.get("t", ""))
    try:
        erstes = next(strom)          # Kamera starten, Fehler hier als Antwort statt abgebrochenem Strom
    except StopIteration:
        return jsonify(fehler="kein Kamerabild"), 503
    except Exception as fehler:
        return jsonify(fehler=f"Kamera: {fehler}"), 503

    def alles():
        yield erstes
        yield from strom
    return Response(alles(), mimetype="multipart/x-mixed-replace; boundary=bild",
                    headers={"Cache-Control": "no-store"})


@app.route("/api/kamera/lebt")
def kamera_lebt():
    """Bild-Wächter der Steuerseite (Nutzer 2026-12-09): ging über die Verbindung ?id= in den letzten 5 s ein Bild hinaus?
    Nein (oder Verbindung unbekannt, z. B. nach Neustart des Programms) → die Seite verbindet das Bild neu."""
    return jsonify(lebt=kamera.lebt(request.args.get("id", ""), 5.0))


@app.route("/api/kamera/neustart", methods=["POST"])
def kamera_neustart():
    """Knopf „Kamera neu“ auf der Steuerseite (Nutzer 2026-12-09): Kamera auf dem Zero neu starten, die Seite verbindet
    danach das Bild neu. Nur wenn die Baugruppe Kamera an ist – der Knopf schaltet sie nie ein."""
    if not KONFIG["aktiv"]["kamera"]:
        return jsonify(fehler="Kamera ist aus"), 409
    return jsonify(ok=kamera.neu_starten("Knopf Steuerseite"))


# ---- Konfig-Programm ----
@app.route("/konfig")
def konfig_seite():
    return render_template("konfig.html")


@app.route("/konfig/motoren")
def konfig_motoren():
    return render_template("konfig_motoren.html")


@app.route("/api/konfig")
def konfig_lesen():
    return jsonify(KONFIG)


@app.route("/api/konfig/radtest", methods=["POST"])
def konfig_radtest():
    """Motor dreht 3 s vorwärts (mit seiner Umkehrung), egal welchem Rad er zugeordnet ist."""
    kanal = (request.get_json(silent=True) or {}).get("kanal")
    if kanal not in KANAELE:
        return jsonify(fehler="unbekannter Motor"), 400
    if not KONFIG["aktiv"]["motoren"]:
        return jsonify(fehler="Motoren sind deaktiviert"), 409
    steuerung.radtest(kanal, 3.0)
    return jsonify(ok=True)


@app.route("/api/konfig/stopp", methods=["POST"])
def konfig_stopp():
    steuerung.stopp()
    return jsonify(ok=True)


@app.route("/api/konfig/motor", methods=["POST"])
def konfig_motor():
    """{"kanal": "motor1", "rad": "hinten_rechts" | "" , "umkehren": true}  (beide Felder optional).
    Ist das Rad schon einem anderen Motor zugeordnet, wird dieser auf „nicht zugeordnet“ gesetzt."""
    d = request.get_json(silent=True) or {}
    kanal = d.get("kanal")
    if kanal not in KANAELE:
        return jsonify(fehler="unbekannter Motor"), 400
    k = KONFIG["kanaele"]
    if "rad" in d:
        rad = d["rad"] or None
        if rad is not None and rad not in RAEDER:
            return jsonify(fehler="unbekanntes Rad"), 400
        if rad:
            for andere, z in k.items():
                if andere != kanal and z["rad"] == rad:
                    z["rad"] = None
        k[kanal]["rad"] = rad
    if "umkehren" in d:
        k[kanal]["umkehren"] = bool(d["umkehren"])
    steuerung.zuordnen({n: {"rad": z["rad"], "umkehren": z["umkehren"]} for n, z in k.items()})
    _konfig_speichern()
    return jsonify(KONFIG)


@app.route("/api/konfig/drossel", methods=["POST"])
def konfig_drossel():
    """{"prozent": 10..100}: höchste Motorleistung, gilt für Fahren und Tests (Schutz bei 15 V Versorgung)."""
    try:
        p = max(10, min(100, int((request.get_json(silent=True) or {}).get("prozent"))))
    except (TypeError, ValueError):
        return jsonify(fehler="ungültiger Wert"), 400
    KONFIG["drossel"] = p
    DROSSEL["wert"] = p / 100
    _konfig_speichern()
    return jsonify(KONFIG)


@app.route("/api/konfig/max_tempo", methods=["POST"])
def konfig_max_tempo():
    """{"prozent": 10..100}: Maximale Geschwindigkeit (Steuerseite → Einstellungen). Seit 17.12. auf dem Pi gespeichert
    und für JEDEN Fahrbefehl gültig (Webseite, PC-Programm, API) – vorher nur im Browser."""
    try:
        p = _max_tempo_runden((request.get_json(silent=True) or {}).get("prozent"))
    except (TypeError, ValueError):
        return jsonify(fehler="ungültiger Wert"), 400
    KONFIG["max_tempo"] = p
    steuerung.max_tempo = p / 100
    _konfig_speichern()
    print(f"[Konfig] Maximale Geschwindigkeit {p} %", flush=True)
    return jsonify(max_tempo=p)


@app.route("/konfig/kamera")
def konfig_kamera():
    return render_template("konfig_kamera.html")


@app.route("/api/konfig/kamera", methods=["POST"])
def konfig_kamera_setzen():
    """{"drehen": bool}: Bild um 180° drehen. Wirkt sofort (laufende Kamera startet neu)."""
    d = request.get_json(silent=True) or {}
    if "drehen" in d:
        try:
            kamera.einstellen(bool(d["drehen"]))
        except Exception as fehler:
            return jsonify(fehler=f"Kamera: {fehler}"), 503
        KONFIG["kamera"]["drehen"] = kamera.drehen
        _konfig_speichern()
    return jsonify(KONFIG["kamera"])


@app.route("/konfig/servos")
def konfig_servos():
    return render_template("konfig_servos.html")


def _servos_merken():
    for n, s in steuerung.hw.servos.items():
        KONFIG["servos"][n] = {f: getattr(s, f) for f in SERVO_FELDER}
    _konfig_speichern()


@app.route("/api/konfig/servos")
def konfig_servos_lesen():
    """Einstellungen der Servos für die Kalibrierseite."""
    return jsonify(aktiv=KONFIG["aktiv"]["servos"], servos={n: s.daten() for n, s in steuerung.hw.servos.items()},
                   daumen=steuerung.daumen)


@app.route("/api/konfig/daumen", methods=["POST"])
def konfig_daumen():
    """Linker Joystick: {"feld": "tempo_grad_s", "wert": Grad/s} = Winkeltempo am Anschlag,
    10–180 Grad pro Sekunde; Kurve in Steuerung.kamera()."""
    d = request.get_json(silent=True) or {}
    if d.get("feld") not in steuerung.daumen:
        return jsonify(fehler="unbekanntes Feld"), 400
    try:
        steuerung.daumen[d["feld"]] = _daumen_runden(d.get("wert"))
    except (TypeError, ValueError) as fehler:
        return jsonify(fehler=f"ungültiger Wert: {fehler}"), 400
    KONFIG["daumen"] = dict(steuerung.daumen)
    _konfig_speichern()
    return konfig_servos_lesen()


@app.route("/api/konfig/servo", methods=["POST"])
def konfig_servo():
    """Kalibrierung (180°-Servos). {"servo": "schwenk"|"neige", "aktion": ..., "wert": ...}
    schritt / bewegen (wert -1/1: um schritt_grad Grad weiter) | winkel (wert Grad) | mitte |
    schritt_grad (wert 1–30) | umkehren (wert bool) | halt |
    max_grad_s (wert 0–600, 0 = ungebremst) | min_grad / max_grad / mitte_grad (wert Grad oder "hier") | grenzen_frei"""
    d = request.get_json(silent=True) or {}
    name, aktion, wert = d.get("servo"), d.get("aktion"), d.get("wert")
    if name not in steuerung.hw.servos:
        return jsonify(fehler="unbekannter Servo"), 400
    if not KONFIG["aktiv"]["servos"]:
        return jsonify(fehler="Servos sind deaktiviert. In der Übersicht einschalten."), 409
    s = steuerung.hw.servos[name]
    try:
        if aktion in ("bewegen", "schritt"):
            steuerung.servo_schritt(name, float(wert))
            return konfig_servos_lesen()
        if aktion == "winkel":
            s.setzen(float(wert))
            return konfig_servos_lesen()
        if aktion == "mitte":
            steuerung.servo_mitte(name)
            return konfig_servos_lesen()
        if aktion == "schritt_grad":
            s.schritt_grad = max(s.SCHRITT_MIN, min(s.SCHRITT_MAX, int(wert)))
        elif aktion == "umkehren":
            s.umkehren = bool(wert)
        elif aktion == "max_grad_s":                       # Tempo drosseln, 0 = ungebremst
            s.max_grad_s = max(0, min(s.TEMPO_MAX, int(wert)))
        elif aktion in ("min_grad", "max_grad", "mitte_grad"):   # wert = Grad, oder "hier" = aktueller Winkel
            with steuerung.lock:
                s.grenzen(**{aktion: s.ziel if wert == "hier" else wert})
        elif aktion == "grenzen_frei":                     # Anschläge auf 0–180° zurück (zum Neu-Einstellen)
            with steuerung.lock:
                s.grenzen(min_grad=0, max_grad=180)
        elif aktion == "halt":
            steuerung.servos_aus()
        else:
            return jsonify(fehler="unbekannte Aktion"), 400
    except (TypeError, ValueError) as fehler:
        return jsonify(fehler=f"ungültiger Wert: {fehler}"), 400
    _servos_merken()
    return konfig_servos_lesen()


@app.route("/api/konfig/aktiv", methods=["POST"])
def konfig_aktiv():
    d = request.get_json(silent=True) or {}
    if d.get("gruppe") not in GRUPPEN:
        return jsonify(fehler="unbekannte Gruppe"), 400
    steuerung.aktivieren(d["gruppe"], bool(d.get("an")))
    KONFIG["aktiv"] = steuerung.hw.aktiv()
    print(f"[Konfig] Schalter {d['gruppe']} {'an' if d.get('an') else 'aus'}", flush=True)   # nachvollziehbar (Nutzer 2026-12-09)
    if not KONFIG["aktiv"]["kamera"]:
        kamera.aus()
    _konfig_speichern()
    return jsonify(KONFIG)


# ---- WLAN: Router-Netz oder eigener Hotspot ----
def _ist_ip(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


@app.before_request
def _captive_portal():
    """Im Hotspot leitet der Zero alle Namen auf sich um (dnsmasq). Fremde Namen (z. B. die Prüfadressen von
    Android/iOS/Windows) bekommen eine Weiterleitung zur Steuerseite → das Handy öffnet sie beim Verbinden."""
    host = (request.host or "").lower()
    host = host.rsplit(":", 1)[0] if not host.startswith("[") else host.split("]")[0] + "]"
    eigen = socket.gethostname().lower()
    if not host or _ist_ip(host) or host == "localhost" or host.startswith(eigen) or host.endswith(".local"):
        return None
    return redirect(f"http://{wlan.HOTSPOT_IP}/", 302)


@app.route("/konfig/wlan")
def konfig_wlan():
    return render_template("konfig_wlan.html")


@app.route("/api/wlan")
def wlan_lesen():
    try:
        return jsonify(wlan.status())
    except Exception as fehler:
        return jsonify(fehler=f"WLAN-Status nicht lesbar: {fehler}"), 500


def _ssid_passwort():
    d = request.get_json(silent=True) or {}
    return str(d.get("ssid", "")).strip(), str(d.get("passwort", ""))


@app.route("/api/wlan/hotspot", methods=["POST"])
def wlan_hotspot():
    """Hotspot-Name speichern (nur in NetworkManager). Passwort immer wlan.HOTSPOT_PASSWORT (Thomas 2026-12-11). Schaltet nicht um."""
    try:
        wlan.hotspot_speichern(_ssid_passwort()[0], wlan.HOTSPOT_PASSWORT)
    except (ValueError, RuntimeError) as fehler:
        return jsonify(fehler=str(fehler)), 400
    return wlan_lesen()


@app.route("/api/wlan/netz", methods=["POST"])
def wlan_netz():
    """Bekanntes WLAN (Router) hinzufügen; bleibt auf dem Pi gespeichert, verbindet nicht sofort."""
    try:
        wlan.netz_hinzufuegen(*_ssid_passwort())
    except (ValueError, RuntimeError) as fehler:
        return jsonify(fehler=str(fehler)), 400
    return wlan_lesen()


@app.route("/api/wlan/modus", methods=["POST"])
def wlan_modus():
    """{"modus": "router"|"auto"|"hotspot", "jetzt": bool}. jetzt = sofort umschalten, ohne Neustart.
    Die Antwort kommt vorher; nach 2 s schaltet der Zero um (die Verbindung zum Browser reißt dann ab)."""
    d = request.get_json(silent=True) or {}
    modus = d.get("modus")
    try:
        if modus == "hotspot" and not wlan.status()["hotspot_ssid"]:
            raise ValueError("Erst Hotspot-Namen speichern")
        wlan.modus_speichern(modus)
    except (ValueError, RuntimeError) as fehler:
        return jsonify(fehler=str(fehler)), 400
    if d.get("jetzt"):
        def spaeter():
            time.sleep(2)
            try:
                wlan.umsetzen(modus)
            except Exception as fehler:
                print(f"[wlan] Umschalten: {fehler}", flush=True)
        threading.Thread(target=spaeter, daemon=True).start()
    return jsonify(ok=True, modus=modus, jetzt=bool(d.get("jetzt")))


@app.route("/api/status")
def api_status():
    return jsonify(steuerung.status())


@sock.route("/ws")
def ws(verbindung):
    """Nachrichten als JSON. Von der Oberfläche:
    {"typ":"fahren","x":0,"y":1,"tempo":0.6,"schutz":true} (schutz = Protect Car) | {"typ":"stopp"} |
    {"typ":"kamera","x":0.5,"y":-1} (alle 50 ms solange gedrückt: Schritte) | {"typ":"kamera_halt"}
    Einstellungen nur über das Konfig-Programm (/konfig, /api/konfig/...).
    An die Oberfläche: {"typ":"status", ...} alle 0,2 s.
    ?s=… = Kennung der offenen Seite. Verbindet sie sich nach einem Funkloch neu, gilt nur noch die neue Verbindung:
    verspätete Befehle aus der alten werden verworfen."""
    funk.steuerung(request.environ)
    seite = request.args.get("s") or object()
    _ws_neueste[seite] = verbindung
    gesendet = 0.0
    try:
        while True:
            daten = verbindung.receive(timeout=STATUS_INTERVALL)
            if _ws_neueste.get(seite) is not verbindung:
                break
            if daten:
                _befehl(daten, verbindung)
            jetzt = time.monotonic()
            if jetzt - gesendet >= STATUS_INTERVALL:      # nicht nach jedem Befehl: spart Funkzeit
                gesendet = jetzt
                verbindung.send(json.dumps(steuerung.status()))
    finally:
        if _ws_neueste.get(seite) is verbindung:
            _ws_neueste.pop(seite, None)
        steuerung.verbindung_weg(verbindung)     # fährt das Auto über diese Verbindung: sofort anhalten


_ws_neueste = {}     # Kennung der Seite → ihre neueste Verbindung


def _befehl(daten, verbindung):
    try:
        b = json.loads(daten)
        typ = b.get("typ")
        if typ == "fahren":
            steuerung.fahren(b.get("x", 0), b.get("y", 0), b.get("tempo", 1), bool(b.get("schutz")),
                             quelle=verbindung)
        elif typ == "stopp":
            steuerung.stopp()
        elif typ == "kamera":
            if KONFIG["aktiv"]["servos"]:
                steuerung.kamera(b.get("x", 0), b.get("y", 0))
        elif typ == "kamera_halt":
            steuerung.kamera_halt()
    except (ValueError, TypeError, AttributeError, OSError) as fehler:
        print(f"[WebSocket] ungültiger Befehl {daten!r}: {fehler}", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=CONFIG["server"]["port"])
    a = p.parse_args()
    app.run(host=CONFIG["server"]["host"], port=a.port, threaded=True)
