// Ansicht der noch zu druckenden Teile (nur Darstellung, keine Änderung) – 2026-11-30
use <../entwurf_v3c_rund.scad>
use <haube_entwurf.scad>
use <powerbank_behaelter.scad>
teil = "deck";
ROT = "#c0392b"; PETG = "#7f8c8d";
if (teil=="deck") color(PETG) deck();
if (teil=="motordeckel") color(ROT) motordeckel();
if (teil=="haube") color(ROT) haube();
if (teil=="lade") color(PETG) behaelter();
