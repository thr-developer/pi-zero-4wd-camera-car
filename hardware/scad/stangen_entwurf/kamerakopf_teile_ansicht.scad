// Einzelansicht aller Kamerakopf-Teile aus den aktuellen Quellen (nur Darstellung, keine Änderung) – 2026-11-30
use <standhalter_servo_test.scad>
use <servo_halter.scad>
use <sg90_modell.scad>
use <servo_teller.scad>
use <drehteller_schlank.scad>
use <kamera_gehaeuse_wippe.scad>
use <explosion_2026-11-28.scad>
teil = "stand";
ROT = "#c0392b";   // PLA rot matt (Nutzer 30.11.: Gehäuse, Abdeckplatte, Wippe)
PETG = "#7f8c8d";
module kopf(e) {   // wie kamerakopf() aus explosion_2026-11-28.scad, Wippe rot
    color(PETG) drehteller_schlank();
    translate([-16.2 - 1.6*e, 11.5, 28.2]) rotate([0,90,0]) rotate([0,0,180]) sg90();
    for (z=[8.95, 36.45]) translate([-20 - 2.4*e, 11.5, z]) rotate([0,90,0]) schraube(8, 2, 3.8, 1.2);
    translate([0, 1.3*e, 0.9*e]) {
        wippe_zu_dt() color(ROT) import("../kamerakopf_nutzer/3_kamerawippe.stl");
        translate([0, 0.5*e, 0]) wippe_zu_dt() kamera_dummy();
        translate([0, 1.0*e, 0]) wippe_zu_dt() color("#a93226") kamera_gehaeuse();
        translate([0, 1.35*e, 0]) wippe_zu_dt() for (p=[[-10,-7.46],[11,-7.46],[-10,5.04],[11,5.04]]) translate([p[0],p[1],3.6]) schraube(12, 2, 4, 1.2);
    }
    translate([36 + 1.6*e, 11.5, 28.2]) rotate([0,-90,0]) schraube(12, 3, 5.7, 1.65);
}
if (teil=="stand") color("#5d6d7e") standhalter();
if (teil=="halter") color("#5d6d7e") servo_halter();
if (teil=="servo1") sg90();
if (teil=="teller") color(ROT) servo_teller();
if (teil=="dt") color(PETG) drehteller_schlank();
if (teil=="servo2") { color("#e67e22", 0.35) drehteller_schlank(); translate([-16.2, 11.5, 28.2]) rotate([0,90,0]) rotate([0,0,180]) sg90(); }
if (teil=="wippe") color(ROT) import("../kamerakopf_nutzer/3_kamerawippe.stl");
if (teil=="gehaeuse") color(ROT) kamera_gehaeuse();
if (teil=="aufbau") { color("#5d6d7e") standhalter(); translate([18,0,68.1]) sg90(); color(ROT) servo_teller(); dt_zu_fzg() kopf(0); }
if (teil=="explosion") { color("#5d6d7e") standhalter(); translate([18,0,68.1+25]) sg90(); translate([0,0,55]) color(ROT) servo_teller(); translate([0,0,80]) dt_zu_fzg() kopf(14); }
