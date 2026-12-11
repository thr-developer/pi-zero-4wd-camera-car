// Powerbank-Behälter VARIANTE A KURZ + HECK-RIEGEL (Entwurf 2026-11-27, Nutzer: "bekomme ich die lade dann auch wieder raus?")
// Seitliche Rastnasen/Zungen entfallen. Federlasche aus dem Boden: Behälter x −45 … −93,2 (Fahrzeug −52,8 … −101), y ±8, 1,6 dick, 1 Schlitz rundum;
// 2 Haken (y ±2,5 … ±6, Lücke für die Mittel-Längsstrebe) 2 tief, Rastfläche bei Fahrzeug x −94,0, 0,3 vor den Streben, die an der Stoßstangenmitte zusammenlaufen (Stoßstange x −99,2 … −96,2, Oberkante z 3,5), Schräge 2 nach vorn;
// Griffkante hinten 4 hoch. Lösen: Lasche hinten 2,5 anheben, Lade ziehen.
// (Entwurf 2026-11-27, Nutzer: "kannst du die lade kürzer machen? oder oben schräg")
// Heck bündig mit der Haube (x −87 statt −99,2), 12,2 kürzer; Rastnase bleibt im Fahrzeug bei x −79,4. Stand vorher: powerbank_behaelter_stand_stl_2026-11-27.scad
// Zunge Behälter x −76,5 … −24,5 (Fahrzeug −84,3 … −32,3), Nase x −71,6 (Fahrzeug −79,4 unverändert), Bodenfenster bei x −54 / −4 / 46
// Nutzer: "Erstelle den Behälter" / "Berücksichtige die Löcher für die Kabel. Mach den Behälter so lang, dass er gut in das Fahrzeug passt."
// Koordinaten: x = Fahrzeug-Längsrichtung (+x = vorn), Ursprung Mitte Unterseite Behälter
zeige_pb = "behaelter";   // "behaelter" | "mit_powerbank"
pb   = [115, 70, 25];     // Inui 20000 (Nutzer)
schaum = 4.4;             // Neopren 6 mm, auf ca. 4,4 gedrückt (hinten, seitlich, unten)
wand = 1.6;  boden = 1.6;
aussen = [158.4, 82, 32];   // Variante A: Heck bei Fahrzeug x −87 (= Haube hinten) // Länge = vorderer Anschlag (x 71,4) bis Rahmen-Heck (x −99,2); Breite/Höhe = Schacht
lade_mitte_x = (71.4 + -87)/2;   // −7,8: Lage der Behältermitte im Fahrzeug (ganz eingeschoben)
innen = [aussen[0] - 2*wand, aussen[1] - 2*wand, aussen[2] - boden];   // 165,4 × 78,8 × 30,4
// Powerbank liegt hinten, vorn bleibt eine Kammer für die USB-C-Stecker und den Kabelbogen
pb_x1 = -innen[0]/2 + schaum + pb[0];          // Vorderkante Powerbank (Kabelende)
kammer = innen[0]/2 - pb_x1;                   // Länge Steckerkammer (≈ 46)
// Anschläge vorn an der Powerbank: 2 Eck-Klötze, Mitte frei für die Stecker
anschlag_t = 4;  anschlag_y = 25;  anschlag_h = 20;   // Dicke x, frei bis |y| = 25, Höhe ab Boden
// 2 Kabeldurchführungen in der Stirnwand vorn (U-Schlitze von oben, Stecker passt durch)
kabel_y = [-15, 15];  kabel_b = 13;  kabel_tief = 18;   // Mitte y, Breite, Tiefe von oben (Boden des Schlitzes z = 14)
griff_b = 30;  griff_t = 10;   // Griffmulde hinten oben
// Rastnasen seitlich (Nutzer 2026-11-27: "Rastnasen seitlich"): federnde Zunge in jeder Seitenwand, Nase rastet vor dem Rastklotz an der hinteren Stütze ein
zunge_x = [-76.5, -24.5];  zunge_z = [8, 24];  zunge_spalt = 1;   // Zunge (Behälterkoordinaten), vorn fest, hinten frei
nase_x = -71.6;  nase_l = 26;  nase_h = 2;  nase_z = [10, 22];  // steile Rastfläche bei nase_x (Fahrzeug x = −79,4, 0,4 Spiel zum Rastklotz, Nutzer 2026-11-27: "0,2 mm weiter versenkbar"), Rampe nach vorn
druck_l = 3;  druck_h = 1;     // Drückfläche am freien Zungenende (hinten)
module u_schlitz(xw, b, t) translate([xw, 0, aussen[2] - t]) hull() {
    translate([0, 0, b/2]) rotate([0,90,0]) cylinder(d=b, h=wand + 2, center=true, $fn=30);
    translate([0, 0, t]) cube([wand + 2, b, 8], center=true);
}
module behaelter() difference() {
    union() {
        difference() {
            translate([-aussen[0]/2, -aussen[1]/2, 0]) cube(aussen);
            translate([-innen[0]/2, -innen[1]/2, boden]) cube([innen[0], innen[1], 50]);
        }
        // Heck-Riegel: Lasche hinten über die Rückwand hinaus, Haken unten, Griffkante
        translate([-93.2, -8, 0]) cube([93.2 - 79.2 + 0.01, 16, boden]);
        for (s=[-1,1]) translate([0, s>0 ? 2.5 : -6, 0]) hull() {
            translate([-86.2, 0, -2]) cube([2, 3.5, 2.01]);
            translate([-86.2, 0, -0.01]) cube([4, 3.5, 0.01]);
        }
        translate([-93.2, -8, 0]) cube([1.6, 16, 4]);
    // keine Anschläge innen (Nutzer 2026-11-27: "Keine Sperre innen. Das machen extra gedruckte Füller")
    }
    // Schlitz um die Federlasche im Boden (vorn x −45 bleibt fest) und unten durch die Rückwand
    difference() {
        translate([-80, -9, -1]) cube([80 - 45, 18, boden + 1 + 1]);
        translate([-81, -8, -1.01]) cube([81 - 45 + 0.01, 16, boden + 1.01]);
    }
    // keine Kabelöffnung vorn (Nutzer 2026-11-27: Lade über die ganze Länge, Kabel gehen innen gleich nach oben)
    translate([0, 0, 0]) u_schlitz(-aussen[0]/2 + wand/2, griff_b, griff_t);
    // Bodenfenster (Material sparen), Stege tragen Schaum und Powerbank
    for (x=[-54, -4, 46], y=[-1,1]) translate([x - 20, x == -54 ? (y > 0 ? 11 : -34) : y*19 - 15, -1]) cube([40, x == -54 ? 23 : 30, boden + 2]);
}
module powerbank_dummy() color("#2c3e50") translate([pb_x1 - pb[0], -pb[1]/2, boden + schaum]) cube(pb);
module stecker_dummy() for (y=kabel_y) {
    color("#888") translate([pb_x1, y - 4, boden + schaum + pb[2]/2 - 1.5]) cube([22, 8, 3]);
    color("#111") translate([pb_x1 + 22, y, boden + schaum + pb[2]/2]) rotate([0,90,0]) cylinder(d=4, h=40, $fn=16);
}
if (zeige_pb == "behaelter") behaelter();
else { color("#27ae60") behaelter(); powerbank_dummy(); stecker_dummy(); }
