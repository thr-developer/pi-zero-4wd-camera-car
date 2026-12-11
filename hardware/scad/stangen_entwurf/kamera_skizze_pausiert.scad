// =====================================================================
// Modellauto-Chassis v3c – ENTWURF Stangengerüst, runde Stangen, hohe Längsholme, verankerte Stützen
// Alle Teile flach druckbar, ohne Stützmaterial. Material: PETG
// part = "base" | "deck" | "assembly"
// =====================================================================
part = "assembly";
include <profil_b_flach.scad>
include <profil_b_hoch.scad>
include <profil_b_mittel.scad>
$fn = 32;
eps = 0.01;

// ---------- Bauteile ----------
wheel_d = 67;                                  // Reifendurchmesser (vom Nutzer)
motor = [65, 20, 23];  shaft_from_end = 11;  shaft_h = 11.5;
bank  = [115, 70, 25];
l298  = [43, 43, 27];  l298_holes = 37;
pi_size = [65, 30];    pi_holes = [58, 23];
pd_size = [32, 13, 10];                       // USB-PD-Trigger (geschätzt)

// ---------- Gerüst ----------
bar_w = 3;        // Stangenbreite
bar_h = 2.5;      // Stangenhöhe Unterteil
clr   = 0.4;
center_gap = 10;
stop_t = 2;

L  = 2*motor[0] + center_gap + 2*stop_t + 2*clr;   // ~144.8
pw = motor[1] + clr;                               // Motorbreite + Spiel
y_mi = bank[1]/2 + 5.2;                            // Innenkante Motor (40.2)
y_mo = y_mi + pw;                                  // Außenkante Motor
y_mc = (y_mi + y_mo)/2;
W  = 2*(y_mo + bar_w/2);
x_end = L/2 - bar_w/2;                             // Endtraverse
shaft_x = L/2 - stop_t - clr/2 - shaft_from_end;
post_xy = [x_end-2.5, 28];
post_h  = bank[2] + 3;
post_d  = 6;

// Stange mit Profil B flach (ovaler Tropfen 3 x 2,5 mm, 0,8-mm-Auflage, 45°-Flanken)
module knoten() rotate_extrude($fn=24) polygon(profil_B_halb);
rail_h = 4.5;     // hohe Längsholme (Profil B hoch, 3 x 4,5 mm)
module knoten_hoch() rotate_extrude($fn=24) polygon(profil_B_hoch_halb);
module bar_hoch(p1, p2) {
    d = [p2[0]-p1[0], p2[1]-p1[1]]; len = norm(d); ang = atan2(d[1], d[0]);
    translate([p1[0], p1[1], 0]) rotate([0,0,ang]) rotate([90,0,90]) linear_extrude(len) polygon(profil_B_hoch);
    for (p=[p1,p2]) translate([p[0],p[1],0]) knoten_hoch();
}
module knoten_mittel() rotate_extrude($fn=24) polygon(profil_B_mittel_halb);
module bar_mittel(p1, p2) {   // Streben Unterteil (Profil B mittel, 3 x 3,5 mm)
    d = [p2[0]-p1[0], p2[1]-p1[1]]; len = norm(d); ang = atan2(d[1], d[0]);
    translate([p1[0], p1[1], 0]) rotate([0,0,ang]) rotate([90,0,90]) linear_extrude(len) polygon(profil_B_mittel);
    for (p=[p1,p2]) translate([p[0],p[1],0]) knoten_mittel();
}
module bar(p1, p2, w=bar_w, h=bar_h) {            // Stange zwischen 2 Punkten
    d = [p2[0]-p1[0], p2[1]-p1[1]]; len = norm(d); ang = atan2(d[1], d[0]);
    translate([p1[0], p1[1], 0]) rotate([0,0,ang]) rotate([90,0,90]) linear_extrude(len) polygon(profil_B_flach);
    for (p=[p1,p2]) translate([p[0],p[1],0]) knoten();
}

