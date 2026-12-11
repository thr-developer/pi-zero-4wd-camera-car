# Druckhinweise – Stand 2026-12-11

Grundlage: Fassung vom 3.12. (Nutzer: "alle stl neu erstellen", liegt auch in `GESAMTPAKET_2026-12-08/stl/`), ergänzt um Haube 7.12. und Ultraschall-Halter 10.12. Neueste Version je Teil: `teileliste/TEILELISTE.md`.

**Ablageort:** Alle aktuellen STL liegen in `stl/` (seit 11.12. aus `GESAMTPAKET_2026-12-08/stl/` geholt, byte-gleich). Ältere Stände, das Paket `kamerakopf_komplett_2026-11-30_v3/` und die alten Slicer-Bundles liegen in `stl/veraltet_NICHT_DRUCKEN/`.

Slicer-Paket: `druck/prusaslicer_0.25_petg_pla_2026-12-07.ini`. Unterbau und Oberdeck sind gedruckt.

## Aktuelle Dateien (diese drucken)
| Datei | Stück | Material | Maße (mm) | Volumen | Gewicht ca. | Drucklage |
|---|---|---|---|---|---|---|
| unterbau_v3c_2026-11-27.stl | 1 | PETG weiß | 198,4 × 160,6 × 38,0 | 78,3 cm³ | 100 g | Stangen unten, Brim 5 mm (bereits gedruckt) |
| oberdeck_2026-12-03.stl (12:54, am 03.12. 14:00 gegen Quelle geprüft, identisch) | 1 | PETG weiß | 169,6 × 130,4 × 10,6 | 15,7 cm³ | 20 g | flach, Brim 5 mm, keine Stützen |
| powerbank_lade_2026-12-03.stl (8 kürzer, Boden hinten 10 zu) | 1 | PETG weiß | 162,6 × 86,0 × 32,0 | 39,5 cm³ | 50 g | Boden unten, Stützen organisch nur vom Bett (Rastnasen) |
| haube_2026-12-07.stl | 1 | PLA rot | 174,0 × 131,0 × 35,2 | 45,1 cm³ | 56 g | kopfüber, Decke auf dem Bett; Ecksockel Ø11 für M3 × 40; USB-C-Ausschnitt eng (Buchse 9,4 × 3,7 + Platinenschlitz 11,4 × 2,0) für PD-Trigger 30 × 11 |
| motordeckel_2026-12-03.stl (ohne L-Form, 5,5 dick) | 2 | PLA rot | 64,8 × 20,0 × 7,8 | 7,2 cm³ | je 9 g | Motorseite unten, Stifte oben |
| motordeckel_gespiegelt_2026-12-03.stl | 2 | PLA rot | 64,8 × 20,0 × 7,8 | 7,2 cm³ | je 9 g | wie oben |
| servo_halter_auto_2026-12-03.stl (alle Außenkanten rund) | 1 | PETG weiß | 63,5 × 28,5 × 21,0 | 2,4 cm³ | 3 g | Beine unten, wie im Auto |
| abdeckplatte_gleitring_2026-12-03.stl (Ring 2,4 höher) | 1 | PLA rot | Ø50 × 10,6 | 3,9 cm³ | 5 g | Platte unten, Ring oben |
| drehteller_deckscheibe_2026-12-03.stl (Kabelloch Servo-Seite, Arme +5) | 1 | PETG weiß | 66 × 66 × 44,9 | 9,6 cm³ | 12 g | Scheibe unten, Arme oben |
| kamerawippe_1koerper_2026-11-30.stl | 1 | PLA rot | 35 × 38 × 16 | 5,2 cm³ | 6,5 g | wie bisher |
| kamera_gehaeuse_2026-11-30.stl | 1 | PLA rot | 27,4 × 27,2 × 12,6 | 2,4 cm³ | 3 g | wie bisher |
| ultraschall_halter_2026-12-11_sockel_plus3.stl (11.12., einzig gültig) | 4 | PETG weiß | 47,4 × 28,4 × 10,7 | – | – | Rahmen auf dem Bett, Sockel, Bolzen und Noppe oben; keine Stützen |

Alle neuen Dateien geschlossen (wasserdicht), je 1 Körper. Ersetzte Stände in veraltet_NICHT_DRUCKEN/: haube_2026-12-03 (7.12.), powerbank_lade_2026-11-27, haube_x0_2026-11-30, motordeckel(_gespiegelt)_2026-11-30, servo_halter_auto_2026-11-30, abdeckplatte_gleitring_r20_2026-11-29, drehteller_deckscheibe_2026-11-29.
Drucker Prusa MK3S, Düse 0,25, 4 Perimeter, 0,27 mm.

