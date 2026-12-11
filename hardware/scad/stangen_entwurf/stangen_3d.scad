// 3D-Ansicht der vier Stangenprofile (je 20 mm lang, liegend wie gedruckt)
include <profile.scad>
P = [profil_A, profil_B, profil_C, profil_D];
for (i=[0:3]) translate([i*7, 0, 0]) rotate([90,0,0]) linear_extrude(20) polygon(P[i]);
color("#555") translate([-4,-22,-0.3]) cube([29, 24, 0.3]);
