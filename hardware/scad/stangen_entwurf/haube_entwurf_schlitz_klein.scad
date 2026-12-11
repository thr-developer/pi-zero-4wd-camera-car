// Haube Konzept C, so flach wie möglich (Entwurf 2026-11-26)
use <../entwurf_v3c_rund.scad>
use <tt_motor_modell.scad>
use <sg90_modell.scad>
zeige = "alles";   // "alles" | "haube" | "schnitt"
zd   = 40.5;            // Deck-Oberseite (Auflage Haube)
t    = 1.2;             // Wandstärke
hx   = 87;  hy = 57.5;  // halbe Außenmaße (über Deck 85,8 und Ringe y 53,7 + 3,5)
ecke = 8;               // Fase an den Ecken (Draufsicht)
h_l298 = 72.5;          // Oberkante L298N-Kühlkörper
luft = 2;
z_top = h_l298 + luft + t;     // 75,7 außen
x_knick = 40;  z_front = 62;   // Front-Schräge: ab x = 40 auf 62 an der Stirn
// SG90-Servo (Nutzer 2026-11-26: "hier den 9v servomotor anbringen", Stelle in haube_entwurf.png markiert)
servo_pos = [10, 0];   // Wellenachse, ca. 10 vor Fahrzeugmitte wie markiert, auf Mittellinie
sg_L = 22.8; sg_B = 12.2; sg_welle_rand = 5.9; sg_loch_a = 27.7;
sg_xm = sg_welle_rand - sg_L/2;
servo_spiel = 0.3;     // je Seite
kragen_t = 1.6;  kragen_h = 5;   // Versteifungsrahmen unter der Decke
dom_d = 6;  dom_h = 6;  dom_loch = 1.6;   // Dome für die beiliegenden Blechschrauben (Ø2)
// Öffnung für das Kameraband (Nutzer 2026-11-26), Entwurf: Langloch quer, auf der Mittellinie vor dem Servo
band_x = 24;  band_l = 18;  band_b = 3;   // Mitte x, Länge in y (Band max. 16 breit + Spiel), Breite in x
module grundriss(dx=0) offset(delta=-dx) polygon([[-hx+ecke,-hy],[hx-ecke,-hy],[hx,-hy+ecke],[hx,hy-ecke],[hx-ecke,hy],[-hx+ecke,hy],[-hx,hy-ecke],[-hx,-hy+ecke]]);
module koerper(dx=0, dz=0) intersection() {
    translate([0,0,zd-1]) linear_extrude(z_top - zd + 1 - dz) grundriss(dx);
    // Seitenprofil mit Schräge vorn
    rotate([90,0,0]) linear_extrude(2*hy+2, center=true) polygon([[-hx-1,zd-1],[hx+1,zd-1],[hx+1,z_front-dz],[x_knick,z_top-dz],[-hx-1,z_top-dz]]);
}
module haube() difference() {
    union() {
        haube_schale();
        // Servo: Kragen und 2 Schraubdome unter der Decke
        translate([servo_pos[0], servo_pos[1], 0]) {
            translate([sg_xm - sg_L/2 - servo_spiel - kragen_t, -sg_B/2 - servo_spiel - kragen_t, z_top - kragen_h]) cube([sg_L + 2*(servo_spiel+kragen_t), sg_B + 2*(servo_spiel+kragen_t), kragen_h]);
            for (s=[-1,1]) translate([sg_xm + s*sg_loch_a/2, 0, z_top - dom_h]) cylinder(d=dom_d, h=dom_h, $fn=24);
        }
    }
    // Kameraband-Schlitz
    hull() for (s=[-1,1]) translate([band_x, s*(band_l - band_b)/2, z_top - 10]) cylinder(d=band_b, h=20, $fn=20);
    // Servo-Ausschnitt (Gehäuse wird von oben eingesetzt, Laschen liegen auf der Decke)
    translate([servo_pos[0], servo_pos[1], 0]) {
        translate([sg_xm - sg_L/2 - servo_spiel, -sg_B/2 - servo_spiel, z_top - 20]) cube([sg_L + 2*servo_spiel, sg_B + 2*servo_spiel, 30]);
        for (s=[-1,1]) translate([sg_xm + s*sg_loch_a/2, 0, z_top - dom_h - 1]) cylinder(d=dom_loch, h=dom_h + 2, $fn=12);
    }
}
module haube_schale() difference() {
    union() {
        koerper();
        // 6 Laschen zu den Stützen (2 dick, auf den Deck-Ringen), mit 45°-Stütze zur Wand
        for (p=[[81.3,45],[81.3,-45],[-81.3,45],[-81.3,-45],[0,53.7],[0,-53.7]]) {
            w = abs(p[0])>1 ? [sign(p[0])*(hx-t-4), p[1]] : [0, sign(p[1])*(hy-t-4)];
            wi = abs(p[0])>1 ? [sign(p[0])*(hx-t-1), p[1]] : [0, sign(p[1])*(hy-t-1)];
            hull() { translate([p[0],p[1],zd]) cylinder(d=8, h=2, $fn=24); translate([w[0],w[1],zd]) cylinder(d=8, h=2, $fn=24); }
            hull() { translate([wi[0],wi[1],zd]) cylinder(d=2, h=7, $fn=12); translate([p[0]+(wi[0]-p[0])*0.45,p[1]+(wi[1]-p[1])*0.45,zd]) cylinder(d=2, h=2, $fn=12); }
        }
    }
    koerper(t, t);
    for (p=[[81.3,45],[81.3,-45],[-81.3,45],[-81.3,-45],[0,53.7],[0,-53.7]]) translate([p[0],p[1],zd-1]) cylinder(d=3.4, h=10, $fn=20);
    // Lüftung über den L298N: Schlitze oben und seitlich
    for (x=[-56:6:-16]) { translate([x, -36, z_top-5]) cube([3, 72, 10]); for (s=[-1,1]) translate([x, s*hy-5, 52]) cube([3, 10, 16]); }
}
module chassis() {
    color("SteelBlue") base();
    for (sx=[-1,1], sy=[-1,1]) translate([sx*72.2, sy*53.7, 8.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) tt_motor_modell();
    color("tomato") for (sx=[-1,1], sy=[-1,1]) translate([0,0,35.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) motordeckel();
    color("orange") translate([0,0,38]) deck();
    for (sy=[-1,1]) color("red") translate([-35-21.5, sy*23.5-21.5, 45.5]) cube([43,43,27]);
    color("green") translate([0.5, -15, 45.5]) cube([65,30,6]);   // Pi längs (Entwurf Pi Mitte)
    color("purple") translate([72-6.5, -16, 40.5]) cube([13,32,10]);
    for (sx=[-1,1], sy=[-1,1]) color("#222") translate([sx*61.2, sy*(64.4+13), 20]) rotate([90,0,0]) cylinder(d=67, h=26, center=true, $fn=48);
}
if (zeige=="haube") haube();
else if (zeige=="schnitt") { intersection() { union() { chassis(); color("#8e44ad") haube(); } translate([-120,-1,-20]) cube([240,80,140]); } }
else { chassis(); color("#8e44ad", 0.85) haube(); }
if (zeige!="haube") translate([servo_pos[0], servo_pos[1], z_top]) sg90();
