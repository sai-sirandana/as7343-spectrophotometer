// Main removable lid with an opening for the cuvette. Dimensions in mm.
// Keep the cap's SCAD file beside this one to use the assembly preview.
use <cuvette_lid.scad>

// Match the screw-hole tessellation of the selected lid STL.
$fn = 32;

// Set true to inspect the cap together with the lid. Export with false.
/* [Preview] */
show_cap = false;

/* [Lid dimensions] */
base_width = 94;
base_depth = 140;
overhang = 2;
lid_thickness = 4;

base_screw_inset = 8;
screw_clearance_diameter = 3.6;
cuvette_opening_size = 14;
// Position relative to the lid's lower-left corner, measured from the STL.
cuvette_opening_center = [49, 38];

/* [Hidden] */
lid_width = base_width + 2 * overhang;
lid_depth = base_depth + 2 * overhang;
screw_inset = base_screw_inset + overhang;
epsilon = 0.01;
screw_positions = [
    [screw_inset, screw_inset],
    [lid_width - screw_inset, screw_inset],
    [screw_inset, lid_depth - screw_inset],
    [lid_width - screw_inset, lid_depth - screw_inset]
];

module enclosure_lid() {
    difference() {
        cube([lid_width, lid_depth, lid_thickness]);

        for (center = screw_positions)
            translate([center[0], center[1], -epsilon])
                cylinder(h = lid_thickness + 2 * epsilon, d = screw_clearance_diameter);

        translate([
            cuvette_opening_center[0] - cuvette_opening_size / 2,
            cuvette_opening_center[1] - cuvette_opening_size / 2,
            -epsilon
        ])
            cube([
                cuvette_opening_size,
                cuvette_opening_size,
                lid_thickness + 2 * epsilon
            ]);
    }
}

enclosure_lid();

if (show_cap)
    %translate([cuvette_opening_center[0], cuvette_opening_center[1], lid_thickness - 4])
        cuvette_access_cap();
