// Drehteller + Gabel SCHLANK – Entwurf 2026-11-27 (Nutzer: "baue das kamera modul so schlank wie möglich")
// Nachgebaut aus den ausgemessenen Maßen von 2_drehteller_gabel.stl des Nutzers (getestet); alle Anschlussmaße 1:1:
//   Horn-Vertiefung (Doppelarm-Horn: Hülle aus r 4,2 in der Mitte und r 2,45 an den Enden, 35,3 lang, 1,6 tief von unten),
//   Mittelloch Ø5,2, Hornschrauben Ø1,6 bei ±10, Fenster 12,8 × 23,4 + Laschenlöcher Ø1,8 (Abstand 27,5) im linken Arm,
//   Neigeachse Ø3,4 bei y 11,5 / z 28,2 im rechten Arm, Gabel innen 43,5 breit, Armstärke 3, Teller 4,2.
// Koordinaten = STL des Nutzers: Pan-Achse (12,75; 11,5).
// Weggenommen gegenüber dem Original (13,2 cm³):
//   - linker Flügel x < -16,25 unter dem Neige-Servo (Servo hängt nur an den Laschen, berührt den Teller nicht)
//   - Tellerstreifen y -4,5 … 1,5 und langer Ausleger (war auf den Ringschlitz im Autodach bei r 28,8 abgestimmt; Dach ist weg)
//   - linker Arm oben 42,2 -> 39,9 (Rundung r 3,45 um das obere Laschenloch)
//   - rechter Arm verjüngt: unten 20 tief, oben nur Ø10 um die Neigeachse (Oberkante 33,2 statt 38,2)
// Neu: kurzer Kabel-Ausleger 2,5 dick: Flachkabel-Schlitz 16,6 × 2,4 und Loch Ø3 fürs Servokabel auf r 27,3 um die Pan-Achse (Stand 27.11.);
//      2 Kabelbinder-Schlitze 1,5 × 3 durch den linken Arm unter dem Fenster (Neige-Servokabel).
pan = [12.75, 11.5];
t_teller = 4.2;  horn_t = 1.6;
ax0 = -16.25;  ax1 = 33.25;  arm_t = 3;   // Arme außen
y0 = 1.5;  y1 = 21.5;                     // Armtiefe
z_neige = 28.2;
r_kabel = 27.3;  y_schlitz = pan[1] - r_kabel;   // -15,8 (2026-11-27: r 26 -> 33 -> 35,2 -> 27,3; Nutzer: Führung nur ca. 5 mm vom Dreh-Servo; Ring r 25 … 30 zwischen Platte Ø50 und Haubenöffnung Ø60)
schlitz_l = 16.6;                                 // Flachkabel 16 breit
servo_w = asin((schlitz_l/2 + 1.5 + 1.2) / r_kabel);   // Servokabel-Loch Ø3 auf gleichem Radius, um 23,8° gedreht (1,2 Steg zum Flachkabel-Schlitz)
servo_loch = [pan[0] + r_kabel*sin(servo_w), pan[1] - r_kabel*cos(servo_w)];
// 2026-11-29 Nutzer: "eigentlich könnte man auch den gleitring mit dem Servo mitbewegen lassen, oder zumindest eine sehr dünne Platte, damit man den Kreis für das Kabel nicht sieht"
// Entwurf: dünne Deckscheibe Ø66 × 0,8 als Unterseite des Drehtellers (dreht mit), deckt die Haubenöffnung Ø60 samt Kabelring ab (3 Überdeckung).
// Kabel gehen durch die vorhandenen Löcher bei r 27,3 in der Scheibe (Flachkabel-Schlitz, Loch Ø3). Gleitring bleibt fest auf der Abdeckplatte; die Scheibe gleitet bei Stößen darauf.
// Druck wie bisher: Unterseite (Horn-Vertiefung) auf dem Bett -> Scheibe = erste Schichten, keine Stützen. Stand davor: drehteller_schlank_vor_deckscheibe.scad
deckscheibe = true;  scheibe_d = 66;  scheibe_t = 0.8;
module horn_tasche() hull() {
    translate([pan[0], pan[1]]) circle(r=4.2, $fn=40);
    for (x=[-2.45, 27.95]) translate([x, pan[1]]) circle(r=2.45, $fn=30);
}
module drehteller_schlank() difference() {
    union() {
        // Teller zwischen und unter den Armen
        translate([ax0, y0, 0]) cube([ax1-ax0, y1-y0, t_teller]);
        // linker Arm mit gerundeter Oberkante
        hull() {
            translate([ax0, y0, 0]) cube([arm_t, y1-y0, 36.45]);
            for (y=[y0+3.45, y1-3.45]) translate([ax0, y, 36.45]) rotate([0,90,0]) cylinder(r=3.45, h=arm_t, $fn=40);
        }
        // rechter Arm verjüngt
        hull() {
            translate([ax1-arm_t, y0, 0]) cube([arm_t, y1-y0, 8]);
            translate([ax1-arm_t, pan[1], z_neige]) rotate([0,90,0]) cylinder(r=5, h=arm_t, $fn=40);
        }
        // Zwickel wie Original: links 7 lang / 10 hoch, rechts 5 / 5, je 3 dick an beiden Armkanten
        for (y=[y0, y1-3]) {
            translate([0, y+3, 0]) rotate([90,0,0]) linear_extrude(3) polygon([[ax0+arm_t, t_teller],[ax0+arm_t+7, t_teller],[ax0+arm_t, t_teller+10]]);
            translate([0, y+3, 0]) rotate([90,0,0]) linear_extrude(3) polygon([[ax1-arm_t, t_teller],[ax1-arm_t-5, t_teller],[ax1-arm_t, t_teller+5]]);
        }
        // Deckscheibe (dreht mit)
        if (deckscheibe) translate([pan[0], pan[1], 0]) cylinder(d=scheibe_d, h=scheibe_t, $fn=160);
        // kurzer Kabel-Ausleger
        linear_extrude(2.5) hull() {
            translate([pan[0]-schlitz_l/2-2, y_schlitz-1.2-2]) square([schlitz_l+4, 2.4+4]);
            translate(servo_loch) circle(r=3.5, $fn=30);
            translate([pan[0]-schlitz_l/2-2, y0]) square([schlitz_l+4+ (servo_loch[0]+3.5 - (pan[0]+schlitz_l/2+2)), 1.6]);
        }
    }
    // Horn-Vertiefung von unten, Mittelloch, Hornschrauben
    translate([0,0,-1]) linear_extrude(horn_t + 1) horn_tasche();
    translate([pan[0], pan[1], -1]) cylinder(d=5.2, h=10, $fn=32);
    for (x=[2.75, 22.75]) translate([x, pan[1], -1]) cylinder(d=1.6, h=10, $fn=16);
    // Fenster Neige-Servo + Laschenlöcher (links)
    translate([ax0-1, 5.1, 11.0]) cube([arm_t+2, 12.8, 23.4]);
    for (z=[8.95, 36.45]) translate([ax0-1, pan[1], z]) rotate([0,90,0]) cylinder(d=1.8, h=arm_t+2, $fn=16);
    // Neigeachse (rechts)
    translate([ax1-arm_t-1, pan[1], z_neige]) rotate([0,90,0]) cylinder(d=3.4, h=arm_t+2, $fn=24);
    // Kabelbinder-Schlitze links unter dem Fenster
    for (y=[3.0, 18.5]) translate([ax0-1, y, 6]) cube([arm_t+2, 1.5, 3]);
    // Kabel-Schlitze im Ausleger
    // Flachkabel-Schlitz 16,6 × 2,4 mittig auf r 27,3 (r 26,1 … 29,7) + Loch Ø3 fürs Neige-Servokabel auf r 27,3, 23,8° daneben
    translate([pan[0]-schlitz_l/2, y_schlitz-1.2, -1]) cube([schlitz_l, 2.4, 5]);
    translate([servo_loch[0], servo_loch[1], -1]) cylinder(d=3, h=5, $fn=20);
}
if (zeige_dt) drehteller_schlank();
zeige_dt = true;
