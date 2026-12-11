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
bank  = [115, 70, 25];        // aktuelle Powerbank (Inui 20000)
bank_max = [170, 82, 32];     // Schacht für größere Powerbanks (L hinten offen, B, H)
l298  = [43, 43, 27];  l298_holes = 37;
pi_size = [65, 30];    pi_holes = [58, 23];
pd_size = [32, 13, 10];                       // ALT: USB-PD-Trigger (geschätzt), Halter vorn x 72 entfällt 2026-11-30
// 303pdsinkC1 (Nutzer 2026-11-30, ca.-Maße): Platine 27 lang (x) × 11 breit (y), Bauhöhe 10; USB-C hinten (zum Heck), 12-V-Ausgang vorn; keine Löcher
pds = [27, 11, 10];  pds_x0 = -85.6;   // Hinterkante 0,2 vor der Haubenrückwand innen (x −85,8)
pds_pcb = 1.6;                         // Annahme Platinendicke
pds_lift = 5;  mp_lift = 5;  mp_pcb = 1.6;
pds_y = -10;   // 2026-11-30 Nutzer "ruhig seitlich": PD-Sink 10 zur Seite (Platz für Heck-HC-SR04)
// 2026-11-30 HC-SR04 ×4 (vorn, hinten, links, rechts), kopfüber (Pins oben, Nutzer). ANNAHMEN: Platine 45 × 20 × 1,6, Kapseln Ø16 × 12 vor der Platine,
// Mittenabstand 26, unten (nach Drehung) 2 Rand frei vorn und hinten. Halter: 3 Nuten (unten + Enden), Rastnase oben, keine Löcher nötig.
hc = [45, 20, 1.6];  hc_kap_l = 12;  hc_kap_a = 26;  hc_z0 = 1;   // Platinen-Unterkante 1 über Deck-Oberseite
hc_innen_x = 85.8;  hc_innen_y = 64.3;  hc_luft = 0.5;              // Haube innen; Kapselspitze 0,5 vor der Innenwand
hc_seite_x = 0;  hc_heck_y = 25;                                    // 2026-11-30: Seiten x 26 -> 0 (bei x 26 sah die vordere Kapsel das Vorderrad); Heck: Mitte y 25 (PD-Sink y −10)
// 2026-11-30 Nutzer: 2 Erweiterungsplätze (Lautsprecher/Mikrofon) "ähnlich wie für Raspberry": 30 × 30 neben dem Pi,
// ANNAHME Lochbild 25 × 25, M2,5 (Kernloch 2,1), Abstandhalter Ø5 × 5 wie beim Pi
erw_pos = [[29, 31], [29, -31]];  erw_loch = 25;   // 2026-11-30 Nutzer "beide": Unterseite mind. 5 über Deck; mp_pcb Annahme
usbc_b = 10;  usbc_h = 4.5;  usbc_z = 1.6 + 1.6;   // Ausschnitt Haube (Annahme: Buchse 8,9 × 3,2, Mitte 3,2 über Deck-Oberseite)
// MP1584EN Step-down (Standardmodul, Quelle Soldered 109023: 22 × 17 × 4, keine Löcher)
mp = [22, 17, 4];  mp_pos = [-6, 26.5];   // Nutzer 2026-11-30 "mp15 näher zum pi": x −17 … 5, y 18 … 35

// ---------- Gerüst ----------
bar_w = 3;        // Stangenbreite
bar_h = 2.5;      // Stangenhöhe Unterteil
clr   = 0.4;
center_gap = 14;                    // Platz für Motorkabel (vom Nutzer 2026-11-26)
stop_t = 2;
tail_x = center_gap/2 - stop_t/2;   // Mitte Motorende-Anschlag (Anlagefläche 0,2 mm vor dem Motor)

L  = 2*motor[0] + center_gap + 2*stop_t + 2*clr;   // ~144.8
pw = motor[1] + clr;                               // Motorbreite + Spiel
verbreit = 8;     // Gerüst je Seite breiter (Nutzer 2026-11-27: "Mach das Gerüst etwas breiter"), damit die inneren Wellenstummel außerhalb des Schachts enden
y_mi = bank_max[1]/2 + 1 + bar_w/2 + verbreit;      // innere Holme / Innenkante Motor (51,5; vorher 43,5)
y_mo = y_mi + pw;                                  // Außenkante Motor
y_mc = (y_mi + y_mo)/2;
W  = 2*(y_mo + bar_w/2);
x_end = L/2 - bar_w/2;                             // Endtraverse
shaft_x = L/2 - stop_t - clr/2 - shaft_from_end;
// Überhang vorn/hinten wie beim Jeep: Stoßstange knapp vor dem Reifen
ueberhang_vor_reifen = 3;                          // Abstand Stoßstange vor Reifenvorderkante
x_front = shaft_x + wheel_d/2 + ueberhang_vor_reifen;   // Stoßstangen-Traverse (Mitte)
rad_frei = 2.5;                                    // Luft zwischen Gerüst und Getriebe-Außenseite (Felge greift übers Getriebe)
y_ro = y_mo - bar_w/2 - rad_frei;                   // äußere Längsstange, ganz unter dem Motor
ecke = y_ro - y_mi;                                // Abschrägung der Rahmenecken (45°)
post_xy = [x_front - ecke, y_mi + 1.5];  // Stützen im Überhang, neben dem Schacht -> Heck frei für die Powerbank
bank_z = 3.5;                                      // Powerbank liegt auf den 3,5-mm-Streben
post_h  = bank_z + bank_max[2] + 2.5 - bar_h;       // Deck 2,5 mm über der größten Powerbank
post_d  = 6;

