use <../entwurf_v3c_rund.scad>
view = "base";
color("SteelBlue") base();
if (view=="motoren" || view=="raeder" || view=="bank" || view=="schacht") motoren_eingesetzt();
if (view=="raeder") raeder();
if (view=="bank") powerbank(-70);
if (view=="schacht") { powerbank(); schacht_max(); }
color("#333") translate([-125,-105,-0.6]) cube([250,210,0.6]);
color("#555") for (x=[-125:25:125]) translate([x-0.15,-105,-0.5]) cube([0.3,210,0.55]);
color("#555") for (y=[-105:25:105]) translate([-125,y-0.15,-0.5]) cube([250,0.3,0.55]);
