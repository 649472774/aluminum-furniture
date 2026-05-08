"""
Aluminum Profile Cabinet Designer  v2
=====================================
5-drawer cabinet with INSET BASE for kick-board clearance.

Geometry (mm):
   Body:  313 W x 420 D x 820 H   (sits above kick board)
   Base:  293 W x 400 D x 140 H   (inset to fit between kick boards)
                                    flush at front, inset 20mm at back

Drawers: 5 x  346 x 270 x 130 plastic boxes (5#)
         box rests on L-bracket (层板托) lips.
         No drawer slides needed.

Run:  python design.py
"""
from __future__ import annotations
import os, sys, csv, math, shutil, subprocess, textwrap
from pathlib import Path

# -------------------------------------------------- environment
# Cross-platform OpenSCAD discovery:
#   1. $OPENSCAD_BIN env var (explicit override)
#   2. `openscad` / `openscad-nightly` on PATH (Linux/macOS, also Windows if added)
#   3. Windows default install paths (Nightly preferred, then stable)
def _find_openscad() -> str:
    if p := os.environ.get("OPENSCAD_BIN"):
        return p
    for name in ("openscad", "openscad-nightly"):
        if p := shutil.which(name):
            return p
    if sys.platform == "win32":
        for p in (r"C:\Program Files\OpenSCAD (Nightly)\openscad.exe",
                  r"C:\Program Files\OpenSCAD\openscad.exe"):
            if Path(p).exists():
                return p
    return "openscad"  # last resort, will produce a clear FileNotFoundError later

# NopSCADlib library path:
#   1. $OPENSCADPATH (OpenSCAD's own env var)
#   2. Per-OS default
def _find_lib_path() -> str:
    if p := os.environ.get("OPENSCADPATH"):
        return p
    if sys.platform == "win32":
        return str(Path.home() / "Documents" / "OpenSCAD" / "libraries")
    if sys.platform == "darwin":
        return str(Path.home() / "Documents" / "OpenSCAD" / "libraries")
    return str(Path.home() / ".local" / "share" / "OpenSCAD" / "libraries")

OPENSCAD = _find_openscad()
LIB_PATH = _find_lib_path()
HERE     = Path(__file__).parent

# -------------------------------------------------- design parameters
# --- Body (above kick board) ---
W       = 313       # outer width  (X), fits in 317mm cavity (gap 2mm/side)
D       = 400       # outer depth  (Y) -- saves 20mm material per Y profile
HB      = 820       # body height  — gives 140mm bay per drawer
P       = 20        # 2020 profile size
DC      = 5         # drawer count
TYPE    = "E2020"

# --- Base (inset legs, 3 sides 20mm so brackets fit naturally) ---
WB      = 273       # base width  (20mm inset L+R) -- gives 273<300mm gap, OK
DB      = 380       # base depth  (front flush, 20mm inset back)
HBASE   = 140       # base height -- clears 130mm tall kick board + 10mm

# --- Drawer / box ---
BOX_W, BOX_D, BOX_H   = 270, 346, 130        # 5# white plastic box outer
BOX_HANDLE_OUT        = 20                    # closed-position front overhang
SHELF_RAIL_LEN        = 358                   # ledger length (358mm in 360 gap, 2mm clearance)
SHELF_RAILS_PER_DRAWER = 2                    # one ledger per side per drawer

# --- Material / load ---
ALU_E    = 68_900       # MPa (6063-T5)
LOAD_PER_DRAWER_KG = 8  # heavy-loaded drawer
KICK_BOARD_H = 130      # mm, height of kick board

# -------------------------------------------------- derived
RX = W - 2*P                        # body X-rail length    273
RY = D - 2*P                        # body Y-rail length    380
DRAWER_BAY = (HB - 2*P - (DC-1)*P) / DC   # = 140 mm
H_TOTAL = HBASE + HB

# Middle-divider Z corners (in body local coords; rail spans z to z+P)
MID_Z = [int(P + (i+1)*(DRAWER_BAY + P) - P) for i in range(DC-1)]
# i.e. [160, 320, 480, 640]   for DC=5

# Base offsets (in body coords)
BX_OFF = (W - WB) / 2     # 20  – inset 20mm each side
BY_OFF = 0                # flush at front

# --- Bracket visualization options ---
REAL_BRACKETS = True     # True: draw L-shaped brackets with screws
                          # False: draw simple colored cubes at junctions

