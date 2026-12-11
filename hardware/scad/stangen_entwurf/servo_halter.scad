// Servo-Halter v2 (materialsparend) für den Dreh-Servo (SG92R) auf den 4 Pi-Stehern – ENTWURF 2026-11-27
// Nutzer: "prüfe diesen aufbau auf stabilität und baue ihn mit wenig materialverbrauch", dann zu v1 (4,55 cm³): "viel materialschonender bauen".
// v1 (Hülle rund um den Servo) liegt als servo_halter_v1_huelse.scad daneben.
// Prinzip v2: keine Hülle mehr. Der Servo hängt nur an seinen 2 Laschen auf 2 Säulen; die Säulen stehen auf einem flachen Rahmen,
// der auf die 4 Stifte über den Pi-Löchern gesteckt wird. Das Servogehäuse selbst verbindet die beiden Säulen oben.
// Aufbau: Oberdeck -> Pi Zero auf die 4 Abstandhalter -> dieser Halter -> 4 × M2,5 × 16 von oben durch Bein + Pi in die Abstandhalter -> Servo (2× M2-Blechschraube) -> Kamerakopf.
// Koordinaten wie Gesamtmodell (+x vorn). Pi-Oberseite z 47,1, Laschen-Unterseite Servo z 68,1 (Kamerahöhe unverändert).
include <../entwurf_v3c_rund.scad>
part = "keins";

pan_xy    = [18, 0];
z_pi_oben = 45.5 + 1.6;       // 47,1
z_lasche  = 68.1;
sgL = 22.8; sgB = 12.2; sg_welle = 5.9; sg_loch = 27.5; spiel = 0.3;
sg_x0 = pan_xy[0] + sg_welle - sgL;    // 1,1  Gehäuse hinten (Kabelseite)
sg_x1 = pan_xy[0] + sg_welle;          // 23,9
sg_xm = (sg_x0 + sg_x1)/2;             // 12,5
loch_h = sg_xm - sg_loch/2;            // -1,25 hinteres Laschenloch
loch_v = sg_xm + sg_loch/2;            // 26,25 vorderes Laschenloch
// Rahmen: 4 mm über der Pi-Oberseite (höchste Bauteile oben auf dem Zero ca. 3,3: Mini-HDMI)
z_r0 = z_pi_oben + 4;  z_r1 = z_r0 + 3;      // 51,1 … 54,1
bein_d = 5.5;  schraub_loch = 2.8;   // 2026-11-27 Nutzer: 4 Schrauben M2,5 × 16 statt Stiften (Durchgangsloch, Kopf liegt oben auf dem Bein z 54,1, Spitze z 38,1)
stab = 3;                                    // Stabbreite Rahmen
// Säulen unter den Laschen
saeule_x = 5;                                // Tiefe in x (innen bündig mit Servo-Stirn + Spiel)
saeule_y = 6;                                // vordere Säule: 6 breit (y ±3)
portal_y = 12;  portal_steg = 3.5;           // hintere Säule als Portal (Kabel geht unten durch): 2 Beine je 3,5, oben Brücke
bruecke_h = 4;
function beine() = [for (dx=[-1,1], dy=[-1,1]) [pi_pos[0]+dx*pi_holes[0]/2, pi_pos[1]+dy*pi_holes[1]/2]];
xh = beine()[0][0];  xv = beine()[3][0];     // -11 / 47
sh0 = sg_x0 - spiel - saeule_x;  sh1 = sg_x0 - spiel;   // hintere Säule x -4,2 … 0,8
sv0 = sg_x1 + spiel;  sv1 = sg_x1 + spiel + saeule_x;   // vordere Säule x 24,2 … 29,2

module servo_halter() difference() {
    union() {
        // 4 Beine über den Pi-Löchern
        for (p=beine()) translate([p[0],p[1],z_pi_oben]) cylinder(d=bein_d, h=z_r1 - z_pi_oben, $fn=32);
        // 2 Querstäbe über den Pi-Enden
        for (x=[xh, xv]) hull() for (s=[-1,1]) translate([x, s*pi_holes[1]/2, z_r0]) cylinder(d=stab, h=z_r1-z_r0, $fn=20);
        // vorn: 1 Mittelstab vom Querstab zur vorderen Säule
        translate([sv0, -stab/2, z_r0]) cube([xv - sv0, stab, z_r1-z_r0]);
        // hinten: 2 Stäbe y ±4,25 (Kabel geht in der Mitte durch)
        for (s=[-1,1]) translate([xh, s*(portal_y/2 - portal_steg/2) - stab/2, z_r0]) cube([sh1 - xh, stab, z_r1-z_r0]);
        // Verbindung unter dem Servo (Mitte, 3 breit, z 49,1 … 52,0: 2 mm über dem Pi, 0,2 unter dem Servo) verbindet hinteren und vorderen Teil
        translate([sh0, -stab/2, z_pi_oben + 2]) cube([sv1 - sh0, stab, 52.0 - (z_pi_oben + 2)]);
        translate([sv0, -stab/2, z_pi_oben + 2]) cube([saeule_x, stab, z_r0 - (z_pi_oben + 2) + 0.01]);
        translate([sh0, -portal_y/2, z_pi_oben + 2]) cube([saeule_x, portal_y, z_r0 - (z_pi_oben + 2) + 0.01]);   // Sockel unter dem Portal
        // vordere Säule
        translate([sv0, -saeule_y/2, z_r0]) cube([saeule_x, saeule_y, z_lasche - z_r0]);
        // hintere Säule als Portal
        for (s=[-1,1]) translate([sh0, s>0 ? portal_y/2 - portal_steg : -portal_y/2, z_r0]) cube([saeule_x, portal_steg, z_lasche - z_r0]);
        translate([sh0, -portal_y/2, z_lasche - bruecke_h]) cube([saeule_x, portal_y, bruecke_h]);
    }
    // Laschen-Schraublöcher Ø1,6 (M2-Blechschraube), 6 tief
    for (x=[loch_h, loch_v]) translate([x, 0, z_lasche - 6]) cylinder(d=1.6, h=7, $fn=12);
    // Durchgangslöcher für M2,5 × 16 (durch Bein + Pi in den Abstandhalter, Loch Ø2,1 dort durchgehend)
    for (p=beine()) translate([p[0],p[1],z_pi_oben - 1]) cylinder(d=schraub_loch, h=20, $fn=20);
}
if (zeige_halter) servo_halter();
zeige_halter = true;
