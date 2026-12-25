# Modellauto-Steuerung (Stand 2026-12-08)

Weboberfläche zum Fahren, Kamerabild und Einstellen. Python-Backend (Flask + flask-sock), Frontend HTML + jQuery + Bootstrap (lokal),
Verbindung per WebSocket (`/ws`). Läuft auf dem Pi Zero 2 W (Hostname `pi-3d-car-1`) als Dienst `auto` auf Port 80. Lizenz: GPL-3.0-only (siehe THIRD-PARTY.md).

## Grundregeln
- **Standardmäßig bewegt sich nichts**: Start, Neustart, Überspielen und Aktivieren senden keine Pulse an Motoren und Servos.
- Totmann: Fahrbefehl alle 100 ms; kommt 500 ms keiner oder bricht die Verbindung ab, gehen alle Motoren aus.
- Funk knapp (seit 25.12.): bleibt beim Fahren ein Fahrbefehl länger als 200 ms aus, pausiert das Kamerabild; kam er mehr als 300 ms verspätet, 5 s lang nur etwa 8 Bilder/s. Aussetzer stehen im Protokoll (`journalctl -u auto | grep Funk`) und als Zähler `funk` in `/api/status`.
- Einstellungen laufen nur über `/konfig`. Gespeichert in `zustand/konfig.json` (bleibt beim Überspielen erhalten).

## Überspielen auf den Zero (Windows, PowerShell, im Ordner software)
```
.\ueberspielen.ps1            # Port 80
.\ueberspielen.ps1 -Port 8000
```
Packt alles außer `*_vor_*`, Bildern, `designs/`, `verlauf/`, `zustand/`, kopiert per `scp` nach `zero:/home/pi/auto` (letzter Stand in `~/auto_vorher`), legt venv an, richtet die Dienste `auto` (gunicorn, 1 Worker) und `wlan-auto` ein und startet neu. Braucht SSH-Host `zero` in `~/.ssh/config` und sudo ohne Passwort für `pi`.

## Entwickeln am PC
```
pip install -r requirements.txt
python app.py --port 8080      # ohne GPIO = Simulation
```

## Seiten
| Adresse | Inhalt |
|---|---|
| `/` | Steuerseite, Smartphone quer: Kamerabild im Hintergrund. Kopfzeile (seit 10.12.): Badge „verbunden“, Schalter „Kamera“ (grün = an, rot = aus, schaltet die Baugruppe Kamera), Knopf „Vollbild“ (grün = an, rot = aus, wo der Browser es kann); keine Motorwerte, keine Beschriftungen „Kamera“/„Fahren“, Loslassen des linken Joysticks lässt einen laufenden Schritt mit Bremse fertig laufen, rechter Daumen-Punkt Fahren, linker Daumen-Punkt Kamera (erste 10 % frei, solange gedrückt, ein Schritt nach dem anderen), 4 Abstände ganz am Rand (links/rechts unten auf Höhe von hinten) mit Farbrand je Seite. Doppeltipp → Einstellungen (max. Geschwindigkeit, Schalter „Smooth Drive“: Vollgas lenkt sanft (30 %), kein Einrasten, rechts/links rastet ein, Startfassung seit 9.12.; Schalter „Protect Car“), ganz unten Link zur Konfig |
| `/konfig` | Übersicht, Baugruppen-Schalter (Motoren, Abstandsmesser, Servos, Kamera) |
| `/konfig/motoren` | Motor 1–4 testen (3 s), Rad zuordnen (Blick von hinten), umkehren, Drossel 10–100 % (Start 90 %) |
| `/konfig/servos` | je Servo: Mitte 1500 µs, Ausschlag je Richtung 20–150 µs, Pfeil = 1 Puls (20 ms), danach Puls aus; Schalter „Bremsen“ mit „Antriebspulse bei Bremsen“ 1–5 (Standard: Bremsen an, 2 Pulse) und „Pause vor Bremse“ 0–1000 ms (−/+ je 20), „Richtung umkehren“. Block „Joystick links“: ein Schieberegler = kürzester Abstand zwischen zwei Schritten bei Anschlag (500–4000 ms, Start 1000 ms); erste 10 % frei, direkt danach 4 × so lang, Kurve Abstand = Wert ÷ (0,25 + 0,75·u²); keine Grenze der Schrittzahl. Kein 0-Punkt, keine Grenzen, keine Impulsdauer, kein Wippen (seit 9.12.) |
| `/konfig/kamera` | Bild um 180° drehen. Kamera-Wächter: 2 s kein Bild → Kamera neu öffnen; von Hand: Schalter Kamera aus/ein. Bild-Wächter der Steuerseite: kommt über die Verbindung 5 s kein Bild, verbindet sie neu (/api/kamera/lebt) (seit 9.12.) |
| `/konfig/wlan` | Router-Netz / Hotspot (SSID = Hostname, änderbar), Netze eintragen. Modus „auto“ (gesetzt 10.12.): 5 min kein bekanntes Netz → eigener Hotspot `pi-3d-car-1`, Passwort `12345678`; zurück ins Router-Netz erst nach Neustart oder Umschalten. Umschalten nur mit OK von Thomas |
| `/kamera.mjpg` | MJPEG 640 × 480, 15 Bilder/s (picamera2), nur bei offener Seite |
| `POST /api/kamera/neustart` | Kamera neu öffnen (früher Knopf „Kamera neu“, seit 10.12. ohne Knopf auf der Steuerseite), nur wenn die Baugruppe Kamera an ist |
| `/api/status` | Zustand als JSON |

