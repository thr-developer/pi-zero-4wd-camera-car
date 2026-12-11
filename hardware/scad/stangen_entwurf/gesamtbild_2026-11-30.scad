include <../entwurf_v3c_rund.scad>
use <tt_motor_modell.scad>
use <sg90_modell.scad>
use <haube_entwurf.scad>
use <servo_halter.scad>
use <servo_teller.scad>
use <drehteller_schlank.scad>
use <powerbank_behaelter.scad>
use <kamera_gehaeuse_wippe.scad>
S="../stl/";
ROT="#c0392b"; GRAU="#b8b8b8";
pan=[18,0]; z_dt=79.4; rad_d=65; rad_b=26;
module dt_zu_fzg() translate([pan[0], pan[1], z_dt]) rotate([0,0,-90]) translate([-12.75, -11.5, 0]) children();
module wippe_zu_dt() translate([10.3, 1.5, 28.2]) rotate([-90,0,0]) children();
module auto() {
  color(GRAU) import(str(S,"unterbau_v3c_2026-11-27.stl"));
  for (sx=[-1,1], sy=[-1,1]) translate([sx*72.2, sy*y_mc, motor_z]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) tt_motor_modell();
  color("#222") for (sx=[-1,1], sy=[-1,1]) translate([sx>0 ? 7.2 : -72.2, sy*y_mc - 10, motor_z+motor[2]]) cube([65, 20, 4]);
  // Räder Ø65 × 26 (Reifen schwarz, Felge gelb)
  for (sx=[-1,1], sy=[-1,1]) translate([sx*shaft_x, sy*(y_mo+0.5+13), motor_z+shaft_h]) rotate([90,0,0]) {
    color("#1c1c1c") difference(){ cylinder(d=rad_d, h=rad_b, center=true, $fn=72); cylinder(d=rad_d-20, h=rad_b+2, center=true, $fn=48); }
    color("#f1c40f") difference(){ cylinder(d=rad_d-20, h=rad_b-4, center=true, $fn=48); for (a=[0:60:300]) rotate([0,0,a]) translate([11,0,0]) cylinder(d=7, h=rad_b, center=true, $fn=20); } }
  color(ROT) for (sx=[-1,1], sy=[-1,1]) translate([0,0,35.5]) mirror([sx<0?1:0,0,0]) mirror([0,sy<0?1:0,0]) motordeckel();
  translate([-13.9, 0, 3.5]) { color(ROT) import(str(S,"powerbank_lade_2026-11-27.stl")); powerbank_dummy(); }
  translate([0,0,38]) { color(GRAU) import(str(S,"oberdeck_x0_2026-11-30.stl"));
    for (p=l298_pos) { color("#c0392b",0) cube(0.1); color("#1a5276") translate([p[0],p[1],dbar_h+standoff_h+0.8]) cube([43,43,1.6], center=true);
      color("#333") translate([p[0],p[1],dbar_h+standoff_h+1.6+10]) cube([23,16,20], center=true); }
    color("#1e8449") translate([pi_pos[0],pi_pos[1],dbar_h+standoff_h+0.8]) cube([pi_size[0],pi_size[1],1.6], center=true);
    color("#8e44ad") translate([pds_x0, pds_y-pds[1]/2, dbar_h+pds_lift]) cube(pds);
    color("#f39c12") translate([mp_pos[0]-mp[0]/2, mp_pos[1]-mp[1]/2, dbar_h+mp_lift]) cube(mp);
    hc_lagen() hc_dummy(); }
  color(GRAU) servo_halter();
  translate([18, 0, 68.1]) sg90();
  color(ROT) translate([0,0,75.682]) rotate([180,0,0]) import(str(S,"haube_x0_2026-11-30.stl"));
  color(ROT) servo_teller();
  dt_zu_fzg() { color(GRAU) drehteller_schlank();
    translate([-16.2, 11.5, 28.2]) rotate([0,90,0]) rotate([0,0,180]) sg90();
    wippe_zu_dt() color(ROT) import(str(S,"kamerawippe_1koerper_2026-11-30.stl"));
    wippe_zu_dt() kamera_dummy();
    wippe_zu_dt() color(ROT) kamera_gehaeuse(); }
}
auto();