// Stange mit Profil B flach (ovaler Tropfen 3 x 2,5 mm, 0,8-mm-Auflage, 45°-Flanken)
module knoten() rotate_extrude($fn=24) polygon(profil_B_halb);
rail_h = 4.5;     // hohe Längsholme (Profil B hoch, 3 x 4,5 mm)
schaum = 4;       // Spielraum unter den Motoren für Neopren-Schaumband (Nutzer 2026-11-26)
motor_z = rail_h + schaum;   // Unterseite Motor
wand_i = 2.0;     // Innenwand Motorrahmen (Schachtkante begrenzt)
wand_a = 2.4;     // Außenwand Motorrahmen
lasche_t = 0.5;   // Halte-Lasche Getriebe außen: Dicke
lasche_l = 5;     // Halte-Lasche: Überdeckung am Getriebe
rahmen_h = bar_h + post_h;   // Oberkante Motorrahmen = Deck-Unterseite (z = 38,0); Motordeckel liegt eingelassen innen (Nutzer 2026-11-26)
auflage_t = 1.2;  // durchgehende Auflageplatte unter jedem Motor (Oberkante = Holm-Oberkante), als Brücke zwischen den Holmen gedruckt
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
mid_post = [0, y_mc];                               // Mittelstützen: zwischen den Motorenden
function alle_stuetzen() = concat([for (sx=[-1,1], sy=[-1,1]) [sx*post_xy[0], sy*post_xy[1]]],
                                  [for (sy=[-1,1]) [mid_post[0], sy*mid_post[1]]]);
