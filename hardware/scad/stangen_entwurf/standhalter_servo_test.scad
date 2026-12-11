// Standhalterung für den Dreh-Servo (SG92R) zum Testen des Kamerakopfs – ENTWURF 2026-11-30
// Nutzer: "dann drucken wir den gesamten kameraaufbau. Zum testen baue auch eine verschraubbare Standhalterung für den unteren Servo."
// Nutzer: "nicht anpassen!" -> Servo-Maße und Anschluss wie im bestehenden Servo-Halter (servo_halter.scad), nichts an den anderen Teilen geändert.
// Gleicher Servo-Anschluss wie Servo-Halter: Laschen auf 2 Säulen, 2 × M2-Blechschraube in Löcher Ø1,6 (Lochabstand 27,5), hintere Säule als Portal fürs Kabel.
// Statt auf dem Pi steht die Halterung auf einer Grundplatte (Stangenrahmen) mit 4 Schraublöchern zum Festschrauben (z. B. auf ein Brett).
// Koordinaten wie Gesamtmodell: Pan-Achse (18; 0), Laschen-Unterseite z 68,1 -> Abdeckplatte, Drehteller und Kamerakopf sitzen genau wie im Auto.
pan = [18, 0];
z_lasche = 68.1;
sgL = 22.8; sg_welle = 5.9; sg_loch = 27.5; spiel = 0.3; sg_unter = 15.9;
sg_x0 = pan[0] + sg_welle - sgL;   // 1,1
sg_x1 = pan[0] + sg_welle;         // 23,9
sg_xm = (sg_x0 + sg_x1)/2;         // 12,5
loch_h = sg_xm - sg_loch/2;  loch_v = sg_xm + sg_loch/2;   // -1,25 / 26,25
saeule_x = 5;  saeule_y = 6;  portal_y = 12;  portal_steg = 3.5;  bruecke_h = 4;
sh0 = sg_x0 - spiel - saeule_x;  sh1 = sg_x0 - spiel;      // -4,2 … 0,8
sv0 = sg_x1 + spiel;  sv1 = sv0 + saeule_x;                // 24,2 … 29,2
// v2 (Nutzer 2026-11-30: "minimales material für die halterung"): statt Rahmen ein H aus Stangen (v1 mit Rahmen: standhalter_servo_test_v1_rahmen.scad, 8,39 cm³).
// 2 Querstangen genau unter den Säulen mit je 2 Schraubaugen an den Enden, 1 Längsstange dazwischen; nur Querrippen an den Säulen.
rahmen_t = 3;  z_b1 = z_lasche - sg_unter - 2;  z_b0 = z_b1 - rahmen_t;   // 47,2 … 50,2 (2 unter der Servo-Unterkante 52,2)
stab = 4;                          // Stangenbreite
quer_y = 18;                       // Schraublöcher bei y ±18
auge_d = 9;                        // Schraubauge
loch_d = 4.5; senk_d = 8.5;        // Holzschraube Ø4 (Senkkopf) bzw. M4
xq = [(sh0+sh1)/2, (sv0+sv1)/2];   // Querstangen-Mitte x -1,7 / 26,7
loecher = [for (x=xq, y=[-quer_y, quer_y]) [x, y]];
rippe_h = 8;  rippe_l = 8;         // Querrippen 3 dick
module standhalter() difference() {
    union() {
        // 2 Querstangen mit Schraubaugen
        for (x=xq) hull() for (y=[-quer_y, quer_y]) translate([x, y, z_b0]) cylinder(d=stab, h=rahmen_t, $fn=24);
        for (p=loecher) translate([p[0], p[1], z_b0]) cylinder(d=auge_d, h=rahmen_t, $fn=40);
        // Längsstange zwischen den Säulen
        translate([xq[0], -stab/2, z_b0]) cube([xq[1]-xq[0], stab, rahmen_t]);
        // vordere Säule
        translate([sv0, -saeule_y/2, z_b1-0.01]) cube([saeule_x, saeule_y, z_lasche - z_b1 + 0.01]);
        // hintere Säule als Portal (Kabel unten durch)
        for (s=[-1,1]) translate([sh0, s>0 ? portal_y/2 - portal_steg : -portal_y/2, z_b1-0.01]) cube([saeule_x, portal_steg, z_lasche - z_b1 + 0.01]);
        translate([sh0, -portal_y/2, z_lasche - bruecke_h]) cube([saeule_x, portal_y, bruecke_h]);
        // Querrippen an den Säulen (Dreiecke 3 dick, mittig auf der Querstange)
        for (c=[[xq[0], portal_y/2], [xq[1], saeule_y/2]], s=[-1,1]) translate([c[0]-1.5, 0, 0]) rotate([90,0,90]) linear_extrude(3)
            polygon([[s*(c[1]-0.01), z_b1-0.01], [s*(c[1]+rippe_l), z_b1-0.01], [s*(c[1]-0.01), z_b1+rippe_h]]);
    }
    // Laschen-Schraublöcher Ø1,6, 6 tief
    for (x=[loch_h, loch_v]) translate([x, 0, z_lasche - 6]) cylinder(d=1.6, h=7, $fn=12);
    // Schraublöcher mit Senkung oben
    for (p=loecher) {
        translate([p[0], p[1], z_b0-1]) cylinder(d=loch_d, h=rahmen_t+2, $fn=24);
        translate([p[0], p[1], z_b1 - (senk_d-loch_d)/2]) cylinder(d1=loch_d, d2=senk_d, h=(senk_d-loch_d)/2 + 0.01, $fn=32);
    }
}
if (zeige_stand) standhalter();
zeige_stand = true;
