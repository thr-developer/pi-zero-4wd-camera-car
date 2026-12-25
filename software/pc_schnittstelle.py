# SPDX-License-Identifier: GPL-3.0-only
"""Schnittstelle für den PC (Personen verfolgen, 2026-12-16).
Der Pi ist zu schwach für die Bildauswertung. Deshalb holt sich der PC das Kamerabild, wertet es aus und schickt
dem Pi nur Fahr- und Kamerabefehle.

Bild:
  GET  /stream          Seite nur mit dem Livebild (keine Steuerung), Vollbild, schwarzer Hintergrund
  GET  /stream.mjpg     MJPEG-Livestream (z. B. für OpenCV: cv2.VideoCapture("http://<pi>/stream.mjpg"))
  GET  /stream.jpg      ein einzelnes aktuelles Bild

Befehle (JSON per POST an /api/pc/befehl, Antwort = Status):
  {"typ": "fahren", "x": -1..1, "y": -1..1, "tempo": 0..1, "schutz": true}
        x = lenken (−1 links … 1 rechts), y = fahren (−1 zurück … 1 vor). schutz = Protect Car (Standard: an).
        Totmann: kommt 500 ms kein neuer Fahrbefehl, bleiben die Motoren stehen → der PC sendet z. B. alle 100 ms.
  {"typ": "stopp"}                              Motoren sofort aus
  {"typ": "kamera", "x": -1..1, "y": -1..1}     Kamerakopf auf Position (0/0 = Mitte, ±1 = Endlage)
  {"typ": "kamera_winkel", "schwenk": 0..180, "neige": 0..180}   Kamerakopf direkt in Grad (Felder optional)
  {"typ": "kamera_mitte"}                       beide Servos auf die Mitte
  GET  /api/pc/status                           Motoren, Abstände, Servowinkel, aktive Baugruppen

Optional: Schlüssel in config.toml, Abschnitt [pc] schluessel = "…". Ist er gesetzt, muss jeder Befehl den Header
"X-Schluessel: …" mitschicken. Ohne Eintrag ist die API (wie die Steuerseite) im WLAN offen.
"""
import json
import time

from flask import Blueprint, Response, jsonify, request

import funk

pc = Blueprint("pc", __name__)
_ctx = {}        # wird von einrichten() gefüllt: steuerung, kamera, konfig, schluessel


def einrichten(app, steuerung, kamera, konfig, config):
    """In app.py nach dem Anlegen von steuerung/kamera aufrufen."""
    _ctx.update(steuerung=steuerung, kamera=kamera, konfig=konfig,
                schluessel=str(config.get("pc", {}).get("schluessel", "") or ""))
    app.register_blueprint(pc)


def _kamera_an():
    return _ctx["konfig"]["aktiv"]["kamera"]


# ---------------- Bild ----------------
_SEITE = """<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kamera – Livebild</title>
<style>
 html,body{margin:0;height:100%;background:#000;overflow:hidden}
 img{width:100vw;height:100vh;object-fit:contain;display:block}
 #info{position:fixed;inset:0;display:none;align-items:center;justify-content:center;color:#aaa;font:16px sans-serif}
</style></head>
<body>
<img id="bild" alt="">
<div id="info">kein Kamerabild – neuer Versuch …</div>
<script>
 // Bricht der Strom ab (Kamera aus, WLAN-Wackler), alle 2 s neu verbinden.
 const img = document.getElementById("bild"), info = document.getElementById("info");
 function verbinden(){ img.src = "/stream.mjpg?t=" + Date.now(); }
 img.onload = () => { info.style.display = "none"; };
 img.onerror = () => { info.style.display = "flex"; setTimeout(verbinden, 2000); };
 verbinden();
</script>
</body></html>"""


@pc.route("/stream")
def stream_seite():
    return Response(_SEITE, mimetype="text/html")