---

## Älterer Stand (2026-11-30, nur zur Nachverfolgung)

## Aktuelle Dateien (diese drucken)
| Datei | Maße (mm) | Volumen | Gewicht PETG ca. |
|---|---|---|---|
| **oberdeck_2026-12-03.stl** (Stand 12:54: Gestänge Variante A, 6 Scheiden ohne Boden: HC-SR04 vorn/hinten/links/rechts + P1 (38; 39) / P2 (31; −33,3), L298N ×2, Pi, PD-Sink, MP1584EN vorn (52; 25,3)) | 169,6 × 130,4 × 10,6 | 15,7 cm³ | ≈ 20 g (PETG) |
| **haube_x0_2026-11-30.stl** (kopfüber, Decke auf dem Bett; 8 Löcher Ø16 für HC-SR04, seitlich x ±13, USB-C y −10, 6 versenkte Schraubdome) | 174 × 131,4 × 35,2 | 43,4 cm³ | ≈ 54 g (PLA rot matt) |
| **motordeckel_2026-11-30.stl** – 2× drucken (Motoren vorn rechts + hinten links) | 64,8 × 20 × 4,8 | 3,0 cm³ | je ≈ 3,7 g (PLA rot matt) |
| **motordeckel_gespiegelt_2026-11-30.stl** – 2× drucken (vorn links + hinten rechts) | 64,8 × 20 × 4,8 | 3,0 cm³ | je ≈ 3,7 g (PLA rot matt) |
| unterbau_v3c_2026-11-27.stl | 198,4 × 160,6 × 38,0 | 78,3 cm³ | ≈ 100 g |
| powerbank_lade_2026-11-27.stl | 170,6 × 86,0 × 32,0 | 35,9 cm³ | ≈ 45 g (PLA, Nutzer 2026-11-30) |
| abdeckplatte_gleitring_r20_2026-11-29.stl | Ø50 × 8,2 | 3,3 cm³ | ≈ 4,2 g (PETG) |
| drehteller_deckscheibe_2026-11-29.stl | 66 × 66 × 39,9 | 9,1 cm³ | ≈ 11,6 g (PETG) |
| ~~standhalter_servo_test_2026-11-30.stl~~ **NICHT MEHR BENÖTIGT** (Nutzer 30.11.) | 37,4 × 45 × 20,9 | 3,0 cm³ | ≈ 3,8 g (PETG) |
| kamerawippe_1koerper_2026-11-30.stl (Nutzer-Wippe, Geometrie unverändert, zu 1 geschlossenen Körper vereinigt) | 35 × 38 × 16 | 5,24 cm³ | ≈ 6,5 g (PLA) |
| ~~../kamerakopf_nutzer/3_kamerawippe.stl~~ **NICHT DRUCKEN** (8 lose Hüllen, nicht dicht; ersetzt durch kamerawippe_1koerper_2026-11-30.stl) | – | – | – |
| servo_halter_auto_2026-11-30.stl (Servo-Halter auf dem Pi im Auto) | 63,5 × 28,5 × 21 | 2,6 cm³ | ≈ 3,3 g (PETG) |
| kamera_gehaeuse_2026-11-30.stl (Kameragehäuse Waben, Kameramaße angenommen!) | 27,4 × 27,2 × 12,6 | 2,4 cm³ | ≈ 3,1 g |
| ~~abdeckplatte_gleitring_2026-11-29.stl~~ **NICHT DRUCKEN** (Ring r 9,2 … 11,2 trifft die Hornschrauben; ersetzt durch …_r20_…) | – | – | – |

Beide sind geschlossen (wasserdicht), je ein Körper, und liegen so in der Datei, wie sie gedruckt werden: Unterbau flach mit den Stangen unten, Lade mit dem Boden unten (oben offen). Beide passen einzeln aufs MK3S-Bett (250 × 210).

Nicht mehr aktuell: testdruck_motorrahmen*.stl (Testdruck v1), ../chassis_unterteil.stl, ../chassis_oberdeck.stl, ../v1_*.stl (alte Versionen vom 25.11.).

## Einstellungen: Profil des Nutzers (oasify_prusaslicer_bundle.ini, 2026-11-27)
Preset: print "oasify 0.15 PETG", filament "oasify PETG 0.25" (250 °C / Bett 90 °C, max. 3 mm³/s), printer "oasify MK3S 0.25". 4 Perimeter, 0,27 Breite, Arachne, 20 % Gyroid – passt für beide Teile.