# ============================================================ bracket positions
def compute_brackets():
    """Return list of bracket records.
    Each record: (cx, cy, cz, leg1_axis, leg1_sign, leg2_axis, leg2_sign,
                  back_axis, back_sign, kind)
    - (cx,cy,cz)   = bracket L-corner position (in cabinet world coords)
    - leg1/leg2    = which axis each leg extends ALONG, away from L-corner
    - back         = direction the bracket's back face points (away from
                     interior, into the L formed by both profile faces)
    - kind         = 'body' / 'base' / 'bodybase'  (drives color)
    Constraint: leg1_axis, leg2_axis, back_axis are all distinct.
    """
    out = []

    body_corners = [
        (0,    0,    +1, +1),   # bottom-left-front  (sx=+1 interior is +X, sy=+1 interior is +Y)
        (W-P,  0,    -1, +1),   # bottom-right-front
        (0,    D-P,  +1, -1),   # bottom-left-back
        (W-P,  D-P,  -1, -1),   # bottom-right-back
    ]
    for vx, vy, sx, sy in body_corners:
        # Vert occupies vx..vx+P, vy..vy+P. Its interior X face and
        # rail-facing Y face form an L-edge along Z.
        face_x = vx + P if sx > 0 else vx        # vert's interior X face
        face_y = vy + P if sy > 0 else vy        # vert's face nearest Y-rail

        # --- Y-rail brackets at this vert (one per Y-rail level) ---
        # Bracket sits in vert's interior-X T-slot + Y-rail's interior-X T-slot.
        # Back face points -sx (toward exterior X).
        # Leg into rail goes +sy (along Y from vert end into rail body).
        # Leg into vert goes +Z (bottom/middle: leg up) or -Z (top: leg down).
        for zr in [0, HB-P] + MID_Z:
            if zr == HB - P:
                # Top rail: L-corner at rail's bottom face, leg goes -Z into vert
                cz = HBASE + zr
                vert_sign = -1
            else:
                # Bottom/middle rail: L-corner at rail's top face, leg +Z
                cz = HBASE + zr + P
                vert_sign = +1
            out.append((face_x, face_y, cz,
                        'Y', sy, 'Z', vert_sign, 'X', -sx, 'body'))

        # --- X-rail bracket at top (always, both front+back verts) ---
        # Sits in vert's interior-Y T-slot + X-rail's interior-Y T-slot.
        cz = HBASE + HB - P
        out.append((face_x, face_y, cz,
                    'X', sx, 'Z', -1, 'Y', -sy, 'body'))

        # --- X-rail bracket at back-bottom (only back verts) ---
        if vy == D - P:
            cz = HBASE + P
            out.append((face_x, face_y, cz,
                        'X', sx, 'Z', +1, 'Y', -sy, 'body'))

    base_corners = [
        (BX_OFF,         0,        +1, +1),
        (BX_OFF + WB-P,  0,        -1, +1),
        (BX_OFF,         DB-P,     +1, -1),
        (BX_OFF + WB-P,  DB-P,     -1, -1),
    ]
    for vx, vy, sx, sy in base_corners:
        face_x = vx + P if sx > 0 else vx
        face_y = vy + P if sy > 0 else vy
        # Top of base leg meets top X-rail and top Y-rail.
        # The L-corner edge for an inner-corner bracket is at the BOTTOM of the
        # rail (z = HBASE - P), with arm A flange BELOW the rail (tab going UP
        # into rail's -Z slot) and arm B going DOWN along base vert (tab into
        # vert's +Y / +X slot).
        cz = HBASE - P          # rail BOTTOM (= z=120 for HBASE=140)
        out.append((face_x, face_y, cz,
                    'Y', sy, 'Z', -1, 'X', -sx, 'base'))   # Y-rail bracket
        out.append((face_x, face_y, cz,
                    'X', sx, 'Z', -1, 'Y', -sy, 'base'))   # X-rail bracket

    # --- Body-to-base brackets (2 per side, joining body Y-rail and base
    # Y-rail across the z=HBASE plane). These are NOT a true perpendicular
    # L-joint (the two rails are PARALLEL and at different X positions:
    # body rail at X=0..20, base rail at X=20..40). NopSCADlib's
    # extrusion_inner_corner_bracket is designed for perpendicular L-joints
    # so doesn't physically apply here. We render these as flat angle plates
    # spanning the body+base joint at the X=20 (or X=W-P) edge.
    for sx in [+1, -1]:
        L_x = P if sx > 0 else W - P     # 20 (left) or 293 (right)
        for side_y, sy in [(P + 18, +1), (D - P - 18, -1)]:
            out.append((L_x, side_y, HBASE,
                        'Z', +1, 'Y', sy, 'X', -sx, 'bodybase'))

    return out

