#!/usr/bin/env python3
"""Roboter-App für den PC: Automatik (Suchen / Gesten / Folgen) oder Manuell (selbst steuern). Version 1 (17.12.2026).

Alles läuft über die PC-API des Pi (/api/pc/status, /api/pc/befehl, /stream.mjpg).
  Automatik  startet roboter_modi.py (eigenes Fenster mit Kamerabild, Q = Ende) als zweiten Prozess
  Manuell    Livebild + Fahren mit W/A/S/D oder Pfeiltasten, Kamerakopf mit I/J/K/L, Leertaste = Stopp

Start:  python roboter_app.py         (als Programm: RoboterApp.exe, Installer mit Inno Setup)
"""
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

import cv2
import requests
from PIL import Image, ImageTk

APP_NAME = "Roboter-Steuerung"
VERSION = "1.0"
FAHR_TAKT_S = 0.1          # Fahrbefehl alle 0,1 s (Totmann am Pi: 0,5 s)
KOPF_SCHRITT_GRAD = 3.0    # je Takt beim Halten von I/J/K/L
EINSTELLUNGEN = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "RoboterSteuerung", "app.txt")


def ip_laden():
    try:
        with open(EINSTELLUNGEN, encoding="utf-8") as f:
            return f.read().strip() or "192.168.1.30"
    except OSError:
        return "192.168.1.30"


def ip_speichern(ip):
    try:
        os.makedirs(os.path.dirname(EINSTELLUNGEN), exist_ok=True)
        with open(EINSTELLUNGEN, "w", encoding="utf-8") as f:
            f.write(ip)
    except OSError:
        pass


