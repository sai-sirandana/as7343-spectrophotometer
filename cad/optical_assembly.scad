/*
  LARGER INTERNAL-SENSOR OPTICAL CHAMBER

  Optical path:
      LED -> round front entry -> cuvette slit -> cuvette
           -> cuvette slit -> AS7343 sensor

  The Arduino Nano and breadboard remain outside the chamber.
  The AS7343 holder is inside the rear of the chamber and does not protrude.
  Insert the AS7343 board vertically from above, with its sensing face toward
  the cuvette.

  Render modes:
    0 = chamber plus removable parts laid out for inspection
    1 = chamber base
    2 = lid
    3 = cuvette holder
    4 = separate sensor-holder test piece
    5 = separate LED collar
*/

$fn = 64;
render_mode = 11;

// -------------------- Main chamber --------------------
casing_width = 80;
casing_depth = 65;
// The 45 mm cuvette sits above the 4 mm base and holder floor. 55 mm leaves
// a small practical clearance above the cuvette while keeping the enclosure
// compact.
casing_height = 50;
wall = 3;
base_thickness = 4;

// -------------------- Kartell 0196100 cuvette --------------------
cuvette_width = 12;
cuvette_depth = 12;
cuvette_height = 45;
cuvette_clearance = 1;

// -------------------- Pimoroni PIM707 AS7343 --------------------
sensor_width = 19;
sensor_height = 20;
sensor_depth = 5;
sensor_clearance = 1.5;

// -------------------- LED and optical openings --------------------
// The photographed LED appears to be a 10 mm diffused through-hole LED.
// Confirm its body diameter with a ruler/caliper before final printing.
led_body_diameter = 10;
// This is the insertion bore for the LED body. It is intentionally larger
// than the nominal 10 mm body so the LED can be inserted without force.
// The narrow optical tunnel remains separate and is still 6.4 mm internally.
led_hole_diameter = 12.0;
led_collar_outer = 20;
led_collar_length = 8;

// Side-wall cable opening for the Qw/ST lead.  It is deliberately modest in
// size: large enough for the connector/cable bend, but not a large rectangular
// cut-out that would weaken the holder or admit unnecessary stray light.
sensor_cable_slit_width = 8;   // along Y, mm
sensor_cable_slit_height = 6;  // along Z, mm
sensor_cable_slit_top_margin = 1;
// This is the optical aperture, not the board slot. It is deliberately
// about 80% of the 8 mm LED body diameter to reduce stray light.
sensor_aperture_diameter = 6.4;
// Circular openings through the front and rear walls of the cuvette holder.
cuvette_aperture_diameter = 6.4;

// -------------------- Optical alignment --------------------
optical_height = 30;
led_to_cuvette = 14;
cuvette_centre_y = wall + led_to_cuvette + cuvette_depth / 2;

// Fixed cuvette holder
cuvette_holder_wall = 3;
// Widened outer rim to give the separate lid a more comfortable seating area.
cuvette_holder_side_wall = 5;
cuvette_holder_width = cuvette_width + 2*cuvette_clearance + 2*cuvette_holder_side_wall;
cuvette_holder_depth = cuvette_depth + 2*cuvette_clearance + 2*cuvette_holder_side_wall;
cuvette_holder_height = cuvette_height + cuvette_holder_wall;
cuvette_holder_x = casing_width/2 - cuvette_holder_width/2;
cuvette_holder_y = cuvette_centre_y - cuvette_holder_depth/2;
// With the compact 50 mm enclosure, the holder is lowered into the base
// floor so the 45 mm cuvette clears the lid by approximately 0.5 mm.
cuvette_holder_mount_z = base_thickness - 2.5;

// Top access opening above the cuvette. This is sized for the 12 mm cuvette,
// not for the larger cuvette holder. One millimetre clearance is provided on
// each side for practical 3D printing and insertion.
cuvette_access_width = cuvette_width + 2;
cuvette_access_depth = cuvette_depth + 2;

// Internal sensor holder. It sits against the inside of the rear wall.
sensor_slot_inner_width = sensor_width + 2*sensor_clearance; // restore original 22 mm inner width
sensor_slot_inner_height = sensor_height + 2*sensor_clearance;
sensor_slot_rail = 3;
// The vertical rail is separate from the side rail so the holder can be
// lowered without moving the sensing face away from the optical axis.
sensor_vertical_rail = 1.5;
sensor_holder_outer_width = sensor_slot_inner_width + 2*sensor_slot_rail;
sensor_holder_outer_height = sensor_slot_inner_height + 2*sensor_vertical_rail;
// The board is approximately 5 mm thick. 12 mm gives a more substantial
// holder around it while retaining clearance for the Qw/ST connector.
sensor_holder_depth = 10; // reduce front-to-back holder length by 2 mm
// Recommended working gap between the rear of the cuvette holder and the
// front of the sensor holder. This reduces stray light without making
// insertion and alignment unnecessarily difficult.
cuvette_to_sensor_gap = 8;
sensor_holder_y = cuvette_holder_y + cuvette_holder_depth + cuvette_to_sensor_gap;
sensor_holder_x = casing_width/2 - sensor_holder_outer_width/2;
// The active AS7343 sensing area is near the lower edge of the PIM707 board,
// rather than at the board centre.  This approximate offset is based on the
// supplied photographs and should be checked with a ruler/caliper.
sensor_active_offset_from_board_bottom = 5;
sensor_board_floor_z = optical_height - sensor_active_offset_from_board_bottom;
// The board rests on the pocket floor. Raising the floor aligns the active
// sensing area with the optical axis at optical_height.
sensor_holder_z = sensor_board_floor_z - sensor_vertical_rail;

