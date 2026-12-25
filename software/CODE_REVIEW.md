# Code-Review (kritischer Code, vor Übernahme freigeben)

| Datum | Datei | Zweck | Ausschnitt | Status |
|---|---|---|---|---|
| 2026-12-05 | software/hardware.py | Schaltet Motoren (L298N), Servos, HC-SR04 über gpiozero, sobald Pins in config.toml gesetzt sind | Klassen `MotorKanal`, `ServoKanal`, `Ultraschall` | offen |
| 2026-12-05 | software/steuerung.py | Totmann: Motoren aus, wenn 500 ms kein Fahrbefehl | `Steuerung._waechter` | offen |
| 2026-12-05 | software/app.py | Webserver Port 80, WebSocket `/ws`, Motoren aus beim Trennen | `ws()` | offen |
| 2026-12-09 | software/hardware.py, steuerung.py, app.py | Servos ohne 0-Punkt, Positionsschätzung und Grenzen (Auftrag Thomas). Totmann 0,3 s und Sicherungs-Ende bleiben | `ServoKanal.takt()`, `Steuerung.servo_schritt()` | übernommen |
| 2026-12-09 | software/kamera.py, app.py | Kamera-Wächter: 2 s kein Bild → picamera2 schließen und neu öffnen; von Hand über Schalter Kamera aus/ein | `Kamera._waechter()`, `Kamera._neu_starten()` | übernommen |
| 2026-12-09 | software/hardware.py | Hardware-PWM: Ein-/Ausschalten nur mit Pulswert 0, neuer Wert erst in der Lücke nach dem Einschalten (gegen alten Pulswert beim Einschalten) | `HardwarePWM.value` | übernommen |
| 2026-12-09 | software/kamera.py, app.py, static/app.js | Bild-Wächter: Zeitpunkt des letzten abgenommenen Bildes je Verbindung, Abfrage /api/kamera/lebt, Seite verbindet neu | `Kamera.lebt()`, `Kamera.strom()`, `kamera_lebt()`, `kameraFrisch()` | übernommen |
| 2026-12-09 | software/hardware.py, steuerung.py, app.py | Dauerlauf des linken Joysticks (Test): Dauerpuls 1500 ± Dauerlauf-Ausschlag solange gehalten, Totmann 0,3 s, Stopp mit Bremse | `ServoKanal.bewegen(us=)`, `Steuerung._dauerlauf()`, `_dauer_stopp()`, `kamera_halt()` | entfernt (Nutzer 2026-12-09) |
| 2026-12-09 | software/steuerung.py | Loslassen des linken Joysticks: laufender Schritt läuft mit Bremse fertig (vorher Abbruch beider Servos, oft ohne Bremse); Servos ohne laufenden Schritt sofort aus; Abbruch durch Stopp wird protokolliert | `Steuerung.kamera_halt()`: kein `servos_aus()` mehr, nur `s.aus()` für Servos mit `jetzt >= _schritt_bis`; `servo_schritt.laufen()`: `abbruch(wo)` druckt „ABGEBROCHEN …“. Längste Restlaufzeit eines Schritts ≈ (Pulse + 5) × 20 ms + Pause + 50 ms; Sicherung im Takt (fahrt_bis) bleibt. Stopp-Knopf (/api/konfig/servo halt) bricht weiter sofort ab | übernommen (Nutzer 2026-12-09 "Ja, fertig bremsen") |
| 2026-12-09 | software/kamera.py, app.py, static/app.js, templates/index.html | Knopf „Kamera neu“: POST /api/kamera/neustart → `Kamera.neu_starten()` (nur wenn `an`, unter `_sperre`), sonst 409 „Kamera ist aus“; Seite verbindet Bild neu. Kamera-Schalter: Status überschreibt den Schalter nicht, solange die Antwort aussteht; Bild sofort weg beim Ausschalten; Schalter-Log „[Konfig] Schalter …“ | schaltet die Kamera nie ein | übernommen (Nutzer 2026-12-09) |
| 2026-12-09 | software/steuerung.py | Normale Fahrmischung neu: je schneller, desto später bleibt die Innenseite stehen (Kipp-Winkel 45° → 85°), bei 90°/270° auf der Stelle drehen wie bisher | `Steuerung.mischen(x, y, tempo)`: aussen = min(1, |x|+|y|), w = atan2(|x|,|y|) in Grad, w0 = 45 + 40·r·tempo (r = Auslenkung), f = 1 − w/w0 bzw. −(w−w0)/(90−w0), innen = aussen·f; rückwärts gespiegelt. `fahren()` × tempo wie bisher, Totmann unverändert. Werte auf dem Zero nachgerechnet (Rand 0°/20°/45°/60°/75°/85°/90°/135°/180°/270°, Mitte 0) | übernommen (Nutzer 2026-12-09 "Auf der Stelle drehen") |