// =====================================================================
module base() {
    difference() {
        union() {
            // Längsholme unter den Motorkanten
            for (s=[-1,1], y=[y_mi, y_mo]) bar_hoch([-x_end, s*y], [x_end, s*y]);
            // Quertraversen (Ende, Mitte, Kabelbinderpunkte)
            for (x=[-x_end, -35, 0, 35, x_end]) bar_mittel([x, -y_mo], [x, y_mo]);
            // Diagonalen im Powerbank-Feld (Verwindungssteifigkeit)
            for (sx=[-1,1], sy=[-1,1]) bar_mittel([0, sy*y_mi], [sx*x_end, -sy*y_mi]);
            // Motor-Gabeln an der Welle (innen + außen), oben offen
            for (sx=[-1,1], sy=[-1,1], y=[y_mi-0.8, y_mo+0.8], dx=[-6.5, 6.5])
                translate([sx*shaft_x+dx-1.5, sy*y-0.6, 0]) cube([3, 1.2, rail_h+15]);
            // Motor-Endanschläge (Getriebeseite außen, Motorende Mitte)
            for (sx=[-1,1], sy=[-1,1]) {
                translate([sx*(L/2-stop_t/2)-stop_t/2, sy*y_mc-pw/2, 0]) cube([stop_t, pw, rail_h+8]);
                translate([sx*(center_gap/2+0.2)-stop_t/2, sy*y_mc-6, 0]) cube([stop_t, 12, rail_h+6]);
            }
            // Steg unter den Motor-Endanschlägen in der Mitte
            for (sy=[-1,1]) bar_mittel([-center_gap/2-1.5, sy*y_mc], [center_gap/2+1.5, sy*y_mc]);
            // Diagonalstreben zur Verankerung der Stützen
            for (sx=[-1,1], sy=[-1,1]) {
                bar_mittel([sx*post_xy[0], sy*post_xy[1]], [sx*(post_xy[0]-25), sy*y_mi]);   // zum Längsholm
                bar_mittel([sx*post_xy[0], sy*post_xy[1]], [sx*50, sy*(-y_mi + 2*y_mi*50/x_end)]); // zur Diagonale
            }
            // Powerbank-Anschläge
            for (sx=[-1,1], sy=[-1,1]) translate([sx*(bank[0]/2+1.5), sy*25, bar_h/2+3])
                cube([2, 8, bar_h+6], center=true);
            // Stützen fürs Oberdeck
            for (sx=[-1,1], sy=[-1,1]) translate([sx*post_xy[0], sy*post_xy[1], 0]) {
                cylinder(d=post_d, h=bar_h+post_h);
                cylinder(d1=post_d+3, d2=post_d, h=bar_h+4);
            }
        }
        for (sx=[-1,1], sy=[-1,1]) translate([sx*post_xy[0], sy*post_xy[1], bar_h+post_h-10])
            cylinder(d=2.6, h=11);
    }
}

// =====================================================================
deck_L = L - 4;  deck_W = 90;  dbar_h = 2.5;  ring_h = 2.5;
l298_pos = [[-35, -23.5], [-35, 23.5]];
pi_pos   = [deck_L/2 - 25, 0];
pd_pos   = [9, 0];
standoff_h = 5;


// ---------------- Kamera Joy-IT RB-Camera-WW (OV5647, 160°) ----------------
// Maße teils angenommen (Standard-Rev-1.3-Platine), bitte nachmessen:
cam_pcb   = [25, 24];        // Platine B x H
cam_holes = [21, 12.5];      // Lochabstand (M2)
cam_hole_top = 2;            // Lochreihe oben ab Platinenoberkante
cam_lens  = [14, 15];        // Linse Ø / Höhe über Platine (angenommen)
cam_tilt  = -10;             // Neigung in ° (negativ = nach unten)
cam_pivot = [70, 16];        // Drehachse: x auf Deck, Höhe über Deckoberkante
cam_plate_w = 30; cam_plate_t = 2; cam_arm_t = 1.6; cam_arm_len = 9; cam_arm_hole = 5;
cam_standoff = 3.5;
cam_ear_y = cam_plate_w/2 + 0.3 + 0.8;

