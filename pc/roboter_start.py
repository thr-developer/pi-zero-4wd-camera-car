#!/usr/bin/env python3
"""Startdatei für RoboterSteuerung.exe (17.12.2026).

Ohne Angaben fragt sie beim Start nach Pi-Adresse und ob das Auto fahren soll; mit Angaben (z. B.
RoboterSteuerung.exe --fahren --pi 192.168.1.30) startet sie direkt wie roboter_modi.py.
"""
import sys

import roboter_modi


def main():
    if len(sys.argv) == 1:
        print("=== Roboter-Steuerung (Suchen / Gesten / Folgen) ===")
        pi = input("IP-Adresse vom Pi [192.168.1.30]: ").strip() or "192.168.1.30"
        fahren = input("Soll das Auto wirklich fahren? (j/n) [n]: ").strip().lower().startswith("j")
        sys.argv += ["--pi", pi] + (["--fahren"] if fahren else [])
    try:
        roboter_modi.main()
    except SystemExit as e:
        if e.code not in (None, 0):
            print(e.code if isinstance(e.code, str) else f"Beendet (Code {e.code})")
            input("Enter zum Schließen …")
        raise
    except Exception:
        import traceback
        traceback.print_exc()
        input("Fehler – Enter zum Schließen …")


if __name__ == "__main__":
    main()