// The rectangular cable slit is centered in the side wall. The
// extra 0.5 mm cutter overlap removes the complete 3 mm wall thickness.
sensor_cable_slit_y = sensor_holder_y +
    (sensor_holder_depth - sensor_cable_slit_width)/2;
sensor_cable_slit_z = sensor_holder_z + (sensor_holder_outer_height - sensor_cable_slit_height)/2;

// Cylindrical light-tunnel sections. The tunnel is split at the cuvette so
// the cuvette remains removable through the top opening.
// The entire LED-to-cuvette front tunnel is wide enough for the LED body.
// There is no separate insertion ring in the optical-only assembly.
front_tube_inner_diameter = 12.0;
front_tube_outer_diameter = 16.0;
optical_tube_inner_diameter = 6.4;
optical_tube_outer_diameter = 10.4;
optical_tube_overlap = 0.3;
front_tube_start_y = wall - optical_tube_overlap;
front_tube_end_y = cuvette_holder_y + optical_tube_overlap;
rear_tube_start_y = cuvette_holder_y + cuvette_holder_depth - optical_tube_overlap;
rear_tube_end_y = sensor_holder_y + optical_tube_overlap;

// Qw/ST cable management
// The cable is guided upward from the board and exits through the rear wall.
cable_guide_width = 7;
cable_guide_wall = 2;
cable_guide_height = 4;
// Small round rear opening for the Qw/ST cable.
cable_exit_diameter = 5.5;
cable_exit_z = casing_height - 3.5;

// -------------------- Main chamber shell --------------------
module chamber_shell()
{
    difference()
    {
        union()
        {
            cube([casing_width, casing_depth, casing_height]);

            // Small external collar around the LED entry only.
            // The sensor holder is deliberately not outside the casing.
            translate([casing_width/2, -led_collar_length, optical_height])
                rotate([-90,0,0])
                    cylinder(h=led_collar_length, d=led_collar_outer);
        }

        // Hollow chamber, open at the top
        translate([wall, wall, base_thickness])
            cube([
                casing_width - 2*wall,
                casing_depth - 2*wall,
                casing_height - base_thickness + 1
            ]);

        // Round front hole for the LED body
        translate([casing_width/2, -led_collar_length-1, optical_height])
            rotate([-90,0,0])
                cylinder(h=led_collar_length + wall + 2, d=led_hole_diameter);

        // Small round rear cable hole. The cable bends gently from the
        // internal guide and exits through this hole.
        translate([casing_width/2, casing_depth - wall - 1, cable_exit_z])
            rotate([-90,0,0])
                cylinder(h=wall + 2, d=cable_exit_diameter);

        // Finger notch for lifting the cuvette holder
        translate([casing_width/2, cuvette_centre_y, casing_height - 2])
            cylinder(h=8, d=16);
    }
}

// -------------------- Internal cable guide --------------------
module internal_sensor_cable_guide()
{
    // Two rails keep the Qw/ST cable centred above the sensor connector.
    // The guide is intentionally open at the top so the cable can be placed
    // into it without threading the connector through a closed tunnel.
    translate([
        casing_width/2 - cable_guide_width/2,
        sensor_holder_y + 2,
        sensor_holder_z + sensor_holder_outer_height - 1
    ])
        cube([
            cable_guide_wall,
            sensor_holder_depth - 3,
            cable_guide_height
        ]);

    translate([
        casing_width/2 + cable_guide_width/2 - cable_guide_wall,
        sensor_holder_y + 2,
        sensor_holder_z + sensor_holder_outer_height - 1
    ])
        cube([
            cable_guide_wall,
            sensor_holder_depth - 3,
            cable_guide_height
        ]);
}

