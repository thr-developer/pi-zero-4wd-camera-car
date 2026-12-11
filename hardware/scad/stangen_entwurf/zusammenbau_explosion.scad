use <../entwurf_v3c_rund.scad>
use <tt_motor_modell.scad>
E = 1;
labels = false;
O = [0, 40, 70, 95, 110, 125, 142];
function o(i) = E*O[i];
step = 7;      // wie viele Schichten
nh = [for (sx=[-1,1], sy=[-1,1], x=[19,55]) [sx*x, sy*53.7]];
posts = [[81.3,45],[81.3,-45],[-81.3,45],[-81.3,-45],[0,53.7],[0,-53.7]];
l298_pos = [[-35, -23.5], [-35, 23.5]];
module screw(l, d=3, head=5.5, hh=2) { color("#8a8f98") { cylinder(d=d, h=l, $fn=16); translate([0,0,l]) cylinder(d=head, h=hh, $fn=20);} }
module csk(l) { color("#8a8f98") { translate([0,0,1.7]) cylinder(d=3, h=l-1.7, $fn=16); cylinder(d1=6, d2=3, h=1.7, $fn=20);} }
module nut() color("#8a8f98") cylinder(d=6.0, h=2.4, $fn=6);
// 1 Grundgerüst
if (step>=1) color("SteelBlue") base();
// 2 Schaum unten
if (step>=2) translate([0,0,o(1)]) color("#222") for (sx=[-1,1], sy=[-1,1]) translate([sx>0 ? 7.2 : -72.2, sy*53.7 - 10, 4.5]) cube([65, 20, 4]);
// 3 Motoren
if (step>=3) translate([0,0,o(2)]) for (sx=[-1,1], sy=[-1,1]) translate([sx*72.2, sy*53.7, 8.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) tt_motor_modell();
// 4 Schaum oben
if (step>=4) translate([0,0,o(3)]) color("#222") for (sx=[-1,1], sy=[-1,1]) translate([sx>0 ? 7.2 : -72.2, sy*53.7 - 10, 31.5]) cube([65, 20, 4]);
// 5 Motordeckel + Senkkopfschrauben (von unten)
if (step>=5) translate([0,0,o(4)]) {
    color("tomato") for (sx=[-1,1], sy=[-1,1]) translate([0,0,35.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) motordeckel();
}
// 6 Deck + Muttern + Deckschrauben
if (step>=6) translate([0,0,o(5)]) {
    color("orange") translate([0,0,38]) deck();
    for (p=posts) translate([p[0],p[1],40.5 + E*8]) screw(10);
}
// 7 Elektronik
if (step>=7) translate([0,0,o(6)]) translate([0,0,38]) {
    for (p=l298_pos) color("red") translate([p[0],p[1],2.5+5+27/2]) cube([43,43,27], center=true);
    color("green") translate([60.8,0,2.5+5+2.5]) cube([30,65,5], center=true);
    color("purple") translate([9,0,2.5+5]) cube([13,32,10], center=true);
}

module lab(z, t) color("black") translate([-150, 0, z]) rotate([90,0,0]) linear_extrude(0.5) text(t, size=7, halign="right", valign="center", font="Liberation Sans:style=Bold");
if (labels) {
  lab(20, "1 Grundgerüst");
  lab(o(1)+6.5, "2 Schaum unten (4 mm)");
  lab(o(2)+20, "3 Motoren (von oben einlegen)");
  lab(o(3)+33.5, "4 Schaum oben (4 mm)");
  lab(o(4)+38, "5 Motordeckel (mit Stiften, ohne Schrauben)");
  lab(o(5)+44, "6 Oberdeck + 6x M3x10 in die Stützen");
  lab(o(6)+52, "7 L298N, PD-Trigger, Pi Zero");
}
