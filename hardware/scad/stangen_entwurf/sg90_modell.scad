// SG90 Micro Servo 9 g (Standardmaße Datenblatt, Nutzerfoto 2026-11-26), Skizze
// Ursprung: Wellenachse, z = 0 = Unterseite der Befestigungslaschen (Auflageebene)
// Gehäuse erstreckt sich von der Welle nach -x
zeige_sg90 = true;
sg_L = 22.8;  sg_B = 12.2;  sg_H = 22.7;   // Gehäuse
sg_unter = 15.9;          // Gehäuse unterhalb der Laschen
sg_lasche_L = 32.5; sg_lasche_t = 2.5;
sg_loch_a = 27.7; sg_loch_d = 2.0;
sg_welle_rand = 5.9;      // Wellenachse ab Gehäuse-Stirn
sg_xm = sg_welle_rand - sg_L/2;   // Gehäusemitte relativ zur Welle (-5,5)
module sg90() {
    color("#3a5bd9", 0.9) difference() {
        union() {
            translate([sg_welle_rand - sg_L, -sg_B/2, -sg_unter]) cube([sg_L, sg_B, sg_H]);
            translate([sg_xm - sg_lasche_L/2, -sg_B/2, 0]) cube([sg_lasche_L, sg_B, sg_lasche_t]);
            translate([0,0,sg_H - sg_unter]) cylinder(d=11.8, h=4, $fn=40);
            translate([-6,0,sg_H - sg_unter]) cylinder(d=5, h=4, $fn=24);
        }
        for (s=[-1,1]) translate([sg_xm + s*sg_loch_a/2, 0, -1]) cylinder(d=sg_loch_d, h=5, $fn=16);
    }
    color("white") translate([0,0,sg_H - sg_unter + 4]) cylinder(d=4.8, h=3, $fn=24);
    // Kabel (braun, rot, orange) an der Stirn gegenüber der Welle, ca. 4 über Unterkante
    for (i=[0:2]) color(["#6b3e1e","red","orange"][i]) translate([sg_welle_rand - sg_L - 6, -1.3 + i*1.3, -sg_unter + 4]) rotate([0,90,0]) cylinder(d=1.2, h=6.5, $fn=8);
}
if (zeige_sg90) sg90();