## 2026-12-10 – HC-SR04: Lesen blockiert nicht mehr (hardware.py, Klasse Ultraschall)
Befund beim Test (nur vorderer HC angeschlossen): Nach dem Einschalten von Ultraschall hing der ganze Dienst. Ursache: gpiozero `DistanceSensor.distance` wartet ohne Echo endlos (Warteschlange wird nie voll); `/api/status` und die WebSocket-Statusschleife blieben stehen.
```python
return DistanceSensor(echo=..., trigger=..., max_distance=2, partial=True)   # Lesen blockiert nie
...
cm = round(self.echt.distance * 100, 1)
return cm if cm > 0 else None      # 0 = noch kein Echo gemessen → kein Wert
```
Getestet einzeln auf dem Zero: vorn 4,1 cm, nicht angeschlossener Sensor mit partial=True sofort 0,0 statt Hängen. Sicherung hardware_vor_hcpartial.py.

## 2026-12-10 – Protect Car (steuerung.py `fahren()` / `_schutz()`, app.py, index.html, app.js)
Schalter „Protect Car“ in den Einstellungen (wie Smooth Drive, im Browser gespeichert). Jede Fahr-Nachricht trägt `schutz: true/false`. Auf dem Auto:
```python
SCHUTZ_CM = 5.0
def fahren(self, x, y, tempo, schutz=False):
    ...
    if schutz:
        y = self._schutz(y)          # vor (y > 0) gesperrt bei vorn <= 5 cm, zurück (y < 0) bei hinten <= 5 cm
```
Lenken/auf der Stelle drehen und Wegfahren bleiben frei. Kein Messwert (Ultraschall aus, kein Echo) = keine Sperre. Seitensensoren werden nicht benutzt. Log nur beim Wechsel: `[Protect Car] vorn gesperrt (4.1 cm)`. Logiktest auf dem Zero bestanden. Sicherungen *_vor_protect.*.
Grenze: Abstand = Median der letzten 9 Messungen (ca. 0,6 s alt) → bei hohem Tempo kann das Auto über die 5 cm hinausrollen.

## 2026-12-10 – WLAN: Hotspot nach 5 min, festes Passwort (wlan.py)
```python
WARTEN_S = 300                 # vorher 55
HOTSPOT_PASSWORT = "12345678"  # Nutzer-Vorgabe; WPA2 braucht 8–63 Zeichen ("1234" ginge nicht)
def hotspot_sicherstellen():   # Wächter-Start: Profil anlegen (Name = Hostname) oder Passwort zurücksetzen
```
Wirkt nur im Modus „auto“. Ein auf der WLAN-Seite eingegebenes anderes Passwort gilt nur bis zum nächsten Start des Wächters. Sicherung wlan_vor_hotspot5min.py.

## 2026-12-10 – Protect Car schneller (hardware.py, steuerung.py)
- `DistanceSensor(..., partial=True, queue_len=3)`: Median aus 3 statt 9 Messungen → neuer Abstand nach ca. 0,1 s statt 0,3 s.
- `fahren()` merkt sich die laufende Fahrt (`_schutz_fahrt`), der Wächter (alle 20 ms) prüft sie: Wand erreicht → vor/zurück sofort weg, Lenken bleibt (`_motoren_setzen(x, 0, tempo)`). Totmann löscht die Fahrt.
- Mischen + Räder setzen in `_motoren_setzen()` ausgelagert (gleiches Verhalten).
Test auf dem Zero mit Ersatz-Hardware: Wand 4 cm ohne neuen Befehl → nach < 60 ms alle Räder 0; zurück frei; vor+rechts an der Wand = auf der Stelle drehen. Sicherungen *_vor_schnellschutz.py.

## 2026-12-10 – Protect Car: Stoppabstand aus der Geschwindigkeit (steuerung.py `_schutz()`, `_annaeherung()`)
```python
v = Annäherung an die Wand (cm/s) = Abstandsänderung am Sensor über ca. 0,3 s, >= 0
grenze = min(SCHUTZ_MAX_CM, SCHUTZ_CM + v * SCHUTZ_T)    # 21, 5, 0,3 s (ANNAHME)
gesperrt = cm <= grenze
```
Kein Messwert → Verlauf gelöscht, keine Sperre. Lücke > 1 s → Verlauf neu. Log: `[Protect Car] vorn gesperrt (19.5 cm, Annäherung 50 cm/s, Grenze 20.0 cm)`.
Test auf dem Zero (Ersatz-Hardware, ohne Deckel 21): 0 cm/s → 4,0; 20 → 10,7; 50 → 19,5; 100 → 33,6 cm (jetzt durch 21 begrenzt). Sicherung steuerung_vor_schutztempo.py.

