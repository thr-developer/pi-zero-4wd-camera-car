// Ansicht Testaufbau: Standhalterung + Dreh-Servo + Abdeckplatte + Kamerakopf (alle Teile unverändert), nur Darstellung
use <explosion_2026-11-28.scad>
use <sg90_modell.scad>
use <servo_teller.scad>
use <standhalter_servo_test.scad>
ansicht = "aufbau";
if (ansicht=="stand" || ansicht=="aufbau") color("#5d6d7e") standhalter();
if (ansicht=="aufbau") {
    translate([18, 0, 68.1]) sg90();
    for (x=[-1.25, 26.25]) translate([x, 0, 70.6]) schraube(8, 2, 3.8, 1.2);
    color("#7f8c8d") servo_teller();
    dt_zu_fzg() kamerakopf(0);
}
