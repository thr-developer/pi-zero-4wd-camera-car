// Haube Konzept C, so flach wie möglich (Entwurf 2026-11-26; 2026-11-27 an Verbreiterung, Oberdeck zur Mitte und Servo-Turm angepasst)
use <../entwurf_v3c_rund.scad>
use <tt_motor_modell.scad>
use <sg90_modell.scad>
zeige = "alles";   // "alles" | "haube" | "schnitt"
zd   = 40.5;            // Deck-Oberseite (Auflage Haube)
t    = 1.2;             // Wandstärke
hx   = 87;  hy = 65.5;  // halbe Außenmaße (über Deck 85,8 und Ringe y 61,7 + 3,5 + 0,3; vorher 57,5 vor der Verbreiterung)
ecke = 8;               // Fase an den Ecken (Draufsicht)
h_l298 = 72.5;          // Oberkante L298N-Kühlkörper
luft = 2;
z_top = h_l298 + luft + t;     // 75,7 außen
fase = 19;   // 2026-11-27 Nutzer: vorn "abschrägen bzw abrunden", hinten "auch abschrägen": beide Enden 45°-Fase 19 (statt nur vorn 13 → 13,7); Fase statt Rundung, weil die Haube kopfüber gedruckt wird (Rundung an der Decke bräuchte Stützen)
x_knick = hx - fase;  z_front = z_top - fase;      // 68 / 56,7 (vorher 74 / 62; Autodach ist weg, flache Decke bis x 73 nicht mehr nötig)
x_knick_h = -(hx - fase);  z_heck = z_top - fase;  // -68 / 56,7 Heck-Schräge (L298N-Hinterkante x -66,5 bleibt unter der flachen Decke)
// SG90-Servo (Nutzer 2026-11-26: "hier den 9v servomotor anbringen", Stelle in haube_entwurf.png markiert)
servo_pos = [18, 0];   // Wellenachse (2026-11-27: x 18, Servo sitzt im Turm auf dem Pi, nicht mehr in der Haube)
laschen_pos = [[81.3,53],[81.3,-53],[-81.3,53],[-81.3,-53],[0,61.7],[0,-61.7]];   // Stützen nach Verbreiterung (post_xy = 81,3; 53 und Mittelstützen 0; 61,7)
oeffnung_r = 30;       // 2026-11-27: 38,5 -> 30 (Autodach weg; Servo-Platte Ø50 + Kabelring 5 breit; Kabelführung Drehteller bei r 27,3)
// 2026-11-30 Nutzer "ist es unnötig? dann weg damit": 4 Autodach-Polster Ø8 × 2 und 4 Löcher Ø3,4 (Lochbild 96 × 96) entfernt; alter Stand haube_entwurf_vor_dach_weg.scad
sg_L = 22.8; sg_B = 12.2; sg_welle_rand = 5.9; sg_loch_a = 27.7;
sg_xm = sg_welle_rand - sg_L/2;
servo_spiel = 0.3;     // je Seite
kragen_t = 1.6;  kragen_h = 5;   // Versteifungsrahmen unter der Decke
dom_d = 6;  dom_h = 6;  dom_loch = 1.6;   // Dome für die beiliegenden Blechschrauben (Ø2)
// Öffnung für das Kameraband (Nutzer 2026-11-26: Kamera dreht oben, Kabel braucht Bewegungsfreiheit)
// Entwurf: Bogen-Langloch konzentrisch zur Servowelle über die vordere Hälfte (180°), das Band wandert beim Schwenken im Bogen mit
band_r_i = 15;  band_r_a = 25;   // Innen-/Außenradius um die Servowelle (Breite 10)
band_winkel = 287;               // Bogen fast rundum (Nutzer 2026-11-27, 360°-Servo): mit runden Enden ca. 316° offen
band_mitte = -8;                 // Bogenmitte (Grad, 0 = vorn): Steg bleibt hinten von 150° bis 194° (44°), trägt hinteren Schraubdom und verbindet die Servo-Insel mit der Haube
module grundriss(dx=0) offset(delta=-dx) polygon([[-hx+ecke,-hy],[hx-ecke,-hy],[hx,-hy+ecke],[hx,hy-ecke],[hx-ecke,hy],[-hx+ecke,hy],[-hx,hy-ecke],[-hx,-hy+ecke]]);
// 2026-11-27 Nutzer: "kannst du auch das top gehäuse so konzipieren dass es keine ecken mehr hat?"
// Haube rundum gerundet: alle senkrechten Ecken und alle oberen Kanten Radius 15 (Hülle aus 4 Zylindern + 4 Kugeln).
// Ersetzt Achteck-Fasen und die Schrägen vorn/hinten (fase). Innen dieselbe Form mit Radius 15 - t.
r_rund = 15;
module koerper(dx=0, dz=0) hull() for (sx=[-1,1], sy=[-1,1]) {
    translate([sx*(hx-r_rund), sy*(hy-r_rund), zd-1]) cylinder(r=r_rund-dx, h=(z_top-r_rund)-(zd-1), $fn=64);
    translate([sx*(hx-r_rund), sy*(hy-r_rund), z_top-r_rund]) sphere(r=r_rund-dx, $fn=64);
}
// 2026-11-27 Nutzer: "das gehäuse kannst du oberflächlich mit coolen mustern, die der 3d drucker kann verzieren. der 3d druck wird mit pla rot matt gemacht"
// Muster nur VERTIEFT (graviert), damit die Haube weiter kopfüber ohne Stützen auf der Decke druckt:
//   Decke liegt auf dem Bett -> vertiefte Linien entstehen einfach als Lücken in den ersten Schichten.
//   Seitenwände stehen senkrecht -> vertiefte Linien drucken problemlos.
muster = "waben";        // "waben" | "streifen" | "keins"
m_tief = 0.45;           // Gravurtiefe (3 Schichten à 0,15), Restwand 0,75 nur unter den schmalen Linien
m_linie = 0.8;           // Linienbreite (3 Bahnen à 0,27)
wabe = 9;                // Waben: Schlüsselweite der Sechsecke
flach_x = hx - r_rund;  flach_y = hy - r_rund;   // flache Decke |x| <= 72, |y| <= 50,5
module decke_frei() difference() {    // Bereich der Decke, der verziert werden darf
    translate([-flach_x+2, -flach_y+2]) square([2*flach_x-4, 2*flach_y-4]);
    translate([-67, -39]) square([45, 78]);                          // Lüftung über den L298N
    translate(servo_pos) circle(r=oeffnung_r + 3, $fn=96);           // Öffnung + 3 Rand
}
module waben2d() {      // Wabengitter: Rillen m_linie breit auf den Sechseck-Kanten (Schlüsselweite wabe)
    a = wabe/sqrt(3);   // Umkreisradius = Kantenlänge
    for (i=[-12:12], j=[-8:8]) translate([i*1.5*a, (j + (abs(i)%2)/2)*wabe])
        difference() { circle(r=(wabe/2 + m_linie/2)/cos(30), $fn=6); circle(r=(wabe/2 - m_linie/2)/cos(30), $fn=6); }
}
module streifen2d() {    // 2 Rennstreifen längs außen neben Öffnung und Lüftung (y ±40 … ±46) + 3 Pfeile ">" vorn
    for (s=[-1,1]) translate([-flach_x, s>0 ? 40 : -46]) square([2*flach_x, 6]);
    for (k=[0:2]) translate([54 + k*5, 0]) for (s=[-1,1]) hull() { translate([0, s*18]) circle(d=1.6, $fn=12); translate([6, 0]) circle(d=1.6, $fn=12); }
}
module seite2d() {       // Seiten (Ansicht in x/z): 4 parallele schräge Speed-Linien vorn, nach hinten kürzer
    for (k=[0:3]) hull() { translate([68 - k*6, 46]) circle(d=1.6, $fn=12); translate([68 - k*6 - 10 + k*2, 59 - k*2.5]) circle(d=1.6, $fn=12); }
}
module muster_gravur() {   // Gravur nur in der äußeren Haut (m_tief), Schnitt mit Schale aus koerper() - koerper(m_tief)
    intersection() {
        difference() { koerper(); koerper(m_tief); }
        union() {
            if (muster=="waben") translate([0,0,z_top - 5]) linear_extrude(10) intersection() { waben2d(); decke_frei(); }
            if (muster=="streifen") translate([0,0,z_top - 5]) linear_extrude(10) intersection() { streifen2d(); decke_frei(); }
            if (muster!="keins") rotate([90,0,0]) linear_extrude(2*hy + 10, center=true) seite2d();
        }
    }
}
// 2026-11-30 Nutzer (Kommentar an Variante 3): "mach versenkbare Schrauben in das gehäuse"
// 6 Schraubdome Ø8 von der Deck-Oberseite (z 40,5, stehen auf den Deck-Ringen) bis in die Haubenschale.
// Oben Senkbohrung Ø6,5 für M3-Zylinderkopf Ø5,5 × 3; Kopf 0,5 unter dem tiefsten Punkt der gewölbten Oberfläche am Bohrungsrand.
// Die Dome ersetzen die Laschen (die beim Aushöhlen weggeschnitten wurden) und tragen die Haube.
phi = 1.618;                 // Grundregel Nutzer 2026-11-30 (goldener Schnitt), hier nicht verwendet
dom_s_d = 8;                 // Dom-Außen-Ø (Fibonacci 8)
dom_bohr = 3.4;              // Durchgang M3
senk_d = 6.5;                // Senkbohrung Ø (Kopf Ø5,5 + 0,5 je Seite)
kopf_h = 3;                  // Kopfhöhe M3 Zylinderkopf (ISO 4762)
// Sitzfläche (Unterseite Kopf) je Position: Ecken z 64,9 (Schraube M3 × 35), Mitte z 61,2 (M3 × 30)
function sitz_z(p) = abs(p[0]) > 1 ? 64.9 : 61.2;
module haube() difference() {
    union() {
        haube_schale();
        intersection() {
            koerper();
            for (p=laschen_pos) translate([p[0],p[1],zd]) cylinder(d=dom_s_d, h=z_top, $fn=40);
        }
    }
    // Öffnung für Ringe, Klötze und Dreh-Servo des Autodachs (Nutzer-Kamerakopf, 2026-11-27)
    translate([servo_pos[0], servo_pos[1], zd]) cylinder(r=oeffnung_r, h=60, $fn=160);
    muster_gravur();
    // 2026-11-30 Nutzer "ja, kürzen": Haubenunterkante auf Deck-Oberseite z 40,5 (vorher 39,5, überschnitt das Deck)
    translate([-200, -200, zd - 20]) cube([400, 400, 20]);
    // 2026-11-30: Ausschnitt USB-C des 303pdsinkC1 in der Haubenrückwand (Nutzer: Buchse von außen sichtbar), 10 × 4,5, Mitte z 48,7 (Annahme; 2026-11-30 +5, PD-Sink 5 höher)
    hull() for (s=[-1,1]) translate([-hx-1, -10 + s*(10-4.5)/2, zd + 5 + 3.2]) rotate([0,90,0]) cylinder(d=4.5, h=4, $fn=24);
    // 2026-11-30: 8 Löcher Ø16 (Annahme) für die Kapseln der 4 HC-SR04, Mitte z 51,5 (Platine 41,5 … 61,5)
    hc_lz = 51.5;
    for (sy=[-1,1], dx=[-13,13]) translate([0 + dx, sy*(hy - 3), hc_lz]) rotate([90,0,0]) cylinder(d=16, h=6, center=true, $fn=64);
    for (dy=[-13,13]) translate([hx - 3, dy, hc_lz]) rotate([0,90,0]) cylinder(d=16, h=6, center=true, $fn=64);
    for (dy=[-13,13]) translate([-hx + 3, 25 + dy, hc_lz]) rotate([0,90,0]) cylinder(d=16, h=6, center=true, $fn=64);
    for (p=laschen_pos) {
        translate([p[0],p[1],zd-1]) cylinder(d=dom_bohr, h=60, $fn=24);
        translate([p[0],p[1],sitz_z(p)]) cylinder(d=senk_d, h=40, $fn=40);
    }
}
module haube_schale() difference() {
    union() {
        koerper();
        // 6 Laschen zu den Stützen (2 dick, auf den Deck-Ringen), mit 45°-Stütze zur Wand
        for (p=laschen_pos) {
            w = abs(p[0])>1 ? [sign(p[0])*(hx-t-4), p[1]] : [0, sign(p[1])*(hy-t-4)];
            wi = abs(p[0])>1 ? [sign(p[0])*(hx-t-1), p[1]] : [0, sign(p[1])*(hy-t-1)];
            hull() { translate([p[0],p[1],zd]) cylinder(d=8, h=2, $fn=24); translate([w[0],w[1],zd]) cylinder(d=8, h=2, $fn=24); }
            hull() { translate([wi[0],wi[1],zd]) cylinder(d=2, h=7, $fn=12); translate([p[0]+(wi[0]-p[0])*0.45,p[1]+(wi[1]-p[1])*0.45,zd]) cylinder(d=2, h=2, $fn=12); }
        }
    }
    koerper(t, t);
    for (p=laschen_pos) translate([p[0],p[1],zd-1]) cylinder(d=3.4, h=10, $fn=20);
    // Lüftung über den L298N: Schlitze oben und seitlich
    for (x=[-64:6:-28]) { translate([x, -36, z_top-5]) cube([3, 72, 10]); for (s=[-1,1]) translate([x, s*hy-5, 52]) cube([3, 10, 16]); }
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