// -------------------- Internal sensor holder --------------------
module internal_sensor_holder()
{
    // This holder is inside the chamber, against the rear wall.
    difference()
    {
        translate([sensor_holder_x, sensor_holder_y, sensor_holder_z])
            cube([
                sensor_holder_outer_width,
                sensor_holder_depth,
                sensor_holder_outer_height
            ]);

        // Board pocket. It is open above so the board slides downward.
        // A front and rear wall remain to support and protect the board.
        translate([
            sensor_holder_x + sensor_slot_rail,
            sensor_holder_y + 2,
            sensor_holder_z + sensor_vertical_rail
        ])
            cube([
                sensor_slot_inner_width,
                sensor_holder_depth - 3,
                sensor_holder_outer_height
            ]);

        // Front viewing aperture facing the cuvette
        // Circular optical aperture through the front wall of the holder.
        // The cutter travels from the chamber side into the sensor pocket.
        translate([casing_width/2, sensor_holder_y - 1, optical_height])
            rotate([-90,0,0])
                cylinder(h=4, d=sensor_aperture_diameter);

        // Rectangular side-wall exit for the Qw/ST cable.  It is positioned
        // high enough to meet the connector at the top of the board while
        // leaving the front optical wall intact.
        translate([
            sensor_holder_x + sensor_holder_outer_width - 3.5,
            sensor_cable_slit_y,
            sensor_cable_slit_z
        ])
            cube([
                5,
                sensor_cable_slit_width,
                sensor_cable_slit_height
            ]);
    }
}

// -------------------- Cylindrical optical tunnel --------------------
module optical_tube_segment(y_start, y_end)
{
    optical_tube_segment_custom(
        y_start,
        y_end,
        optical_tube_outer_diameter,
        optical_tube_inner_diameter
    );
}

module optical_tube_segment_custom(y_start, y_end, outer_diameter, inner_diameter)
{
    translate([casing_width/2, y_start, optical_height])
        rotate([-90,0,0])
            difference()
            {
                cylinder(h=y_end - y_start, d=outer_diameter);
                translate([0,0,-0.5])
                    cylinder(
                        h=y_end - y_start + 1,
                        d=inner_diameter
                    );
            }
}

module front_tube_segment(y_start, y_end)
{
    optical_tube_segment_custom(
        y_start,
        y_end,
        front_tube_outer_diameter,
        front_tube_inner_diameter
    );
}

module optical_tunnel()
{
    // One continuous wide LED-to-cuvette tunnel. The LED body can be inserted
    // directly into this tunnel without an additional ring.
    front_tube_segment(-led_collar_length, front_tube_end_y);

    // Rear section: cuvette holder to sensor holder
    optical_tube_segment(rear_tube_start_y, rear_tube_end_y);
}

// -------------------- Compact optical-only assembly --------------------
// This version removes the large rectangular outer casing. It retains only
// the parts that define and shield the optical path.
module optical_only_led_collar()
{
    translate([casing_width/2, -led_collar_length, optical_height])
        rotate([-90,0,0])
            difference()
            {
                cylinder(h=led_collar_length, d=led_collar_outer);
                translate([0,0,-1])
                    cylinder(h=led_collar_length+2, d=led_hole_diameter);
            }
}

module optical_only_tunnel()
{
    // The LED body fits directly into the continuous wide front tunnel.
    front_tube_segment(-led_collar_length, front_tube_end_y);

    optical_tube_segment(rear_tube_start_y, rear_tube_end_y);
}

module optical_only_assembly()
{
    union()
    {
        translate([cuvette_holder_x, cuvette_holder_y, cuvette_holder_mount_z])
            cuvette_holder(cuvette_holder_mount_z);
        optical_only_tunnel();
        internal_sensor_holder();
    }
}

// -------------------- Rectangular optical enclosure --------------------
// This is a separate outer shell for the optical-only assembly.  The
// Arduino, breadboard, and their wiring remain outside this enclosure.
// Coordinates are chosen to surround the existing optical assembly:
// LED collar front: y=-8 mm
// sensor-holder rear: y=53 mm
optical_enclosure_width = 44;
optical_enclosure_front_y = -11;
optical_enclosure_depth = 70;
optical_enclosure_height = 56;
optical_enclosure_wall = 3;
// A 1.2 mm floor leaves clearance below the existing holder mount at z=1.5
// while still giving six 0.2 mm print layers.
optical_enclosure_base = 1.2;
optical_enclosure_x = casing_width/2 - optical_enclosure_width/2;

optical_enclosure_lid_clearance = 2;
optical_enclosure_lid_thickness = 4;
optical_enclosure_lid_width = optical_enclosure_width +
    2*optical_enclosure_lid_clearance;
optical_enclosure_lid_depth = optical_enclosure_depth +
    2*optical_enclosure_lid_clearance;
optical_enclosure_lid_x = optical_enclosure_x - optical_enclosure_lid_clearance;
optical_enclosure_lid_y = optical_enclosure_front_y - optical_enclosure_lid_clearance;