module mittelstuetze(sy) {
    y0 = sy*mid_post[1];
    translate([0, y0, 0]) {
        cylinder(d=post_d, h=bar_h+post_h);
        cylinder(d1=post_d+3, d2=post_d, h=bar_h+4);
    }
    // senkrechte Dreiecksrippe quer (y), 45°, zwischen den Motorenden
    rotate([90,0,90]) linear_extrude(1.6, center=true)
        polygon([[sy*(y_mi+0.5), 0], [sy*(y_ro+1), 0], [sy*(y_ro+1), 3], [y0+sy*2, 18], [y0-sy*2, 18], [sy*(y_mi+0.5), 3]]);
    // Längsrippen zu den Motor-Endanschlägen (H-Rahmen)
    for (sx=[-1,1]) translate([sx*tail_x/2, y0, (motor_z+6)/2]) cube([tail_x, 1.6, motor_z+6], center=true);
    // Bodenstreben im X unter den Motoren (unterhalb der Auflage)
    for (sx=[-1,1], yy=[y_mi, y_ro]) bar_mittel([0, y0], [sx*30, sy*yy]);
}
// Motorrahmen (Nutzer 2026-11-26): Motor wird von oben eingelegt, Deckel klemmt ihn über die Niederhalter.
// Volle Motorhöhe, geschlossene Wände, kraftübertragend (Nutzer: "kein Material sparen, muss Kraft übertragen").
// Innenwand über die ganze Länge (Schlitz für die innere Welle), Außenwand nur am Motorgehäuse (am Getriebe sitzt die Felge),
// Stirnwände an beiden Enden, Stützrippen hinter dem Getriebe-Anschlag und an der Außenwand.
fahne_l  = 8;     // Freiraum Lötfahnen ab Stirnwand-Innenseite (x 7,0 .. 15,0), oberhalb z = motor_z + 4 (Nutzer 2026-11-26)
steg_b   = 14;    // Mittelsteg Stirnwand Motorende (vorher 12)
spitze_d = 4.9;   // Loch für die Lagerspitze, zentriert das Motorende (Nutzer 2026-11-26: Ø10 -> Ø7; 2026-11-27: 30 % kleiner -> Ø4,9)
schlitz_extra = 1.5;   // Wellenschlitz Innenwand zum Motorende hin 1,5 breiter, getriebeseitige Kante bleibt (Nutzer 2026-11-27, statt Verschieben)
ende_vor = 0.2;   // Stirnwand Motorende 0,2 näher zum Motor (Nutzer 2026-11-27): Anlage jetzt ohne Spiel
rast_b = 3;  rast_h = 20;  rast_spiel = 1.0;   // Rastklotz: x-Breite, Höhe, Innenfläche bei |y| = 42,0 (Nase steht 2 vor, greift 1 über)
abst_x = [25, 45];   // Lage der Abstandhalter je Motor (zwischen Lötfahnen-Ausschnitt x ≤ 15 und Wellenschlitz x 57,7 … 64,7)
abst_t = 2;  abst_h = 30;  abst_spiel = 0.25;   // Dicke (x), Höhe, Spiel zur Schachtkante 41,0
module motor_rahmen() {   // für sx=+1, sy=+1; wird gespiegelt
    xa = center_gap/2;  xb = L/2 - stop_t;            // 7,0 .. 72,4 (Motor + Spiel)
    yi = y_mc - motor[1]/2 - clr/2;                    // Motor-Innenseite mit Spiel (43,5)
    yo = y_mc + motor[1]/2 + clr/2;                    // Motor-Außenseite mit Spiel (63,9)
    x_aussen = 22;                                     // Außenwand bis hier (Reifen beginnt bei x≈27,7)
    // Innenwand (2,0 dick, mehr geht nicht: Schacht-Kante bei y = 41,0)
    difference() {
        translate([xa - stop_t, yi - wand_i, 0]) cube([xb - xa + 2*stop_t, wand_i, rahmen_h]);
        translate([shaft_x - 3.5 - schlitz_extra, yi - wand_i - 1, rail_h]) cube([7 + schlitz_extra, wand_i + 2, 40]);   // Schlitz innere Welle / Kabel, bis auf die Auflageplatte (Nutzer 2026-11-26)
        translate([xa - stop_t - 1, yi - wand_i - 1, motor_z + 4]) cube([stop_t + fahne_l + 1, wand_i + 2, 40]);   // Freiraum Lötfahne + Kabel am Motorende, oben offen
    }
    // Abstandhalter zum Powerbank-Schacht (Nutzer 2026-11-27): Rippen von der Innenwand bis zur Schachtkante, halten die Powerbank von den Wellenstummeln fern
    for (x=abst_x) translate([x - abst_t/2, bank_max[1]/2 + abst_spiel, 0]) cube([abst_t, yi - wand_i - (bank_max[1]/2 + abst_spiel) + eps, abst_h]);
    // Außenwand am Motorgehäuse (2,4 dick) + Fußplatte + Stützrippe nach außen
    translate([xa - stop_t, yo, 0]) cube([x_aussen - xa + stop_t, wand_a, rahmen_h]);   // Außenwand voll (beide Lötfahnen innen, Nutzer 2026-11-26)
    translate([xa - stop_t, y_ro, 0]) cube([x_aussen - xa + stop_t, yo + wand_a + 6 - y_ro, auflage_t]);
    translate([x_aussen - 2, yo + wand_a - eps, 0]) rotate([90,0,90]) linear_extrude(2)
        polygon([[0,0],[6,0],[6,2],[0,rahmen_h]]);
    // Stirnwand Motorende: unten über die ganze Breite, oben mittig 12 breit; seitlich frei für die Motoranschlüsse
    translate([xa - stop_t + ende_vor, yi - wand_i, 0]) cube([stop_t, yo + wand_a - (yi - wand_i), motor_z + 4]);
    difference() {
        translate([xa - stop_t + ende_vor, y_mc - steg_b/2, 0]) cube([stop_t, steg_b, rahmen_h]);
        translate([xa - stop_t + ende_vor - 1, y_mc, motor_z + motor[2]/2]) rotate([0,90,0]) cylinder(d=spitze_d, h=stop_t + 2, $fn=40);   // Freiraum Lagerspitze
    }
    // Stirnwand Getriebe: ganze Breite bis vor die Felge, volle Höhe
    translate([xb, yi - wand_i, 0]) cube([stop_t, y_ro + bar_w/2 - (yi - wand_i), rahmen_h]);
    // Halte-Lasche außen am Getriebe-Ende (Nutzer 2026-11-26): 0,5 mm Wand, greift 5 mm über die Getriebe-Außenseite
    translate([xb, y_ro + bar_w/2 - eps, 0]) cube([stop_t, yo + lasche_t - (y_ro + bar_w/2), rahmen_h]);   // Stirnwand bis zur Lasche verlängert
    translate([xb - lasche_l, yo, 0]) cube([lasche_l + eps, lasche_t, rahmen_h]);
    // 2 Stützrippen hinter dem Getriebe-Anschlag (senkrecht, schräge Oberkante)
    for (yr=[yi, y_ro + bar_w/2]) translate([xb + stop_t - eps, yr, 0]) rotate([90,0,0]) linear_extrude(2)   // y von yr-2 bis yr
        polygon([[0,0],[10,0],[10,2],[0,rahmen_h]]);
}
// Testteil (Nutzer 2026-11-26): Rahmen für EINEN Motor mit Holm-Abschnitten, zum Testdruck
module test_motorrahmen() {
    xa = center_gap/2 - stop_t;  xe = L/2;            // 5,0 .. 74,4
    motor_rahmen();
    // Auflageplatte
    translate([center_gap/2, y_mi - bar_w/2, rail_h - auflage_t]) cube([L/2 - stop_t - center_gap/2, y_ro + bar_w/2 - (y_mi - bar_w/2), auflage_t]);
    // Holm-Abschnitte unter dem Motor
    bar_hoch([xa, y_mi], [xe, y_mi]);
    bar_hoch([xa, y_ro], [xe, y_ro]);
    // Querstreben zwischen den Holmen
    for (x=[xa + 1.5, 35, xe - 1.5]) bar_mittel([x, y_mi], [x, y_ro]);
}
module base() {
    difference() {
        union() {
            // Längsholme unter den Motorkanten
            for (s=[-1,1]) bar_hoch([-x_front, s*y_mi], [x_front, s*y_mi]);
            for (s=[-1,1]) bar_hoch([-(x_front-ecke), s*y_ro], [x_front-ecke, s*y_ro]);
            // abgeschrägte Ecken (Dreiecke)
            for (sx=[-1,1], sy=[-1,1]) bar_hoch([sx*(x_front-ecke), sy*y_ro], [sx*x_front, sy*y_mi]);
            // Quertraversen (Ende, Mitte, Kabelbinderpunkte)
            for (x=[-x_end, -35, 0, 35, x_end]) bar_mittel([x, -y_ro], [x, y_ro]);
            for (x=[-x_front, x_front]) bar_mittel([x, -y_mi], [x, y_mi]);   // Stoßstangen
            // Längsstrebe in der Mitte unter der Lade (Nutzer 2026-11-27: "Längsstrebe in der Mitte"), halbiert die Spannweite der Quertraversen
            bar_mittel([-x_front, 0], [x_end, 0]);
            // Diagonalen im Powerbank-Feld (Verwindungssteifigkeit)
            for (sx=[-1,1], sy=[-1,1]) bar_mittel([0, sy*y_mi], [sx*x_end, -sy*y_mi]);
            // Motor-Gabeln an der Welle (nur innen), oben offen
            for (sx=[-1,1], sy=[-1,1], y=[y_mi-0.8], dx=[-6.5, 6.5])   // nur innen, außen sitzt das Rad
                translate([sx*shaft_x+dx-1.5, sy*y-0.6, 0]) cube([3, 1.2, motor_z+15]);
            // Motor-Endanschläge (Getriebeseite außen, Motorende Mitte)
            // (jetzt Teil von motor_rahmen)
            // Steg unter den Motor-Endanschlägen in der Mitte
            for (sy=[-1,1]) bar_mittel([-center_gap/2-1.5, sy*y_mc], [center_gap/2+1.5, sy*y_mc]);
            // Diagonalstreben zur Verankerung der Stützen
            for (sx=[-1,1], sy=[-1,1]) {
                bar_mittel([sx*post_xy[0], sy*post_xy[1]], [sx*x_end, sy*y_ro]);   // zum äußeren Holm
                bar_mittel([sx*post_xy[0], sy*post_xy[1]], [sx*50, sy*(-y_mi + 2*y_mi*50/x_end)]); // zur Diagonale
            }
            // 2 weitere Bodenstreben je Eckstütze ins Front-/Heckfeld (Raute, Nutzer 2026-11-26)
            for (sx=[-1,1], sy=[-1,1]) {
                bar_mittel([sx*post_xy[0], sy*post_xy[1]], [sx*x_front, 0]);   // zur Stoßstangenmitte
                bar_mittel([sx*post_xy[0], sy*post_xy[1]], [sx*x_end, 0]);     // zur Mitte der Endtraverse
            }
            // Powerbank-Anschläge
            for (sx=[1], sy=[-1,1]) translate([sx*(x_end - 0.5), sy*25, bar_h/2+3])   // nur vorn auf der Endtraverse, hinten wird eingeschoben
                cube([2, 8, bar_h+6], center=true);
            // Rastklötze für die Rastnasen der Powerbank-Lade (Nutzer 2026-11-27: "Rastnasen seitlich"), an den hinteren Stützen
            for (sy=[-1,1]) translate([-post_xy[0] - rast_b/2, sy>0 ? bank_max[1]/2 + rast_spiel : -post_xy[1], 0]) cube([rast_b, post_xy[1] - bank_max[1]/2 - rast_spiel, rast_h]);
            // Stützen fürs Oberdeck
            for (sx=[-1,1], sy=[-1,1]) translate([sx*post_xy[0], sy*post_xy[1], 0]) {
                cylinder(d=post_d, h=bar_h+post_h);
                cylinder(d1=post_d+3, d2=post_d, h=bar_h+4);
            }
            // Durchgehende Auflageflächen für den Schaum unter jedem Motor (Nutzer 2026-11-26)
            for (sx=[-1,1], sy=[-1,1]) {
                x0 = center_gap/2;  x1 = L/2 - stop_t;          // zwischen Motorende- und Getriebe-Anschlag
                y0 = y_mi - bar_w/2; y1 = y_ro + bar_w/2;       // innere bis äußere Holm-Außenkante
                translate([sx>0 ? x0 : -x1, sy>0 ? y0 : -y1, rail_h - auflage_t]) cube([x1-x0, y1-y0, auflage_t]);
            }
            // Motorrahmen
            for (sx=[-1,1], sy=[-1,1]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) motor_rahmen();
            // Mittelstützen in der Lücke zwischen den Motoren, verstrebt
            for (sy=[-1,1]) mittelstuetze(sy);
        }
        for (p=alle_stuetzen()) translate([p[0], p[1], bar_h+post_h-10])
            cylinder(d=2.6, h=11);
    }
}

