// Kameragehäuse auf der Kamerawippe des Nutzers (3_kamerawippe.stl) – ENTWURF 2026-11-27
// Nutzer: "baue ein schönes gehäuse für die kamera"
// Koordinaten = Wippe-STL: Rückplatte z 0 … 3 (y ±12, x −15,7 … 16,5), Wangen innen x −13,5 / 14,5, Neigeachse x-Richtung bei y 0 / z 10.
// Im Fahrzeug zeigt Wippe +z nach vorn (+x Fahrzeug), Wippe +y nach UNTEN.
// Kamera: Lochbild 21 × 12,5 (Pi-Kamera-Format, wie Wippe) – Abstandhalter Ø4,6 (Loch Ø1,7) bei x −10 / 11, y −7,46 / 5,04, Oberkante z 6.
// ANNAHMEN (RB-Camera-WW nicht vermessen): Platine 25 × 23,86 × 1 (Pi-Format), Löcher 2 vom oberen Rand und 14,5 vom oberen Rand,
// Linse mittig auf der Neigeachse (x 0,5 / y 0), Objektiv Ø12, Oberkante 8 über der Platine. Alles über Parameter anpassbar.
// Prinzip: Haube über die Platine, 4 Klemmdome drücken die Platine auf die Abstandhalter; 4 × M2 × 12 Blechschraube von vorn
// durch Gehäuse + Platine in die Abstandhalter der Wippe (ersetzt die 4 × M2 × 6 aus der Stückliste).
// Druck: Vorderseite auf dem Bett, ohne Stützen.
muster_kam = true;
pl = [25, 23.86, 1];  pl_x0 = -12;  pl_y0 = -9.46;  z_abst = 6;   // Platine x −12 … 13, y −9,46 … 14,4, z 6 … 7
loecher = [[-10, -7.46], [11, -7.46], [-10, 5.04], [11, 5.04]];
linse = [0.5, 0];  linse_d = 12;  linse_h = 8;                      // Objektiv
wand = 1.2;  front_t = 1.6;  r_ecke = 3;  spiel = 0.2;
gx = [-13.5 + 0.3, 14.5 - 0.3];          // zwischen den Wangen, 0,3 Luft
gy = [-12, 15.2];                         // oben bündig mit der Rückplatte, unten 0,8 über die Platine hinaus
gz0 = 3;                                   // sitzt auf der Rückplatte
z_front = z_abst + pl[2] + linse_h - 1;    // 14: Objektiv schaut 1 vorn heraus (Bildwinkel 160° wird nicht beschnitten)
kabel_b = 18;                              // Flachkabel 16 + Luft, unten offen
module rundbox(x, y, z0, z1, r) hull() for (px=[x[0]+r, x[1]-r], py=[y[0]+r, y[1]-r]) translate([px, py, z0]) cylinder(r=r, h=z1-z0, $fn=40);
module waben_klein() {    // Wabenrillen wie auf der Haube, kleiner: Schlüsselweite 4, Rille 0,6
    w = 4; a = w/sqrt(3);
    for (i=[-8:8], j=[-6:6]) translate([linse[0] + i*1.5*a, linse[1] + (j + (abs(i)%2)/2)*w])
        difference() { circle(r=(w/2 + 0.3)/cos(30), $fn=6); circle(r=(w/2 - 0.3)/cos(30), $fn=6); }
}
module kamera_gehaeuse() difference() {
    union() {
        difference() {
            // Außenform: abgerundeter Kasten, Vorderkante mit 1,2 Fase
            hull() {
                rundbox(gx, gy, gz0, z_front + front_t - 1.2, r_ecke);
                rundbox([gx[0]+1.2, gx[1]-1.2], [gy[0]+1.2, gy[1]-1.2], gz0, z_front + front_t, r_ecke - 1.2);
            }
            // innen hohl bis zur Frontplatte
            rundbox([gx[0]+wand, gx[1]-wand], [gy[0]+wand, gy[1]-wand], gz0 - 1, z_front, r_ecke - wand);
        }
        // 4 Klemmdome von der Front bis auf die Platine
        for (p=loecher) translate([p[0], p[1], z_abst + pl[2] + 0.05]) cylinder(d=4.6, h=z_front - (z_abst + pl[2]) + 0.1, $fn=32);
        // Ring um das Objektiv
        translate([linse[0], linse[1], z_abst + pl[2] + 4]) cylinder(d=linse_d + 4, h=z_front - (z_abst + pl[2] + 4) + 0.1, $fn=64);
    }
    // Objektiv-Öffnung mit 45°-Fase nach vorn
    translate([linse[0], linse[1], gz0]) cylinder(d=linse_d + 0.8, h=30, $fn=64);
    translate([linse[0], linse[1], z_front + front_t - 1.2]) cylinder(d1=linse_d + 0.8, d2=linse_d + 0.8 + 2*1.4, h=1.4, $fn=64);
    // Schraubenlöcher M2 mit Senkung
    for (p=loecher) {
        translate([p[0], p[1], 0]) cylinder(d=2.2, h=30, $fn=20);
        translate([p[0], p[1], z_front + front_t - 1.1]) cylinder(d1=2.2, d2=4.2, h=1.11, $fn=24);
    }
    // Platz für die Platine (sie liegt innen, Ränder frei)
    translate([pl_x0 - spiel, pl_y0 - spiel, gz0 - 1]) cube([pl[0] + 2*spiel, pl[1] + 2*spiel, z_abst + pl[2] + 0.2 - gz0 + 1]);
    // Aussparung rechts für den Kopf der Achsschraube M3 × 12 Linsenkopf (ISO 7380, Ø5,7 × 1,65), die von innen durch die rechte Wange geht (Achse y 0 / z 10)
    translate([12.8, -3.2, 6.9]) cube([2, 6.4, 6.3]);
    // Kabel unten offen (Wippe +y = unten im Fahrzeug)
    translate([pl_x0 + pl[0]/2 - kabel_b/2, gy[1] - wand - 1, gz0 - 1]) cube([kabel_b, wand + 2, z_abst + pl[2] + 2 - gz0 + 1]);
    // Wabenrillen in der Front, 0,4 tief, frei um Objektiv und Schrauben
    if (muster_kam) translate([0, 0, z_front + front_t - 0.4]) linear_extrude(1) difference() {
        intersection() { waben_klein(); translate([gx[0]+2.5, gy[0]+2.5]) square([gx[1]-gx[0]-5, gy[1]-gy[0]-5]); }
        translate(linse) circle(d=linse_d + 6, $fn=48);
        for (p=loecher) translate(p) circle(d=5.2, $fn=24);
    }
}
// Platzhalter Kamera (Platine + Objektiv) für die Ansicht
module kamera_dummy() {
    color("darkgreen") difference() { translate([pl_x0, pl_y0, z_abst]) cube(pl); for (p=loecher) translate([p[0], p[1], 0]) cylinder(d=2.2, h=20, $fn=12); }
    color("#111") translate([linse[0]-4.25, linse[1]-4.25, z_abst + pl[2]]) cube([8.5, 8.5, 3]);
    color("#222") translate([linse[0], linse[1], z_abst + pl[2]]) cylinder(d=linse_d, h=linse_h, $fn=48);
    color("#5dade2") translate([linse[0], linse[1], z_abst + pl[2] + linse_h - 0.1]) cylinder(d=linse_d - 3, h=0.1, $fn=48);
}
zeige_kg = "gehaeuse";   // "gehaeuse" | "mit_wippe" | "keins"
if (zeige_kg == "gehaeuse") kamera_gehaeuse();
else if (zeige_kg == "mit_wippe") {
    color("#f5b041") import("../kamerakopf_nutzer/3_kamerawippe.stl");
    kamera_dummy();
    color("#b8322a") kamera_gehaeuse();
}