module rectangular_optical_enclosure()
{
    difference()
    {
        translate([optical_enclosure_x, optical_enclosure_front_y, 0])
            cube([
                optical_enclosure_width,
                optical_enclosure_depth,
                optical_enclosure_height
            ]);

        // Hollow interior; the top remains open until the larger lid is
        // installed.
        translate([
            optical_enclosure_x + optical_enclosure_wall,
            optical_enclosure_front_y + optical_enclosure_wall,
            optical_enclosure_base
        ])
            cube([
                optical_enclosure_width - 2*optical_enclosure_wall,
                optical_enclosure_depth - 2*optical_enclosure_wall,
                optical_enclosure_height - optical_enclosure_base + 1
            ]);

        // LED entry through the front wall, aligned with the existing LED
        // collar and optical axis.
        translate([
            casing_width/2,
            optical_enclosure_front_y - 1,
            optical_height
        ])
            rotate([-90,0,0])
                cylinder(
                    h=optical_enclosure_wall + 2,
                    d=led_hole_diameter
                );

        // Cable exit through the right-hand wall. It aligns with the small
        // slit already present in the AS7343 sensor holder.
        translate([
            optical_enclosure_x + optical_enclosure_width -
                optical_enclosure_wall - 0.5,
            sensor_cable_slit_y,
            sensor_cable_slit_z
        ])
            cube([
                optical_enclosure_wall + 1,
                sensor_cable_slit_width,
                sensor_cable_slit_height
            ]);
    }
}

module rectangular_optical_enclosure_lid()
{
    difference()
    {
        translate([
            optical_enclosure_lid_x,
            optical_enclosure_lid_y,
            0
        ])
            cube([
                optical_enclosure_lid_width,
                optical_enclosure_lid_depth,
                optical_enclosure_lid_thickness
            ]);

        // Larger lid opening directly above the cuvette. The existing
        // separate cuvette access lid can close this opening.
        translate([
            casing_width/2 - cuvette_access_width/2,
            cuvette_centre_y - cuvette_access_depth/2,
            -1
        ])
            cube([
                cuvette_access_width,
                cuvette_access_depth,
                optical_enclosure_lid_thickness + 2
            ]);
    }
}

// Inspection-only model: the outer enclosure and optical assembly are shown
// together. Print the base and optical assembly separately for real use.
module rectangular_optical_enclosure_with_assembly()
{
    union()
    {
        rectangular_optical_enclosure();
        optical_only_assembly();
    }
}

// -------------------- Full breadboard + optical enclosure --------------------
// This enclosure houses the already-printed optical assembly and the user's
// half-size 400-point breadboard with the Nano mounted on it.
// Layout: optical assembly in the upper bay, electronics in the lower bay.
// The electronics remain exposed when the separate lid is removed.
full_enclosure_width = 94;
full_enclosure_depth = 140;
// The optical assembly reaches approximately 51 mm after placement. A 52 mm
// wall height leaves about 1 mm clearance below the main lid.
full_enclosure_height = 52;
full_enclosure_wall = 3;
full_enclosure_base = 3;

// User-measured half breadboard footprint: 81 x 61 mm. Position it across
// the enclosure width and forward in the extended electronics bay so its
// rear edge clears the lower screw bosses.
full_breadboard_x = 6.5;
full_breadboard_y = 63;
full_breadboard_width = 81;
full_breadboard_depth = 61;
full_breadboard_rail_height = 3;
full_breadboard_rail_thickness = 2;
// Set false for the open electronics-bay version.  The default preserves
// the earlier guided-breadboard design when this file is used directly.
full_breadboard_guides_enabled = is_undef(full_breadboard_guides_enabled)
    ? true
    : full_breadboard_guides_enabled;

// Solid divider shifted 10 mm toward the optical bay to lengthen the
// electronics bay without changing the outer enclosure dimensions.
full_electronics_bay_end_y = 58;
full_divider_end_y = 62;
full_optical_bay_end_y = 58;
full_assembly_tx = full_enclosure_width/2 - casing_width/2;
// Local optical assembly bounds are approximately y=-8 to y=55. With this
// translation it occupies world y=5 to y=68, immediately below the divider.
// The optical assembly keeps its original orientation.
full_assembly_ty = 13;
full_assembly_tz = 1.5;
full_optical_axis_x = full_enclosure_width/2;
full_optical_axis_z = optical_height + full_assembly_tz;
full_cuvette_y = cuvette_centre_y + full_assembly_ty;

// Cable routing for the full enclosure. The divider has two independent
// openings: one for the pre-installed LED wires and one for the AS7343 lead.
// The LED itself should be inserted into the optical tunnel before the
// optical assembly is fitted into the enclosure; these are cable openings,
// not optical apertures.
full_divider_wire_slot_width = 12;
full_divider_wire_slot_height = 8;
full_divider_wire_slot_z = 16;
full_led_wire_slot_x = 32;
full_sensor_wire_slot_x = 62;

// The USB cable remains connected to the Nano and exits through a small
// pass-through for the cable jacket only. The connector is not intended to
// pass through this opening.
full_usb_slot_width = 8;
full_usb_slot_height = 6;
full_usb_slot_y = 105;
full_usb_slot_z = 8;

