// Kameragehäuse Joy-IT RB-Camera-WW auf SG90-Servo (Entwurf 2026-11-26)
// Nutzer: "Nimm die WW. Bau auch ein Gehäuse dafür, dass man es auf den Servo 9 g stecken kann"
// Koordinaten: Ursprung = Servowelle, z = 0 = Oberkante Getriebekopf SG90; Kamera blickt nach +x
zeige_kg = "gehaeuse";   // "gehaeuse" | "mit_teilen"
eps = 0.01;
// Kamera (Datenblatt Joy-IT: "Abmessungen 25 x 6 x 20 mm"; Lage Linse/Stecker/Löcher NICHT im Datenblatt)
cam = [6, 25, 20];        // Tiefe x, Breite y, Höhe z
cam_spiel = 0.3;
// Servohorn SG90 (Doppelarm, beiliegend; Maße angenommen, bitte nachmessen)
horn_nabe_d = 7;  horn_nabe_h = 4;    // Nabe auf der Welle
horn_l = 32;  horn_b_innen = 6;  horn_b_aussen = 4;  horn_t = 1.6;   // Arm (quer, in y)
horn_z0 = 0.5;            // Unterkante Nabe über Getriebekopf
horn_spiel = 0.2;
// Gehäuse
wand = 1.6;
sockel_z0 = 1.0;          // Unterseite Sockel (1 mm über Getriebekopf, dreht frei)
dach = 1.6;               // Material über dem Horn
sockel_oben = horn_z0 + horn_nabe_h + dach;   // 6,1
box_x0 = 15;              // Rückwand der Kamerabox ab Welle (Box steht über dem Kabelbogen r 15..25)
rahmen = 2;               // Rand vorn, der die Kamera hält (Fenster = Kamera − 2 × Rand)
band_spalt = [3, 18];     // Kabelschlitz im Boden unter der Kamera (x, y)
schraub_r = 10;  schraub_d = 1.5;   // 2 Sicherungsschrauben durchs Dach in die Horn-Löcher
// Runde Abdeckplatte (Nutzer 2026-11-27: "mach am servo auch eine runde Abdeckplatte, die den Servo abdeckt"):
// Teil des Gehäuses, dreht mit der Kamera, deckt Servo und Haubenöffnung (r 27) von oben ab
platte_r = 30;  platte_t = 1.6;

box_in = [cam[0] + 2*cam_spiel, cam[1] + 2*cam_spiel, cam[2] + cam_spiel];
box_x1 = box_x0 + wand + box_in[0] + wand;          // Vorderkante
function cam_pos() = [box_x0 + wand + cam_spiel, -cam[1]/2, sockel_oben];

module horn(spiel=0) {
    translate([0,0,horn_z0]) cylinder(d=horn_nabe_d + 2*spiel, h=horn_nabe_h + spiel, $fn=40);
    translate([0,0,horn_z0 + horn_nabe_h - horn_t]) linear_extrude(horn_t + spiel)
        hull() for (s=[-1,1]) { circle(d=horn_b_innen + 2*spiel, $fn=30); translate([0, s*(horn_l/2 - horn_b_aussen/2)]) circle(d=horn_b_aussen + 2*spiel, $fn=24); }
}
module sockel_grundriss() hull() {
    for (s=[-1,1]) translate([0, s*(horn_l/2 - horn_b_aussen/2)]) circle(d=horn_b_aussen + 2*horn_spiel + 2*wand + 1, $fn=30);
    translate([-6, -8]) square([1, 16]);
    translate([box_x0, -(box_in[1]/2 + wand)]) square([box_x1 - box_x0, box_in[1] + 2*wand]);
}
module gehaeuse() difference() {
    union() {
        translate([0,0,sockel_z0]) linear_extrude(sockel_oben - sockel_z0) sockel_grundriss();
        translate([0,0,sockel_z0]) cylinder(r=platte_r, h=platte_t, $fn=120);   // Abdeckplatte
        translate([box_x0, -(box_in[1]/2 + wand), sockel_z0]) cube([box_x1 - box_x0, box_in[1] + 2*wand, sockel_oben - sockel_z0 + box_in[2]]);
    }
    // Horn-Aufnahme von unten (aufstecken)
    translate([0,0,-5]) linear_extrude(5 + horn_z0 + horn_nabe_h + horn_spiel) projection() horn(horn_spiel);
    // Zugang zur Hornschraube in der Mitte
    translate([0,0,-1]) cylinder(d=3, h=20, $fn=20);
    // 2 Sicherungsschrauben durch Dach in die Hornarme
    for (s=[-1,1]) translate([0, s*schraub_r, -1]) cylinder(d=schraub_d, h=20, $fn=12);
    // Kamerafach, oben offen (Kamera von oben einschieben)
    translate([box_x0 + wand, -box_in[1]/2, sockel_oben]) cube([box_in[0], box_in[1], box_in[2] + 1]);
    // Fenster vorn
    translate([box_x1 - wand - 1, -(cam[1]/2 - rahmen), sockel_oben + rahmen]) cube([wand + 2, cam[1] - 2*rahmen, 40]);
    // Kabelschlitz im Boden direkt unter der Kamera
    translate([box_x0 + wand + box_in[0]/2 - band_spalt[0]/2, -band_spalt[1]/2, -1]) cube([band_spalt[0], band_spalt[1], 20]);
}
module kamera_dummy() {
    translate(cam_pos()) color("darkgreen") cube(cam);
    translate(cam_pos() + [cam[0], cam[1]/2, cam[2]/2]) rotate([0,90,0]) color("#111") cylinder(d=8, h=2, $fn=30);
}
if (zeige_kg == "gehaeuse") gehaeuse();
else { color("#f39c12") gehaeuse(); color("white") horn(); kamera_dummy(); }
