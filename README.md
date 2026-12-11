# Pi 3D Car

3D-printed 4WD model car with a Raspberry Pi Zero 2 W, a 160° pan/tilt camera and four ultrasonic sensors, driven from the phone browser.

*Deutsche Kurzfassung: [weiter unten](#deutsch-kurzfassung). Build guide, parts list and print notes are in German.*

| The built car | OpenSCAD model |
|---|---|
| <img src="docs/pi_3d_car_foto.jpg" alt="Pi 3D Car, built" width="420"> | <img src="docs/pi_3d_car_rendering.png" alt="Pi 3D Car, rendering" width="420"> |

## Features

- 4 TT gear motors, each driven individually by 2 × L298N, tank steering, turn on the spot
- Camera Joy-IT RB-Camera-WW (OV5647, 160°) on a pan/tilt head with two continuous-rotation servos (DIYmall SG92R 360°), live MJPEG view in the browser
- 4 × HC-SR04 front, rear, left, right; coloured edge in the camera view as a wall gets closer (orange below 55 cm, red below 21 cm)
- **Protect Car**: blocks the driving direction before a wall, stopping distance grows with the approach speed (8 cm + speed × 0.3 s, max. 55 cm)
- Runs in the browser (phone in landscape): right thumb drives, left thumb moves the camera, double tap opens the settings; no app needed
- Own Wi-Fi hotspot after 5 minutes without a known network
- Powered by one USB-C power bank: PD trigger 15 V for the motors, buck converter MP1584EN 5 V for Pi, servos and sensors
- Nothing moves on start-up, restart or update: motors and servos only run on a command from the web page; dead-man timeout 500 ms
- Strut-frame chassis designed in OpenSCAD, printed in PETG and PLA on a Prusa MK3S (0.25 mm nozzle), mostly without supports

## Screenshots

Drive page on the phone (landscape) with the live image of the car camera: left thumb = camera, right thumb = drive, distances of the HC-SR04 at the edges.

![Drive page on the phone, wall ahead at 33 cm](docs/steuerseite_wand.jpg)

*On the phone: wall ahead at 33 cm, the front distance turns orange and the top edge of the image is tinted.*

![Drive page with live camera image](docs/steuerseite.jpg)

| Camera image (160°, 640 × 480) | Operation (build guide p. 18) |
|---|---|
| <img src="docs/kamera_bild.jpg" alt="Camera image" width="420"> | <img src="docs/plaene/bedienung.jpg" alt="Operation" width="300"> |

## Repository

| Path | Content | Licence |
|---|---|---|
| `hardware/stl/` | released STL files, newest version of every part | CC BY-SA 4.0 |
| `hardware/scad/` | OpenSCAD sources; `entwurf_v3c_rund.scad` = base, deck and motor covers (`part="base"` / `"deck"` / `"motordeckel"`), `stangen_entwurf/` = hood, camera head, servo holder, power bank tray | CC BY-SA 4.0 |
| `hardware/druck/` | PrusaSlicer profile (0.25 nozzle, PETG/PLA), print notes `DRUCKHINWEISE.md` | CC BY-SA 4.0 |
| `hardware/teileliste.md` | printed parts with description | CC BY-SA 4.0 |
| `docs/bauanleitung.pdf` | build guide, 22 pages (German) | CC BY-SA 4.0 |
| `docs/pinbelegung_komplett.svg/.png` | complete wiring: all 40 pins, power chain, every part in its own colour | CC BY-SA 4.0 |
| `software/` | Python web control (Flask, flask-sock, gunicorn), runs on the Pi | GPL-3.0-only |

## Electronics

| Qty | Part | Note |
|---|---|---|
| 1 | Raspberry Pi Zero 2 W | 65 × 30 mm, holes 58 × 23, M2.5 |
| 1 | Joy-IT RB-Camera-WW (OV5647, 160°) | CSI ribbon cable |
| 2 | DIYmall SG92R 360° continuous-rotation servo | pan and tilt, 1.5 ms = stop, no position feedback |
| 4 | TT gear motor, yellow, double shaft | wheels Ø65 |
| 2 | L298N motor driver module (red standard board) | holes 37 × 37, M3 |
| 4 | HC-SR04 ultrasonic sensor | mounted upside down, pins on top |
| 4 | voltage divider 1 kΩ / 2 kΩ | HC-SR04 echo 5 V → 3.3 V |
| 1 | USB-C PD trigger with DIP switch, set to **15 V** | board 30 × 11 mm |
| 1 | buck converter MP1584EN, set to 5.1 V before connecting | 22 × 17 mm |
| 1 | USB-C power bank with PD (built with Inui 20000, 115 × 70 × 25 mm, 45–48 W) | tray takes up to 170 × 82 × 32 mm |

## Printed parts

| No | Part | Qty | Material | STL |
|---|---|---|---|---|
| 01 | Base frame | 1 | PETG | `unterbau_v3c_2026-11-27.stl` |
| 02 | Power bank tray | 1 | PETG | `powerbank_lade_2026-12-03.stl` |
| 03 | Top deck | 1 | PETG | `oberdeck_2026-12-03.stl` |
| 04 | Hood (print upside down) | 1 | PLA | `haube_2026-12-07.stl` |
| 05 | Motor cover | 2 | PLA | `motordeckel_2026-12-03.stl` |
| 06 | Motor cover, mirrored | 2 | PLA | `motordeckel_gespiegelt_2026-12-03.stl` |
| 07 | Servo holder (stands on the Pi) | 1 | PETG | `servo_halter_auto_2026-12-03.stl` |
| 08 | Cover plate with slide ring | 1 | PLA | `abdeckplatte_gleitring_2026-12-03.stl` |
| 09 | Turntable with cover disc | 1 | PETG | `drehteller_deckscheibe_2026-12-03.stl` |
| 10 | Camera tilt cradle | 1 | PLA | `kamerawippe_1koerper_2026-11-30.stl` |
| 11 | Camera housing | 1 | PLA | `kamera_gehaeuse_2026-11-30.stl` |
| 12 | HC-SR04 holder | 4 | PETG | `ultraschall_halter_2026-12-11_sockel_plus3.stl` |

Printer: Prusa MK3S, 0.25 mm nozzle, 4 perimeters, line width 0.27 mm. PETG 250 °C / bed 90 °C, organic supports from the bed only, brim 5 mm on the base frame. Warm parts near the Pi and L298N in PETG. Details: `hardware/druck/DRUCKHINWEISE.md`, profile `hardware/druck/prusaslicer_0.25_petg_pla_2026-12-07.ini`.

### Screws

| Qty | Screw | Where |
|---|---|---|
| 4 | M3 × 40 | corners: hood + deck + base frame |
| 2 | M3 × 10 | middle posts of the deck |
| 8 | M3 × 5 | L298N on the deck |
| 4 | M2.5 × 16 | servo holder legs through the Pi into the deck |
| 4 | M2 × 12 | camera housing on the tilt cradle |
| 1 + 2 nuts | M3 × 14 | tilt axis of the camera cradle (nuts locked against each other) |

Motor covers need no screws: the deck clamps them, two printed pins centre each cover.

## Drawings

Pages from the build guide (German). Click an image for full size.

| Printed parts 01–03 | Printed parts 04–06 |
|---|---|
| <img src="docs/plaene/druckteile_1.jpg" alt="Printed parts 1" width="400"> | <img src="docs/plaene/druckteile_2.jpg" alt="Printed parts 2" width="400"> |
| **Printed parts 07–09** | **Printed parts 10–12** |
| <img src="docs/plaene/druckteile_3.jpg" alt="Printed parts 3" width="400"> | <img src="docs/plaene/druckteile_4.jpg" alt="Printed parts 4" width="400"> |
| **Modules (bought parts)** | **Screws and small parts** |
| <img src="docs/plaene/kaufteile.jpg" alt="Bought parts" width="400"> | <img src="docs/plaene/schrauben.jpg" alt="Screws" width="400"> |
| **Wiring (positions)** | **HC-SR04 holder, current STL** |
| <img src="docs/plaene/verkabelung.jpg" alt="Wiring" width="400"> | <img src="docs/ultraschall_halter_skizze.png" alt="HC-SR04 holder" width="400"> |

The guide page for part 12 still shows the previous holder; the current one is `ultraschall_halter_2026-12-11_sockel_plus3.stl` (sockets 3 mm higher, drawing above).

## Build steps

Full build guide with drawings: [`docs/bauanleitung.pdf`](docs/bauanleitung.pdf) (German). Numbers in brackets = printed part No.

| Step | What | Guide page |
|---|---|---|
| 1–3 | Base frame (01): foam strips into the 4 motor frames, insert the TT motors (cables to the middle), foam on top, motor covers (05, 06) | 11 |
| 4–6 | Wheels on the motor shafts; top deck (03) on, cover pins into the deck rings, 2 × M3 × 10 into the middle posts; both L298N with 8 × M3 × 5 | 12 |
| 7–9 | PD trigger (rear) and MP1584EN (front, next to the Pi); HC-SR04 upside down on the holders (12), holders with their tab into the 4 sockets in the deck until the nub clicks; Pi on its 4 spacers | 13 |
| 10–12 | Servo holder (07) on the Pi with 4 × M2.5 × 16; pan servo between the columns; hood (04) on, 4 × M3 × 40 through hood and deck into the base frame | 14 |
| 13–15 | Cover plate (08) on the servo housing; horn on the turntable (09), turntable on the servo shaft; tilt servo on the turntable fork | 15 |
| 16–18 | Camera into the housing (11), 4 × M2 × 12 onto the cradle (10); cradle on the tilt servo horn, M3 × 14 axle with locked nuts; power bank into the tray (02), slide in from the rear | 16 |
| – | Power and motor wiring | 9, 10, 17 |
| – | Software install, configuration, operation | 18–21 |

## Wiring

![Wiring diagram](docs/pinbelegung_komplett.png)

**Power chain:** power bank (USB-C) → PD trigger 15 V → both L298N (+12 V terminal) → 4 TT motors (software throttle 90 %, about 12 V at the motor).
15 V → MP1584EN → 5 V → Pi, both servos, 4 × HC-SR04. All grounds connected.

**Pi power:** 5 V to **pin 2**, GND to **pin 9** of the header. Alternative: micro-USB PWR IN, then leave pins 2/9 unconnected. **Never both at the same time.**

**Pins** (physical pin numbers, GPIO = BCM):

| Part | Pins | Function |
|---|---|---|
| Motor front left (L298N 1 A) | 15 / 16 / 18 | ENA / IN1 / IN2 |
| Motor rear left (L298N 1 B, reversed) | 22 / 13 / 11 | ENB / IN3 / IN4 |
| Motor rear right (L298N 2 A) | 36 / 38 / 40 | ENA / IN1 / IN2 |
| Motor front right (L298N 2 B, reversed) | 37 / 35 / 12 | ENB / IN3 / IN4 |
| Servo pan | 32 (GPIO 12) | hardware PWM0 |
| Servo tilt | 33 (GPIO 13) | hardware PWM1 |
| HC-SR04 front | 8 / 7 / 6 | Trig / Echo / GND |
| HC-SR04 left | 19 / 21 / 20 | Trig / Echo / GND |
| HC-SR04 right | 24 / 26 / 25 | Trig / Echo / GND |
| HC-SR04 rear | 31 / 29 / 30 | Trig / Echo / GND |
| Pi power | 2 / 9 | 5 V in / GND |

Wheel names seen from behind. The wheel assignment and motor direction can be changed later on `/konfig/motoren`.
HC-SR04 echo never directly to the Pi: echo → 1 kΩ → GPIO, GPIO → 2 kΩ → GND. Servo power comes directly from the MP1584EN, not from the Pi. The camera uses the CSI ribbon cable.

## Software

Flask + flask-sock (WebSocket `/ws`), gunicorn with 1 worker and 8 threads on port 80, jQuery and Bootstrap bundled locally (no internet needed). Based on [thr-developer/pi-gpio-dashboard](https://github.com/thr-developer/pi-gpio-dashboard).

### Install on the Pi

1. Raspberry Pi OS Lite on the Zero 2 W (running on the car: Raspberry Pi OS 13 "trixie", 32-bit), user `pi`, SSH on, camera connected.
2. Hardware PWM for the servos in `/boot/firmware/config.txt`:
   `dtoverlay=pwm-2chan,pin=12,func=4,pin2=13,func2=4`
3. System packages: `sudo apt install python3-gpiozero python3-lgpio python3-picamera2`
4. Copy `software/` to `/home/pi/auto`, then:
   ```sh
   cd ~/auto
   python3 -m venv --system-site-packages venv
   venv/bin/pip install -r requirements.txt
   venv/bin/gunicorn -w 1 -k gthread --threads 8 -b 0.0.0.0:80 app:app
   ```
   (port 80 needs `CAP_NET_BIND_SERVICE` or root; `software/ueberspielen.ps1` shows the complete systemd services `auto` and `wlan-auto`.)
5. Open `http://<pi-address>/` on the phone, landscape.

From a Windows PC, `software/ueberspielen.ps1` copies the software via SSH (host `zero` in `~/.ssh/config`) and sets up both services. Simulation on a PC without GPIO: `python app.py --port 8080`.

### Pages

| Address | Content |
|---|---|
| `/` | drive page: camera view, right thumb = drive, left thumb = camera, distances at the edges, double tap = settings (max. speed, Smooth Drive, Protect Car) |
| `/konfig` | modules on/off (motors, distance sensors, servos, camera) |
| `/konfig/motoren` | test each motor, assign wheel, reverse, throttle (default 90 %) |
| `/konfig/servos` | centre, travel, brake pulses, direction for both continuous servos |
| `/konfig/kamera` | rotate image 180° |
| `/konfig/wlan` | router network / hotspot (name changeable, password always `12345678`), add networks |

All settings are saved on the Pi in `~/auto/zustand/`; `config.toml` holds the start values.

> ⚠ **The built-in hotspot always uses the password `12345678`** (SSID = hostname, name changeable on `/konfig/wlan`). Anyone nearby who knows it can connect and drive the car – use the hotspot only where that is acceptable.

## Deutsch (Kurzfassung)

Pi 3D Car: ein selbst konstruiertes 4WD-Modellauto mit Raspberry Pi Zero 2 W, 160°-Weitwinkelkamera auf Schwenk-/Neigekopf und vier Ultraschallsensoren HC-SR04. Gesteuert wird im Browser mit zwei Daumen-Joysticks über dem Live-Kamerabild; „Protect Car“ stoppt je nach Tempo 8–55 cm vor der Wand. Das Chassis ist in OpenSCAD konstruiert und auf einem Prusa MK3S (Düse 0,25) in PETG und PLA gedruckt. Strom aus einer USB-C-Powerbank über PD-Trigger 15 V, 5 V über MP1584EN.

- Druckteile: `hardware/stl/`, Teileliste `hardware/teileliste.md`, Druckhinweise `hardware/druck/DRUCKHINWEISE.md`
- Bauanleitung: `docs/bauanleitung.pdf`, Pinplan: `docs/pinbelegung_komplett.svg`
- Software: `software/README.md`
- **Hotspot-Passwort ist immer `12345678`** – jeder in der Nähe, der es kennt, kann das Auto steuern.

## Licence

- Hardware (OpenSCAD, STL, print profile, docs, images): [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), see `LICENSE`
- Software (`software/`): GPL-3.0-only, see `software/LICENSE` and `software/THIRD-PARTY.md` (pi-gpio-dashboard GPL-3.0, jQuery and Bootstrap MIT)