// Raised corner guides for the removable breadboard. The guides sit outside
// the nominal 84 x 56 mm breadboard footprint, so they retain the breadboard
// without occupying its connection holes or interfering with the Nano pins.
full_breadboard_corner_arm = 8;
full_breadboard_corner_ridge_height = 6;
full_breadboard_corner_ridge_thickness = 2;

// Crosswise guides reduce the unused space around the already-printed optical
// assembly. The two ridges are rotated 90 degrees relative to the previous
// side rails and run across the complete optical assembly width.
full_optical_guide_left_x = 23;
full_optical_guide_right_x = 55;
full_optical_guide_start_y = 12;
full_optical_guide_end_y = 72;
full_optical_guide_height = 10;
full_optical_guide_thickness = 2;

// M3 screw positions. Pilot holes let M3 screws thread directly into the
// printed plastic bosses; the lid has separate clearance holes.
full_screw_positions = [
    [8, 8],
    [full_enclosure_width - 8, 8],
    // The lower pair remains at the bottom end of the breadboard chamber.
    [8, full_enclosure_depth - 8],
    [full_enclosure_width - 8, full_enclosure_depth - 8]
];
full_lid_clearance = 2;
full_lid_thickness = 4;
full_lid_width = full_enclosure_width + 2*full_lid_clearance;
full_lid_depth = full_enclosure_depth + 2*full_lid_clearance;
full_m3_insert_hole_diameter = 2.6;
full_m3_insert_depth = 8;

// Dedicated cuvette cap for the full enclosure. The 30 mm plate rests on the
// main lid; the 13.2 mm locating plug enters the 14 mm lid opening. The cap
// is modelled in its installed orientation, so it may need a 180-degree
// rotation in the slicer for easier support-free printing.
full_cuvette_cap_plate_width = 30;
full_cuvette_cap_plate_depth = 30;
full_cuvette_cap_plate_thickness = 3;
full_cuvette_cap_plug_width = 13.2;
full_cuvette_cap_plug_depth = 13.2;
full_cuvette_cap_plug_length = 4;

module full_breadboard_locators()
{
    // Four low rails hold the breadboard in place while keeping its top and
    // wiring exposed.
    translate([full_breadboard_x - full_breadboard_rail_thickness,
               full_breadboard_y - full_breadboard_rail_thickness,
               full_enclosure_base])
        cube([full_breadboard_rail_thickness,
              full_breadboard_depth + 2*full_breadboard_rail_thickness,
              full_breadboard_rail_height]);

    translate([full_breadboard_x + full_breadboard_width,
               full_breadboard_y - full_breadboard_rail_thickness,
               full_enclosure_base])
        cube([full_breadboard_rail_thickness,
              full_breadboard_depth + 2*full_breadboard_rail_thickness,
              full_breadboard_rail_height]);

    translate([full_breadboard_x - full_breadboard_rail_thickness,
               full_breadboard_y - full_breadboard_rail_thickness,
               full_enclosure_base])
        cube([full_breadboard_width + 2*full_breadboard_rail_thickness,
              full_breadboard_rail_thickness,
              full_breadboard_rail_height]);

    translate([full_breadboard_x - full_breadboard_rail_thickness,
               full_breadboard_y + full_breadboard_depth,
               full_enclosure_base])
        cube([full_breadboard_width + 2*full_breadboard_rail_thickness,
              full_breadboard_rail_thickness,
              full_breadboard_rail_height]);
}

module full_breadboard_corner_ridges()
{
    // Each L-corner overlaps by the ridge thickness. This keeps the printed
    // corner guide a valid solid instead of two boxes touching only at an
    // edge, which some slicers/OpenSCAD versions reject as non-manifold.
    // Front-left
    translate([
        full_breadboard_x - full_breadboard_corner_ridge_thickness,
        full_breadboard_y - full_breadboard_corner_ridge_thickness,
        full_enclosure_base
    ])
        cube([
            full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_arm + full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_height
        ]);
    translate([
        full_breadboard_x - full_breadboard_corner_ridge_thickness,
        full_breadboard_y - full_breadboard_corner_ridge_thickness,
        full_enclosure_base
    ])
        cube([
            full_breadboard_corner_arm + full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_height
        ]);

    // Front-right
    translate([
        full_breadboard_x + full_breadboard_width,
        full_breadboard_y - full_breadboard_corner_ridge_thickness,
        full_enclosure_base
    ])
        cube([
            full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_arm + full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_height
        ]);
    translate([
        full_breadboard_x + full_breadboard_width -
            full_breadboard_corner_arm,
        full_breadboard_y - full_breadboard_corner_ridge_thickness,
        full_enclosure_base
    ])
        cube([
            full_breadboard_corner_arm + full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_height
        ]);