module teardrop_hole(d, len) {   // Loch entlang y, oben spitz (druckbar ohne Stütze)
    rotate([90,0,0]) linear_extrude(len, center=true)
        hull() { circle(d=d, $fn=24); translate([0, d/2*1.41]) square(0.01, center=true); }
}
// Kamerahalter, Druckausrichtung: Platte flach auf dem Bett, Arme + Abstandshalter nach oben
module cam_holder() {
    hy = [cam_hole_top, cam_hole_top + cam_holes[1]];
    difference() {
        union() {
            translate([-cam_plate_w/2, -1, 0]) cube([cam_plate_w, cam_hole_top+cam_holes[1]+3.5, cam_plate_t]);
            for (sx=[-1,1], y=hy) translate([sx*cam_holes[0]/2, y, 0]) cylinder(d=4.5, h=cam_plate_t+cam_standoff, $fn=20);
            for (sx=[-1,1]) translate([sx*(cam_plate_w/2-cam_arm_t/2)-cam_arm_t/2, cam_pcb[1]/2-6, 0])
                cube([cam_arm_t, 12, cam_plate_t+cam_arm_len]);
        }
        for (sx=[-1,1], y=hy) translate([sx*cam_holes[0]/2, y, 0.6]) cylinder(d=1.8, h=10, $fn=16);
        // Fenster
        translate([-cam_holes[0]/2+3, hy[0]+2.5, -1]) cube([cam_holes[0]-6, cam_holes[1]-5, 5]);
        // Drehachse (M3 selbstschneidend, 2,6 mm)
        for (sx=[-1,1]) translate([sx*(cam_plate_w/2-cam_arm_t/2), cam_pcb[1]/2, cam_plate_t+cam_arm_hole])
            rotate([0,0,90]) rotate([0,90,0]) cylinder(d=2.6, h=4, center=true, $fn=20);
    }
}
module cam_dummy() {   // in Halter-Koordinaten
    translate([-cam_pcb[0]/2, 0, cam_plate_t+cam_standoff]) color("darkgreen") cube([cam_pcb[0], cam_pcb[1], 1]);
    translate([0, cam_hole_top+cam_holes[1]/2, cam_plate_t+cam_standoff+1]) color("black") cylinder(d=cam_lens[0], h=cam_lens[1]-1);
}
// Halter-Koordinaten -> Welt (Platte senkrecht, Arme nach vorn, Platinen-Oberkante oben)
module cam_place() {
    translate([cam_pivot[0], 0, dbar_h + cam_pivot[1]]) rotate([0, -cam_tilt, 0])
        multmatrix([[0,0,1,0],[1,0,0,0],[0,-1,0,0],[0,0,0,1]])
            translate([0, -cam_pcb[1]/2, -(cam_plate_t+cam_arm_hole)]) children();
}
module cam_ears() {   // Lagerböcke auf dem Oberdeck
    for (s=[-1,1]) difference() {
        hull() {
            translate([cam_pivot[0]-5, s*cam_ear_y-0.8, 0]) cube([10, 1.6, dbar_h]);
            translate([cam_pivot[0], s*cam_ear_y, dbar_h+cam_pivot[1]]) rotate([90,0,0]) cylinder(d=7, h=1.6, center=true, $fn=24);
        }
        translate([cam_pivot[0], s*cam_ear_y, dbar_h+cam_pivot[1]]) teardrop_hole(3.3, 5);
    }
    // Steg unter den Lagerböcken
    bar([cam_pivot[0], -cam_ear_y], [cam_pivot[0], cam_ear_y]);
}

