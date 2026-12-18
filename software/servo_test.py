#!/usr/bin/env python3
"""Servo-Test: dreht einen 180°-Servo ueber Hardware-PWM langsam hin und her (Mitte -> 45° -> 135° -> Mitte, mehrfach).
Aufruf:  python3 servo_test.py [neige|schwenk] [Durchlaeufe]      (Standard: neige, endlos bis Strg+C; Zahl = feste Anzahl)
Vorher den Dienst stoppen (er belegt den PWM-Kanal):   sudo systemctl stop auto
Danach wieder starten:                                  sudo systemctl start auto
neige = GPIO 13 (Pin 33, PWM-Kanal 1), schwenk = GPIO 12 (Pin 32, PWM-Kanal 0)."""
import sys
import time

KANAL = {"schwenk": 0, "neige": 1}
CHIP = "/sys/class/pwm/pwmchip0"
PERIODE_NS = 20_000_000          # 50 Hz
PULS_MIN_US, PULS_MAX_US = 500, 2400   # 0° ... 180° (SG92R)


def schreiben(datei, wert):
    with open(datei, "w") as f:
        f.write(str(wert))


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "neige"
    runden = int(sys.argv[2]) if len(sys.argv) > 2 else 0   # 0 = endlos bis Strg+C
    if name not in KANAL:
        sys.exit("Servo: neige oder schwenk")
    pfad = f"{CHIP}/pwm{KANAL[name]}"
    try:
        import os
        if not os.path.isdir(pfad):
            schreiben(f"{CHIP}/export", KANAL[name])
            time.sleep(0.5)
        schreiben(f"{pfad}/enable", 0)
    except OSError as e:
        sys.exit(f"Hardware-PWM nicht nutzbar ({e}). Overlay pwm-2chan in config.txt? Dienst gestoppt? Mit sudo versuchen.")
    schreiben(f"{pfad}/duty_cycle", 0)
    schreiben(f"{pfad}/period", PERIODE_NS)

    def winkel(grad):
        us = PULS_MIN_US + (PULS_MAX_US - PULS_MIN_US) * grad / 180.0
        schreiben(f"{pfad}/duty_cycle", int(us * 1000))
        print(f"{name}: {grad:5.1f}°  ({us:.0f} µs)", flush=True)

    try:
        winkel(90)
        schreiben(f"{pfad}/enable", 1)
        time.sleep(1.0)
        pos = 90.0
        runde = 0
        print("laeuft, beenden mit Strg+C", flush=True)
        while runden <= 0 or runde < runden:   # Durchlaeufe 0 (Standard) = endlos
            runde += 1
            for ziel in (45, 135):
                schritte = 30
                for i in range(1, schritte + 1):   # langsam fahren, ca. 1,5 s pro Hub
                    winkel(pos + (ziel - pos) * i / schritte)
                    time.sleep(0.05)
                pos = ziel
                time.sleep(0.5)
        winkel(90)
        time.sleep(1.0)
    except KeyboardInterrupt:
        print("\nabgebrochen", flush=True)
    finally:
        schreiben(f"{pfad}/duty_cycle", 0)
        schreiben(f"{pfad}/enable", 0)
        print("fertig, Signal aus")


if __name__ == "__main__":
    main()