    // Rear-left
    translate([
        full_breadboard_x - full_breadboard_corner_ridge_thickness,
        full_breadboard_y + full_breadboard_depth -
            full_breadboard_corner_arm,
        full_enclosure_base
    ])
        cube([
            full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_arm + full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_height
        ]);
    translate([
        full_breadboard_x - full_breadboard_corner_ridge_thickness,
        full_breadboard_y + full_breadboard_depth,
        full_enclosure_base
    ])
        cube([
            full_breadboard_corner_arm + full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_height
        ]);

    // Rear-right
    translate([
        full_breadboard_x + full_breadboard_width,
        full_breadboard_y + full_breadboard_depth -
            full_breadboard_corner_arm,
        full_enclosure_base
    ])
        cube([
            full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_arm + full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_height
        ]);
    translate([
        full_breadboard_x + full_breadboard_width -
            full_breadboard_corner_arm,
        full_breadboard_y + full_breadboard_depth,
        full_enclosure_base
    ])
        cube([
            full_breadboard_corner_arm + full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_thickness,
            full_breadboard_corner_ridge_height
        ]);
}

module full_optical_assembly_guides()
{
    // Two continuous crosswise ridges snug the optical assembly at its front
    // and rear ends without enclosing the sensor or blocking the cuvette
    // opening from above.
    translate([
        full_optical_guide_left_x,
        full_optical_guide_start_y,
        full_enclosure_base
    ])
        cube([
            full_optical_guide_right_x - full_optical_guide_left_x +
                full_optical_guide_thickness,
            full_optical_guide_thickness,
            full_optical_guide_height
        ]);

    translate([
        full_optical_guide_left_x,
        full_optical_guide_end_y,
        full_enclosure_base
    ])
        cube([
            full_optical_guide_right_x - full_optical_guide_left_x +
                full_optical_guide_thickness,
            full_optical_guide_thickness,
            full_optical_guide_height
        ]);
}

module full_lid_screw_holes()
{
    for (position = full_screw_positions)
        translate([
            position[0] + full_lid_clearance,
            position[1] + full_lid_clearance,
            -1
        ])
            cylinder(h=full_lid_thickness + 2, d=3.6);
}

module full_base_screw_insert_holes()
{
    for (position = full_screw_positions)
        translate([position[0], position[1], -1])
            cylinder(
                h=full_m3_insert_depth + 2,
                d=full_m3_insert_hole_diameter
            );
}

module full_system_enclosure_base()
{
    difference()
    {
        union()
        {
            // Main tray with open top.
            difference()
            {
                cube([
                    full_enclosure_width,
                    full_enclosure_depth,
                    full_enclosure_height
                ]);

                translate([
                    full_enclosure_wall,
                    full_enclosure_wall,
                    full_enclosure_base
                ])
                    cube([
                        full_enclosure_width - 2*full_enclosure_wall,
                        full_enclosure_depth - 2*full_enclosure_wall,
                        full_enclosure_height - full_enclosure_base + 1
                    ]);
            }

            // Solid divider between electronics and optical bays. Only the
            // two dedicated wire pass-throughs below are cut into it.
            translate([
                full_enclosure_wall,
                full_electronics_bay_end_y,
                full_enclosure_base
            ])
                cube([
                    full_enclosure_width - 2*full_enclosure_wall,
                    full_divider_end_y - full_electronics_bay_end_y,
                    full_enclosure_height - full_enclosure_base
                ]);

            if (full_breadboard_guides_enabled)
            {
                full_breadboard_locators();
                full_breadboard_corner_ridges();
            }
            // The optical assembly is deliberately left without internal
            // retaining ridges. It remains positioned by the enclosure,
            // divider, and lid while keeping the optical chamber open.

            // Reinforced corner bosses for the lid screws.
            for (position = full_screw_positions)
                translate([position[0], position[1], full_enclosure_base])
                    cylinder(h=full_enclosure_height - full_enclosure_base,
                             d=10);
        }

        // Blind M3 pilot holes in the plastic screw bosses. The cutter is
        // positioned from the top down.
        for (position = full_screw_positions)
            translate([
                position[0],
                position[1],
                full_enclosure_height - full_m3_insert_depth
            ])
                cylinder(
                    h=full_m3_insert_depth + 0.5,
                    d=full_m3_insert_hole_diameter
                );

        // LED-wire opening through the divider. The LED is fitted into the
        // optical tunnel before the optical assembly is installed.
        translate([
            full_led_wire_slot_x,
            full_electronics_bay_end_y - 1,
            full_divider_wire_slot_z
        ])
            cube([
                full_divider_wire_slot_width,
                full_divider_end_y - full_electronics_bay_end_y + 2,
                full_divider_wire_slot_height
            ]);

        // Separate AS7343 sensor-wire opening through the divider.
        translate([
            full_sensor_wire_slot_x,
            full_electronics_bay_end_y - 1,
            full_divider_wire_slot_z
        ])
            cube([
                full_divider_wire_slot_width,
                full_divider_end_y - full_electronics_bay_end_y + 2,
                full_divider_wire_slot_height
            ]);

        // Small USB cable pass-through in the right-hand electronics wall.
        translate([
            full_enclosure_width - full_enclosure_wall - 1,
            full_usb_slot_y,
            full_usb_slot_z
        ])
            cube([
                full_enclosure_wall + 2,
                full_usb_slot_width,
                full_usb_slot_height
            ]);
    }
}