module deck() {
    xr = deck_L/2 - bar_w/2;  yr = deck_W/2 - bar_w/2;
    l298_h = [for (p=l298_pos, dx=[-1,1], dy=[-1,1]) [p[0]+dx*l298_holes/2, p[1]+dy*l298_holes/2]];
    pi_h   = [for (dx=[-1,1], dy=[-1,1]) [pi_pos[0]+dx*pi_holes[1]/2, pi_pos[1]+dy*pi_holes[0]/2]];
    posts  = [for (sx=[-1,1], sy=[-1,1]) [sx*post_xy[0], sy*post_xy[1]]];
    difference() {
        union() {
            // Rahmen
            for (s=[-1,1]) { bar([-xr, s*yr], [xr, s*yr], h=ring_h); bar([s*xr, -yr], [s*xr, yr], h=ring_h); }
            // Mittelholm
            bar([-xr, 0], [xr, 0], h=dbar_h);
            // Querstreben unter den Lochreihen
            for (x=[-35-l298_holes/2, -35+l298_holes/2, pi_pos[0]-pi_holes[1]/2, pi_pos[0]+pi_holes[1]/2])
                bar([x, -yr], [x, yr], h=dbar_h);
            // Diagonalen im freien Feld
            for (s=[-1,1]) bar([-35+l298_holes/2, s*yr], [pi_pos[0]-pi_holes[1]/2, -s*yr], h=dbar_h);
            cam_ears();
            // Stützen-Querholme
            for (s=[-1,1]) bar([s*post_xy[0], -yr], [s*post_xy[0], yr], h=dbar_h);
            // Abstandshalter
            for (p=l298_h) translate(p) cylinder(d=6, h=dbar_h+standoff_h);
            for (p=pi_h)   translate(p) cylinder(d=5, h=dbar_h+standoff_h);
            for (p=posts)  translate(p) cylinder(d=7, h=dbar_h);
            // PD-Trigger-Halter: 2 Querbügel mit Seitenanschlägen, Kabelbinder um die Bügel
            for (dy=[-pd_size[0]/4, pd_size[0]/4]) translate([pd_pos[0], dy, 0]) {
                bar([-(pd_size[1]/2+5), 0], [pd_size[1]/2+5, 0], h=dbar_h);
                for (s=[-1,1]) translate([s*(pd_size[1]/2+0.3+0.6), 0, (dbar_h+3)/2])
                    cube([1.2, 4, dbar_h+3], center=true);
            }
        }
        for (p=l298_h) translate([p[0],p[1],0.6]) cylinder(d=2.6, h=20);
        for (p=pi_h)   translate([p[0],p[1],0.6]) cylinder(d=2.1, h=20);
        for (p=posts)  translate([p[0],p[1],-eps]) cylinder(d=3.4, h=20);
    }
}

// =====================================================================
module dummies() {
    for (sx=[-1,1], sy=[-1,1]) color("gold", 0.8)
        translate([sx*(L/2-stop_t-clr/2-motor[0]/2), sy*y_mc, rail_h+motor[2]/2]) cube(motor, center=true);
    for (sx=[-1,1], sy=[-1,1]) color("dimgray")
        translate([sx*shaft_x, sy*(W/2+16), rail_h+shaft_h]) rotate([90,0,0]) cylinder(d=wheel_d, h=26, center=true, $fn=48);
    color("steelblue", 0.8) translate([0,0,bar_h+bank[2]/2]) cube(bank, center=true);
    translate([0,0,bar_h+post_h]) {
        color("orange") deck();
        for (p=l298_pos) color("red") translate([p[0],p[1],dbar_h+standoff_h+l298[2]/2]) cube(l298, center=true);
        color("green") translate([pi_pos[0],pi_pos[1],dbar_h+standoff_h+2.5]) cube([pi_size[1],pi_size[0],5], center=true);
        color("dimgray") cam_place() cam_holder();
        cam_place() cam_dummy();
        color("purple") translate([pd_pos[0],pd_pos[1],dbar_h+pd_size[2]/2]) cube([pd_size[1],pd_size[0],pd_size[2]], center=true);
    }
}

if (part=="base") base();
else if (part=="deck") deck();
else if (part=="cam") cam_holder();
else if (part=="cam_preview") { color("orange") deck(); color("dimgray") cam_place() cam_holder(); cam_place() cam_dummy(); }
else { color("lightgray") base(); dummies(); }
