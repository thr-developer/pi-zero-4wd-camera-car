# Teileliste 4WD-Modellauto mit Kameramodul

Letzte Version, wird bei jeder Änderung überschrieben. Stand: 2026-12-08. Maße aus den STL-Dateien gemessen; Bilder neu gerendert am 08.12.
Farben in den Bildern: PLA = rot-orange matt, PETG = weiß-grau. Alle Teile in Drucklage.

## Druckteile

| Nr | Teil | Stück | Material | STL-Datei | Status | Bild |
|---|---|---|---|---|---|---|
| 01 | Unterbau | 1 | PETG | `stl/unterbau_v3c_2026-11-27.stl` | gedruckt | `01_unterbau.png` |
| 02 | Powerbank-Lade | 1 | PETG (weiß) | `stl/powerbank_lade_2026-12-03.stl` | STL fertig 03.12.: 8 kürzer, Boden hinten 10 zu, Rastzunge seitlich | `02_powerbank_lade.png` |
| 03 | Oberdeck | 1 | PETG | `stl/oberdeck_2026-12-03.stl` (Stand 12:54) | **gedruckt** (wird nicht neu gedruckt). Gestänge Variante A, P1 (38; 39), P2 (31; −33,3), MP1584EN vorn (52; 25,3), Pi x 31, L298N x −34,7 / y ±22,6, 15,7 cm³ | `03_oberdeck.png` |
| 04 | Haube | 1 | PLA | `stl/haube_2026-12-07.stl` | STL fertig 07.12., noch nicht gedruckt (kopfüber drucken, Ecksockel für M3 × 40, USB-C-Ausschnitt eng für PD-Trigger) | `04_haube.png` |
| 05 | Motordeckel | 2 | PLA | `stl/motordeckel_2026-12-03.stl` | STL fertig 03.12.: ohne L-Form, 5,5 dick | `05_motordeckel.png` |
| 06 | Motordeckel gespiegelt | 2 | PLA | `stl/motordeckel_gespiegelt_2026-12-03.stl` | STL fertig 03.12. | `06_motordeckel_gespiegelt.png` |
| 07 | Servo-Halter | 1 | PETG | `stl/servo_halter_auto_2026-12-03.stl` | STL fertig 03.12.: alle Außenkanten gerundet | `07_servo_halter.png` |
| 08 | Abdeckplatte mit Gleitring | 1 | PLA | `stl/abdeckplatte_gleitring_2026-12-03.stl` | STL fertig 03.12.: Gleitring 2,4 höher | `08_abdeckplatte.png` |
| 09 | Drehteller mit Deckscheibe | 1 | PETG | `stl/drehteller_deckscheibe_2026-12-03.stl` | STL fertig 03.12.: Kabelloch Servo-Seite, Arme +5 | `09_drehteller.png` |
| 10 | Kamerawippe | 1 | PLA | `stl/kamerawippe_1koerper_2026-11-30.stl` | STL fertig | `10_kamerawippe.png` |
| 11 | Kameragehäuse | 1 | PLA | `stl/kamera_gehaeuse_2026-11-30.stl` | STL fertig, Kameramaße teils Annahme | `11_kamera_gehaeuse.png` |
| 12 | Ultraschall-Halter HC-SR04 | 4 | PETG | `stl/ultraschall_halter_2026-12-11_sockel_plus3.stl` (11.12., einzig gültig: Datei von Thomas mit Sockeln +3 mm; ersetzt U_bolzen_1-5, 10.12. und 2.12.) | STL fertig | `12_ultraschall_halter.png` |