module full_system_enclosure_lid()
{
    difference()
    {
        cube([full_lid_width, full_lid_depth, full_lid_thickness]);

        // Four M3 clearance holes. Screws pass through the lid and thread
        // directly into the plastic pilot holes in the base bosses.
        full_lid_screw_holes();

        // Cuvette opening directly above the translated cuvette holder.
        translate([
            full_optical_axis_x + full_lid_clearance - cuvette_access_width/2,
            full_cuvette_y + full_lid_clearance - cuvette_access_depth/2,
            -1
        ])
            cube([
                cuvette_access_width,
                cuvette_access_depth,
                full_lid_thickness + 2
            ]);
    }
}

module full_cuvette_access_cap()
{
    union()
    {
        // The locating plug is below the plate in the installed orientation.
        translate([
            (full_cuvette_cap_plate_width - full_cuvette_cap_plug_width)/2,
            (full_cuvette_cap_plate_depth - full_cuvette_cap_plug_depth)/2,
            0
        ])
            cube([
                full_cuvette_cap_plug_width,
                full_cuvette_cap_plug_depth,
                full_cuvette_cap_plug_length
            ]);

        translate([0, 0, full_cuvette_cap_plug_length])
            cube([
                full_cuvette_cap_plate_width,
                full_cuvette_cap_plate_depth,
                full_cuvette_cap_plate_thickness
            ]);
    }
}

// Inspection-only model. The real printable parts are the base and lid; the
// already-printed optical assembly is shown here in its intended position.
module full_system_enclosure_with_optical_assembly()
{
    union()
    {
        full_system_enclosure_base();
        translate([full_assembly_tx, full_assembly_ty, full_assembly_tz])
            optical_only_assembly();
        translate([-full_lid_clearance, -full_lid_clearance, full_enclosure_height + 8])
            full_system_enclosure_lid();
    }
}

// -------------------- Chamber bases --------------------
module casing_base_with_wire_guide()
{
    // The sensor holder is added after hollowing the shell so it remains
    // inside the chamber instead of being cut away by the hollowing step.
    union()
    {
        chamber_shell();
        // Fixed cuvette holder. The cuvette itself remains removable.
        translate([cuvette_holder_x, cuvette_holder_y, cuvette_holder_mount_z])
            cuvette_holder(cuvette_holder_mount_z);
        internal_sensor_holder();
        internal_sensor_cable_guide();
    }
}

// Base with the cylindrical optical tunnel but without the rectangular
// cable-guide rails.
module casing_base_with_tunnel()
{
    union()
    {
        chamber_shell();
        translate([cuvette_holder_x, cuvette_holder_y, cuvette_holder_mount_z])
            cuvette_holder(cuvette_holder_mount_z);
        optical_tunnel();
        internal_sensor_holder();
    }
}

// Final default casing base: no rectangular wire guide, but the small
// circular rear cable hole remains in the chamber shell.
module casing_base()
{
    union()
    {
        chamber_shell();
        // Fixed cuvette holder. The cuvette itself remains removable.
        translate([cuvette_holder_x, cuvette_holder_y, cuvette_holder_mount_z])
            cuvette_holder(cuvette_holder_mount_z);
        internal_sensor_holder();
    }
}

// Compatibility alias for the no-guide version.
module casing_base_without_wire_guide()
{
    casing_base();
}

// -------------------- Removable cuvette holder --------------------
module cuvette_holder(holder_mount_z = base_thickness)
{
    difference()
    {
        cube([cuvette_holder_width, cuvette_holder_depth, cuvette_holder_height]);

        // Cuvette pocket, open at the top and centred inside the widened rim
        translate([
            (cuvette_holder_width - (cuvette_width + 2*cuvette_clearance))/2,
            (cuvette_holder_depth - (cuvette_depth + 2*cuvette_clearance))/2,
            cuvette_holder_wall
        ])
            cube([
                cuvette_width + 2*cuvette_clearance,
                cuvette_depth + 2*cuvette_clearance,
                cuvette_holder_height + 2
            ]);

        // Circular light opening through the front and rear walls.
        // Keep the optical centre at optical_height regardless of the
        // holder's mounting height.
        translate([
            cuvette_holder_width/2,
            -1,
            optical_height - holder_mount_z
        ])
            rotate([-90,0,0])
                cylinder(h=cuvette_holder_depth + 2, d=cuvette_aperture_diameter);
    }
}

