// Explosionsbild Gesamtfahrzeug + Kameramodul, Stand 28.11. (nur Darstellung, keine Konstruktionsänderung)
use <../entwurf_v3c_rund.scad>
use <tt_motor_modell.scad>
use <sg90_modell.scad>
use <haube_entwurf.scad>
use <servo_halter.scad>
use <servo_teller.scad>
use <drehteller_schlank.scad>
use <powerbank_behaelter.scad>
use <kamera_gehaeuse_wippe.scad>
modus = "gesamt";   // "gesamt" | "kamera"
nur = "";           // Gruppe einzeln (für Beschriftungs-Position), "" = alles
E = 1;              // Explosionsfaktor
$fn = 32;
kopfteile = ["dt","servo2","wippe","kamera","gehaeuse","achse"];
chassisteile = ["unterbau","deck","deckel","haube","schr_haube","lade"];
function zeig(g) = nur=="" || nur==g || (nur=="kopf" && [for (t=kopfteile) if (t==g) 1]!=[]) || (nur=="ohne_chassis" && [for (t=chassisteile) if (t==g) 1]==[]) || (nur=="unterbau_deck" && [for (t=["deckel","haube","schr_haube","lade"]) if (t==g) 1]==[]);
y_mc = 61.7; wheel_y = 85.4; shaft_x = 59.2; wheel_d = 65;
pan = [18, 0]; z_dt = 79.4;
module schraube(l, d, k=5.5, kh=2) color("#9aa0a8") { cylinder(d=d, h=l, $fn=16); translate([0,0,l]) cylinder(d=k, h=kh, $fn=20); }
// --- Kameramodul in Drehteller-Koordinaten (STL des Nutzers), e = Explosionsabstand innerhalb des Moduls
module dt_zu_fzg() translate([pan[0], pan[1], z_dt]) rotate([0,0,-90]) translate([-12.75, -11.5, 0]) children();
module wippe_zu_dt(dx=0, dz=0) translate([10.3 + dx, 1.5, 28.2 + dz]) rotate([-90,0,0]) children();
module kamerakopf(e) {
    // Drehteller + Gabel
    if (zeig("dt")) color("#e67e22") drehteller_schlank();
    // Neige-Servo (Servo 2) links außen, Welle +x
    if (zeig("servo2")) translate([-16.2 - 1.6*e, 11.5, 28.2]) rotate([0,90,0]) rotate([0,0,180]) sg90();
    if (zeig("schr_servo2")) for (z=[8.95, 36.45]) translate([-20 - 2.4*e, 11.5, z]) rotate([0,90,0]) schraube(8, 2, 3.8, 1.2);
    // Wippe + Kamera + Gehäuse, zusammen nach oben/vorn
    translate([0, 1.3*e, 0.9*e]) {
        if (zeig("wippe")) wippe_zu_dt() color("#f5b041") import("../kamerakopf_nutzer/3_kamerawippe.stl");
        if (zeig("kamera")) translate([0, 0.5*e, 0]) wippe_zu_dt() kamera_dummy();
        if (zeig("gehaeuse")) translate([0, 1.0*e, 0]) wippe_zu_dt() color("#c0392b") kamera_gehaeuse();
        if (zeig("schr_kamera")) translate([0, 1.35*e, 0]) wippe_zu_dt() for (p=[[-10,-7.46],[11,-7.46],[-10,5.04],[11,5.04]]) translate([p[0],p[1],3.6]) schraube(12, 2, 4, 1.2);
    }
    // Achsschraube M3 x 12 rechts
    if (zeig("achse")) translate([36 + 1.6*e, 11.5, 28.2]) rotate([0,-90,0]) schraube(12, 3, 5.7, 1.65);
}
// ---------------- Gesamtfahrzeug ----------------
module gesamt() {
    k = 34*E;   // Grundabstand
    if (zeig("unterbau")) color("#c8ccd2") base();
    if (zeig("schaum_u")) translate([0,0,0.5*k]) color("#222") for (sx=[-1,1], sy=[-1,1]) translate([sx>0 ? 7.2 : -72.2, sy*y_mc - 10, 4.5]) cube([65, 20, 4]);
    if (zeig("motoren")) translate([0,0,1.2*k]) for (sx=[-1,1], sy=[-1,1]) translate([sx*72.2, sy*y_mc, 8.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) tt_motor_modell();
    if (zeig("raeder")) for (sx=[-1,1], sy=[-1,1]) translate([sx*shaft_x, sy*(wheel_y + 1.6*k), 20 + 1.2*k]) rotate([90,0,0]) {
        color("#333") difference() { cylinder(d=wheel_d, h=26, center=true, $fn=60); cylinder(d=wheel_d-22, h=30, center=true, $fn=40); }
        color("#f1c40f") cylinder(d=wheel_d-22, h=20, center=true, $fn=40);
    }
    if (zeig("schaum_o")) translate([0,0,1.9*k]) color("#222") for (sx=[-1,1], sy=[-1,1]) translate([sx>0 ? 7.2 : -72.2, sy*y_mc - 10, 31.5]) cube([65, 20, 4]);
    if (zeig("deckel")) translate([0,0,2.4*k]) color("tomato") for (sx=[-1,1], sy=[-1,1]) translate([0,0,35.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) motordeckel();
    translate([-2.4*k, 0, 0]) translate([-13.9, 0, 3.5]) { if (zeig("lade")) color("#2e86c1") behaelter(); if (zeig("powerbank")) color("#1b2631") translate([-85.3+1.6+4.4, -35, 1.6+4.4]) cube([115,70,25]); }
    if (zeig("deck")) translate([0,0,3.0*k]) color("orange") translate([0,0,38]) deck();
    // Elektronik auf dem Deck
    translate([0,0,3.7*k + 38]) {
        if (zeig("l298n")) for (y=[-23.5, 23.5]) color("red") translate([-45, y, 2.5+5+13.5]) cube([43,43,27], center=true);
        if (zeig("pd")) color("purple") translate([72, 0, 2.5+5]) cube([13,32,10], center=true);
        if (zeig("pi")) color("green") translate([18, 0, 2.5+5+0.8]) cube([65,30,1.6], center=true);
    }
    if (zeig("halter")) translate([0,0,4.7*k]) color("#8e9aa6") servo_halter();
    if (zeig("schr_halter")) translate([0,0,5.2*k]) for (dx=[-29,29], dy=[-11.5,11.5]) translate([18+dx, dy, 54.1-16]) schraube(16, 2.5, 4.5, 1.8);
    if (zeig("servo1")) translate([0,0,5.6*k]) translate([18, 0, 68.1]) sg90();
    if (zeig("haube")) translate([0,0,6.6*k]) color("#c0392b") haube();
    if (zeig("schr_haube")) translate([0,0,7.3*k]) for (p=[[81.3,53],[81.3,-53],[-81.3,53],[-81.3,-53],[0,61.7],[0,-61.7]]) translate([p[0],p[1],30.5]) schraube(12, 3);
    if (zeig("teller")) translate([0,0,7.9*k]) color("#7f8c8d") servo_teller();
    translate([0,0,8.7*k]) dt_zu_fzg() kamerakopf(0);
}
if (modus=="gesamt") gesamt();
else kamerakopf_explodiert();
// ---------------- nur Kameramodul ----------------
module kamerakopf_explodiert() {
    e = 22*E;
    // Servo-Halter + Schrauben + Dreh-Servo + Platte in Fahrzeugkoordinaten, ab Pi-Oberseite
    if (zeig("pi")) color("green") translate([18, 0, 46.3]) cube([65,30,1.6], center=true);
    if (zeig("halter")) translate([0,0,1*e]) color("#8e9aa6") servo_halter();
    if (zeig("schr_halter")) translate([0,0,1.9*e]) for (dx=[-29,29], dy=[-11.5,11.5]) translate([18+dx, dy, 54.1-16]) schraube(16, 2.5, 4.5, 1.8);
    if (zeig("servo1")) translate([0,0,2.6*e]) translate([18, 0, 68.1]) sg90();
    if (zeig("schr_servo1")) translate([0,0,3.3*e]) for (x=[-1.25, 26.25]) translate([x, 0, 70.6]) schraube(8, 2, 3.8, 1.2);
    if (zeig("teller")) translate([0,0,4.1*e]) color("#7f8c8d") servo_teller();
    translate([0,0,5.3*e]) dt_zu_fzg() kamerakopf(e);
}
