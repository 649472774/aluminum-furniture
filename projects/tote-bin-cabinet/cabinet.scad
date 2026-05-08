//
// 5-Drawer Cabinet  --  All-Bracket Joinery (auto-generated)
//   Body:  313 x 400 x 820 mm    Base:  273 x 380 x 140 mm
//   Body inset 20mm L+R+back from cabinet front (front flush)
//   Joinery: 42 brackets total
//     - 38 external L corner brackets (E20, M5 cap screw + T-nut)
//     - 4 stiffener plates at body/base joint (custom 40x40x4 + 4 M5 bolts)
//
include <NopSCADlib/lib.scad>

// M5 variant of NopSCADlib's E20_corner_bracket (default uses M4 t-nut).
// Re-using NopSCADlib's bracket geometry but with M5 sliding T-nut so the
// assembly module (extrusion_corner_bracket_assembly) auto-picks M5 cap
// screw + M5 T-nut models. Hole clearance also auto-sized for M5.
E20_corner_bracket_M5 = ["E20_corner_bracket_M5", [28, 28, 20], 2, 3, 19.5,
                         M5_sliding_t_nut, E2020t];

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

// ============ CORNER BRACKETS ============
// Two render modes (toggle REAL_BRACKETS in design.py):
//   true  = realistic NopSCADlib bracket models with cap screws + T-nuts
//   false = simple colored cubes straddling each L-edge (faster)
//   DARK BLUE  = body frame brackets   (external L, E20)
//   DARK GREEN = base frame brackets   (external L, E20)
//   BRIGHT RED = body-to-base joint brackets (custom stiffener plate)
REAL_BRACKETS = true;

// Color lookup
function bracket_color(kind) =
    kind == "body"     ? [0.10, 0.25, 0.65] :
    kind == "base"     ? [0.10, 0.50, 0.20] :
                         [0.95, 0.20, 0.10];

// --- BRACKET DESIGN PRINCIPLE ---
//   This cabinet is a simple rectangular frame with light loads (plastic
//   bins, ~5 kg each). For 38 of the 42 joints we use the EXTERNAL L
//   corner bracket (NopSCADlib extrusion_corner_bracket_assembly), which:
//     - is the cheapest 2020 connector (~0.5 RMB / pc on Taobao)
//     - is shear-loaded (much stronger than grub-screw friction)
//     - needs ZERO machining (T-nuts slide into existing slots)
//     - uses 1 M5 cap screw + 1 sliding T-nut per arm = 2 of each per bracket
//   For the 4 'bodybase' joints (parallel Y-rails at different X positions,
//   spanning the body/base junction) the external L bracket cannot engage,
//   so we use a custom 40 x 40 x 4 mm flat stiffener plate with 4 x M5 cap
//   screws. (See AGENTS.md case 2 for why we no longer mix inner+external.)
//
//   NOTE on canonical pose:
//     NopSCADlib's extrusion_corner_bracket_assembly(E20_corner_bracket_M5)
//     places its L-spine along the canonical Z axis (+/-10 mm), with plate
//     1 (length along +Y, normal +X, sits on profile-1 +X face) and plate
//     2 (length along +X, normal +Y, sits on profile-2 +Y face).  The
//     existing bracket transform M (built from leg1/leg2/back in
//     compute_brackets) maps:
//        canonical X -> world leg1 (profile-1 long axis)
//        canonical Y -> world leg2 (profile-2 long axis)
//        canonical Z -> world body = -back   (cabinet interior side)
//     so this cascades to: plate 1 long edge along profile-1, plate 2
//     long edge along profile-2, spine across the corner-shared width.
//     No extra rotation needed.
module mybracket(kind="body") {
    color(bracket_color(kind))
        if (kind == "bodybase") {
            // Custom flat stiffener plate (40x40x4) for parallel-rail joint
            translate([-20, -20, -2])
                cube([40, 40, 4]);
            // 4 M5 socket-head bolts (real NopSCADlib model)
            for (dx = [-12, 12], dy = [-12, 12])
                translate([dx, dy, 2])
                    rotate([180, 0, 0])
                        screw(M5_cap_screw, 8);
        } else {
            // External L corner bracket + sliding T-nut + M5x8 cap screw
            // (assembly module places all three real NopSCADlib models)
            extrusion_corner_bracket_assembly(E20_corner_bracket_M5);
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