// =====================================================================
deck_L = 2*(post_xy[0] + 4.5);  deck_W = 2*(post_xy[1] + 4.5);  dbar_h = 2.5;  ring_h = 2.5;
l298_pos = [[-45, -30], [-45, 30]];   // 2026-11-30 Nutzer "b - ja": je 6,5 nach außen (vorher ±23,5), Lücke 17 für den PD-Sink hinten mittig
// vorher: l298_pos = [[-45, -23.5], [-45, 23.5]];   // Nutzer 2026-11-27 "alles mehr in die Mitte, rote Bauteile verschieben": von x -35 auf -45, damit der Pi unter den Servo-Turm passt
pi_laengs = true;   // Pi längs auf der Mittellinie, Kamerastecker (CSI) hinten auf Fahrzeugmitte x = 0 (Nutzer 2026-11-26)
pi_pos   = pi_laengs ? [18, 0] : [deck_L/2 - 25, 0];   // Pi-Mitte genau unter der Servowelle (18; 0); 2026-11-27: x 33 -> 10 -> 18 (Kamera 8 nach vorn, 9 mm Platz für das Kamerakabel vor den L298N)
pd_pos   = pi_laengs ? [72, 0] : [9, 0];   // PD-Trigger, 2026-11-27: x 72 -> 52 -> 60 -> 72 (Nutzer: "weiter vom pi")
function pi_x() = pi_laengs ? [pi_pos[0]-pi_holes[0]/2, pi_pos[0]+pi_holes[0]/2] : [pi_pos[0]-pi_holes[1]/2, pi_pos[0]+pi_holes[1]/2];
standoff_h = 5;
// Niederhalter-Klötze (separat gedruckt, unter das Deck geschraubt, drücken über 6-mm-Schaum auf die Motoren; Nutzer 2026-11-26)
schaum_oben = 4;                          // Schaum oben, zusammengedrückt (6 mm Band)
nh_size = [16, 14, (bar_h+post_h) - (motor_z+motor[2]) - schaum_oben];   // 16 x 14 x 2,5
nh_x = [19, 55];                          // |x| der Klötze: über Motorgehäuse und Getriebe
function nh_pos() = [for (sx=[-1,1], sy=[-1,1], x=nh_x) [sx*x, sy*y_mc]];
// Motordeckel (Nutzer 2026-11-26, ersetzt die Niederhalter-Klötze): je Motor eine Platte, liegt auf den Rahmenwänden (z = 35,5),
// drückt über 4 mm Schaum auf den Motor und wird mit 2 M3-Senkkopfschrauben unter das Deck geschraubt (Deck klemmt ihn).
stift_d = 3.0;  stift_h = 2.3;   // Zentrierstifte Motordeckel (Ring-Loch Ø3,4, Ring 2,5 hoch)
deckel_t = nh_size[2];                    // 2,5
module motordeckel() {   // für den Motor bei +x/+y, Koordinaten wie im Chassis; Druck: Motorseite unten
    // eingelassen zwischen den Rahmenwänden, 0,2 Spiel zu den Wänden; Oberseite bündig mit Rahmen-Oberkante (Deck-Unterseite)
    x0 = center_gap/2 + ende_vor + clr/2;  x1 = L/2 - stop_t - clr/2;   // 7,4 .. 72,2 (2026-11-30 Nutzer "ja": 0,2 kürzer am Motorende, 0,2 Spiel zur Stirnwand x 7,2)
    y0 = y_mc - motor[1]/2;                                            // 43,7 (Innenwand 43,5)
    y1 = y_mc + motor[1]/2;                                            // 63,7 (Außenwand 63,9)
    difference() {
        union() {
            translate([x0, y0, 0]) cube([x1 - x0, y_ro + bar_w/2 - y0, deckel_t]);   // am Getriebe bis 61,4 (Felge)
            translate([x0, y0, 0]) cube([22 - x0, y1 - y0, deckel_t]);             // am Motorgehäuse bis zur Außenwand
        }
        // keine Schrauben: Deckel wird vom Deck geklemmt (Nutzer 2026-11-26)
    }
    // 2 gedruckte Stifte nach oben, greifen in die Deck-Ringe (Nutzer 2026-11-26)
    for (x=nh_x) translate([x, y_mc, deckel_t - eps]) cylinder(d=stift_d, h=stift_h + eps, $fn=24);
}
module niederhalter() {   // Druckrichtung: Motorseite unten (z=0), Rippen oben greifen beidseitig um die Deckstrebe
    difference() {
        union() {
            translate([-nh_size[0]/2, -nh_size[1]/2, 0]) cube(nh_size);
            for (sx=[-1,1], sy=[-1,1]) translate([sx*6 - 2, sy*2.3 - 0.5, nh_size[2]-eps]) cube([4, 1, 1.2]);
        }
        translate([0,0,-eps]) cylinder(d=3.4, h=10);
        translate([0,0,-eps]) cylinder(d1=6.4, d2=3.4, h=1.5+eps);     // Senkung M3 (90°)
    }
}