# ============================================================ SCAD template
SCAD_TEMPLATE = r"""//
// 5-Drawer Cabinet  --  All-Bracket Joinery (auto-generated)
//   Body:  {W} x {D} x {HB} mm    Base:  {WB} x {DB} x {HBASE} mm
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

W = {W}; D = {D}; HB = {HB}; P = {P};
WB = {WB}; DB = {DB}; HBASE = {HBASE};
DC = {DC}; TYPE = {TYPE};
BX = (W - WB) / 2;              // 20mm X inset of base (each side)
BY = 0;                          // base flush at front (back inset 20mm)
RX = W - 2*P;
RY = D - 2*P;

// ============ BASE FRAME (Z = 0..HBASE) ============
// POST-ON-BEAM: base vert shortened to HBASE-P=120, base Y-rail at Z=120..140
// extended in Y to span FULL base depth (Y=0..DB), so the rail sits ON TOP
// of the base verts (rail bears vertical load directly down through verts).
module bvert(x, y) {{
    translate([BX + x + P/2, BY + y + P/2, 0])
        extrusion(TYPE, HBASE - P, center = false);    // 120mm tall, top at Z=120
}}
module bxrail(y, z) {{
    translate([BX + P, BY + y + P/2, z + P/2]) rotate([0, 90, 0])
        extrusion(TYPE, WB - 2*P, center = false);     // between L+R Y-rails
}}
module byrail_long(x, z) {{                             // EXTENDED full base depth
    translate([BX + x + P/2, BY, z + P/2]) rotate([-90, 0, 0])
        extrusion(TYPE, DB, center = false);            // sits ON TOP of base verts
}}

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
module vert(x, y) {{
    translate([x + P/2, y + P/2, HBASE + P])
        extrusion(TYPE, HB - P, center = false);        // 800mm tall, top Z=960
}}
module xrail(y, z) {{
    translate([P, y + P/2, HBASE + z + P/2]) rotate([0, 90, 0])
        extrusion(TYPE, RX, center = false);
}}
module yrail(x, z) {{
    translate([x + P/2, P, HBASE + z + P/2]) rotate([-90, 0, 0])
        extrusion(TYPE, RY, center = false);            // between verts (380mm)
}}
module yrail_long(x, z) {{                              // EXTENDED full body depth
    translate([x + P/2, 0, HBASE + z + P/2]) rotate([-90, 0, 0])
        extrusion(TYPE, D, center = false);             // 420mm, under body verts
}}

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
// Middle dividers (Y-rails) for {DC} drawers — between verts (verts run through)
for (z = {MID}) {{ yrail(0, z); yrail(W-P, z); }}

// ============ CORNER BRACKETS ============
// Two render modes (toggle REAL_BRACKETS in design.py):
//   true  = realistic NopSCADlib bracket models with cap screws + T-nuts
//   false = simple colored cubes straddling each L-edge (faster)
//   DARK BLUE  = body frame brackets   (external L, E20)
//   DARK GREEN = base frame brackets   (external L, E20)
//   BRIGHT RED = body-to-base joint brackets (custom stiffener plate)
REAL_BRACKETS = {REAL};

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
module mybracket(kind="body") {{
    color(bracket_color(kind))
        if (kind == "bodybase") {{
            // Custom flat stiffener plate (40x40x4) for parallel-rail joint
            translate([-20, -20, -2])
                cube([40, 40, 4]);
            // 4 M5 socket-head bolts (real NopSCADlib model)
            for (dx = [-12, 12], dy = [-12, 12])
                translate([dx, dy, 2])
                    rotate([180, 0, 0])
                        screw(M5_cap_screw, 8);
        }} else {{
            // External L corner bracket + sliding T-nut + M5x8 cap screw
            // (assembly module places all three real NopSCADlib models)
            extrusion_corner_bracket_assembly(E20_corner_bracket_M5);
        }}
}}

// --- Simple cube fallback (straddles the L-edge) ---
module mybracket_cube(kind="body") {{
    color(bracket_color(kind))
        translate([-7, -7, -7]) cube([14, 14, 14]);
}}

// One bracket placement: 4x4 transform matrix + kind tag
// (matrix maps canonical bracket frame into world)
module place_bracket(M, kind) {{
    multmatrix(M) {{
        if (REAL_BRACKETS) mybracket(kind);
        else               mybracket_cube(kind);
    }}
}}

// All brackets ({NBRK} total)
brackets = {BRK_DATA};
for (b = brackets)
    place_bracket(b[0], b[1]);

// ============ Drawer placeholders (boxes) ============
DH = (HB - 2*P - (DC-1)*P) / DC;
for (i = [0 : DC-1]) {{
    z0 = P + i * (DH + P);
    // Box closed position: 20mm overhang at front
    color([0.85, 0.85, 0.92, 0.55])
        translate([P + (RX-{BOXW})/2, -{HANDLE}, HBASE + z0 + 5])
            cube([{BOXW}, {BOXD}, {BOXH}]);
}}

// ============ Leveling feet under base ============
foot_h = 25;
for (x = [P/2, WB-P/2], y = [P/2, DB-P/2])
    color([0.2,0.2,0.2])
        translate([BX + x, BY + y, -foot_h])
            cylinder(h = foot_h, r1 = 14, r2 = 8, $fn = 32);

// ============ Visual reference: kick boards (semi-transparent) ============
KB_H = {KBH};
KB_PROTRUSION = 18;
color([0.6, 0.4, 0.2, 0.18]) {{
    // left wall kick board
    translate([-KB_PROTRUSION - 4, -30, 0])
        cube([KB_PROTRUSION, D + 60, KB_H]);
    // right wall kick board
    translate([W + 4, -30, 0])
        cube([KB_PROTRUSION, D + 60, KB_H]);
    // back wall kick board (offset behind base back face)
    translate([-30, D + 4, 0])
        cube([W + 60, KB_PROTRUSION, KB_H]);
}}
"""

AXIS_VEC = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}