## Dateien
| Datei | Zweck |
|---|---|
| `config.toml` | Pins (physische Nummer 1–40), Totmann, Drossel, Servos |
| `app.py` | Webserver, Konfig-Seiten, API, WebSocket |
| `steuerung.py` | Fahren (Panzerlenkung: Außenseite |y| + |x|, Innenseite fällt mit dem Winkel; Kipp-Punkt der Innenseite wandert mit dem Tempo von 45° bis 85°, bei 90°/270° auf der Stelle drehen), Motortest, Kamera-Schritte, Totmann |
| `hardware.py` | MotorKanal (L298N), ServoKanal (360°-Dauerlauf, Hardware-PWM über `/sys/class/pwm`, Rückfall Software-PWM), Ultraschall (HC-SR04); ohne Pin oder Baugruppe aus = simuliert |
| `kamera.py` | Kamerastream |
| `wlan.py` | nmcli: Router-Netz, Hotspot (Kanal 1/6/11 je nach Nachbarnetzen, Stromsparen aus), Wächter |
| `funk.py` | Netzwerkverbindungen: Vorrang der Steuerung vor dem Kamerabild, tote Verbindungen nach 4 bzw. 8 s beenden |
| `gpio_pins.py` | Pin → BCM-GPIO |
| `ueberspielen.ps1` | Überspielen auf den Zero |
| `templates/`, `static/` | Oberfläche |

## Pins (Stand am Auto, vollständig in SPEZIFIKATION.md Abschnitt 3a)
Motoren EN/IN1/IN2 (Rad-Zuordnung im Konfig-Programm, Stand 11.12., Blick von hinten): hinten rechts 36/38/40 (L298N 2 A), vorn rechts 37/35/12 (L298N 2 B, umgekehrt), vorn links 15/16/18 (L298N 1 A), hinten links 22/13/11 (L298N 1 B, umgekehrt). Die Radnamen in config.toml sind nur Startwerte.
Pi-Versorgung (11.12.): MP1584EN 5 V → Pin 2, GND → Pin 9. Alternative: Micro-USB PWR IN, dann Pin 2/9 frei; nie beides gleichzeitig.
Servos: Drehen 32 (GPIO 12), Neigen 33 (GPIO 13), Hardware-PWM per `dtoverlay=pwm-2chan,pin=12,func=4,pin2=13,func2=4`.
HC-SR04 Trig/Echo/GND (seit 10.12., je Sensor nebeneinander, nah an der Sensorseite): vorn 8/7/6, links 19/21/20, rechts 24/26/25, hinten 31/29/30; VCC 5 V über Pin 4 (Vorschlag) oder direkt vom MP1584EN. Pin 8 = UART-TX, serielle Konsole aus. Echo nur über Spannungsteiler (5 V → 3,3 V).
Abstands-Anzeige im Kamerabild (seit 10.12.): je Seite ein transparenter Farbrand (Bild oben = vorn, unten = hinten), ab unter 55 cm orange (Stärke 0,15 → 0,35), unter 21 cm rot (0,35 → 0,5). Breite oben/unten 21 %, Seiten 13 % (ANNAHME, anpassbar). Nur Anzeige, das Auto bremst nicht.
Protect Car (seit 10.12., Schalter in den Einstellungen wie Smooth Drive, im Browser gespeichert): Ist der Sensor in Fahrtrichtung unter dem Stoppabstand (siehe unten), sperrt das Auto diese Richtung (vorn → kein Vorwärts, hinten → kein Rückwärts). Lenken, auf der Stelle drehen und Wegfahren bleiben frei. Nur mit eingeschalteten Sensoren; Seitensensoren werden nicht benutzt. Seit 10.12. abends: Median aus 3 Messungen (ca. 0,1 s), das Auto prüft zusätzlich selbst alle 20 ms. Stoppabstand = 8 cm + Annäherung (cm/s, am Sensor gemessen) × 0,3 s (ANNAHME), höchstens 55 cm; einmal gesperrt bleibt gesperrt, bis die Wand 3 cm weiter weg ist als beim Sperren.

## WebSocket `/ws`
Oberfläche → Server: `{"typ":"fahren","x":…,"y":…,"tempo":…}`, `{"typ":"stopp"}`, `{"typ":"kamera","x":…,"y":…}`, `{"typ":"kamera_halt"}`, `{"typ":"kamera_mitte"}`.
Server → Oberfläche alle 0,2 s: `{"typ":"status", …}`.

## Hinweis
Pins-Fenster, Kamera-Kalibrierung in 5 Schritten und „Raum vermessen“ (Stand 05.12., `pins.py`, `einstellungen.py`, `vermessung.py`, `sim_raum.py`) sind in dieser Fassung nicht enthalten. Sie liegen nur in der Cloud-Fassung (5.12.).

## Offen
Passwort ändern, Konfig-Seiten Abstandssensoren, „Init-Konfiguration“, Kamera-Modus „Richtung halten“ (Richtungssensor fehlt).
