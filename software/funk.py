# SPDX-License-Identifier: GPL-3.0-only
"""Netzwerkverbindungen fürs Fahren über WLAN einstellen (2026-12-25).
Steuerung und Kamerabild teilen sich einen Funkkanal. Das Bild wird deshalb als „Hintergrund“ markiert, die Steuerung
als „Sprache“ (DSCP → WLAN-Klassen, WMM), und das Bild darf nur wenig Daten im Voraus in die Warteschlange legen.
Tote Verbindungen beendet das System nach wenigen Sekunden, sonst belegen sie minutenlang einen der 8 Threads."""
import socket

STEUERUNG_TOS = 0xC0        # DSCP CS6 → WLAN-Klasse Sprache
BILD_TOS = 0x20             # DSCP CS1 → WLAN-Klasse Hintergrund: Fahrbefehle des Handys kommen eher zum Zug
BILD_PUFFER = 100_000       # Byte, etwa 2 Bilder
STEUERUNG_TOT_MS = 4000     # so lange bestätigt die Gegenseite nichts → Verbindung beenden
BILD_TOT_MS = 8000


def _setzen(environ, tos, tot_ms, puffer=None):
    s = environ.get("gunicorn.socket") or environ.get("werkzeug.socket")
    if s is None:
        return
    optionen = [(socket.IPPROTO_IP, socket.IP_TOS, tos), (socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)]
    if hasattr(socket, "TCP_USER_TIMEOUT"):         # nur Linux (Pi)
        optionen.append((socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT, tot_ms))
    if puffer:
        optionen.append((socket.SOL_SOCKET, socket.SO_SNDBUF, puffer))
    for ebene, name, wert in optionen:
        try:
            s.setsockopt(ebene, name, wert)
        except OSError as fehler:                   # Verbindung geht auch ohne die Einstellung
            print(f"[Funk] Einstellung {name}: {fehler}", flush=True)


def steuerung(environ):
    _setzen(environ, STEUERUNG_TOS, STEUERUNG_TOT_MS)


def bild(environ):
    _setzen(environ, BILD_TOS, BILD_TOT_MS, BILD_PUFFER)
