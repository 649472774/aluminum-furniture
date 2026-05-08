//
// 5-Drawer Cabinet  --  All-Bracket Joinery (auto-generated)
//   Body:  313 x 400 x 820 mm    Base:  273 x 380 x 140 mm
//   Body inset 20mm L+R+back from cabinet front (front flush)
//   Joinery: 42 M5 inner-hidden corner brackets, all in T-slots
//
include <NopSCADlib/lib.scad>

W = 313; D = 400; HB = 820; P = 20;
WB = 273; DB = 380; HBASE = 140;
DC = 5; TYPE = E2020;
BX = (W - WB) / 2;              // 20mm X inset of base (each side)
BY = 0;                          // base flush at front (back inset 20mm)
RX = W - 2*P;
RY = D - 2*P;

// ============ BASE FRAME (Z = 0..HBASE) ============
// POST-ON-BEAM: base vert shortened to HBASE-P=120, base Y-rail at Z=120..140
// extended in Y to span FULL base depth (Y=0..DB), so the rail sits ON TOP
// of the base verts (rail bears vertical load directly down through verts).
module bvert(x, y) {
    translate([BX + x + P/2, BY + y + P/2, 0])
        extrusion(TYPE, HBASE - P, center = false);    // 120mm tall, top at Z=120
}
module bxrail(y, z) {
    translate([BX + P, BY + y + P/2, z + P/2]) rotate([0, 90, 0])
        extrusion(TYPE, WB - 2*P, center = false);     // between L+R Y-rails
}
module byrail_long(x, z) {                             // EXTENDED full base depth
    translate([BX + x + P/2, BY, z + P/2]) rotate([-90, 0, 0])
        extrusion(TYPE, DB, center = false);            // sits ON TOP of base verts
}

// 4 base legs (shortened to HBASE-P = 120mm, top face at Z=120)
bvert(0,0); bvert(WB-P,0); bvert(0,DB-P); bvert(WB-P,DB-P);
// Base top rectangle: Y-rails extended over base verts (post-on-beam)
//   X-rails butt between Y-rails (their length is unchanged, WB-2P = 233mm)
bxrail(0,    HBASE-P);   bxrail(DB-P, HBASE-P);
byrail_long(0,    HBASE-P);   byrail_long(WB-P, HBASE-P);

// ============ BODY (Z = HBASE..HBASE+HB) ============
// POST-ON-BEAM: body vert raised to start at Z=HBASE+P=160 (sits on body
// bottom Y-rail). Body vert length HB-P=800. Body bottom Y-rail at
// Z=140..160 extended in Y to span FULL body depth (Y=0..D), so it bears
// the body verts directly above.
module vert(x, y) {
    translate([x + P/2, y + P/2, HBASE + P])
        extrusion(TYPE, HB - P, center = false);        // 800mm tall, top Z=960
}
module xrail(y, z) {
    translate([P, y + P/2, HBASE + z + P/2]) rotate([0, 90, 0])
        extrusion(TYPE, RX, center = false);
}
module yrail(x, z) {
    translate([x + P/2, P, HBASE + z + P/2]) rotate([-90, 0, 0])
        extrusion(TYPE, RY, center = false);            // between verts (380mm)
}
module yrail_long(x, z) {                              // EXTENDED full body depth
    translate([x + P/2, 0, HBASE + z + P/2]) rotate([-90, 0, 0])
        extrusion(TYPE, D, center = false);             // 420mm, under body verts
}

vert(0,0); vert(W-P,0); vert(0,D-P); vert(W-P,D-P);
// X-rails: ONLY 2 top + 1 BACK bottom
//   (front bottom X-rail REMOVED -- would foul drawer #1's L-brackets;
//    body-base bracket pairs at the L-corners replace its shear role)
xrail(D-P, 0);                 // back bottom (kept, doesn't block drawer)
xrail(0,    HB-P);             // front top
xrail(D-P,  HB-P);             // back top
// BOTTOM Y-rails (extended) bear the body verts above
yrail_long(0, 0);  yrail_long(W-P, 0);
// TOP Y-rails (between verts, normal length)
yrail(0, HB-P);    yrail(W-P, HB-P);
// Middle dividers (Y-rails) for 5 drawers — between verts (verts run through)
for (z = [160, 320, 480, 640]) { yrail(0, z); yrail(W-P, z); }

// ============ M5 INNER CORNER BRACKETS ============
// Two render modes (toggle REAL_BRACKETS in design.py):
//   true  = realistic L-shaped brackets with grub-screw heads
//   false = simple colored cubes straddling each L-edge (faster)
//   DARK BLUE  = body frame brackets
//   DARK GREEN = base frame brackets
//   BRIGHT RED = body-to-base joint brackets (special, in the L-corner)
REAL_BRACKETS = true;

// Color lookup
function bracket_color(kind) =
    kind == "body"     ? [0.10, 0.25, 0.65] :
    kind == "base"     ? [0.10, 0.50, 0.20] :
                         [0.95, 0.20, 0.10];