module deck() {
    xr = deck_L/2 - bar_w/2;  yr = deck_W/2 - bar_w/2;
    l298_h = [for (p=l298_pos, dx=[-1,1], dy=[-1,1]) [p[0]+dx*l298_holes/2, p[1]+dy*l298_holes/2]];
    pi_h   = pi_laengs ? [for (dx=[-1,1], dy=[-1,1]) [pi_pos[0]+dx*pi_holes[0]/2, pi_pos[1]+dy*pi_holes[1]/2]]
                       : [for (dx=[-1,1], dy=[-1,1]) [pi_pos[0]+dx*pi_holes[1]/2, pi_pos[1]+dy*pi_holes[0]/2]];
    posts  = alle_stuetzen();
    difference() {
        union() {
            // Rahmen
            for (s=[-1,1]) { bar([-xr, s*yr], [xr, s*yr], h=ring_h); bar([s*xr, -yr], [s*xr, yr], h=ring_h); }
            // Mittelholm
            bar([-xr, 0], [xr, 0], h=dbar_h);
            // Querstreben unter den Lochreihen
            for (x=[l298_pos[0][0]-l298_holes/2, l298_pos[0][0]+l298_holes/2, pi_x()[0], pi_x()[1]])
                bar([x, -yr], [x, yr], h=dbar_h);
            // Diagonalen im freien Feld
            for (s=[-1,1]) bar([l298_pos[0][0]+l298_holes/2, s*yr], [pi_x()[0], -s*yr], h=dbar_h);
            // Stützen-Querholme
            for (s=[-1,1]) bar([s*post_xy[0], -yr], [s*post_xy[0], yr], h=dbar_h);
            // Abstandshalter
            for (p=l298_h) translate(p) cylinder(d=6, h=dbar_h+standoff_h);
            for (p=pi_h)   translate(p) cylinder(d=5, h=dbar_h+standoff_h);
            for (p=posts)  translate(p) cylinder(d=7, h=dbar_h);
            // Längsstreben über den Motoren (Träger der Niederhalter)
            for (sy=[-1,1]) bar([-75, sy*y_mc], [75, sy*y_mc], h=dbar_h);
            for (sx=[-1,1], sy=[-1,1]) bar([sx*75, sy*y_mc], [sx*xr, sy*yr], h=dbar_h);
            for (x=[l298_pos[0][0]-l298_holes/2, l298_pos[0][0]+l298_holes/2, pi_x()[0], pi_x()[1]], sy=[-1,1])
                bar([x, sy*yr], [x, sy*y_mc], h=dbar_h);
            for (p=nh_pos()) translate(p) cylinder(d=7, h=dbar_h);   // Ringe: nehmen die Stifte der Motordeckel auf
            // Ausleger zu den Mittelstützen (Dreieck zum Rahmen)
            for (sy=[-1,1]) for (sx=[-1,1]) bar([0, sy*mid_post[1]], [sx*18, sy*yr], h=dbar_h);
            // 2026-11-30: PD-Sink-Halter hinten mittig (ersetzt PD-Trigger-Halter vorn x 72)
            // 2026-11-30 Nutzer "beide" (mind. 5 mm höher): Platine nur an den Längskanten getragen (Auflagestufe 1 breit),
            // Unterseite pds_lift = 5 über Deck-Oberseite (Platz für ca. 4 mm Bauteile unten); Rastnase 0,5 über Platinen-Oberkante;
            // vorn 2 Eckanschläge (Mitte frei für 12-V-Ausgang)
            translate([pds_x0 + 3, pds_y, 0]) for (s=[-1,1]) {
                translate([0, s*(pds[1]/2 + 0.2 + 0.6) - 0.6, 0]) cube([21, 1.2, dbar_h + pds_lift + pds_pcb + 1.5]);   // Seitenleiste
                translate([0, s>0 ? pds[1]/2 - 1 : -pds[1]/2 - 0.2, 0]) cube([21, 1.2, dbar_h + pds_lift]);             // Auflagestufe 1 unter der Platine
                translate([0, s*(pds[1]/2 + 0.2) - (s>0 ? 0.5 : 0), dbar_h + pds_lift + pds_pcb + 0.2]) cube([21, 0.5, 0.8]);   // Rastnase
            }
            for (s=[-1,1]) translate([pds_x0 + pds[0] + 0.2, pds_y + (s>0 ? pds[1]/2 - 1 : -pds[1]/2 - 1.4), 0]) cube([1.2, 2.4, dbar_h + pds_lift + pds_pcb + 1]);   // Eckanschläge vorn
            translate([pds_x0 + pds[0] + 0.2, pds_y - pds[1]/2 - 1.4, 0]) cube([1.2, -(pds_y - pds[1]/2 - 1.4) + 0.5, dbar_h]);   // 2026-11-30: Steg verbindet die Eckanschläge mit dem Mittelholm (y −16,9 … 0,5), unter der Platine (Unterseite 5 höher)
            // MP1584EN-Halter neben dem Pi, 2026-11-30 Nutzer "beide" (mind. 5 mm höher): Modul-Unterseite mp_lift = 5 über Deck-Oberseite.
            // 3 Querbügel (Profil B flach): 2 außen vor/hinter dem Modul (x Modulende ± 0,8), 1 in der Mitte.
            // Auf dem Mittelbügel 2 Seitenwände 8 lang (Fibonacci) mit Auflagestufe 1 + Rastnase (Längskanten, Mitte frei von Lötpads, Annahme);
            // an den Enden je 1 Anschlag 5 breit mittig (zwischen den Eck-Lötpads, Annahme)
            ex = mp[0]/2 + 0.2 + 0.6;   // 11,8: Mitte der Endanschläge
            for (dx=[-ex, 0, ex]) bar([mp_pos[0]+dx, mp_pos[1]-mp[1]/2-3], [mp_pos[0]+dx, mp_pos[1]+mp[1]/2+3], h=dbar_h);
            bar([mp_pos[0]-ex, mp_pos[1]+mp[1]/2+3], [-11, yr], h=dbar_h);      // Anbindung an Pi-Querstrebe/Rahmen
            bar([mp_pos[0]+ex, mp_pos[1]-mp[1]/2-3], [mp_pos[0]+ex, 0], h=dbar_h);   // Anbindung an Mittelholm
            for (sx=[-1,1]) translate([mp_pos[0] + sx*ex - 0.6, mp_pos[1] - 2.5, 0]) cube([1.2, 5, dbar_h + mp_lift + mp_pcb + 1]);
            for (sy=[-1,1]) translate([mp_pos[0] - 4, 0, 0]) {
                translate([0, sy>0 ? mp_pos[1] + mp[1]/2 + 0.2 : mp_pos[1] - mp[1]/2 - 1.4, 0]) cube([8, 1.2, dbar_h + mp_lift + mp_pcb + 1.5]);   // Seitenwand
                translate([0, sy>0 ? mp_pos[1] + mp[1]/2 - 1 : mp_pos[1] - mp[1]/2 - 0.2, 0]) cube([8, 1.2, dbar_h + mp_lift]);   // Auflagestufe 1
                translate([0, sy>0 ? mp_pos[1] + mp[1]/2 - 0.3 : mp_pos[1] - mp[1]/2 - 0.2, dbar_h + mp_lift + mp_pcb + 0.2]) cube([8, 0.5, 0.8]);   // Rastnase
            }
            // 2026-11-30: 4 HC-SR04-Halter + Anbindung
            hc_lagen() hc_halter();
            for (sx=[-1,1], dy=[-23, 23]) bar([sx*(hc_innen_x - hc_luft - hc_kap_l - 0.8), dy], [sx*post_xy[0], dy], h=dbar_h);   // vorn: zum Querholm x 81,3
            for (dy=[-23, 23]) bar([-(hc_innen_x - hc_luft - hc_kap_l - 0.8), hc_heck_y + dy], [-post_xy[0], hc_heck_y + dy], h=dbar_h);   // hinten
            // 2026-11-30: 2 Erweiterungsplätze 30 × 30 (Abstandhalter + 2 Längsstreben je Platz von Pi-Querstrebe x −11 bis x 47)
            for (e=erw_pos) {
                for (dy=[-1,1]) bar([pi_x()[0], e[1]+dy*erw_loch/2], [pi_x()[1], e[1]+dy*erw_loch/2], h=dbar_h);
                for (dx=[-1,1], dy=[-1,1]) translate([e[0]+dx*erw_loch/2, e[1]+dy*erw_loch/2]) cylinder(d=5, h=dbar_h+standoff_h, $fn=24);
            }
        }
        for (p=nh_pos()) translate([p[0],p[1],-eps]) cylinder(d=3.4, h=20);   // Löcher für die Deckel-Stifte
        for (p=l298_h) translate([p[0],p[1],0.6]) cylinder(d=2.6, h=20);
        for (p=pi_h)   translate([p[0],p[1],-eps]) cylinder(d=2.1, h=20);
        for (e=erw_pos, dx=[-1,1], dy=[-1,1]) translate([e[0]+dx*erw_loch/2, e[1]+dy*erw_loch/2, 0.6]) cylinder(d=2.1, h=20, $fn=16);   // Kernloch M2,5, Boden 0,6   // 2026-11-27: durchgehend, M2,5 × 16 von oben durch Halter-Bein + Pi (Nutzer-Entscheidung)
        for (p=posts)  translate([p[0],p[1],-eps]) cylinder(d=3.4, h=20);
    }
}