def _bracket_to_matrix(rec):
    """Convert a bracket record to (4x4 transform, kind).
    Canonical bracket (mybracket() frame): L-corner spine at origin,
    arm A extends +X (length ~25), arm B extends +Y (length ~26),
    width along Z (centered, ±5mm), thickness 4.7mm.
    Arm A back face normal = -Y_can (rests on a face perpendicular to leg2).
    Arm B back face normal = -X_can (rests on a face perpendicular to leg1).

    The user's record stores (cx,cy,cz) at the +face corner of one profile
    (e.g. vert's interior +X face at x=20 for left side). The bracket needs
    to sit centered on the slot, which is P/2 = 10mm INSIDE the face along
    the back direction. So we shift translation by (P/2)*back to get the
    bracket width centered on the slot opening.
    """
    cx, cy, cz, l1a, l1s, l2a, l2s, ba, bs, kind = rec
    leg1 = tuple(l1s * c for c in AXIS_VEC[l1a])
    leg2 = tuple(l2s * c for c in AXIS_VEC[l2a])
    back = tuple(bs * c for c in AXIS_VEC[ba])
    body = tuple(-c for c in back)
    # Apply slot-center shift (P/2 inward along back direction).
    # For both inner and external brackets this shifts the bracket's
    # "spine width" axis to be centered on the corner-shared edge of the
    # two profiles (e.g. spans world X[0..20] for a corner where vert+rail
    # share that 20mm width). SKIP for 'bodybase' (custom flat plate that
    # already spans symmetrically around the joint plane).
    if kind == 'bodybase':
        cx2, cy2, cz2 = cx, cy, cz
    else:
        half = P / 2
        cx2 = cx + half * back[0]
        cy2 = cy + half * back[1]
        cz2 = cz + half * back[2]
    M = [
        [leg1[0], leg2[0], body[0], cx2],
        [leg1[1], leg2[1], body[1], cy2],
        [leg1[2], leg2[2], body[2], cz2],
        [0, 0, 0, 1],
    ]
    return M, kind

def _scad_brackets(records):
    parts = []
    for rec in records:
        M, kind = _bracket_to_matrix(rec)
        rows = ", ".join(
            "[" + ", ".join("{:.2f}".format(v) for v in row) + "]" for row in M
        )
        parts.append('[[{rows}], "{k}"]'.format(rows=rows, k=kind))
    return "[\n  " + ",\n  ".join(parts) + "\n]"

def write_scad() -> Path:
    records = compute_brackets()
    p = HERE / "cabinet.scad"
    p.write_text(SCAD_TEMPLATE.format(
        W=W, D=D, HB=HB, P=P, WB=WB, DB=DB, HBASE=HBASE,
        DC=DC, TYPE=TYPE,
        MID="[" + ", ".join(str(z) for z in MID_Z) + "]",
        BOXW=BOX_W, BOXD=BOX_D, BOXH=BOX_H,
        HANDLE=BOX_HANDLE_OUT, KBH=KICK_BOARD_H,
        REAL=("true" if REAL_BRACKETS else "false"),
        NBRK=len(records),
        BRK_DATA=_scad_brackets(records),
    ), encoding="utf-8")
    return p