// Optional standalone copy of the internal holder for testing or replacement.
module sensor_holder_test_piece()
{
    difference()
    {
        cube([sensor_holder_outer_width, sensor_holder_depth, sensor_holder_outer_height]);

        translate([sensor_slot_rail, 2, sensor_vertical_rail])
            cube([sensor_slot_inner_width, sensor_holder_depth - 3, sensor_holder_outer_height]);

        // Local optical height matches the global holder alignment.
        translate([
            sensor_holder_outer_width/2,
            -1,
            sensor_vertical_rail + sensor_height/2
        ])
            rotate([-90,0,0])
                cylinder(h=4, d=sensor_aperture_diameter);

        // Matching side-wall cable slit on the standalone test piece.
        translate([
            sensor_holder_outer_width - 3.5,
            (sensor_holder_depth - sensor_cable_slit_width)/2,
            (sensor_holder_outer_height - sensor_cable_slit_height)/2
        ])
            cube([5, sensor_cable_slit_width, sensor_cable_slit_height]);
    }
}

// -------------------- Removable lid --------------------
module casing_lid()
{
    lid_clearance = 2;
    lid_thickness = 4;

    // The main lid stays in place but has a dedicated opening above the
    // cuvette. The separate cuvette lid closes this opening.
    difference()
    {
        cube([
            casing_width + 2*lid_clearance,
            casing_depth + 2*lid_clearance,
            lid_thickness
        ]);

        translate([
            casing_width/2 - cuvette_access_width/2,
            cuvette_centre_y - cuvette_access_depth/2,
            -1
        ])
            cube([cuvette_access_width, cuvette_access_depth, lid_thickness + 2]);
    }
}

// -------------------- Separate cuvette access lid --------------------
module cuvette_access_lid()
{
    // Cap with a shallow outer locating skirt. The skirt fits around the
    // existing holder without reducing the cuvette pocket dimensions or
    // touching the cuvette itself.
    plate_width = cuvette_holder_width + 4;
    plate_depth = cuvette_holder_depth + 4;
    plate_thickness = 3;
    skirt_depth = 2;
    skirt_outer_width = cuvette_holder_width + 2;
    skirt_outer_depth = cuvette_holder_depth + 2;
    skirt_inner_width = cuvette_holder_width + 0.6;
    skirt_inner_depth = cuvette_holder_depth + 0.6;

    union()
    {
        // The plate is raised above the seating skirt.
        translate([0, 0, skirt_depth])
            cube([plate_width, plate_depth, plate_thickness]);

        // Thin rectangular skirt, open underneath, which locates the cap on
        // the outside of the cuvette holder.
        translate([
            (plate_width - skirt_outer_width)/2,
            (plate_depth - skirt_outer_depth)/2,
            0
        ])
            difference()
            {
                cube([skirt_outer_width, skirt_outer_depth, skirt_depth]);
                translate([
                    (skirt_outer_width - skirt_inner_width)/2,
                    (skirt_outer_depth - skirt_inner_depth)/2,
                    -0.1
                ])
                    cube([
                        skirt_inner_width,
                        skirt_inner_depth,
                        skirt_depth + 0.2
                    ]);
            }
    }
}

// Optional removable LED collar
module led_collar_part()
{
    difference()
    {
        cylinder(h=led_collar_length, d=led_collar_outer);
        translate([0,0,-1])
            cylinder(h=led_collar_length+2, d=led_hole_diameter);
    }
}

// -------------------- Print layouts --------------------
module print_layout(with_wire_guide = true)
{
    if (with_wire_guide)
        casing_base_with_wire_guide();
    else
        casing_base();

    // Removable parts laid out beside the chamber
    translate([casing_width + 15, 0, 0])
        casing_lid();

    translate([casing_width + 105, 0, 0])
        cuvette_access_lid();

    // Optional test pieces, not required for normal assembly
    translate([casing_width + 50, 28, 0])
        sensor_holder_test_piece();

    translate([casing_width + 85, 28, 0])
        led_collar_part();
}

// -------------------- Render modes --------------------
if (render_mode == 0) print_layout(false);
if (render_mode == 1) casing_base();
if (render_mode == 2) casing_lid();
if (render_mode == 3) cuvette_holder();
if (render_mode == 4) sensor_holder_test_piece();
if (render_mode == 5) led_collar_part();
if (render_mode == 6) casing_base_with_wire_guide();
if (render_mode == 7) print_layout(true);
if (render_mode == 8) cuvette_access_lid();
if (render_mode == 9) optical_tunnel();
if (render_mode == 10) casing_base_with_tunnel();
if (render_mode == 11) optical_only_assembly();
if (render_mode == 12) rectangular_optical_enclosure();
if (render_mode == 13) rectangular_optical_enclosure_lid();
if (render_mode == 14) rectangular_optical_enclosure_with_assembly();
if (render_mode == 16) full_system_enclosure_base();
if (render_mode == 17) full_system_enclosure_lid();
if (render_mode == 18) full_system_enclosure_with_optical_assembly();
if (render_mode == 19) full_cuvette_access_cap();



