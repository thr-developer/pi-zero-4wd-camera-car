use <servo_teller.scad>
use <drehteller_schlank.scad>
use <sg90_modell.scad>
use <servo_halter.scad>
ansicht = "iso";   // "iso" | "schnitt" | "ohne_teller"
heb = 0;
module dt_roh() translate([18,0,79.4 + heb]) rotate([0,0,-90]) translate([-12.75,-11.5,0]) drehteller_schlank();
module schnitt(c) color(c) linear_extrude(1) projection(cut=true) rotate([-90,0,0]) children();
if (ansicht=="schnitt") {
  schnitt("#3a5bd9") translate([18,0,68.1]) sg90();
  schnitt("#8e9aa6") servo_halter();
  schnitt("#55606a") servo_teller();
  schnitt("#e67e22") dt_roh();
} else {
  translate([18,0,68.1]) sg90();
  color("#8e9aa6") servo_halter();
  color("#7f8c8d") servo_teller();
  if (ansicht=="iso") color("#e67e22", 0.55) dt_roh();
}