Für diese zwei Teile anpassen:
- **Stützen: organisch, wie im Profil** (Nutzer 2026-11-27: "organische Stützstrukturen. leicht lösbar"). Nötig wären sie nicht, stören aber nicht: "nur vom Druckbett" ist an, daher entsteht nichts im Schlitz der Rastzunge oder im Ø4,9-Loch. Stützen fallen v. a. unter die Motor-Auflagebrücken und die Rastnasen der Lade; nach dem Druck dort sauber entfernen, damit Motor und Lade nicht klemmen.
- **Unterbau: Brim 5 mm** (viele dünne Stangen auf großer Fläche).
- Lade: kein Brim nötig.
- Druckzeit grob (begrenzt durch 3 mm³/s): Unterbau ca. 12–15 h, Lade ca. 5–7 h. Genaue Zeit zeigt der Slicer.

## Was im Unterbau drin ist
Verbreiterung +8 je Seite, Abstandhalter, Längsstrebe Mitte, Rastklötze für die Lade (0,4 Spiel), Motorrahmen mit Loch Ø4,9, Stirnwand Motorende 0,2 näher, Wellenschlitz 8,5 breit. Zwei Splitter ohne Volumen wurden vor dem Export entfernt.

## Config-Bundle (2026-11-27)
oasify_prusaslicer_bundle_modellauto.ini = Profil des Nutzers, unverändert, plus ein zusätzliches Druckprofil "oasify 0.15 PETG Brim5 Unterbau" (identisch mit "oasify 0.15 PETG", nur brim_type = outer_only, brim_width = 5). Import: Datei > Import > Konfigurationssammlung importieren. Unterbau mit "Brim5 Unterbau" slicen, Lade mit "oasify 0.15 PETG". Filament-, Drucker- und Stützeinstellungen unverändert (organische Stützen bleiben, Wunsch Nutzer).

## Abdeckplatte mit Gleitring (2026-11-29, Ring r 19 … 21)
Datei abdeckplatte_gleitring_r20_2026-11-29.stl: liegt in Drucklage, Steckrahmen (25,4 × 14,8, Wand 1,2) unten auf dem Bett, Platte Ø50 × 1,2 darüber (z 3,9 … 5,1), Gleitring Ø38 … 42 oben (bis z 8,2, Kanten 0,4 gefast). Geschlossen, 1 Körper.
- **Stützen nötig:** Die Platte steht ringsum über den Steckrahmen hinaus. Organische Stützen "nur vom Druckbett" wie im Profil; sie sitzen nur unter der Platten-Unterseite (unsichtbar). Im Steckrahmen entstehen keine Stützen.
- Gleitring-Oberseite nach dem Druck auf Grate prüfen, ggf. fein schleifen (Deckscheibe gleitet darauf).
- Steckrahmen klemmt mit 0,15 Spiel je Seite auf dem Servogehäuse; wenn zu stramm, innen leicht nachfeilen.

## Drehteller mit Deckscheibe (2026-11-29)
Datei drehteller_deckscheibe_2026-11-29.stl: Drehteller/Gabel schlank mit mitdrehender Deckscheibe Ø66 × 0,8. Drucklage wie das Original des Nutzers: Unterseite (Horn-Vertiefung, Deckscheibe) auf dem Bett, Pan-Achse im Ursprung. Geschlossen, 1 Körper.
- **Keine Stützen nötig** (Scheibe = erste Schichten; Fenster, Löcher und Neigeachse Ø3,4 werden überbrückt). Organische Stützen "nur vom Druckbett" dürfen an bleiben; nach dem Druck prüfen, dass im Fenster des linken Arms und in der Horn-Vertiefung nichts stehen bleibt.
- Erste Schicht sauber haften lassen (Scheibe nur 0,8 dick, große Fläche): Bett reinigen; bei abstehenden Kanten Brim 3 mm.
- Montage: Hornschrauben von unten durch das Horn in die Löcher Ø1,6; Kabel (Flachkabel + Neige-Servokabel) durch Schlitz und Loch Ø3 in der Scheibe.