### Beschreibung
- **01 Unterbau:** Grundgerüst aus Tropfenprofil-Stangen. 4 Motorrahmen, Powerbank-Schacht in der Mitte, 6 Stützen fürs Oberdeck. 198,4 × 160,6 × 38.
- **02 Powerbank-Lade:** Wanne für die Powerbank Inui 20000, wird von hinten in den Schacht geschoben, seitliche Rastnasen. 162,6 × 86 × 32.
- **03 Oberdeck:** Stangengerüst auf den 6 Stützen. Trägt Pi Zero 2 W, 2 × L298N, PD-Sink, MP1584EN. Klemmt die Motordeckel. 4 Scheiden für die Ultraschall-Halter + 2 Plattenschlitze P1/P2 (Tasche 20,2 × 1,8, außen 24,2 × 5,8, 6,2 hoch, ohne Boden, Kerbe Ø2,2 × 0,3). 169,6 × 130,4 × 10,6, 15,7 cm³. STL `stl/oberdeck_2026-12-03.stl` (Stand 12:54).
- **04 Haube:** Abdeckung über allem, Öffnung Ø60 für den Kamerakopf (Mitte x 31), 8 Löcher Ø16,2 für die HC-SR04 (Mitte z 55,4 = Kapselmitte), Lüftungsschlitze oben (seitlich keine), USB-C-Ausschnitt, 4 versenkte Schraubdome an den Ecken (die 2 mittleren an den Längsseiten entfallen). 174 × 131 × 35,2, 42,6 cm³.
- **05/06 Motordeckel:** Halten die TT-Motoren von oben, 2 Zentrierstifte je Deckel in die Deck-Ringe, keine Schrauben. 64,8 × 20 × 7,8 (Platte 5,5 + Stifte).
- **07 Servo-Halter:** Steht mit 4 Beinen auf dem Pi (M2,5 × 16 durch Bein und Pi), trägt den Dreh-Servo. 63,5 × 28,5 × 21.
- **08 Abdeckplatte mit Gleitring:** Wird auf das Gehäuse des Dreh-Servos gesteckt, Gleitring Ø38 … 42 für die Deckscheibe. Ø50 × 10,6.
- **09 Drehteller mit Deckscheibe:** Sitzt auf dem Horn des Dreh-Servos, Gabel trägt Neige-Servo und Wippe, Deckscheibe Ø66 dreht mit. 66 × 66 × 44,9.
- **10 Kamerawippe:** Neigt die Kamera; links am Horn des Neige-Servos, rechts auf M3 × 14 als Achse (2 Muttern gekontert). 35 × 38 × 16.
- **11 Kameragehäuse:** Wabengehäuse für die Joy-IT RB-Camera-WW, mit 4 × M2 × 12 an die Wippe. 27,4 × 27,2 × 12,6.
- **12 Ultraschall-Halter:** hält einen HC-SR04. U-förmiger Rahmen (ohne Steg gegenüber der Lasche) mit 4 Sockeln Ø5,2 (bis z 8,1) und Bolzen Ø1,5 (Abstand 43,2 × 17,2, Spitze Ø1,08), Lasche 20 × 6 × 1,6 mit Rastnoppe zum Einstecken in die Scheide im Oberdeck. 47,4 × 28,4 × 10,7, 1,40 cm³. Stand 11.12.: Datei von Thomas (`ultraschall_halter_2026-12-10_U_bolzen_1-5.stl`) mit 3 mm höheren Sockeln, Bolzen mit nach oben versetzt (Thomas 11.12.: „der sockel soll 3mm länger werden“); alte Stände in stl/veraltet_NICHT_DRUCKEN/. Skizze bilder_2026-12-11/ultraschall_halter_sockel_plus3_skizze_2026-12-11.png.

### Offen (keine STL)
- ~~Scheide für den Ultraschall-Halter~~: erledigt, die 4 Scheiden sind im Oberdeck (gedruckt).
- Blende HC-SR04 (`ultraschall_halter_upload_2026-12-02/5_ultraschall_blende.stl`, Original aus dem Upload): Verwendung nicht festgelegt.
- Lade B (Schräge + Rippen): optionaler Entwurf, `stangen_entwurf/powerbank_behaelter.scad`.

## Kaufteile
Raspberry Pi Zero 2 W · 2 × L298N · 4 × TT-Motor · 4 × Rad Ø65 · Powerbank Inui 20000 (48 W) · USB-C-PD-Trigger mit DIP-Schalter, eingestellt auf 15 V (Platine 30 × 11, Schraubklemme) · Step-down MP1584EN · 2 × Servo DIYmall SG92R 360° (Dauerlauf) · Kamera Joy-IT RB-Camera-WW · 4 × HC-SR04 · Neopren-Schaumband 6 mm · kurzes USB-C-Kabel · Kabelbinder 2,5 · Dupont-Kabel.

## Schrauben
4 × M3 × 40 Zylinderkopf (Haube + Oberdeck + Unterbau, Ecken, ISO 4762) · 2 × M3 × 10 (Oberdeck Mittelstützen) · 8 × M3 × 5 Zylinderkopf (L298N, ISO 4762) · 4 × M2,5 × 16 (Servo-Halter + Pi) · 4 × M2-Blechschraube (Servos) · Hornschrauben (Servo-Beutel) · 1 × M3 × 14 Linsenkopf + 2 Scheiben + 2 Muttern M3 gekontert (Neigeachse) · 4 × M2 × 12 Blechschraube (Kameragehäuse).