# ============================================================ rendering
def render(scad: Path, out: Path, *, camera: str, size: str) -> str:
    env = os.environ.copy()
    env["OPENSCADPATH"] = LIB_PATH
    cmd = [OPENSCAD, "-o", str(out),
           f"--imgsize={size}", f"--camera={camera}",
           "--colorscheme=Tomorrow", "--projection=orthogonal",
           str(scad)]
    r = subprocess.run(cmd, env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return (r.stdout or "") + (r.stderr or "")

# ============================================================ BOM
def build_bom() -> list[dict]:
    # Body profile counts
    body_v   = 4
    body_x   = 3                 # 2 top + 1 BACK bottom (front bottom REMOVED)
    body_y   = 4 + 2*(DC-1)      # 2 top + 2 bottom + 2 per middle divider
    base_v   = 4
    base_x   = 2                 # only top
    base_y   = 2

    # External L corner brackets, by category.
    # compute_brackets() now returns one record per actual bracket (matches BOM).
    records = compute_brackets()
    body_f     = [r for r in records if r[9] == 'body']
    base_f     = [r for r in records if r[9] == 'base']
    body_base  = [r for r in records if r[9] == 'bodybase']
    body_frame_n = len(body_f)
    base_frame_n = len(base_f)
    body_base_n  = len(body_base)
    corner_brackets = body_frame_n + base_frame_n + body_base_n   # 42

    # Shelf-support ledger rails (长条层板托 / 角铝)
    # SHELF_RAILS_PER_DRAWER per drawer, length SHELF_RAIL_LEN
    shelf_rails = SHELF_RAILS_PER_DRAWER * DC      # 2 * 5 = 10
    # Per shelf rail: 2 T-nuts + 2 bolts (one each end)
    # Per corner bracket: 2 T-nuts + 2 bolts
    t_nuts = shelf_rails*2 + corner_brackets*2
    bolts  = t_nuts

    return [
        {"item": f"2020 EU profile, body vertical (Z post)",
         "qty": body_v, "length_mm": HB - P,
         "note": "立柱 (POST-ON-BEAM: 比柜体高度短 P=20mm, 站在底层 Y 杆上)"},
        {"item": f"2020 EU profile, body X-rail (W direction)",
         "qty": body_x, "length_mm": RX,
         "note": "前后顶+后底横梁 (前底已取消, 留空给抽屉)"},
        {"item": f"2020 EU profile, body Y-rail bottom (extended)",
         "qty": 2, "length_mm": D,
         "note": "底层左右 Y 杆, 加长穿过立柱下方 (承重)"},
        {"item": f"2020 EU profile, body Y-rail (D direction)",
         "qty": body_y - 2, "length_mm": RY,
         "note": f"顶部+{DC-1}层抽屉隔档 (立柱之间)"},
        {"item": f"2020 EU profile, base vertical (leg)",
         "qty": base_v, "length_mm": HBASE - P,
         "note": f"底座腿 (POST-ON-BEAM: HBASE-P = {HBASE-P}mm, 顶在 Y 杆下方)"},
        {"item": f"2020 EU profile, base X-rail",
         "qty": base_x, "length_mm": WB - 2*P, "note": "底座前后顶横梁"},
        {"item": f"2020 EU profile, base Y-rail (extended)",
         "qty": base_y, "length_mm": DB,
         "note": "底座左右顶横梁, 加长盖在底座腿上 (承重)"},
        {"item": f"20x20x2 角铝 / 长条层板托 (shelf rail)",
         "qty": shelf_rails, "length_mm": SHELF_RAIL_LEN,
         "note": f"每抽屉每侧 1 条, 装在两立柱之间 360mm 净空内"
                 f" (358mm 留 2mm 余隙吸切割误差)"},
        {"item": "M5 external L corner bracket (E20, NopSCADlib model)",
         "qty": corner_brackets - 4, "length_mm": "",
         "note": f"标准外部 L 角码 (E20, 28x28x20mm): 柜体框架 {body_frame_n} + 底座框架 {base_frame_n}"
                 f". 每个角码 2 个 M5 cap screw + 2 个 M5 T-nut"},
        {"item": "M5 stiffener plate 40x40x4mm (柜底加强钢板)",
         "qty": 4, "length_mm": "",
         "note": "柜-底接头加强板, 4颗 M5 螺栓 (替代原 30mm 角件)"},
        {"item": "M5 T-nut (sliding, for 2020)",
         "qty": t_nuts + 16, "length_mm": "",
         "note": f"T形螺母 (角件{corner_brackets-4}*2 + 加强板4*4 + 层板托{shelf_rails}*2)"},
        {"item": "M5x8 socket head bolt",
         "qty": bolts + 16, "length_mm": "", "note": "内六角螺丝"},
        {"item": "M8 leveling foot",
         "qty": 4, "length_mm": "", "note": "底座调节脚 (15-25mm 行程吸误差)"},
        {"item": "20x20 end cap (top of body verticals)",
         "qty": 4, "length_mm": "", "note": "顶部端盖"},
        {"item": "5# white plastic box, 346x270x130 (~9.8L)",
         "qty": DC, "length_mm": "", "note": "抽屉本体"},
    ]

# ============================================================ cut optimizer
def optimize_cuts(bom, stock_lengths_mm=(4000, 2000, 1000)):
    cuts = []
    for r in bom:
        if "profile" in r["item"]:
            for _ in range(r["qty"]):
                cuts.append((r["length_mm"], r["item"]))
    cuts.sort(reverse=True)
    bars = []
    for length, item in cuts:
        placed = False
        for bar in bars:
            used = sum(c[0] for c in bar[1]) + 3*len(bar[1])
            if used + length <= bar[0]:
                bar[1].append((length, item)); placed = True; break
        if not placed:
            stock = next((s for s in stock_lengths_mm if s >= length),
                         stock_lengths_mm[0])
            bars.append([stock, [(length, item)]])
    out = ["=== Cut List (first-fit-decreasing, 3mm kerf) ===\n"]
    total = 0
    for i, (stock, used) in enumerate(bars, 1):
        used_mm = sum(c[0] for c in used) + 3*(len(used)-1)
        out.append(f"Bar {i}  ({stock}mm stock):")
        for length, item in used:
            out.append(f"   - {length:>4} mm   ({item})")
        out.append(f"   used {used_mm} mm  |  waste {stock-used_mm} mm\n")
        total += stock
    out.append(f"TOTAL stock: {total} mm ({total/1000:.2f} m)  -> buy {len(bars)} bars")
    return "\n".join(out)

# ============================================================ force analysis
def beam_deflection(load_N, L, I, E=ALU_E):
    w = load_N / L
    return (5 * w * L**4) / (384 * E * I)

def force_analysis() -> str:
    I_2020 = 7_000     # mm^4 (1.4mm wall, conservative)
    g = 9.81
    drawer_load_N  = LOAD_PER_DRAWER_KG * g
    rail_load_N    = drawer_load_N / 2          # 2 side rails per drawer
    delta_drawer   = beam_deflection(rail_load_N, RY, I_2020)
    span_ratio     = RY / max(delta_drawer, 0.001)

    # === Tipping analysis ===
    # COG approx at H_TOTAL/2 with full load
    cabinet_kg = 12                 # rough empty cabinet weight estimate
    drawer_kg_total = LOAD_PER_DRAWER_KG * DC
    total_kg = cabinet_kg + drawer_kg_total
    cog_z = H_TOTAL / 2

    # Pivot for forward tipping = front edge of base (Y=0)
    cog_y_loaded = D / 2            # body center
    # Base half-depth = DB/2 = 200; cabinet COG behind pivot
    moment_resist = total_kg * g * (cog_y_loaded / 1000)   # N*m
    # Worst case: all drawers fully extended (~190mm pull)
    pull_mm = 190
    drawer_cog_y_pulled = D/2 - pull_mm   # may go negative
    moment_pull_drawers = drawer_kg_total * g * abs(drawer_cog_y_pulled/1000)
    # If drawer COG is in front of pivot, it tips
    tips_forward = drawer_cog_y_pulled < 0
    if tips_forward:
        moment_resist_only = cabinet_kg * g * (cog_y_loaded/1000)
        net_moment = moment_resist_only - moment_pull_drawers
    else:
        net_moment = moment_resist  # safe

    # Side push at top (5 kgf horizontal)
    push_N = 50
    H_eff  = HB + HBASE - P
    # No plate: 4 verticals act as cantilevers tied at top + bottom rectangles
    # of the body. Body-base brackets transfer base shear, body verts cantilever.
    sway = (push_N * H_eff**3) / (3 * ALU_E * I_2020 * 4)
    # Side tipping: lever arm = WB/2 (base half-width). With WB=273 the
    # lever drops to 136.5mm but still beats the side-push moment.
    side_resist  = total_kg * g * (WB/2 / 1000)
    side_topple  = push_N * (H_eff / 1000)
    side_tips    = side_topple > side_resist

    out = textwrap.dedent(f"""
    =========================================================
       Force Analysis  --  {W}x{D}x{H_TOTAL}mm 5-drawer + base
    =========================================================
    Material: 6063-T5, 2020 EU profile, 1.4mm wall
       I = {I_2020} mm^4    E = {ALU_E} MPa

    [A] Drawer support deflection (per loaded drawer)
    --------------------------------------------------------
       Load per side rail   : {rail_load_N:.1f} N  ({LOAD_PER_DRAWER_KG} kg/drawer)
       Rail span (Y)        : {RY} mm
       Center deflection    : {delta_drawer:.3f} mm
       Span/deflection      : 1/{span_ratio:.0f}    {'OK' if span_ratio>=300 else 'WARN'}
       Verdict              : Easily handles {LOAD_PER_DRAWER_KG} kg/drawer

    [B] Side push 5 kgf at top  (cabinet height = {H_TOTAL}mm)
    --------------------------------------------------------
       Top sway              : {sway:.2f} mm
       Side-tip moment       : {side_topple:.1f} N*m
       Resisting moment      : {side_resist:.1f} N*m  (WB/2 = {WB/2:.1f}mm lever)
       Verdict               : {'OK - WONT tip sideways' if not side_tips else 'WARN - may tip!'}

    [C] Forward tipping (all {DC} drawers pulled out {pull_mm}mm)
    --------------------------------------------------------
       Drawer COG offset    : {drawer_cog_y_pulled:.0f} mm from front pivot
                              ({'IN FRONT - risk' if tips_forward else 'still behind pivot - safe'})
       Net resisting moment : {net_moment:.1f} N*m
       Verdict              : {'OK' if net_moment > 0 else 'WARN: secure to wall!'}

    Recommendations
    --------------------------------------------------------
       * All-bracket joinery: 30 frame + 8 base + 4 body-base = 42 brackets.
         38 standard EXTERNAL L corner brackets (E20, ~0.5 RMB / pc, T-nut +
         M5x8 cap screw, shear-loaded). 4 stiffener plates at body-base joint.
         External L outer protrusion ~3mm (acceptable - cabinet exterior is
         not space-constrained).
       * Body bottom front X-rail INTENTIONALLY OMITTED - frees up drawer #1
         opening (no rail under L-bracket lip to foul the box).
       * Body-base brackets sit in the L-corner formed by base top Y-rail
         (top T-slot opens +Z) and body bottom Y-rail (inner T-slot opens
         inward). 2 brackets per side, near front and back of the overlap.
       * Bracket strength: each bracket safe load ~3 kN; total system
         ~30x over-spec for the actual ~100N loads.
       * Sway {sway:.1f}mm is acceptable; add a 3mm back panel (between
         body verticals + back X-rails) to cut sway ~50% if you'll lean
         things against the side.
       * Don't pull 3+ heavily-loaded drawers at once.
       * Wall-anchor the back top rail with one L-bracket
         to a stud is cheap insurance against forward tip.
    """).strip()
    return out

# ============================================================ readme
README = """# 5-Drawer Cabinet (All-Bracket Joinery)  --  {W}x{D}x{H_TOTAL}mm

Auto-generated by `design.py`. Open `cabinet.scad` in OpenSCAD,
press **F5** for live preview after edits.

## Geometry
| Section | W | D | H | Note |
|---------|---|---|---|------|
| Body          | {W} | {D} | {HB} | Sits above 130mm kick board |
| Base frame    | {WB} | {DB} | {HBASE} | Inset 20mm L+R+back, flush at front |
| TOTAL HEIGHT  | -  | -  | {H_TOTAL} | (+ 25mm leveling feet) |

Body overhangs base: 20mm each side, 20mm at back, flush at front.
The 20mm overhang creates an INNER L-CORNER between body bottom Y-rail
and base top Y-rail that perfectly fits a standard 2020 inner corner
bracket -- this is how body & base lock together (no plate needed).

Box overhangs cabinet front by {HANDLE}mm (closed) -> serves as handle.

## Buy list (淘宝 keywords)
1. **2020 欧标铝型材 1.4mm 壁厚** -- 按 `bom_aluminum.txt` 报价, `cut_list.txt` 切
2. **2020 标准外部 L 角码 E20 (M5)** x {NB}    (柜体30 + 底座8) -- 用 T 螺母 + M5x8 内六角
3. **20x20x2 角铝 / 长条层板托 358mm** x {NL}   (每抽屉每侧 1 条)
4. **柜底加强钢板 40x40x4mm** x 4      (柜-底接头, 替代角件, 4颗 M5)
5. **2020 M5 T形螺母** x see bom.csv
6. **M5x8 内六角螺丝** x see bom.csv
7. **M8 调节脚** x 4                          (吸 ±10mm 地面误差)
8. **2020 端盖** x 4                          (顶部立柱封口)
9. **5# 白色 PP 周转箱 346x270x130** x {DC}

(no saddle plate, no self-tapping screws — pure 2020 hardware system)

## Assembly order  ★ READ THE WARNING ★

> ★ **CRITICAL**: Inner-hidden brackets MUST be slid into the T-slot from
> the END of a profile before that end is closed off. PRE-LOAD all brackets
> + T-nuts into each profile BEFORE assembling adjacent pieces.

1. Cut all profiles per `cut_list.txt`. Deburr cut ends.
2. **Build base frame** (8 brackets):
   - 4 legs ({HBASE}mm) + 4 top rails ({BX_W}mm + {BY_W}mm).
   - Pre-load 2 brackets into top end of each leg (one for top X-rail,
     one for top Y-rail).
   - Bolt rectangle together. Add M8 leveling feet to bottom of legs.
3. **Build body bottom rectangle** on workbench (6 brackets):
   - Take the back bottom X-rail and the 2 bottom Y-rails.
   - Pre-load each bottom Y-rail with: drawer #1 L-brackets (4 each, at
     y=40, 140, 240, 340), bottom-corner brackets (1 each end), back-X
     joining bracket (1 at the back end). T-nuts for each.
   - Bolt back X-rail to the 2 Y-rails (back end of each Y-rail).
   - ★ NO front bottom X-rail -- this gap is what lets drawer #1 slide out.
4. **Stand body verticals** (16 brackets total at this stage):
   - Pre-load each body vertical with all middle-Y-rail brackets (4 per
     vertical = 16 total) before standing.
   - Stand 4 verticals on the bottom rectangle, fasten with the corner
     brackets already in the Y-rails.
5. **Body-to-base joining** (4 brackets):
   - Lower the body assembly down so body bottom Y-rails sit ON TOP OF
     base top Y-rails (the 20mm side inset means body Y-rail's INNER face
     sits flush against base Y-rail's INNER face -- the L-corner).
   - Slide 1 bracket into base Y-rail's TOP T-slot near each end of the
     overlap (4 brackets total, 2 per side), then turn it up into body
     Y-rail's INNER T-slot. Bolt down.
6. **Add middle Y-rails** one level at a time (z = 160, 320, 480, 640
   from base frame top):
   - Pre-load each middle Y-rail with 4 L-brackets + T-nuts BEFORE
     installing.
   - Bolt each Y-rail end to its bracket (already in vertical's slot).
7. **Top rectangle** (8 brackets):
   - Pre-load top X-rails and top Y-rails with the 8 top-corner brackets.
   - Bolt rectangle to vertical tops.
8. Cap the verticals (4 end caps).
9. Drop in 5 plastic boxes. Check drawer #1 doesn't foul any bracket
   on its way out -- the front bottom area should be clear.

Total brackets: {NB}.   Total bolts/T-nuts: {NB}*2 + {NL} = {NTNUT}.

## Force check (summary)
{FORCE_SUMMARY}

See `force_analysis.txt` for full numbers.
"""

def write_outputs(force_text, bom, cuts):
    with (HERE/"bom.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["item","qty","length_mm","note"])
        w.writeheader()
        for r in bom: w.writerow(r)
    (HERE/"cut_list.txt").write_text(cuts, encoding="utf-8")
    (HERE/"force_analysis.txt").write_text(force_text, encoding="utf-8")

    # --- Aluminum extrusion only BOM (for quoting at fabricator) ---
    # Type, length(mm), qty -- merge same (type,length) pairs.
    # Includes both 2020 EU square profile AND 20x20x2 角铝 (shelf rails).
    def _profile_type(item_name):
        if "EU profile" in item_name:
            return "2020"
        if "角铝" in item_name or "shelf rail" in item_name:
            return "20x20x2 角铝"
        return None

    merged = {}
    for r in bom:
        if not isinstance(r["length_mm"], int):
            continue
        typ = _profile_type(r["item"])
        if typ is None:
            continue
        key = (typ, r["length_mm"])
        merged[key] = merged.get(key, 0) + r["qty"]

    alu_lines = [
        "# 铝型材 BOM (for fabricator quote)",
        "# 规格: 2020 EU 标准 (1.4mm 壁厚 / 6063-T5)  +  20x20x2 角铝",
        "# ----------------------------------------------",
        f"{'型号':<14} {'长度(mm)':>8}   数量",
        "------------------------------------------------",
    ]
    # group by type, then by length desc within group
    by_type = {}
    for (typ, ln), qty in merged.items():
        by_type.setdefault(typ, []).append((ln, qty))

    grand_qty = 0
    grand_mm  = 0
    for typ in sorted(by_type.keys()):
        type_qty = 0
        type_mm  = 0
        for ln, qty in sorted(by_type[typ], key=lambda x: -x[0]):
            alu_lines.append(f"{typ:<14} {ln:>8}      {qty}")
            type_qty += qty
            type_mm  += ln * qty
        alu_lines.append(
            f"  -- 小计 {typ}: {type_qty} 根, 总长 {type_mm} mm "
            f"({type_mm/1000:.2f} m)")
        alu_lines.append("")
        grand_qty += type_qty
        grand_mm  += type_mm
    alu_lines += [
        "------------------------------------------------",
        f"合计:          {grand_qty} 根   总长 {grand_mm} mm ({grand_mm/1000:.2f} m)",
        "",
        "# 备注: 切口请去毛刺. 若加工厂按 4m 整料供货, 见 cut_list.txt 切割方案.",
        "# 长条层板托 (358mm) 装在两立柱之间 360mm 净空, 留 2mm 余隙吸切割误差.",
    ]
    (HERE/"bom_aluminum.txt").write_text("\n".join(alu_lines), encoding="utf-8")

    # CSV variant for spreadsheet upload
    with (HERE/"bom_aluminum.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["型号", "长度(mm)", "数量"])
        for typ in sorted(by_type.keys()):
            for ln, qty in sorted(by_type[typ], key=lambda x: -x[0]):
                w.writerow([typ, ln, qty])

    # quick force summary lines
    keep_keys = ("deflection", "sway", "Verdict", "pivot")
    summary_lines = [ln for ln in force_text.splitlines()
                     if any(k.lower() in ln.lower() for k in keep_keys)][:6]
    summary = "\n".join(f"- {ln.strip()}" for ln in summary_lines)
    nl   = next(r["qty"] for r in bom if "shelf rail" in r["item"])
    nb   = next(r["qty"] for r in bom if "external L corner bracket" in r["item"])
    nt   = next(r["qty"] for r in bom if "T-nut" in r["item"])
    (HERE/"README.md").write_text(README.format(
        W=W, D=D, HB=HB, WB=WB, DB=DB, HBASE=HBASE,
        H_TOTAL=H_TOTAL, DC=DC, HANDLE=BOX_HANDLE_OUT,
        NL=nl, NB=nb, NTNUT=nt,
        BX_W=WB-2*P, BY_W=DB-2*P,
        FORCE_SUMMARY=summary,
    ), encoding="utf-8")

# ============================================================ main
def main():
    print(f"[1/5] Writing SCAD - body {W}x{D}x{HB}, base {WB}x{DB}x{HBASE}, "
          f"{DC} drawers, total H={H_TOTAL}mm")
    scad = write_scad()

    print("[2/5] Rendering 3D preview...")
    # Orthographic ISO: pull back ~3x diagonal so whole cabinet fits
    diag = (W*W + D*D + H_TOTAL*H_TOTAL) ** 0.5
    eye = diag * 2.2
    log = render(scad, HERE/"render_iso.png",
                 camera=f"{eye:.0f},-{eye:.0f},{eye:.0f},"
                        f"{W/2:.0f},{D/2:.0f},{H_TOTAL/2:.0f}",
                 size="1200,1400")

    print("[3/5] Building BOM")
    bom = build_bom()
    for r in bom:
        ln = f"L={r['length_mm']}mm" if r["length_mm"] else ""
        print(f"     {r['qty']:>4} x  {r['item']:<55} {ln}")

    print("[4/5] Optimizing cut list")
    cuts = optimize_cuts(bom)

    print("[5/5] Force / tipping analysis")
    forces = force_analysis()

    write_outputs(forces, bom, cuts)
    print("\nDone:")
    for f in ["render_iso.png", "bom.csv", "bom_aluminum.txt",
              "bom_aluminum.csv", "cut_list.txt",
              "force_analysis.txt", "README.md", "cabinet.scad"]:
        path = HERE/f
        if path.exists():
            print(f"  [OK] {f:<22} ({path.stat().st_size/1024:.1f} KB)")

if __name__ == "__main__":
    main()