## Standhalterung Dreh-Servo zum Testen (2026-11-30)
Datei standhalter_servo_test_2026-11-30.stl: H-Fuß aus Stangen (3 dick) mit 4 Schraubaugen, 2 Säulen für die Servo-Laschen (hinten als Portal fürs Kabel). Liegt in Drucklage: Fuß auf dem Bett. Geschlossen, 1 Körper.
- **Keine Stützen nötig** (Rippen 45°, Portal-Brücke 5 lang). Organische Stützen "nur vom Druckbett" dürfen an bleiben; danach prüfen, dass im Portal nichts steht.
- Profil wie oben ("oasify 0.15 PETG"), kein Brim nötig; bei kleiner Auflage der Augen ggf. Brim 3 mm.
- Montage: mit 4 × Holzschraube Ø4 Senkkopf (oder M4 Senkkopf) auf ein Brett; Dreh-Servo von oben zwischen die Säulen, Kabel hinten durchs Portal, 2 × M2-Blechschraube aus dem Servo-Beutel in die Löcher Ø1,6. Danach Abdeckplatte, Drehteller usw. wie im Auto.

## Kamerakopf komplett (2026-11-30)
kamerakopf_alle_teile_2026-11-30.zip: standhalter_servo_test_2026-11-30, servo_halter_auto_2026-11-30, abdeckplatte_gleitring_r20_2026-11-29, drehteller_deckscheibe_2026-11-29, 3_kamerawippe (Nutzer), kamera_gehaeuse_2026-11-30 + diese Hinweise + Profil. Die 2 Servos SG92R sind Kaufteile (Nutzer hat sie). Ältere kamerakopf_test_2026-11-30.zip = gleiche Dateien ohne Servo-Halter und Gehäuse.

## Servo-Halter Auto (2026-11-30)
Datei servo_halter_auto_2026-11-30.stl: Beine (Ø5,5) unten auf dem Bett, Säulen nach oben. Der Rahmen hängt 4 über dem Bett zwischen den Beinen -> **organische Stützen "nur vom Druckbett" nötig** (Profil). Montage: 4 × M2,5 × 16 durch Beine + Pi in die Abstandhalter, Servo mit 2 × M2-Blechschraube auf die Säulen (Löcher Ø1,6).

## Kameragehäuse (2026-11-30)
Datei kamera_gehaeuse_2026-11-30.stl: Vorderseite (Objektivöffnung) auf dem Bett, ohne Stützen. ACHTUNG: Kameramaße der RB-Camera-WW nur angenommen (Platine 25 × 23,86, Lochbild 21 × 12,5, Objektiv Ø12, 8 hoch) – vor dem Einbau Kamera einlegen und prüfen. Montage 4 × M2 × 12 Blechschraube von vorn durch Gehäuse + Platine in die Abstandhalter der Wippe.

## Material Kamerakopf (Nutzer 2026-11-30)
- **PLA rot matt:** kamera_gehaeuse_2026-11-30.stl, abdeckplatte_gleitring_r20_2026-11-29.stl, kamerawippe_1koerper_2026-11-30.stl (passend zur Haube).
- **PETG:** standhalter_servo_test_2026-11-30.stl, servo_halter_auto_2026-11-30.stl, drehteller_deckscheibe_2026-11-29.stl.
- PLA mit dem PLA-Profil des Nutzers drucken (das mitgelieferte oasify-Profil ist PETG). Abdeckplatte: Steckrahmen vorsichtig aufstecken, PLA ist spröder als PETG.

## Kamerawippe als 1 Körper (2026-11-30)
kamerawippe_1koerper_2026-11-30.stl ersetzt 3_kamerawippe.stl. Gleiche Geometrie (alle neuen Flächen liegen auf der Original-Oberfläche, Abweichung 0,000 mm), nur die 8 losen Hüllen (Rückplatte, linke Wange in 2 Hälften, rechte Wange, 4 Abstandhalter) zu einem geschlossenen Körper vereinigt; die 2 offenen Hälften der linken Wange aus ihrem (über die Dicke konstanten) Querschnitt neu extrudiert. Lage wie Original: Rückwand unten, ohne Stützen. PLA rot matt. Skript: ../stangen_entwurf/kamerawippe_1koerper_reparatur.py


