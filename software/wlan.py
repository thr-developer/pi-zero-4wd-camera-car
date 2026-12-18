# SPDX-License-Identifier: GPL-3.0-only
"""WLAN des Zero: Router-Netz (bekannte WLANs) oder eigener Hotspot, über NetworkManager (nmcli).
Der Zero hat nur einen WLAN-Chip: entweder Router-Netz oder Hotspot, nicht beides.

Modus (zustand/wlan.json):
  router  – nur bekannte WLANs, nie Hotspot (Standard)
  auto    – bekanntes WLAN, wenn eins da ist; sonst nach WARTEN_S Sekunden ohne Verbindung der Hotspot
  hotspot – immer Hotspot
Der Hotspot-Name wird nur in NetworkManager gespeichert. Das Passwort ist fest HOTSPOT_PASSWORT: der Wächter legt
beim Start das Profil an (Name = Hostname) bzw. setzt das Passwort zurück (Nutzer 2026-12-10).

Aufrufe:  python3 wlan.py waechter   (Dienst wlan-auto, als root: setzt den Modus beim Start und im Betrieb um)
"""
import json
import os
import socket
import subprocess
import sys
import time

ORDNER = os.path.dirname(os.path.abspath(__file__))
DATEI = os.path.join(ORDNER, "zustand", "wlan.json")
HOTSPOT = "auto-hotspot"           # Name des Hotspot-Profils in NetworkManager
HOTSPOT_IP = "10.42.0.1"           # Standard-Adresse von NetworkManager im Hotspot (ipv4.method shared)
GERAET = "wlan0"
MODI = ("router", "auto", "hotspot")
WARTEN_S = 300                     # auto: 5 min ohne bekanntes WLAN, dann Hotspot (Nutzer 2026-12-10; vorher 55)
HOTSPOT_PASSWORT = "0123456789!"    # fest (Nutzer 2026-12-14; vorher 12345678), Sicherheit WPA2-PSK (AES/CCMP)


def _nmcli(*args, pruefen=True):
    """nmcli ausführen; als Dienst-Benutzer pi über sudo (NetworkManager erlaubt pi sonst keine Änderungen)."""
    befehl = (["nmcli"] if os.geteuid() == 0 else ["sudo", "-n", "nmcli"]) + list(args)
    r = subprocess.run(befehl, capture_output=True, text=True, timeout=30)
    if pruefen and r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip() or f"nmcli Fehler {r.returncode}")
    return r.stdout


def _felder(zeile):
    """nmcli -t trennt mit ':' und maskiert ':' als '\\:'."""
    teile, akt, i = [], "", 0
    while i < len(zeile):
        if zeile[i] == "\\" and i + 1 < len(zeile):
            akt += zeile[i + 1]
            i += 2
            continue
        if zeile[i] == ":":
            teile.append(akt)
            akt = ""
        else:
            akt += zeile[i]
        i += 1
    return teile + [akt]


def modus_lesen():
    try:
        with open(DATEI, encoding="utf-8") as f:
            m = json.load(f).get("modus", "router")
        return m if m in MODI else "router"
    except (OSError, ValueError):
        return "router"


def modus_speichern(modus):
    if modus not in MODI:
        raise ValueError("unbekannter Modus")
    os.makedirs(os.path.dirname(DATEI), exist_ok=True)
    with open(DATEI + ".neu", "w", encoding="utf-8") as f:
        json.dump({"modus": modus}, f)
    os.replace(DATEI + ".neu", DATEI)


def aktive_verbindung():
    """Name der Verbindung auf wlan0 oder None."""
    for z in _nmcli("-t", "-f", "DEVICE,STATE,CONNECTION", "device").splitlines():
        f = _felder(z)
        if len(f) >= 3 and f[0] == GERAET and f[1] == "connected":
            return f[2]
    return None


def profile():
    """Alle WLAN-Profile: [{name, ssid, hotspot, autoconnect, prioritaet}]."""
    namen = [_felder(z) for z in _nmcli("-t", "-f", "NAME,TYPE", "connection", "show").splitlines()]
    liste = []
    for f in namen:
        if len(f) < 2 or f[1] != "802-11-wireless":
            continue
        d = {}
        for z in _nmcli("-t", "-f", "802-11-wireless.ssid,802-11-wireless.mode,connection.autoconnect,"
                        "connection.autoconnect-priority", "connection", "show", f[0]).splitlines():
            k, _, v = z.partition(":")
            d[k] = v
        liste.append({"name": f[0], "ssid": d.get("802-11-wireless.ssid", ""),
                      "hotspot": d.get("802-11-wireless.mode") == "ap",
                      "autoconnect": d.get("connection.autoconnect") == "yes",
                      "prioritaet": int(d.get("connection.autoconnect-priority") or 0)})
    return liste