// =====================================================================
// Detaillierter TT-Motor-Platzhalter (gelb, Welle beidseitig), liegt im Gerüst
module tt_motor() {    // Ursprung: Getriebe-Stirnseite unten Mitte, Motor zeigt nach -x
    color("gold") translate([-42, -motor[1]/2, 0]) cube([42, motor[1], motor[2]]);          // Getriebe
    color("silver") translate([-motor[0], 0, motor[2]/2]) rotate([0,90,0])
        scale([motor[2]/2/9, motor[1]/2/9, 1]) cylinder(r=9, h=motor[0]-42+0.1, $fn=32);     // Motor
    color("white") translate([-shaft_from_end, 0, shaft_h]) rotate([90,0,0])
        cylinder(d=5.4, h=motor[1]+2*9, center=true, $fn=20);                               // Doppelwelle
}
module schaum_dummy() {   // Neopren-Schaum unter den Motoren (zusammengedrückt auf 'schaum')
    for (sx=[-1,1], sy=[-1,1]) color("#333")
        translate([sx*(L/2-stop_t-clr/2-motor[0]/2) - motor[0]/2 + 1, sy*y_mc - motor[1]/2, rail_h]) cube([motor[0]-2, motor[1], schaum]);
}
module motoren_eingesetzt() {
    schaum_dummy();
    for (sx=[-1,1], sy=[-1,1])
        translate([sx*(L/2-stop_t-clr/2), sy*y_mc, motor_z]) mirror([sx<0?1:0,0,0]) tt_motor();
}