# =====================================================================
class Startfenster:
    def __init__(self, root):
        self.root = root
        root.title(f"{APP_NAME} {VERSION}")
        root.resizable(False, False)
        f = ttk.Frame(root, padding=16)
        f.pack()
        ttk.Label(f, text=APP_NAME, font=("Segoe UI", 16, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 10))
        ttk.Label(f, text="IP-Adresse vom Pi:").grid(row=1, column=0, sticky="w")
        self.ip = tk.StringVar(value=ip_laden())
        ttk.Entry(f, textvariable=self.ip, width=18).grid(row=1, column=1, sticky="w")
        self.info = tk.StringVar(value="")
        ttk.Label(f, textvariable=self.info, foreground="#555").grid(row=2, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Button(f, text="Verbindung prüfen", command=self.pruefen).grid(row=3, column=0, columnspan=2, sticky="ew")

        ttk.Separator(f).grid(row=4, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Label(f, text="Automatik", font=("Segoe UI", 12, "bold")).grid(row=5, column=0, columnspan=2, sticky="w")
        ttk.Label(f, text="Sucht Personen, reagiert auf Gesten, folgt dir.\n"
                          "Gesten: Hand hoch = Stopp, Daumen hoch/runter = Folgen an/aus,\n"
                          "Zeigefinger kreisen = 5 Umdrehungen. Ende: Q im Kamerafenster.",
                  foreground="#444").grid(row=6, column=0, columnspan=2, sticky="w")
        self.fahren = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="Auto darf fahren", variable=self.fahren).grid(row=7, column=0, sticky="w")
        self.auto_knopf = ttk.Button(f, text="Automatik starten", command=self.automatik)
        self.auto_knopf.grid(row=7, column=1, sticky="ew")

        ttk.Separator(f).grid(row=8, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Label(f, text="Manuell", font=("Segoe UI", 12, "bold")).grid(row=9, column=0, columnspan=2, sticky="w")
        ttk.Label(f, text="Selbst fahren mit W/A/S/D, Kamera mit I/J/K/L,\nLeertaste = Stopp.",
                  foreground="#444").grid(row=10, column=0, columnspan=2, sticky="w")
        ttk.Button(f, text="Manuell steuern", command=self.manuell).grid(row=11, column=0, columnspan=2, sticky="ew")
        self.prozess = None
        root.protocol("WM_DELETE_WINDOW", self.schliessen)
        root.after(200, self.pruefen)

    def url(self):
        return f"http://{self.ip.get().strip()}"

    def pruefen(self):
        try:
            s = requests.get(f"{self.url()}/api/pc/status", timeout=3).json()
            aktiv = s.get("aktiv", {})
            fehlt = [n for n in ("kamera", "servos", "motoren", "ultraschall") if not aktiv.get(n)]
            try:
                bild = requests.get(f"{self.url()}/stream.jpg", timeout=4).status_code == 200
            except requests.RequestException:
                bild = False
            text = "Verbunden. " + ("Kamerabild ok." if bild else "KEIN Kamerabild (Kamera am Pi prüfen).")
            if fehlt:
                text += f"\nIn /konfig ausgeschaltet: {', '.join(fehlt)}"
            self.info.set(text)
            ip_speichern(self.ip.get().strip())
            return True
        except requests.RequestException:
            self.info.set("Pi nicht erreichbar – IP und WLAN prüfen.")
            return False

    def automatik(self):
        if self.prozess and self.prozess.poll() is None:
            self.prozess.terminate()
            self.stopp()
            return
        if not self.pruefen():
            return
        args = ["--automatik", "--pi", self.ip.get().strip()] + (["--fahren"] if self.fahren.get() else [])
        befehl = [sys.executable] + args if getattr(sys, "frozen", False) else [sys.executable, os.path.abspath(__file__)] + args
        self.prozess = subprocess.Popen(befehl, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        self.auto_knopf.config(text="Automatik beenden")
        self.root.after(500, self.automatik_beobachten)

    def automatik_beobachten(self):
        if self.prozess and self.prozess.poll() is None:
            self.root.after(500, self.automatik_beobachten)
        else:
            self.auto_knopf.config(text="Automatik starten")

    def manuell(self):
        if not self.pruefen():
            return
        if self.prozess and self.prozess.poll() is None:
            messagebox.showinfo(APP_NAME, "Erst die Automatik beenden.")
            return
        Manuell(self.root, self.url())

    def stopp(self):
        try:
            requests.post(f"{self.url()}/api/pc/befehl", json={"typ": "stopp"}, timeout=1)
        except requests.RequestException:
            pass

    def schliessen(self):
        if self.prozess and self.prozess.poll() is None:
            self.prozess.terminate()
        self.stopp()
        self.root.destroy()


# =====================================================================
class Manuell:
    """Selbst steuern. Tasten halten = fahren; der Fahr-Thread schickt alle 0,1 s den aktuellen Befehl (Totmann).
    Fenster verlieren den Fokus → alle Tasten gelten als losgelassen → Auto hält an."""
    FAHRTASTEN = {"w": (0, 1), "up": (0, 1), "s": (0, -1), "down": (0, -1),
                  "a": (-1, 0), "left": (-1, 0), "d": (1, 0), "right": (1, 0)}
    KOPFTASTEN = {"j": (-1, 0), "l": (1, 0), "i": (0, 1), "k": (0, -1)}

    def __init__(self, eltern, url):
        self.url, self.laeuft = url, True
        self.w = tk.Toplevel(eltern)
        self.w.title(f"{APP_NAME} – Manuell")
        self.w.configure(bg="#111")
        self.gedrueckt = set()
        self.status = {}
        self.sitzung = requests.Session()

        self.bild_label = tk.Label(self.w, bg="#000", width=640, height=480)
        self.bild_label.grid(row=0, column=0, rowspan=2, padx=6, pady=6)
        rechts = ttk.Frame(self.w, padding=8)
        rechts.grid(row=0, column=1, sticky="n")

        # Tempo-Regler geht nur bis zur "Maximalen Geschwindigkeit" der Steuerseite (seit 17.12. auf dem Pi
        # gespeichert, kommt mit dem Status). Der Pi kürzt ein höheres Tempo ohnehin selbst.
        self.tempo_text = tk.StringVar(value="Tempo")
        ttk.Label(rechts, textvariable=self.tempo_text).grid(row=0, column=0, sticky="w")
        self.tempo = tk.DoubleVar(value=1.0)
        self.tempo_max = 1.0
        self.tempo_regler = ttk.Scale(rechts, from_=0.1, to=1.0, variable=self.tempo, length=160)
        self.tempo_regler.grid(row=1, column=0, sticky="ew")
        self.schutz = tk.BooleanVar(value=True)
        ttk.Checkbutton(rechts, text="Protect Car (Wände)", variable=self.schutz).grid(row=2, column=0, sticky="w")

        knoepfe = ttk.Frame(rechts)
        knoepfe.grid(row=3, column=0, pady=10)
        for (t, r, c, taste) in (("▲", 0, 1, "w"), ("◀", 1, 0, "a"), ("■", 1, 1, None), ("▶", 1, 2, "d"), ("▼", 2, 1, "s")):
            b = ttk.Button(knoepfe, text=t, width=4)
            b.grid(row=r, column=c, padx=2, pady=2)
            if taste:
                b.bind("<ButtonPress-1>", lambda e, k=taste: self.gedrueckt.add(k))
                b.bind("<ButtonRelease-1>", lambda e, k=taste: self.gedrueckt.discard(k))
            else:
                b.config(command=self.stopp)

        ttk.Label(rechts, text="Kamera").grid(row=4, column=0, sticky="w")
        kk = ttk.Frame(rechts)
        kk.grid(row=5, column=0, pady=4)
        for (t, r, c, taste) in (("↑", 0, 1, "i"), ("←", 1, 0, "j"), ("Mitte", 1, 1, None), ("→", 1, 2, "l"), ("↓", 2, 1, "k")):
            b = ttk.Button(kk, text=t, width=5)
            b.grid(row=r, column=c, padx=2, pady=2)
            if taste:
                b.bind("<ButtonPress-1>", lambda e, k=taste: self.gedrueckt.add(k))
                b.bind("<ButtonRelease-1>", lambda e, k=taste: self.gedrueckt.discard(k))
            else:
                b.config(command=lambda: self.befehl({"typ": "kamera_mitte"}))

        self.anzeige = tk.StringVar(value="…")
        ttk.Label(rechts, textvariable=self.anzeige, font=("Consolas", 10), justify="left").grid(row=6, column=0,
                                                                                                 sticky="w", pady=8)
        ttk.Label(rechts, text="W/A/S/D oder Pfeile = fahren\nI/J/K/L = Kamera\nLeertaste = Stopp",
                  foreground="#555").grid(row=7, column=0, sticky="w")

        self.w.bind("<KeyPress>", self.taste_runter)
        self.w.bind("<KeyRelease>", self.taste_hoch)
        self.w.bind("<FocusOut>", lambda e: self.gedrueckt.clear())
        self.w.protocol("WM_DELETE_WINDOW", self.schliessen)
        self.w.focus_force()

        self.bild = None
        threading.Thread(target=self.video, daemon=True).start()
        threading.Thread(target=self.fahren_takt, daemon=True).start()
        self.anzeigen()

    def befehl(self, daten, timeout=0.3):
        try:
            r = self.sitzung.post(f"{self.url}/api/pc/befehl", json=daten, timeout=timeout)
            if r.ok:
                self.status = r.json()
        except requests.RequestException:
            pass

    def taste_runter(self, e):
        k = e.keysym.lower()
        if k == "space":
            self.gedrueckt.clear()
            self.stopp()
        else:
            self.gedrueckt.add(k)

    def taste_hoch(self, e):
        self.gedrueckt.discard(e.keysym.lower())

    def stopp(self):
        self.befehl({"typ": "stopp"})

    def fahren_takt(self):
        stand = True
        while self.laeuft:
            time.sleep(FAHR_TAKT_S)
            x = sum(v[0] for k, v in self.FAHRTASTEN.items() if k in self.gedrueckt)
            y = sum(v[1] for k, v in self.FAHRTASTEN.items() if k in self.gedrueckt)
            x, y = max(-1, min(1, x)), max(-1, min(1, y))
            if x or y:
                self.befehl({"typ": "fahren", "x": x, "y": y, "tempo": round(self.tempo.get(), 2),
                             "schutz": bool(self.schutz.get())})
                stand = False
            else:
                if not stand:
                    self.stopp()
                    stand = True
                kx = sum(v[0] for k, v in self.KOPFTASTEN.items() if k in self.gedrueckt)
                ky = sum(v[1] for k, v in self.KOPFTASTEN.items() if k in self.gedrueckt)
                if kx or ky:
                    self.kopf(kx, ky)
                else:
                    try:
                        self.status = self.sitzung.get(f"{self.url}/api/pc/status", timeout=0.5).json()
                    except requests.RequestException:
                        self.status = {}
            # Kopf auch während der Fahrt bewegen
            if x or y:
                kx = sum(v[0] for k, v in self.KOPFTASTEN.items() if k in self.gedrueckt)
                ky = sum(v[1] for k, v in self.KOPFTASTEN.items() if k in self.gedrueckt)
                if kx or ky:
                    self.kopf(kx, ky)

    def kopf(self, kx, ky):
        """Kamerakopf schrittweise; Richtung "rechts/oben" wird mit der Kalibrierung aus kalibrierung.json
        (vom Automatik-Modus gemessen) passend gemacht, sonst Annahme Schwenken −1, Neigen +1."""
        servos = self.status.get("servos", {})
        if not servos:
            return
        richtung = kalibrierung()
        # wie in kamera_folgen: nach rechts schauen = Winkel + richtung[0]; nach oben = Winkel + richtung[1]
        schwenk = servos.get("schwenk", 90) + kx * KOPF_SCHRITT_GRAD * richtung[0]
        neige = servos.get("neige", 90) + ky * KOPF_SCHRITT_GRAD * richtung[1]
        self.befehl({"typ": "kamera_winkel", "schwenk": round(schwenk, 1), "neige": round(neige, 1)})

    def video(self):
        while self.laeuft:
            cap = cv2.VideoCapture(f"{self.url}/stream.mjpg")
            while self.laeuft and cap.isOpened():
                ok, b = cap.read()
                if not ok:
                    break
                self.bild = b
            cap.release()
            self.bild = None
            time.sleep(1)

    def anzeigen(self):
        if not self.laeuft:
            return
        if self.bild is not None:
            b = cv2.cvtColor(cv2.resize(self.bild, (640, 480)), cv2.COLOR_BGR2RGB)
            foto = ImageTk.PhotoImage(Image.fromarray(b))
            self.bild_label.configure(image=foto, text="")
            self.bild_label.image = foto
        else:
            self.bild_label.configure(image="", text="kein Kamerabild", fg="#bbb", font=("Segoe UI", 14))
        mt = self.status.get("max_tempo")
        if isinstance(mt, (int, float)) and 0.1 <= mt <= 1.0 and abs(mt - self.tempo_max) > 1e-3:
            voll = self.tempo.get() >= self.tempo_max - 1e-3      # stand auf Anschlag → bleibt auf Anschlag
            self.tempo_max = float(mt)
            self.tempo_regler.configure(to=self.tempo_max)
            if voll or self.tempo.get() > self.tempo_max:
                self.tempo.set(self.tempo_max)
        self.tempo_text.set(f"Tempo {self.tempo.get() * 100:.0f} %  (max. {self.tempo_max * 100:.0f} %)")
        ab = self.status.get("abstand", {}) or {}
        sv = self.status.get("servos", {}) or {}
        zeile = lambda n: f"{n:7s} {ab[n]:5.0f} cm" if ab.get(n) is not None else f"{n:7s}     -"
        self.anzeige.set("\n".join(zeile(n) for n in ("vorn", "hinten", "links", "rechts"))
                         + f"\nKopf    {sv.get('schwenk', '-')}° / {sv.get('neige', '-')}°")
        self.w.after(50, self.anzeigen)

    def schliessen(self):
        self.laeuft = False
        self.gedrueckt.clear()
        self.stopp()
        self.w.destroy()


def kalibrierung():
    """Kopfrichtung, die der Automatik-Modus gemessen hat (kalibrierung.json neben kamera_folgen.py)."""
    import json
    try:
        import kamera_folgen
        with open(os.path.join(os.path.dirname(os.path.abspath(kamera_folgen.__file__)), "kalibrierung.json"),
                  encoding="utf-8") as f:
            return tuple(json.load(f)["richtung"])
    except Exception:
        return (-1, 1)


# =====================================================================
def main():
    if "--automatik" in sys.argv:
        sys.argv.remove("--automatik")
        import roboter_modi
        try:
            roboter_modi.main()
        except SystemExit as e:
            if e.code not in (None, 0):
                print(e.code)
                input("Enter zum Schließen …")
        except Exception:
            import traceback
            traceback.print_exc()
            input("Fehler – Enter zum Schließen …")
        return
    # Die exe ist eine Konsolen-App (für die Ausgaben der Automatik). Im Hauptfenster das Konsolenfenster verstecken.
    if getattr(sys, "frozen", False) and os.name == "nt":
        import ctypes
        fenster = ctypes.windll.kernel32.GetConsoleWindow()
        if fenster:
            ctypes.windll.user32.ShowWindow(fenster, 0)
    root = tk.Tk()
    try:
        root.iconbitmap(os.path.join(os.path.dirname(os.path.abspath(__file__)), "roboter.ico"))
    except tk.TclError:
        pass
    Startfenster(root)
    root.mainloop()


if __name__ == "__main__":
    main()