// --- NopSCADlib E20 inner corner bracket (canonical orientation) ---
//   extrusion_inner_corner_bracket() natively places the L-corner at
//   (-offset, -offset, 0) where offset = extrusion_tab_thickness(E2020)
//   + nut_thickness(M4_sliding_t_nut) = 2.0 + 3.7 = 5.7 mm.
//   After its internal rotate([-90,0,0]), arm1 goes +X and arm2 goes +Y,
//   which already matches our canonical frame.
//   translate([5.7, 5.7, 0]) shifts the L-corner to origin.
//
//   IMPORTANT: NopSCADlib's extrusion_inner_corner_bracket() only supports
//   GRUB SCREWS (find_screw(hs_grub, ...) is hard-coded inside the library).
//   Setting grub_screws=false just suppresses ALL screw rendering - it does
//   NOT render socket head cap screws. To visualise the project's real M5x8
//   socket-head bolts, we manually overlay NopSCADlib's M5_cap_screw model
//   at the same hole positions the library uses internally.
//
//   For 'bodybase' we render a custom flat angle plate, since the
//   body Y-rail (X=0..20) and base Y-rail (X=20..40) are PARALLEL and at
//   different X positions — this is NOT a perpendicular L-joint and so
//   NopSCADlib's inner-corner bracket can't physically engage it.
//   Plate: 40 x 40 x 4 mm with 4 x M5 screw heads (visualised as cylinders).
//   Cx span ±20 (vertical, across z=140 joint, covers body-rail-top to
//        base-rail-bottom = ±20 from joint center).
//   Cy span ±20 (horizontal, along Y, sits over both rails).
//   Cz thickness ±2 (perpendicular to plate).
module mybracket(kind="body") {
    color(bracket_color(kind))
        if (kind == "bodybase") {
            translate([-20, -20, -2])
                cube([40, 40, 4]);
            // 4 M5 socket-head bolts (real NopSCADlib model)
            for (dx = [-12, 12], dy = [-12, 12])
                translate([dx, dy, 2])
                    rotate([180, 0, 0])
                        screw(M5_cap_screw, 8);
        } else {
            translate([5.7, 5.7, 0]) {
                extrusion_inner_corner_bracket(E20_inner_corner_bracket,
                    grub_screws=false, extrusion=E2020);
                // Overlay real M5x8 cap screws at the bracket's t-nut hole
                // positions (mirroring NopSCADlib's internal screw placement
                // logic, but using cap screws instead of grub screws).
                // E20_inner_corner_bracket = [name, [26,25,4.7], M4_tnut, E2020t, [7,6]]
                //   bracket_size = [26, 25, 4.7], screw_offsets = [7, 6]
                //   offset (translation) = extrusion_tab_thickness + tnut_thickness = 5.7
                let(bsx = 26, bsy = 25, sox = 7, soy = 6, ofs = 5.7)
                    translate([-ofs, -ofs])
                        rotate([-90, 0, 0]) {
                            rotate([0, -90, 180])
                                translate([bsx - sox, 0, ofs])
                                    screw(M5_cap_screw, 8);
                            translate([bsy - soy, 0, ofs])
                                screw(M5_cap_screw, 8);
                        }
            }
        }
}

// --- Simple cube fallback (straddles the L-edge) ---
module mybracket_cube(kind="body") {
    color(bracket_color(kind))
        translate([-7, -7, -7]) cube([14, 14, 14]);
}

// One bracket placement: 4x4 transform matrix + kind tag
// (matrix maps canonical bracket frame into world)
module place_bracket(M, kind) {
    multmatrix(M) {
        if (REAL_BRACKETS) mybracket(kind);
        else               mybracket_cube(kind);
    }
}

