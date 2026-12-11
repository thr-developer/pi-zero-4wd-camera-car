zeige_modell = true;
// Skizze TT-Getriebemotor (gelb, Doppelwelle) nach Fotos des Nutzers, 2026-11-26
// Ursprung: Getriebe-Stirnseite (Radseite weg vom Motor) x=0, Mitte y=0, Unterseite z=0; Motor zeigt nach -x.
// Gemessen (Nutzer): Gesamt 65 x 20 x 23. Alles andere ANGENOMMEN (Standard-TT / 130er-Motor).
gb_l = 42;  b = 20;  h = 23;          // Getriebe: Länge, Breite (Wellenrichtung y), Höhe
w_x = 11;  w_z = 11.5;  w_d = 5.4;  w_flat = 3.7;  w_len = 9;   // Welle (D-Profil), Abstand vom Getriebeende, Höhe
can_d = 20; can_flat = 15; can_l = 20; cap_l = 3;              // Motor 130er: rund 20 (in Wellenrichtung y), Abflachung 15 (Flachseiten oben/unten)
boss_d = 6; boss_h = 1.5;            // Lagerspitze an der Kappe
tab_w = 3; tab_t = 0.5; tab_out = 1.5;  // Lötfahnen: beide seitlich auf der vom Rad abgewandten Seite (übereinander, Abstand 5 angenommen, schwarz oben)
$fn = 48;
module can_profile(d=can_d, f=can_flat) intersection() { circle(d=d); square([d+2, f], center=true); }   // in (y,z)-Ebene: rund in y, flach in z
module tt_motor_modell() {
    // Getriebe
    color("gold") hull() for (x=[-gb_l+2, -2], z=[2, h-2]) translate([x, 0, z]) rotate([90,0,0]) cylinder(r=2, h=b, center=true);
    // Lagerbund + Welle beidseitig
    for (s=[-1,1]) {
        color("gold") translate([-w_x, s*b/2, w_z]) rotate([-s*90,0,0]) cylinder(d=8, h=1);
        color("white") translate([-w_x, s*(b/2 + 1), w_z]) rotate([-s*90,0,0])
            linear_extrude(w_len) intersection() { circle(d=w_d); square([w_d, w_flat], center=true); }
    }
    // Motor-Becher (silber), Kappe (schwarz)
    color("silver") translate([-gb_l + 0.1, 0, w_z]) rotate([0,-90,0]) rotate([0,0,90]) linear_extrude(can_l + 0.1) rotate([0,0,90]) can_profile();
    color("#222") translate([-gb_l - can_l + 0.1, 0, w_z]) rotate([0,-90,0]) rotate([0,0,90]) linear_extrude(cap_l + 0.1) rotate([0,0,90]) can_profile(can_d - 0.6, can_flat - 0.6);
    // Lagerspitze
    color("#555") translate([-gb_l - can_l - cap_l + 0.1, 0, w_z]) rotate([0,-90,0]) cylinder(d=boss_d, h=boss_h);
    // Klarsicht-Halteklammer
    color("white", 0.45) translate([-gb_l - 6, 0, w_z]) rotate([0,-90,0]) rotate([0,0,90]) linear_extrude(4) rotate([0,0,90]) can_profile(can_d + 1.6, can_flat + 1.6);
    // Lötfahnen: BEIDE auf der vom Rad abgewandten Seite (-y = zur Fahrzeugmitte), Nutzer 2026-11-26
    for (dz=[2.5,-2.5]) {
        yt = -can_d/2;
        color("#c9a227") translate([-gb_l - can_l - 1, yt - tab_out, w_z + dz - tab_w/2]) cube([tab_t + 2, tab_out, tab_w]);
        color("#c0c0c0") translate([-gb_l - can_l, yt - tab_out*0.6, w_z + dz]) sphere(d=2.4);
        color(dz>0 ? "black" : "red") translate([-gb_l - can_l, yt - tab_out*0.6, w_z + dz]) rotate([0,-90,0]) cylinder(d=1.6, h=12);
    }
}
if (zeige_modell) tt_motor_modell();