## 2026-12-10 – Protect Car nach Wandtest: Sperre halten, Abstände größer (steuerung.py `_schutz()`)
Log Wandtest: gesperrt bei 15,7 cm (146 cm/s), gleich danach „frei (16 cm, Annäherung 0, Grenze 5)“ → Auto fuhr wieder an, Wand.
- Sperre wird gehalten: Grenze vom Moment des Sperrens + 3 cm Hysterese gilt, bis die Wand weiter weg ist. Messung weg (ganz nah) = gesperrt lassen.
- SCHUTZ_CM 5 → 8, SCHUTZ_MAX_CM 21 → 55 (146 cm/s · 0,3 s + 8 ≈ 52 cm), SCHUTZ_T 0,3 s unverändert.
Test mit Ersatz-Hardware (Joystick dauernd vorwärts): 140 cm/s steht bei 49,8 cm, 30 cm/s bei 16,4 cm, bleibt stehen; nach Zurücksetzen frei. Sicherung steuerung_vor_schutzhalten.py.

## 2026-12-11 – WLAN: Hotspot-Passwortfeld entfernt (app.py, templates/konfig_wlan.html, static/konfig_wlan.js)
Auftrag Thomas: „nimm bei den wlan einstellungen das passwort raus. passwort ist immer 12345678!“
```python
@app.route("/api/wlan/hotspot", methods=["POST"])
def wlan_hotspot():
    wlan.hotspot_speichern(_ssid_passwort()[0], wlan.HOTSPOT_PASSWORT)   # Passwort aus dem Browser wird ignoriert
```
Seite: Feld „Passwort (8 bis 63 Zeichen)“ beim Hotspot entfernt, Text „Passwort ist immer 12345678“. Feld Passwort bei „Bekannte WLANs“ (Router-Netz) bleibt. Status: übernommen, überspielt. Sicherungen *_vor_hotspotpw.*

## 2026-12-25 – WLAN-Aussetzer beim Fahren (funk.py neu, app.py, steuerung.py, kamera.py, pc_schnittstelle.py, wlan.py, static/app.js)
Auftrag Thomas: Verbindung verbessern, vor allem im Hotspot; das Auto stoppt immer wieder ganz kurz. Totmann bleibt bei 500 ms.
Status: **offen, noch nicht überspielt**. Am PC mit Ersatz-Hardware getestet, am Auto noch nicht.

1. Fremder Stopp: `ws()` rief beim Ende **jeder** Verbindung `steuerung.stopp()` auf, auch wenn eine zweite Seite oder eine alte, tote Verbindung endete. Nachgestellt: Motorwert fiel beim Schließen einer zweiten Seite mitten in der Fahrt. Jetzt hält nur die Verbindung an, über die zuletzt gefahren wurde:
```python
def verbindung_weg(self, quelle):
    with self.lock:
        if self.fahrer is not quelle:
            return
        self.fahrer = None
    self.stopp()
```
2. Neu verbinden: 1,5 s kein Status → die Seite baut die Verbindung selbst neu auf. Kennung `/ws?s=…`: verspätete Befehle der alten Verbindung werden verworfen, damit das Auto nach dem Loslassen nicht wieder anfährt.
3. Hängende Verbindungen belegten je einen der 8 Threads (nachgestellt: 9 hängende Bilder → Auto länger als 30 s nicht bedienbar, jetzt nach rund 8 s). `TCP_USER_TIMEOUT` 4 s Steuerung, 8 s Bild.
4. Bild gibt den Funk frei: `Steuerung.bild_abstand()`, Werte 0,2 s / 0,3 s / 5 s / 0,12 s = ANNAHME. Steuerung mit DSCP CS6, Bild mit CS1, Sendepuffer des Bildes 100 kB. Bildqualität bei guter Verbindung unverändert.
5. Hotspot: vor dem Start Nachbarnetze suchen, Kanal 1, 6 oder 11 wählen (`_kanal_waehlen()`, Fehler verhindern den Hotspot nie); Stromsparen aus per `iw` (`stromsparen_aus()`), weil NetworkManager es im Hotspot nicht setzt. Wirkung am Auto noch nicht gemessen.
6. Protokoll: `[Funk] Totmann …`, `[Funk] Fahrbefehl kam erst nach … ms`, `[Funk] Verbindung beim Fahren beendet …`; Zähler `funk` in `/api/status`.
