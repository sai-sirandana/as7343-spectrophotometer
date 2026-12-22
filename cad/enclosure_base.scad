// Reconstructs the selected revision 17 enclosure base. Dimensions in mm.
// The four blind holes match the 4.2 mm bore in that STL.
$fn = 64;

// Disable the automatic 3D preview on opening this file. Use Design > Render
// (F6) to show the complete model and export it to STL.
enable_live_preview = false;

width = 94;
depth = 140;
height = 52;
wall = 3;
floor_thickness = 3;

divider_y = 58;
divider_thickness = 4;
wire_slot_x = [32, 62];
wire_slot_z = 16;
wire_slot_width = 12;
wire_slot_height = 8;

usb_slot_y = 105;
usb_slot_z = 8;
usb_slot_width = 8;
usb_slot_height = 6;

screw_inset = 8;
boss_diameter = 10;
boss_hole_diameter = 4.2;
boss_hole_depth = 8;

// The STL bosses are exactly tangent to the wall. Add 0.02 mm radially
// so the bosses and walls overlap and render as one solid.
boss_wall_overlap = 0.02;
epsilon = 0.01;

screw_positions = [
    [screw_inset, screw_inset],
    [width - screw_inset, screw_inset],
    [screw_inset, depth - screw_inset],
    [width - screw_inset, depth - screw_inset]
];

module enclosure_base() {
    difference() {
        union() {
            difference() {
                cube([width, depth, height]);
                translate([wall, wall, floor_thickness])
                    cube([
                        width - 2 * wall,
                        depth - 2 * wall,
                        height - floor_thickness + epsilon
                    ]);
            }

            translate([wall - epsilon, divider_y, floor_thickness - epsilon])
                cube([
                    width - 2 * wall + 2 * epsilon,
                    divider_thickness,
                    height - floor_thickness + epsilon
                ]);

            for (center = screw_positions)
                translate([center[0], center[1], floor_thickness - epsilon])
                    cylinder(
                        h = height - floor_thickness + epsilon,
                        d = boss_diameter + 2 * boss_wall_overlap
                    );
        }

        for (center = screw_positions)
            translate([center[0], center[1], height - boss_hole_depth])
                cylinder(h = boss_hole_depth + epsilon, d = boss_hole_diameter);

        for (x = wire_slot_x)
            translate([x, divider_y - epsilon, wire_slot_z])
                cube([
                    wire_slot_width,
                    divider_thickness + 2 * epsilon,
                    wire_slot_height
                ]);

        translate([width - wall - epsilon, usb_slot_y, usb_slot_z])
            cube([wall + 2 * epsilon, usb_slot_width, usb_slot_height]);
    }
}

if (!$preview || enable_live_preview)
    enclosure_base();
else
    echo("Live preview is off for the enclosure base. Use Design > Render (F6).");
