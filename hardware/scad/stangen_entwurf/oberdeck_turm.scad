// Oberdeck mit 4 Stangen für den Pi Zero 2 W und aufsteckbarem Servo-Turm – ENTWURF 2026-11-27
// Nutzer: "4 stangen nach oben wo ich den zero w2 hinlegen kann und danach mach auf diese 4 Stangen zum aufstecken den Turm für die Servo"
// Koordinaten wie Gesamtmodell (+x vorn). Deck-Oberkante z = 40,5 (Deck-Unterseite 38,0).
include <../entwurf_v3c_rund.scad>
use <sg90_modell.scad>
use <kamera_gehaeuse.scad>
part = "keins";
zeige = "alles";          // "alles" | "deck" | "turm" | "explosion"
// Pi-, L298N- und PD-Lage kommen aus dem Hauptmodell (2026-11-27: Pi x 18, L298N x -45, PD x 60)
servo_xy = [18, 0];       // Servowelle 2026-11-27: x 10 -> 18 (Nutzer: "kamera etwas nach vorne bringen")

z_deck   = bar_h + post_h;                 // 38,0 Deck-Unterseite
z_auflage = z_deck + dbar_h + standoff_h;  // 45,5 Pi-Unterseite (bestehende Abstandshalter Ø5)
pcb_t    = 1.6;
z_pi_oben = z_auflage + pcb_t;             // 47,1
// Stangen-Spitze (Teil des Oberdecks): Ø2,4 durch das Pi-Loch (Ø2,75) und weiter in die Turmbeine
stift_d = 2.4;  stift_h = 1.6 + 5;         // 6,6 hoch ab Abstandhalter
// Turm
z_tab   = 75.7;                            // Laschen-Unterseite SG90 (wie bisher, Kamerahöhe bleibt)
platte_t = 2.5;
bein_d  = 6;  bein_loch = 2.8;  bein_loch_t = 5.5;
rand    = 2;  arm_b = 5;
s_spiel = 0.3;
sgL = 22.8; sgB = 12.2; sg_xm_ = 5.9 - sgL/2; sg_loch = 27.7;
function pi_loecher() = [for (dx=[-1,1], dy=[-1,1]) [pi_pos[0]+dx*pi_holes[0]/2, pi_pos[1]+dy*pi_holes[1]/2]];

module stangen() for (p=pi_loecher()) translate([p[0],p[1],z_auflage - 0.01]) cylinder(d=stift_d, h=stift_h + 0.01, $fn=24);

// Turm v2 (Nutzer 2026-11-27: "mach den turm nach den Stützen nur so groß wie die servo"):
// 4 kurze Beine bis z_platt, dort ein flaches X zur Servo-Hülse; darüber nur noch die Hülse in Servogröße.
z_platt = z_pi_oben + 6;          // 53,1 Unterkante X (Luft über den Pi-Bauteilen)
platt_t = 3;                      // X-Arme 3 dick (bis 56,1)
huelse_w = 1.6;                   // Wand der Servo-Hülse
ohr_h = 4;                        // Laschen-Auflage unter den Schraublöchern (z 71,7 … 75,7)
module turm() difference() {
    hx0 = servo_xy[0] + sg_xm_ - sgL/2 - s_spiel - huelse_w;  hx1 = servo_xy[0] + sg_xm_ + sgL/2 + s_spiel + huelse_w;
    hy  = sgB/2 + s_spiel + huelse_w;
    union() {
        // Beine (Stützen): Pi-Oberseite bis Oberkante X
        for (p=pi_loecher()) translate([p[0],p[1],z_pi_oben]) cylinder(d=bein_d, h=z_platt + platt_t - z_pi_oben, $fn=32);
        // X-Arme von den Beinen zu den Hülsenecken
        for (p=pi_loecher()) hull() {
            translate([p[0],p[1],z_platt]) cylinder(d=arm_b, h=platt_t, $fn=24);
            translate([p[0] < servo_xy[0] + sg_xm_ ? hx0 + arm_b/2 : hx1 - arm_b/2, sign(p[1])*(hy - arm_b/2), z_platt]) cylinder(d=arm_b, h=platt_t, $fn=24);
        }
        // Servo-Hülse: nur Servo-Grundriss + Wand, von z_platt bis Laschen-Unterseite
        translate([hx0, -hy, z_platt]) cube([hx1 - hx0, 2*hy, z_tab - z_platt]);
        // Laschen-Auflagen (innerhalb der Laschenlänge 32,5)
        for (s=[-1,1]) hull() {
            translate([servo_xy[0] + sg_xm_ + s*sg_loch/2, 0, z_tab - ohr_h]) cylinder(d=6, h=ohr_h, $fn=24);
            translate([servo_xy[0] + sg_xm_ + s*(sgL/2), -3, z_tab - ohr_h - 3]) cube([0.01, 6, ohr_h + 3]);
        }
    }
    // Servo-Schacht (unten offen)
    translate([servo_xy[0] + sg_xm_ - sgL/2 - s_spiel, -sgB/2 - s_spiel, z_platt - 1]) cube([sgL + 2*s_spiel, sgB + 2*s_spiel, z_tab - z_platt + 2]);
    for (s=[-1,1]) translate([servo_xy[0] + sg_xm_ + s*sg_loch/2, 0, z_tab - ohr_h - 1]) cylinder(d=1.6, h=ohr_h + 2, $fn=12);
    // Schlitz für das Servokabel in der hinteren Hülsenwand (Kabel tritt ca. 4 über der Servo-Unterseite aus)
    translate([hx0 - 1, -3, z_platt - 1]) cube([huelse_w + 2, 6, (z_tab - 15.9 + 7) - z_platt + 1]);
    // Steckbohrungen für die Stangen
    for (p=pi_loecher()) translate([p[0],p[1],z_pi_oben - 0.01]) cylinder(d=bein_loch, h=bein_loch_t, $fn=20);
}

module oberdeck_mit_stangen() { translate([0,0,z_deck]) deck(); stangen(); }
module elektronik() {
    for (p=l298_pos) color("red") translate([p[0],p[1],z_deck+dbar_h+standoff_h+l298[2]/2]) cube(l298, center=true);
    color("green") difference() {
        translate([pi_pos[0]-pi_size[0]/2, pi_pos[1]-pi_size[1]/2, z_auflage]) cube([pi_size[0], pi_size[1], pcb_t]);
        for (p=pi_loecher()) translate([p[0],p[1],z_auflage-1]) cylinder(d=2.75, h=5, $fn=16);
    }
    color("purple") translate([pd_pos[0],pd_pos[1],z_deck+dbar_h+pd_size[2]/2]) cube([pd_size[1],pd_size[0],pd_size[2]], center=true);
}
module kamera_oben() {
    translate([servo_xy[0], servo_xy[1], z_tab]) sg90();
    translate([servo_xy[0], servo_xy[1], 86.5]) { color("#f39c12") gehaeuse(); color("white") horn(); kamera_dummy(); }
}
if (zeige=="deck") oberdeck_mit_stangen();
else if (zeige=="turm") turm();
else if (zeige=="explosion") { color("orange") oberdeck_mit_stangen(); elektronik(); translate([0,0,30]) color("#16a085") turm(); translate([0,0,30]) kamera_oben(); }
else { color("orange") oberdeck_mit_stangen(); elektronik(); color("#16a085") turm(); kamera_oben(); }