def status():
    aktiv = aktive_verbindung()
    alle = profile()
    hs = next((p for p in alle if p["name"] == HOTSPOT), None)
    ips = _nmcli("-g", "IP4.ADDRESS", "device", "show", GERAET, pruefen=False).strip().replace(" | ", ", ")
    return {"modus": modus_lesen(), "verbunden": aktiv, "ist_hotspot": aktiv == HOTSPOT,
            "ip": ips, "hotspot_ssid": hs["ssid"] if hs else None, "hotspot_vorschlag": socket.gethostname(),
            "hotspot_ip": HOTSPOT_IP,
            "netze": [{"name": p["name"], "ssid": p["ssid"], "aktiv": p["name"] == aktiv}
                      for p in alle if not p["hotspot"]]}


def _pruefen(ssid, passwort):
    if not (1 <= len(ssid.encode()) <= 32):
        raise ValueError("Name (SSID) muss 1 bis 32 Zeichen haben")
    if not (8 <= len(passwort) <= 63):
        raise ValueError("Passwort muss 8 bis 63 Zeichen haben")


def hotspot_speichern(ssid, passwort):
    """Hotspot-Profil anlegen oder ändern. Schaltet NICHT um (autoconnect aus)."""
    _pruefen(ssid, passwort)
    if any(p["name"] == HOTSPOT for p in profile()):
        _nmcli("connection", "modify", HOTSPOT, "802-11-wireless.ssid", ssid, "wifi-sec.key-mgmt", "wpa-psk",
               "wifi-sec.proto", "rsn", "wifi-sec.pairwise", "ccmp", "wifi-sec.group", "ccmp", "wifi-sec.wps-method", "disabled", "wifi-sec.pmf", "disable", "wifi-sec.psk", passwort)   # WPA2, WPS aus, PMF aus (WLAN-Chip des Zero 2 W kann PMF als Hotspot nicht)
    else:
        _nmcli("connection", "add", "type", "wifi", "ifname", GERAET, "con-name", HOTSPOT, "autoconnect", "no",
               "ssid", ssid, "802-11-wireless.mode", "ap", "802-11-wireless.band", "bg",
               "ipv4.method", "shared", "ipv6.method", "disabled",
               "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.proto", "rsn", "wifi-sec.pairwise", "ccmp",
               "wifi-sec.group", "ccmp", "wifi-sec.wps-method", "disabled", "wifi-sec.pmf", "disable", "wifi-sec.psk", passwort)


def hotspot_sicherstellen():
    """Hotspot-Profil gibt es immer, Passwort immer HOTSPOT_PASSWORT. Fehlt es: anlegen, Name = Hostname."""
    hs = next((p for p in profile() if p["name"] == HOTSPOT), None)
    hotspot_speichern(hs["ssid"] if hs else socket.gethostname(), HOTSPOT_PASSWORT)


def netz_hinzufuegen(ssid, passwort):
    """Bekanntes WLAN (Router) hinzufügen. Verbindet nicht sofort, wird nur künftig automatisch genutzt."""
    _pruefen(ssid, passwort)
    name = ssid
    if any(p["name"] == name for p in profile()):
        raise ValueError("Ein Netz mit diesem Namen ist schon eingetragen")
    _nmcli("connection", "add", "type", "wifi", "ifname", GERAET, "con-name", name, "autoconnect", "yes",
           "ssid", ssid, "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", passwort)


def hotspot_an():
    _nmcli("connection", "up", HOTSPOT)


def router_an():
    """Hotspot beenden; NetworkManager verbindet mit dem besten bekannten WLAN."""
    if aktive_verbindung() == HOTSPOT:
        _nmcli("connection", "down", HOTSPOT, pruefen=False)
    _nmcli("device", "connect", GERAET, pruefen=False)


def umsetzen(modus):
    """Modus jetzt anwenden. Die Verbindung zum Browser kann dabei abreißen."""
    if modus == "hotspot":
        hotspot_an()
    elif modus == "router":
        router_an()
    elif modus == "auto" and not aktive_verbindung():
        hotspot_an()


def waechter():
    """Dienst wlan-auto (root): beim Start und laufend den gespeicherten Modus umsetzen."""
    hat_hotspot = lambda: any(p["name"] == HOTSPOT for p in profile())    # noqa: E731
    try:
        hotspot_sicherstellen()
    except Exception as fehler:
        print(f"[wlan] Hotspot-Profil: {fehler}", flush=True)
    ohne_seit = time.monotonic()
    erstes = True
    while True:
        try:
            m, aktiv = modus_lesen(), aktive_verbindung()
            if m == "hotspot" and aktiv != HOTSPOT and hat_hotspot() and erstes:
                hotspot_an()                                  # nur beim Start; sonst schaltet die Weboberfläche
            elif m == "auto":
                if aktiv:
                    ohne_seit = time.monotonic()
                elif time.monotonic() - ohne_seit >= WARTEN_S and hat_hotspot():
                    print("[wlan] kein bekanntes WLAN, starte Hotspot", flush=True)
                    hotspot_an()
                    ohne_seit = time.monotonic()
            erstes = False
        except Exception as fehler:                           # Wächter läuft weiter
            print(f"[wlan] {fehler}", flush=True)
        time.sleep(5)


if __name__ == "__main__":
    if sys.argv[1:] == ["waechter"]:
        waechter()
    else:
        print(json.dumps(status(), ensure_ascii=False, indent=1))
