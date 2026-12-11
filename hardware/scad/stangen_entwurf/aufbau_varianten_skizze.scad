use <../entwurf_v3c_rund.scad>
use <tt_motor_modell.scad>
variante = "B";
zd = 40.5;   // Deck-Oberseite
module rod(a, b, d=3) hull() { translate(a) sphere(d=d, $fn=12); translate(b) sphere(d=d, $fn=12); }
module poly_rods(pts, d=3, closed=false) { for (i=[0:len(pts)-2]) rod(pts[i], pts[i+1], d); if (closed) rod(pts[len(pts)-1], pts[0], d); }
module chassis() {
    color("SteelBlue") base();
    for (sx=[-1,1], sy=[-1,1]) translate([sx*72.2, sy*53.7, 8.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) tt_motor_modell();
    color("tomato") for (sx=[-1,1], sy=[-1,1]) translate([0,0,35.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) motordeckel();
    color("orange") translate([0,0,38]) deck();
    for (sy=[-1,1]) color("red") translate([-35-21.5, sy*23.5-21.5, 45.5]) cube([43,43,27]);
    color("green") translate([60.8-15, -32.5, 45.5]) cube([30,65,6]);
    color("purple") translate([9-6.5, -16, 40.5]) cube([13,32,10]);
    for (sx=[-1,1], sy=[-1,1]) color("#222") translate([sx*61.2, sy*(64.4+13), 20]) rotate([90,0,0]) cylinder(d=67, h=26, center=true, $fn=48);
}
// A: Überrollkäfig aus Stangen
module var_A() color("silver") {
    for (x=[-82,-30,25,82]) poly_rods([[x,-48,zd],[x,-44,80],[x,44,80],[x,48,zd]]);
    for (y=[-44,44]) rod([-82,y,80],[82,y,80]);
    rod([-82,0,80],[82,0,80]);
    for (y=[-48,48]) for (i=[0:2]) { xs=[-82,-30,25,82]; rod([xs[i],y*0.96,zd],[xs[i+1],y*0.92,80]); }
}
// B: Lastwagen: Fahrerhaus vorn (über Pi), Ladekasten hinten (über L298N)
module var_B() {
    // Fahrerhaus
    color("#3a7bd5") {
        difference() {   // Unterteil Türen/Front als dünne Platten 1,2
            hull() { translate([38,-50,zd]) cube([50,100,22]); }
            translate([39.2,-48.8,zd-1]) cube([47.6,97.6,30]);
        }
        translate([86.8,-50,zd]) cube([1.2,100,22]);
        poly_rods([[38,-50,zd+22],[38,-48,100],[78,-48,100],[88,-50,zd+22]],3);
        poly_rods([[38, 50,zd+22],[38, 48,100],[78, 48,100],[88, 50,zd+22]],3);
        rod([38,-48,100],[38,48,100]); rod([78,-48,100],[78,48,100]); rod([58,-48,100],[58,48,100]);
        rod([38,-50,zd+22],[38,50,zd+22]); rod([88,-50,zd+22],[88,50,zd+22]);
        translate([38,-48,99]) cube([40,96,1.2]);   // Dach
    }
    color("silver") for (z=[zd+4:5:zd+19]) translate([88,-30,z]) cube([1.5,60,2]);   // Kühlergrill-Andeutung
    color("#ddd") for (s=[-1,1]) translate([89,s*38,zd+12]) rotate([0,90,0]) cylinder(d=8,h=1.5,$fn=24);   // Scheinwerfer
    // Ladekasten (Gitter-Bordwände, offen für Kühlung)
    color("#c0392b") {
        for (y=[-52,52]) { poly_rods([[-88,y,zd],[-88,y,82],[32,y,82],[32,y,zd]]); rod([-88,y,zd],[32,y,zd]);
            for (i=[0:3]) { x0=-88+i*30; rod([x0,y,zd],[x0+30,y,82]); rod([x0+30,y,zd],[x0,y,82]); } }
        for (x=[-88,32]) { rod([x,-52,82],[x,52,82]); rod([x,-52,zd],[x,52,zd]); rod([x,0,zd],[x,0,82]); }
        for (x=[-58,-28,2]) rod([x,-52,82],[x,52,82]);   // Dachspriegel
    }
}
// C: Kastenwagen-Haube (geschlossen, Lüftungsschlitze)
module var_C() color("#8e44ad", 0.9) difference() {
    hull() { translate([-88,-52,zd]) cube([140,104,1]); translate([-86,-50,84]) cube([128,100,1]); translate([88,-50,zd]) cube([1,100,1]); translate([60,-48,74]) cube([1,96,1]); }
    hull() { translate([-86.8,-50.8,zd-1]) cube([137.6,101.6,1]); translate([-84.8,-48.8,82.8]) cube([125.6,97.6,1]); translate([86.8,-48.8,zd-1]) cube([1,97.6,1]); translate([58.8,-46.8,72.8]) cube([1,93.6,1]); }
    for (x=[-75:8:-5]) translate([x,-60,55]) cube([3,120,18]);   // Lüftungsschlitze seitlich über den L298N
}
chassis();
if (variante=="A") var_A(); else if (variante=="B") var_B(); else if (variante=="C") var_C();