module raeder() {   // TT-Räder Ø67, 26 breit, direkt bis ans Getriebe aufgesteckt (Ansicht über Druckbett angehoben)
    for (sx=[-1,1], sy=[-1,1]) color("#222", 0.85)
        translate([sx*shaft_x, sy*(y_mo+0.5+13), motor_z+shaft_h]) rotate([90,0,0]) cylinder(d=wheel_d, h=26, center=true, $fn=48);
}
bank_front = x_end - 1.5;   // Anschlagfläche vorn
module powerbank(dx=0) { color("steelblue", 0.85) translate([bank_front - bank[0]/2 + dx, 0, bank_z+bank[2]/2]) cube(bank, center=true); }
module schacht_max() { color("red", 0.18) translate([bank_front - bank_max[0], -bank_max[1]/2, bank_z]) cube(bank_max); }
module dummies() {
    for (sx=[-1,1], sy=[-1,1]) color("gold", 0.8)
        translate([sx*(L/2-stop_t-clr/2-motor[0]/2), sy*y_mc, motor_z+motor[2]/2]) cube(motor, center=true);
    for (sx=[-1,1], sy=[-1,1]) color("dimgray")
        translate([sx*shaft_x, sy*(y_mo+0.5+13), motor_z+shaft_h]) rotate([90,0,0]) cylinder(d=wheel_d, h=26, center=true, $fn=48);
    powerbank();
    schaum_dummy();
    for (sx=[-1,1], sy=[-1,1]) {
        color("#333") translate([sx>0 ? 7.2 : -72.2, sy*y_mc - motor[1]/2, motor_z+motor[2]]) cube([motor[0], motor[1], schaum_oben]);
        color("tomato") translate([0,0,motor_z+motor[2]+schaum_oben]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) motordeckel();
    }
    translate([0,0,bar_h+post_h]) {
        color("orange") deck();
        for (p=l298_pos) color("red") translate([p[0],p[1],dbar_h+standoff_h+l298[2]/2]) cube(l298, center=true);
        color("green") translate([pi_pos[0],pi_pos[1],dbar_h+standoff_h+2.5]) cube(pi_laengs ? [pi_size[0],pi_size[1],5] : [pi_size[1],pi_size[0],5], center=true);
        color("purple") translate([pds_x0, pds_y - pds[1]/2, dbar_h + pds_lift]) cube(pds);
        hc_lagen() hc_dummy();
        color("orange") translate([mp_pos[0]-mp[0]/2, mp_pos[1]-mp[1]/2, dbar_h + mp_lift]) cube(mp);
    }
}

