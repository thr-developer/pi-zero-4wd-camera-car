// Runde Abdeckscheibe am Dreh-Servo (Servo 1) – ENTWURF 2026-11-27, 2026-11-28 mit Gleitring (Stand davor: servo_teller_vor_gleitring.scad)
// Nutzer: "hier kommt noch ein runder teller an den servo1. für die optik"
// Steht fest (dreht nicht mit), sitzt auf der Oberseite des Servogehäuses.
// v2 (Nutzer: "mach doch einfach eine runde platte rauf. der durchgang für das kabel ist dann 360 grad"): schlichte Scheibe ohne Schlitz, Ø67 (zuerst Ø44, dann Ø60);
// zwischen Scheibe (r 33,5) und Haubenöffnung (r 38,5) bleibt ein Ring 5 breit rundum frei für Flachkabel + Neige-Servokabel (kommen bei r 34,0 … 38,2 vom Ausleger).
// Koordinaten wie Gesamtmodell (+x vorn). Servowelle (18; 0), Servo längs, Gehäuse x 1,1 … 23,9, y ±6,1, Oberseite z 74,9.
pan = [18, 0];
z_servo_oben = 68.1 + 6.8;    // 74,9 (Laschen-Unterseite + Gehäuse über den Laschen)
z_lasche_oben = 68.1 + 2.5;   // 70,6
teller_d = 50;                // r 25 (2026-11-27 Nutzer: Kabelführung nur ca. 5 mm vom Servo): Platte deckt Servo + Laschen (bis r 22,6); Kabelring r 25 … 30 (5 breit) zur Haubenöffnung Ø60
teller_t = 1.2;               // Oberkante z 76,1 = 0,4 über der Haube (75,7); Drehteller-Unterkante 79,4 -> 3,3 Luft
sgL = 22.8; sgB = 12.2; sg_x0 = 1.1; spiel = 0.15; rock_t = 1.2;
rock_unten = z_lasche_oben + 0.4;   // Steckrahmen endet 0,4 über den Laschen
// 2026-11-28 Gleitring (Nutzer: "das hält?" -> Vorschlag Gleitring, "ja" als Entwurf): fester Ring auf der Platte, auf dem sich der Drehteller abstützt.
// Drehteller-Unterkante z 79,4; Ring endet 0,2 darunter (z 79,2) -> im Normalbetrieb kein Kontakt, bei Stößen/Kippen liegt der Teller auf dem Ring statt am Servolager.
// r 9,2 … 11,2: außerhalb von Getriebekopf Ø12,4 und Nebenkuppel (bis r 8,8); Drehteller ist in Querrichtung ±10 breit, deckt den Ring an jeder Drehstellung zum großen Teil.
gleitring = true;
ring_ri = 19;  ring_ra = 21;   // 2026-11-29 Prüfung: vorher r 9,2 … 11,2 (STL 2026-11-29, Stand servo_teller_stand_stl_2026-11-29.scad) lag genau unter den Köpfen der Hornschrauben (r 10, von unten durch das Horn in den Drehteller) -> Kollision. Jetzt außerhalb der Horn-Spitzen (r 17,65); liegt unter der mitdrehenden Deckscheibe Ø66, daher in jeder Stellung abgedeckt
ring_oben = 79.4 - 0.2;       // 79,2
ring_fase = 0.4;              // obere Kanten gefast (gleitet besser, kein Elefantenfuß-Grat)
module servo_teller() difference() {
    union() {
        translate([pan[0], pan[1], z_servo_oben]) cylinder(d=teller_d, h=teller_t, $fn=160);
        // Steckrahmen über das Servogehäuse (Reibschluss, 0,15 Spiel je Seite)
        translate([sg_x0 - spiel - rock_t, -sgB/2 - spiel - rock_t, rock_unten]) cube([sgL + 2*(spiel+rock_t), sgB + 2*(spiel+rock_t), z_servo_oben - rock_unten + 0.01]);
        // Gleitring
        if (gleitring) translate([pan[0], pan[1], z_servo_oben + teller_t - 0.01]) rotate_extrude($fn=96)
            polygon([[ring_ri, 0], [ring_ra, 0], [ring_ra, ring_oben - (z_servo_oben + teller_t) - ring_fase + 0.01], [ring_ra - ring_fase, ring_oben - (z_servo_oben + teller_t) + 0.01], [ring_ri + ring_fase, ring_oben - (z_servo_oben + teller_t) + 0.01], [ring_ri, ring_oben - (z_servo_oben + teller_t) - ring_fase + 0.01]]);
    }
    translate([sg_x0 - spiel, -sgB/2 - spiel, rock_unten - 1]) cube([sgL + 2*spiel, sgB + 2*spiel, z_servo_oben - rock_unten + 1]);
    // Loch für Getriebekopf Ø11,8 (+0,6) und Nebenkuppel Ø5 bei 6 hinter der Welle
    translate([0,0,z_servo_oben - 1]) linear_extrude(teller_t + 2) hull() {
        translate(pan) circle(d=12.4, $fn=48);
        translate([pan[0]-6, pan[1]]) circle(d=5.6, $fn=24);
    }
}
if (zeige_teller) servo_teller();
zeige_teller = true;