@pc.route("/stream.mjpg")
def stream_mjpg():
    """MJPEG-Livestream. Nutzt dieselbe Kamera wie die Steuerseite (beide können gleichzeitig zuschauen)."""
    if not _kamera_an():
        return jsonify(fehler="Kamera ist deaktiviert (in /konfig einschalten)"), 409
    funk.bild(request.environ)
    strom = _ctx["kamera"].strom(_kamera_an, "pc-" + request.args.get("t", str(time.monotonic())))
    try:
        erstes = next(strom)
    except StopIteration:
        return jsonify(fehler="kein Kamerabild"), 503
    except Exception as fehler:
        return jsonify(fehler=f"Kamera: {fehler}"), 503

    def alles():
        yield erstes
        yield from strom
    return Response(alles(), mimetype="multipart/x-mixed-replace; boundary=bild",
                    headers={"Cache-Control": "no-store"})


@pc.route("/stream.jpg")
def stream_jpg():
    """Ein einzelnes aktuelles Bild (JPEG)."""
    if not _kamera_an():
        return jsonify(fehler="Kamera ist deaktiviert (in /konfig einschalten)"), 409
    strom = _ctx["kamera"].strom(_kamera_an, "pc-jpg-" + str(time.monotonic()))
    try:
        teil = next(strom)
    except StopIteration:
        return jsonify(fehler="kein Kamerabild"), 503
    except Exception as fehler:
        return jsonify(fehler=f"Kamera: {fehler}"), 503
    finally:
        strom.close()       # Zuschauer wieder abmelden (Kamera geht nach 5 s aus, wenn niemand mehr schaut)
    bild = teil.split(b"\r\n\r\n", 1)[1][:-2]
    return Response(bild, mimetype="image/jpeg", headers={"Cache-Control": "no-store"})


# ---------------- Befehle ----------------
def _erlaubt():
    s = _ctx["schluessel"]
    return not s or request.headers.get("X-Schluessel", "") == s


def _status():
    st = _ctx["steuerung"]
    d = st.status()
    d["servos"] = {n: round(s.winkel) for n, s in st.hw.servos.items()}
    # Einstellungen von /konfig/servos (Anschläge, Nullpunkt, Tempo) – der PC richtet sich danach. Der Pi begrenzt
    # kamera_winkel ohnehin selbst darauf (ServoKanal.setzen), egal was der PC schickt.
    d["servo_einstellungen"] = {n: {"min_grad": s.min_grad, "max_grad": s.max_grad, "mitte_grad": s.mitte_grad,
                                    "max_grad_s": s.max_grad_s} for n, s in st.hw.servos.items()}
    return d


@pc.route("/api/pc/status")
def pc_status():
    if not _erlaubt():
        return jsonify(fehler="falscher Schlüssel"), 403
    return jsonify(_status())


@pc.route("/api/pc/befehl", methods=["POST"])
def pc_befehl():
    if not _erlaubt():
        return jsonify(fehler="falscher Schlüssel"), 403
    b = request.get_json(silent=True)
    if not isinstance(b, dict):
        return jsonify(fehler="JSON-Objekt erwartet"), 400
    st, aktiv = _ctx["steuerung"], _ctx["konfig"]["aktiv"]
    typ = b.get("typ")
    try:
        if typ == "fahren":
            if not aktiv["motoren"]:
                return jsonify(fehler="Motoren sind deaktiviert"), 409
            st.fahren(b.get("x", 0), b.get("y", 0), b.get("tempo", 0.5), bool(b.get("schutz", True)))
        elif typ == "stopp":
            st.stopp()
        elif typ in ("kamera", "kamera_winkel", "kamera_mitte"):
            if not aktiv["servos"]:
                return jsonify(fehler="Servos sind deaktiviert"), 409
            if typ == "kamera":
                st.kamera(b.get("x", 0), b.get("y", 0))
            elif typ == "kamera_mitte":
                st.kamera_halt()
            else:
                with st.lock:
                    for name in ("schwenk", "neige"):
                        if name in b and name in st.hw.servos:
                            st.hw.servos[name].setzen(float(b[name]))
        else:
            return jsonify(fehler=f"unbekannter Befehl {typ!r}"), 400
    except (TypeError, ValueError) as fehler:
        return jsonify(fehler=f"ungültiger Wert: {fehler}"), 400
    return jsonify(_status())