if (part=="base") base();
else if (part=="deck") deck();
else if (part=="motordeckel") motordeckel();
else if (part=="test_motor") test_motorrahmen();
else if (part=="assembly") { color("lightgray") base(); dummies(); }

// =====================================================================
// 2026-11-30 HC-SR04 (kopfüber, Pins oben). Lokal: Platine in x-z-Ebene, Vorderseite (Kapseln) bei y = 0 Richtung +y, Mitte x 0, Deck-Unterseite z 0
module hc_lagen() {
    yf = hc_innen_y - hc_luft - hc_kap_l;   // 51,8: Platinen-Vorderseite Seiten
    xf = hc_innen_x - hc_luft - hc_kap_l;   // 73,3: vorn/hinten
    for (sy=[-1,1]) translate([hc_seite_x, sy*yf, 0]) rotate([0,0, sy>0 ? 0 : 180]) children();   // rechts/links
    translate([ xf, 0, 0]) rotate([0,0,-90]) children();                                          // vorn
    translate([-xf, hc_heck_y, 0]) rotate([0,0, 90]) children();                                  // hinten
}
module hc_halter() {
    // 2026-11-30 VORSCHLAG (Nutzer: "geklemmt ... auch die löcher dahinter zum klemmen"): Nut unten + 2 Klemmstifte in den oberen Eckbohrungen.
    // Montage: Platine mit der Unterkante schräg in die Nut, dann oben nach hinten auf die 2 Stifte drücken.
    // ANNAHMEN: Eckbohrungen Ø2, 2 von den Kanten (Lochbild 41 × 16); Rückseite in den Ecken frei.
    sp = 0.1;  w = 1.2;  zb = dbar_h + hc_z0;     // Spiel, Wand, Platinen-Unterkante
    yb = -hc[2] - sp - w;  yv = sp + w;
    xe = hc[0]/2 + 1;                            // Sockel-Ende
    difference() {
        union() {
            translate([-xe, yb - 1.8, 0]) cube([2*xe, yv - yb + 1.8, zb]);                       // Sockel
            for (y0=[yb, sp]) translate([-xe, y0, 0]) cube([2*xe, w, zb + 1.5]);                // Lippen 1,5 hoch (unter den Kapseln)
            for (sx=[-1,1]) translate([sx>0 ? 18.5 : -hc[0]/2, -hc[2] - sp - 3, 0]) cube([hc[0]/2 - 18.5, 3, zb + hc[1]]);   // Klemmpfosten hinter den Ecken 4 × 3 (2026-11-30: außen bündig mit der Platine, vorher 5 breit = 0 mm zum L298N beim Seitensensor x 0)
        }
        translate([-hc[0]/2 - 0.2, -hc[2] - sp, zb]) cube([hc[0] + 0.4, hc[2] + 2*sp, 30]);   // Nut unten 1,8 breit
    }
    for (sx=[-1,1]) translate([sx*(hc[0]/2 - 2), -hc[2] - sp - eps, zb + hc[1] - 2]) rotate([-90,0,0]) cylinder(d=1.8, h=hc[2] + sp + 0.4, $fn=16);   // Klemmstift Ø1,8, 0,4 vorstehend
}
module hc_dummy() {
    zb = dbar_h + hc_z0;
    color("#1f6fb2") translate([-hc[0]/2, -hc[2], zb]) cube([hc[0], hc[2], hc[1]]);
    color("#c8c8c8") for (s=[-1,1]) translate([s*hc_kap_a/2, 0, zb + hc[1]/2]) rotate([-90,0,0]) cylinder(d=16, h=hc_kap_l, $fn=48);
    color("#333") translate([-5, -hc[2]-1, zb + hc[1]]) cube([10, 1, 6]);    // Pins oben 6 (Annahme)
}
