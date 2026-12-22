// Removable cap reproduced from the revision 14 STL. Dimensions in mm.
// The default orientation matches the installed cap. For printing, set
// plate_on_bed to true to put the large flat face against the print bed.

/* [Print orientation] */
plate_on_bed = false;

/* [Cap dimensions] */
plate_size = 30;
plate_thickness = 3;
plug_size = 13.2;
plug_length = 4;

module cuvette_access_cap(plate_size = 30, plate_thickness = 3,
                          plug_size = 13.2, plug_length = 4) {
    // In this orientation the locating plug projects below the plate.
    epsilon = 0.01;
    union() {
        translate([-plug_size / 2, -plug_size / 2, 0])
            cube([plug_size, plug_size, plug_length + epsilon]);
        translate([-plate_size / 2, -plate_size / 2, plug_length])
            cube([plate_size, plate_size, plate_thickness]);
    }
}

// Put the cap within positive XY coordinates, like the original export.
translate([plate_size / 2, plate_size / 2, 0])
    if (plate_on_bed)
        translate([0, 0, plate_thickness + plug_length])
            rotate([180, 0, 0])
                cuvette_access_cap(plate_size, plate_thickness, plug_size, plug_length);
    else
        cuvette_access_cap(plate_size, plate_thickness, plug_size, plug_length);