// All brackets (42 total)
brackets = [
  [[[0.00, 0.00, 1.00, 10.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 160.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [1.00, 0.00, 0.00, 20.00], [0.00, -1.00, 0.00, 940.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 320.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 480.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 640.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 800.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[1.00, 0.00, 0.00, 20.00], [0.00, 0.00, 1.00, 10.00], [0.00, -1.00, 0.00, 940.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 160.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [1.00, 0.00, 0.00, 20.00], [0.00, -1.00, 0.00, 940.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 320.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 480.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 640.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [1.00, 0.00, 0.00, 20.00], [0.00, 1.00, 0.00, 800.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[-1.00, 0.00, 0.00, 293.00], [0.00, 0.00, 1.00, 10.00], [0.00, -1.00, 0.00, 940.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 160.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [-1.00, 0.00, 0.00, 380.00], [0.00, -1.00, 0.00, 940.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 320.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 480.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 640.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 10.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 800.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[1.00, 0.00, 0.00, 20.00], [0.00, 0.00, -1.00, 390.00], [0.00, -1.00, 0.00, 940.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[1.00, 0.00, 0.00, 20.00], [0.00, 0.00, -1.00, 390.00], [0.00, 1.00, 0.00, 160.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 160.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [-1.00, 0.00, 0.00, 380.00], [0.00, -1.00, 0.00, 940.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 320.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 480.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 640.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, -1.00, 303.00], [-1.00, 0.00, 0.00, 380.00], [0.00, 1.00, 0.00, 800.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[-1.00, 0.00, 0.00, 293.00], [0.00, 0.00, -1.00, 390.00], [0.00, -1.00, 0.00, 940.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[-1.00, 0.00, 0.00, 293.00], [0.00, 0.00, -1.00, 390.00], [0.00, 1.00, 0.00, 160.00], [0.00, 0.00, 0.00, 1.00]], "body"],
  [[[0.00, 0.00, 1.00, 30.00], [1.00, 0.00, 0.00, 20.00], [0.00, -1.00, 0.00, 120.00], [0.00, 0.00, 0.00, 1.00]], "base"],
  [[[1.00, 0.00, 0.00, 40.00], [0.00, 0.00, 1.00, 10.00], [0.00, -1.00, 0.00, 120.00], [0.00, 0.00, 0.00, 1.00]], "base"],
  [[[0.00, 0.00, -1.00, 283.00], [1.00, 0.00, 0.00, 20.00], [0.00, -1.00, 0.00, 120.00], [0.00, 0.00, 0.00, 1.00]], "base"],
  [[[-1.00, 0.00, 0.00, 273.00], [0.00, 0.00, 1.00, 10.00], [0.00, -1.00, 0.00, 120.00], [0.00, 0.00, 0.00, 1.00]], "base"],
  [[[0.00, 0.00, 1.00, 30.00], [-1.00, 0.00, 0.00, 360.00], [0.00, -1.00, 0.00, 120.00], [0.00, 0.00, 0.00, 1.00]], "base"],
  [[[1.00, 0.00, 0.00, 40.00], [0.00, 0.00, -1.00, 370.00], [0.00, -1.00, 0.00, 120.00], [0.00, 0.00, 0.00, 1.00]], "base"],
  [[[0.00, 0.00, -1.00, 283.00], [-1.00, 0.00, 0.00, 360.00], [0.00, -1.00, 0.00, 120.00], [0.00, 0.00, 0.00, 1.00]], "base"],
  [[[-1.00, 0.00, 0.00, 273.00], [0.00, 0.00, -1.00, 370.00], [0.00, -1.00, 0.00, 120.00], [0.00, 0.00, 0.00, 1.00]], "base"],
  [[[0.00, 0.00, 1.00, 20.00], [0.00, 1.00, 0.00, 38.00], [1.00, 0.00, 0.00, 140.00], [0.00, 0.00, 0.00, 1.00]], "bodybase"],
  [[[0.00, 0.00, 1.00, 20.00], [0.00, -1.00, 0.00, 362.00], [1.00, 0.00, 0.00, 140.00], [0.00, 0.00, 0.00, 1.00]], "bodybase"],
  [[[0.00, 0.00, -1.00, 293.00], [0.00, 1.00, 0.00, 38.00], [1.00, 0.00, 0.00, 140.00], [0.00, 0.00, 0.00, 1.00]], "bodybase"],
  [[[0.00, 0.00, -1.00, 293.00], [0.00, -1.00, 0.00, 362.00], [1.00, 0.00, 0.00, 140.00], [0.00, 0.00, 0.00, 1.00]], "bodybase"]
];
for (b = brackets)
    place_bracket(b[0], b[1]);

// ============ Drawer placeholders (boxes) ============
DH = (HB - 2*P - (DC-1)*P) / DC;
for (i = [0 : DC-1]) {
    z0 = P + i * (DH + P);
    // Box closed position: 20mm overhang at front
    color([0.85, 0.85, 0.92, 0.55])
        translate([P + (RX-270)/2, -20, HBASE + z0 + 5])
            cube([270, 346, 130]);
}

// ============ Leveling feet under base ============
foot_h = 25;
for (x = [P/2, WB-P/2], y = [P/2, DB-P/2])
    color([0.2,0.2,0.2])
        translate([BX + x, BY + y, -foot_h])
            cylinder(h = foot_h, r1 = 14, r2 = 8, $fn = 32);

// ============ Visual reference: kick boards (semi-transparent) ============
KB_H = 130;
KB_PROTRUSION = 18;
color([0.6, 0.4, 0.2, 0.18]) {
    // left wall kick board
    translate([-KB_PROTRUSION - 4, -30, 0])
        cube([KB_PROTRUSION, D + 60, KB_H]);
    // right wall kick board
    translate([W + 4, -30, 0])
        cube([KB_PROTRUSION, D + 60, KB_H]);
    // back wall kick board (offset behind base back face)
    translate([-30, D + 4, 0])
        cube([W + 60, KB_PROTRUSION, KB_H]);
}
