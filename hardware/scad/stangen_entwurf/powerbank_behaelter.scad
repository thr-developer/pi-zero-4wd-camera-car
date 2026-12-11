// Powerbank-Behälter VARIANTE B SCHRÄG (Entwurf 2026-11-27, Nutzer: "kannst du die lade kürzer machen? oder oben schräg")
// Länge bleibt; hinter der Haube (Fahrzeug x −87 … −99,2) fällt die Oberkante schräg von 32 auf 24 ab. Stand vorher: powerbank_behaelter_stand_stl_2026-11-27.scad
// Nutzer: "Erstelle den Behälter" / "Berücksichtige die Löcher für die Kabel. Mach den Behälter so lang, dass er gut in das Fahrzeug passt."
// Koordinaten: x = Fahrzeug-Längsrichtung (+x = vorn), Ursprung Mitte Unterseite Behälter
zeige_pb = "behaelter";   // "behaelter" | "mit_powerbank"
pb   = [115, 70, 25];     // Inui 20000 (Nutzer)
schaum = 4.4;             // Neopren 6 mm, auf ca. 4,4 gedrückt (hinten, seitlich, unten)
wand = 1.6;  boden = 1.6;
aussen = [170.6, 82, 32]; // Länge = vorderer Anschlag (x 71,4) bis Rahmen-Heck (x −99,2); Breite/Höhe = Schacht
lade_mitte_x = (71.4 + -99.2)/2;   // −13,9: Lage der Behältermitte im Fahrzeug (ganz eingeschoben)
innen = [aussen[0] - 2*wand, aussen[1] - 2*wand, aussen[2] - boden];   // 165,4 × 78,8 × 30,4
// Powerbank liegt hinten, vorn bleibt eine Kammer für die USB-C-Stecker und den Kabelbogen
pb_x1 = -innen[0]/2 + schaum + pb[0];          // Vorderkante Powerbank (Kabelende)
kammer = innen[0]/2 - pb_x1;                   // Länge Steckerkammer (≈ 46)
// Anschläge vorn an der Powerbank: 2 Eck-Klötze, Mitte frei für die Stecker
anschlag_t = 4;  anschlag_y = 25;  anschlag_h = 20;   // (alt, nicht benutzt)
rippen = 2;  rippe_t = 3;  rippe_h = 20;  rippe_y2 = 27;   // Abstandhalter-Rippen an der Kabelseite: 1 mittig oder 2 bei y ±27 (außerhalb der Stecker bei y ±15)
// 2 Kabeldurchführungen in der Stirnwand vorn (U-Schlitze von oben, Stecker passt durch)
kabel_y = [-15, 15];  kabel_b = 13;  kabel_tief = 18;   // Mitte y, Breite, Tiefe von oben (Boden des Schlitzes z = 14)
griff_b = 30;  griff_t = 10;   // Griffmulde hinten oben
// Rastnasen seitlich (Nutzer 2026-11-27: "Rastnasen seitlich"): federnde Zunge in jeder Seitenwand, Nase rastet vor dem Rastklotz an der hinteren Stütze ein
zunge_x = [-82, -30];  zunge_z = [8, 24];  zunge_spalt = 1;   // Zunge (Behälterkoordinaten), vorn fest, hinten frei
nase_x = -65.5;  nase_l = 26;  nase_h = 2;  nase_z = [10, 22];  // steile Rastfläche bei nase_x (Fahrzeug x = −79,4, 0,4 Spiel zum Rastklotz, Nutzer 2026-11-27: "0,2 mm weiter versenkbar"), Rampe nach vorn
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
            // Nasen + Drückflächen außen auf den Zungen
        for (sy=[-1,1]) mirror([0, sy<0 ? 1 : 0, 0]) {
            translate([0, aussen[1]/2, 0]) {
                hull() {
                    translate([nase_x, 0, nase_z[0]]) cube([0.01, nase_h, nase_z[1]-nase_z[0]]);
                    translate([nase_x + nase_l, -0.01, nase_z[0]]) cube([0.01, 0.01, nase_z[1]-nase_z[0]]);
                    translate([nase_x, -0.01, nase_z[0]]) cube([0.01, 0.01, nase_z[1]-nase_z[0]]);
                }
                translate([zunge_x[0], -0.01, zunge_z[0] + 3]) cube([druck_l, druck_h, zunge_z[1]-zunge_z[0]-6]);
            }
        }
    // 2026-11-27 Nutzer: Abstandhalter "die von der hinteren wand weggehen. 1 mittig, oder 2, die maximal bis zum ausschnitt gehen" (Eck-Halter entfernt)
    // Rippen auf dem Boden von der Stirnwand an der Kabelseite (innen x 83,7) bis zur Kante des vorderen Bodenfensters (x 45),
    // Powerbank kann höchstens bis x 45 nach vorn rutschen -> mind. 38,7 frei für Stecker + Kabelbogen. Ende zur Powerbank 45° abgeschrägt.
    for (y = rippen == 1 ? [0] : [-rippe_y2, rippe_y2]) translate([0, y - rippe_t/2, 0]) hull() {
        translate([45 + 3, 0, 0]) cube([innen[0]/2 - 45 - 3 + 0.01, rippe_t, boden + rippe_h]);
        translate([45, 0, 0]) cube([innen[0]/2 - 45 + 0.01, rippe_t, boden + rippe_h - 3]);
    }
    }
    // Schlitz um die Zungen (oben, unten, hinten), vorn bleibt fest
    for (sy=[-1,1]) translate([0, sy*(aussen[1]/2 - wand/2), 0]) difference() {
        translate([zunge_x[0] - zunge_spalt, -wand, zunge_z[0] - zunge_spalt]) cube([zunge_x[1] - zunge_x[0] + zunge_spalt, 2*wand, zunge_z[1] - zunge_z[0] + 2*zunge_spalt]);
        translate([zunge_x[0], -wand - 1, zunge_z[0]]) cube([zunge_x[1] - zunge_x[0] + 1, 2*wand + 2, zunge_z[1] - zunge_z[0]]);
    }
    // keine Kabelöffnung vorn (Nutzer 2026-11-27: Lade über die ganze Länge, Kabel gehen innen gleich nach oben)
    translate([0, 0, 0]) u_schlitz(-aussen[0]/2 + wand/2, griff_b, griff_t);
    // Variante B: Schräge oben hinten, von Behälter x −73,1 (Haubenende) / z 32 nach x −85,3 / z 24
    translate([0, aussen[1]/2 + 1, 0]) rotate([90,0,0]) linear_extrude(aussen[1] + 2) polygon([[-73.1, 32.01], [-86, 23.6], [-86, 40], [-73.1, 40]]);
    // Bodenfenster (Material sparen), Stege tragen Schaum und Powerbank
    for (x=[-75, -25, 25], y=[-1,1]) translate([x - 20, y*19 - 15, -1]) cube([40, 30, boden + 2]);
}
module powerbank_dummy() color("#2c3e50") translate([pb_x1 - pb[0], -pb[1]/2, boden + schaum]) cube(pb);
module stecker_dummy() for (y=kabel_y) {
    color("#888") translate([pb_x1, y - 4, boden + schaum + pb[2]/2 - 1.5]) cube([22, 8, 3]);
    color("#111") translate([pb_x1 + 22, y, boden + schaum + pb[2]/2]) rotate([0,90,0]) cylinder(d=4, h=40, $fn=16);
}
if (zeige_pb == "behaelter") behaelter();
else { color("#27ae60") behaelter(); powerbank_dummy(); stecker_dummy(); }