## Oberdeck (oberdeck_2026-12-03.stl), Nutzer-Freigabe 2026-12-03 12:51 ("gut das finalisieren")
- Ersetzt die Datei vom Vormittag (→ stl/veraltet_NICHT_DRUCKEN/oberdeck_2026-12-03_vormittag.stl, MP1584EN noch hinten, P1 y 37) und oberdeck_x0_2026-11-30.stl → stl/veraltet_NICHT_DRUCKEN/. Quelle entwurf_v3c_rund.scad, part = "deck".
- Liegt so in der Datei, wie es gedruckt wird: Stangen (Profil B flach 3 × 2,5) unten flach, Scheiden, Abstandhalter und Halter nach oben.
- **Brim 5 mm** (viele dünne Stangen). **Stützen: keine** (Überhänge nur Rastnasen 0,5 und Kerben Ø2,2 × 0,3 in den Scheiden).
- Profil: PETG, 4 Perimeter, 0,27 Breite, 20 % Gyroid.
- Slicer meldet evtl. Netzfehler an Stangenkreuzungen: "Reparieren" in PrusaSlicer genügt.
- Kontrolle nach dem Druck: 6 Taschen 20,2 × 1,8 frei durchgehend, Rastnasen PD-Sink/MP1584EN vorhanden.

## Oberdeck alt (oberdeck_x0_2026-11-30.stl, veraltet), Nutzer-Freigabe 2026-11-30 21:57 ("zeig die bilder und aktualisiere die stl und den ordner")
- Ersetzt oberdeck_2026-11-30.stl (Seitensensoren x 26, Vorderrad im Kegel) → stl/veraltet_NICHT_DRUCKEN/. Seitensensoren jetzt x 0, Klemmpfosten 4 × 3 (1 mm Luft zum L298N).
- Liegt so in der Datei, wie es gedruckt wird: Stangen unten flach, Abstandhalter, Halter und Sensorpfosten nach oben. Ein Körper, passt aufs Bett (250 × 210).
- **Brim 5 mm** (viele dünne Stangen).
- **Stützen: keine.** Überhänge sind nur die Rastnasen (0,5) und die 4 × 2 waagrechten Klemmstifte Ø1,8 an den Sensorpfosten (0,4 vorstehend). Organische Stützen "nur vom Druckbett" würden in die Platinennut unter den Stiften wachsen.
- Profil wie oben (4 Perimeter, 20 % Gyroid). Klemmpfosten 4 × 3 × 21 und Sensorpfosten werden dabei voll.
- Slicer meldet evtl. Netzfehler an Stangenkreuzungen (Null-Flächen von OpenSCAD): "Reparieren" in PrusaSlicer genügt, Geometrie ändert sich nicht.
- Kontrolle nach dem Druck: Klemmstifte vollständig (nicht abgebrochen), Nut 1,8 frei, Rastnasen PD-Sink/MP1584EN vorhanden.
- ANNAHMEN (nicht gemessen): HC-SR04 Platine 45 × 20 × 1,6, Kapseln Ø16 × 12, Mittenabstand 26, Ecklöcher Ø2 im Raster 41 × 16; Erweiterungsplätze Lochbild 25 × 25 M2,5.

## Haube (haube_x0_2026-11-30.stl), Nutzer-Freigabe 2026-11-30 21:57 ("zeig die bilder und aktualisiere die stl und den ordner")
- Ersetzt haube_2026-11-30.stl (Seitenlöcher x 26) → stl/veraltet_NICHT_DRUCKEN/. Seitenlöcher jetzt x ±13.
- Liegt kopfüber in der Datei (Decke auf dem Bett, z 0). 1 Körper, dicht. PLA rot matt.
- **Stützen: organisch, nur vom Druckbett** – für die Kantenrundung r 15 (die ersten ca. 4 mm über dem Bett hängen flacher als 45° über). Die 8 Sensorlöcher Ø16 und die Lüftungsschlitze liegen dann waagrecht und drucken ohne Stützen (Bogen oben).
- Kein Brim nötig (große Auflage).
- Schrauben: 4 × M3 × 35 (Ecken), 2 × M3 × 30 (Mitte), ISO 4762, von oben durch Haube + Oberdeck in die Stützen.
## Motordeckel (2 × normal + 2 × gespiegelt)
- Flach, Stifte nach oben, keine Stützen, kein Brim. PLA rot matt. Schaumband 6 mm unten.

## HC-SR04-Halter (ultraschall_halter_2026-12-11_sockel_plus3.stl), einzig gültig seit 2026-12-11

- Datei von Thomas `ultraschall_halter_2026-12-10_U_bolzen_1-5.stl`, nur die 4 Sockel um 3 mm verlängert (Thomas 11.12.: „der sockel soll 3mm länger werden“). Umsetzung: Sockelwände der STL gestreckt, alles ab z 3 um +3 versetzt (8493 Dreiecke, dicht wie die Vorlage).
- Gesamt 47,4 × 28,4 × **10,7**, Volumen 1,40 cm³. Rahmen 1,6, 4 Sockel Ø5,2 **z 1,6 … 8,1**, 4 Bolzen Ø1,5 auf 43,2 × 17,2, 2,6 frei, Fase z 10,4 … 10,7 auf Ø1,08. Lasche 20 × 6 × 1,6 mit Noppe unverändert.
- Druck: PETG, Rahmen auf dem Bett, keine Stützen, 4 ×.
- Skizze: `bilder_2026-12-11/ultraschall_halter_sockel_plus3_skizze_2026-12-11.png`.

## HC-SR04-Halter (ultraschall_halter_2026-12-10_U_bolzen_1-5.stl), Datei von Thomas – ÜBERHOLT seit 2026-12-11 (Sockel +3 mm, siehe oben)
- 4 Stück (vorn, hinten, links, rechts), PETG. Original von Thomas, byte-gleich übernommen; ersetzt `ultraschall_halter_2026-12-10.stl` und den Stand 2.12. (beide in `stl/veraltet_NICHT_DRUCKEN/`).
- Gemessen 11.12. (Mesh-Auswertung, 8493 Dreiecke): gesamt 47,4 × 28,4 × 7,7, Volumen 1,15 cm³. Rahmen 1,6 dick, U-Form: Fenster 36 breit, zur Seite gegenüber der Lasche offen (der Steg y −18,2 … −15 des Stands 10.12. entfällt). 4 Sockel Ø5,2, z 1,6 … 5,1. 4 Bolzen **Ø1,5** auf 43,2 × 17,2 (Mitte ±21,6 / 1,6 und −15,6), 2,6 frei, oben Fase z 7,4 … 7,7 auf Ø1,08. Lasche 20 × 6 × 1,6 (Ecken R 2) mit Noppe Ø2 × 0,2.
- Unterschied zu 10.12.: Bolzen Ø1,8 → Ø1,5, Spitze Ø1,38 → Ø1,08, Steg gegenüber der Lasche entfällt; Außenmaße und Lochbild gleich.
- Skizze: `bilder_2026-12-11/ultraschall_halter_U_bolzen_1-5_skizze_2026-12-11.png`.
- Drucklage wie in der Datei: Rahmen auf dem Bett, Sockel und Bolzen nach oben. Keine Stützen.
- Montage: HC-SR04 kopfüber (Stiftleiste oben) mit den 4 Löchern auf die Bolzen stecken, Lasche in die Scheide im Oberdeck.
- Änderungen an dieser Datei nur auf Ansage von Thomas (keine OpenSCAD-Quelle vorhanden).

## HC-SR04-Halter Stand 10.12. (ultraschall_halter_2026-12-10.stl, ÜBERHOLT 11.12., nicht drucken): Bolzen Ø1,8, geschlossener Rahmen, sonst gleich.

## HC-SR04-Halter alt (ultraschall_halter_2026-12-02.stl, ÜBERHOLT 10.12., nicht drucken), Nutzer-Freigabe 2026-12-02 16:29 ("die hc noppen können gedruckt werden", "stl erstellen")
- 4 Stück (vorn, hinten, links, rechts). Grundlage: 4_ultraschall_halter.stl aus dem Upload des Nutzers, geändert laut Entscheidungsprotokoll 2026-12-02.
- Maße: Rahmen 47,4 × 22,4 × 1,6 (außen bündig mit den 4 Sockeln, Ecken R 2,6 um die Sockel), Fenster 36 × 15, 4 Sockel Ø5,2 × 3,5, 4 Stifte Ø1,8 (Lochbild 42,2 × 17,2) 2,6 über Sockel (1,0 Überstand vor der Platine), Lasche 20 × 6 × 1,6 (Ecken R 2) mit Rastnoppe Ø2 × 0,2 in der Mitte (3 unter Rahmenkante, Seite der Stifte). Gesamt 47,4 × 28,4 × 7,7. 1 Körper, dicht.
- Liegt so in der Datei, wie es gedruckt wird: Rückseite auf dem Bett, Sockel, Stifte und Noppe nach oben. Keine Stützen, kein Brim.
- Material: **PETG** (Nutzer 2026-12-02, zäher beim Einrasten). PETG-Profil wie oben.
- Passt in eine Scheide mit Tasche 20,2 × 1,8 (0,1 Luft je Seite) und Kerbe Ø2,2 × 0,3 3 unter der Taschen-Oberkante. Scheide noch nicht freigegeben.
- Montage: HC-SR04 kopfüber (Stiftleiste oben) mit den 4 Löchern auf die Stifte stecken bis an die Sockel.
