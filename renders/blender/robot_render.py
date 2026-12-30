"""
High-fidelity render of the DIY home robot, proposal "B · Neck and head".

Historical custom-base visual archive, superseded by Turtle Duo V1.
This generator does not produce the current chassis, fixed mounts or safety design.
PNG source-file stamps are removed without changing pixels; review any saved
.blend metadata separately before an explicitly authorized publication.

Usage (from the renders/blender folder):
    /Applications/Blender.app/Contents/MacOS/Blender -b -P robot_render.py
    ... -- --preview-only       quick pass only, 480x320 / 32 samples
    ... -- --skip-preview       skip the quick pass (not recommended)
    ... -- --save-blend         also save robot.blend
    ... -- --expression NAME     expression of the main render (default: happy)
    ... -- --expressions        also render head close-ups with all the expressions
                                (robot_face_<name>.png and the sheet robot_expressions.png)
    ... -- --only-expressions   only the expression close-ups
    ... -- --no-visors         (layouts B and current) head without visors (total height 391.3 mm instead of 397.3)
    ... -- --grille             add the speaker grille on the body (off by default: audio comes from the iPhone 7)
    ... -- --axle-x N          X position of the drive axle in mm (default 60; 0 = previous position)
    ... -- --cap               (layout current) half-tube cap with 2 slots and a 10 mm brim, instead of the visors (397.25 mm)
    ... -- --layout H|B|current  head layout (default: H, the chosen design)
                                H = two landscape phones stacked: eyes on the upper one (iPhone 7), mouth drawn on the
                                    lower one (iPhone 6s) rotated 180 degrees; no LED matrix, visors or cap
                                B = discarded option: phones 10 mm apart, round eyes and a 160 x 64 mm LED mouth;
                                    half-tube cap with a 10 mm brim (--visors for separate visors instead)
                                current = discarded option: upright phones 40 mm apart, 128 x 32 mm LED mouth
                                Outputs of B and current get the suffix _B or _current (robot_preview_B.png, ...)
    ... -- --pan DEG           pose the head panned by DEG degrees (-90 to 90, positive to the left); outputs get the
                                suffix _pan+45, _pan-90, ... The geometry checks always run with the head facing front
    ... -- --palette sand|teal  colorway (default: sand = "Nordic Sand": cream fabric, taupe body, coral accent;
                                teal = the first colorway). A palette other than sand adds the suffix _teal
    ... -- --face-style comic|visor  layout H only. comic (default) = cream eyes with pupils and glints, filled smile;
                                visor = flat glowing eyes and strokes (adds the suffix _visor to the outputs)
Expressions: happy, sad, surprise, sleepy, wink, listening, angry.
Two-phone head (eyes on the upper iPhone, mouth on the lower one): see docs/design/multi-screen-head.md.

Flow: build scene -> check geometry (mm) -> quick pass 480x320/32 spp
(+ automatic exposure adjustment) -> final render 2400x1600 / 128 spp with denoise.
If a geometry check fails, the script stops with exit code 2 before the final render.

Coordinates: meters, Z up, +X = front of the robot, +Y = left, -Y = right.
All design measurements are written in mm and converted with MM.
Tested against the Blender 3.x–4.x API; socket names that changed are resolved
at run time (see setp()).
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

MM = 0.001
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PARTS = {}          # name -> object, for checks


def arg_value(name, default=None):
    """Value that follows `name` in the script arguments (after `--`)."""
    if name in ARGS:
        i = ARGS.index(name)
        if i + 1 < len(ARGS) and not ARGS[i + 1].startswith("--"):
            return ARGS[i + 1]
    return default


EXPR_MAIN = arg_value("--expression", "happy")
DEFAULT_LAYOUT = "H"                       # chosen design: two landscape phones stacked, mouth on the lower one
LAYOUT = arg_value("--layout", DEFAULT_LAYOUT)  # "H", or the discarded options "B" and "current"
if LAYOUT not in ("current", "B", "H"):
    print("ERROR: unknown layout %r. Options: H, B, current" % LAYOUT)
    sys.exit(2)
PAN_DEG = float(arg_value("--pan", "0"))   # head pan pose for the render, degrees (positive to the left, +Y); 0 = facing front
if abs(PAN_DEG) > 90.0:
    print("ERROR: --pan must be between -90 and 90 degrees (range of the pan servo)")
    sys.exit(2)
PALETTE_NAME = arg_value("--palette", "sand")           # colorway: see PALETTES
if PALETTE_NAME not in ("sand", "teal"):
    print("ERROR: unknown palette %r. Options: sand, teal" % PALETTE_NAME)
    sys.exit(2)
FACE_STYLE = arg_value("--face-style", "comic")         # comic (default) or visor; only layout H has both
if FACE_STYLE not in ("comic", "visor"):
    print("ERROR: unknown face style %r. Options: comic, visor" % FACE_STYLE)
    sys.exit(2)
COMIC = LAYOUT == "H" and FACE_STYLE == "comic"
SUFFIX = "" if LAYOUT == DEFAULT_LAYOUT else "_" + LAYOUT
if PAN_DEG:
    SUFFIX += "_pan%+d" % round(PAN_DEG)
if PALETTE_NAME != "sand":
    SUFFIX += "_" + PALETTE_NAME
if LAYOUT == "H" and FACE_STYLE != "comic":
    SUFFIX += "_" + FACE_STYLE
PREVIEW_PNG = os.path.join(HERE, "robot_preview%s.png" % SUFFIX)
FINAL_PNG = os.path.join(HERE, "robot_final%s.png" % SUFFIX)
GAP = {"current": 40.0, "B": 10.0, "H": 6.0}[LAYOUT]   # between phones (H: vertical gap between the stacked phones)
NO_VISORS = "--no-visors" in ARGS          # test of the head without visors (height 391.3 mm)
CAP = "--cap" in ARGS                        # cap with 2 slots over the phones (replaces the visors)
if LAYOUT == "B" and "--visors" not in ARGS and not NO_VISORS:
    CAP = True                               # layout B uses the half-tube cap with a 10 mm brim (--visors: separate visors)
if LAYOUT == "H":                            # landscape phones: no visors or cap in this first pass
    NO_VISORS, CAP = True, False
# Drive axle 60 mm ahead of the global CoM (x = 0) per docs/design/tip-over-stability.md; the caster wheel
# sits at x = -110. With --axle-x 0 the previous position is restored.
AXLE_X = float(arg_value("--axle-x", "60"))
GRILLE = "--grille" in ARGS                 # speaker grille on the body (C2); not modeled by default


# ----------------------------------------------------------------------------
# Color and material utilities
# ----------------------------------------------------------------------------
def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return (_lin(r), _lin(g), _lin(b), a)


def setp(node, value, *names):
    """Set the first existing socket of `names` (the names change between versions)."""
    for n in names:
        if n in node.inputs:
            try:
                node.inputs[n].default_value = value
            except Exception:
                pass
            return True
    return False


def new_mat(name):
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out.location = (400, 0)
    bsdf.location = (100, 0)
    return mat, nt, bsdf


def _bump_chain(nt, bsdf, coord_out, noise_scale, strength, distance, detail=6.0):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = noise_scale
    n.inputs["Detail"].default_value = detail
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(coord_out, n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def mat_plastic(name, hexcol, rough=0.55, spec=0.35, bump=0.06):
    """Printed PETG, matte: medium-high roughness and layer micro-relief."""
    mat, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = hexc(hexcol)
    b.inputs["Roughness"].default_value = rough
    setp(b, spec, "Specular IOR Level", "Specular")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    _bump_chain(nt, b, tc.outputs["Object"], 700.0, bump, 0.0002)
    return mat


def mat_rubber(name, hexcol, rough=0.8):
    mat, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = hexc(hexcol)
    b.inputs["Roughness"].default_value = rough
    setp(b, 0.2, "Specular IOR Level", "Specular")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    _bump_chain(nt, b, tc.outputs["Object"], 900.0, 0.1, 0.0002)
    return mat


def mat_fabric(name, hexcol, period_mm=1.6, rough=0.92, sheen=0.7):
    """Matte fabric: sinusoidal weave in UV (meters) + thread irregularity + tone variation."""
    mat, nt, b = new_mat(name)
    L = nt.links
    uv = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    w = 2 * math.pi / (period_mm * MM)
    mp.inputs["Scale"].default_value = (w, w, 1.0)
    L.new(uv.outputs["UV"], mp.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(mp.outputs["Vector"], sep.inputs["Vector"])
    su = nt.nodes.new("ShaderNodeMath"); su.operation = "SINE"
    sv = nt.nodes.new("ShaderNodeMath"); sv.operation = "SINE"
    L.new(sep.outputs["X"], su.inputs[0]); L.new(sep.outputs["Y"], sv.inputs[0])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    L.new(su.outputs[0], add.inputs[0]); L.new(sv.outputs[0], add.inputs[1])
    weave = nt.nodes.new("ShaderNodeMath"); weave.operation = "MULTIPLY"
    weave.inputs[1].default_value = 0.25
    L.new(add.outputs[0], weave.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1800.0
    nz.inputs["Detail"].default_value = 4.0
    L.new(uv.outputs["UV"], nz.inputs["Vector"])
    h = nt.nodes.new("ShaderNodeMixRGB"); h.blend_type = "MIX"
    h.inputs["Fac"].default_value = 0.35
    L.new(weave.outputs[0], h.inputs["Color1"]); L.new(nz.outputs["Color"], h.inputs["Color2"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.0004
    L.new(h.outputs["Color"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    # tone variation
    nz2 = nt.nodes.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 250.0
    L.new(uv.outputs["UV"], nz2.inputs["Vector"])
    base = hexc(hexcol)
    dark = tuple(c * 0.8 for c in base[:3]) + (1.0,)
    cr = nt.nodes.new("ShaderNodeMixRGB"); cr.blend_type = "MIX"
    cr.inputs["Color1"].default_value = dark
    cr.inputs["Color2"].default_value = base
    L.new(nz2.outputs["Fac"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    setp(b, 0.15, "Specular IOR Level", "Specular")
    setp(b, sheen, "Sheen Weight", "Sheen")
    return mat


def mat_emissive(name, hexcol, strength, base_hex="#050808"):
    mat, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = hexc(base_hex)
    b.inputs["Roughness"].default_value = 0.4
    setp(b, hexc(hexcol), "Emission Color", "Emission")
    setp(b, strength, "Emission Strength")
    return mat


def mat_glass(name, hexcol="#c9d3d6", rough=0.06, ior=1.15):
    mat, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = hexc(hexcol)
    b.inputs["Roughness"].default_value = rough
    setp(b, 1.0, "Transmission Weight", "Transmission")
    setp(b, ior, "IOR")
    return mat


def mat_gloss(name, hexcol, rough=0.18, spec=0.5):
    mat, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = hexc(hexcol)
    b.inputs["Roughness"].default_value = rough
    setp(b, spec, "Specular IOR Level", "Specular")
    return mat


# Colorways. The values are material base colors, not the colors seen in the render: the view transform (AgX)
# and the automatic exposure change them. "sand" was derived from the "teal" materials so that each part
# renders close to the colorway picked from renders/colorways/robot_1_nordic_sand.png
# (fabric #E8E0D2, body and bumper #8A7F73, accent #D9704F, wheels #2E2B28, phones #3A3633).
# If a first preview looks off, tune the values here (the face colors are the most sensitive ones).
PALETTES = {
    "sand": dict(
        chassis="#3e372f", petg_dark="#312c25", petg_slate="#716559", accent="#b54f24",
        fabric_body="#b7afa1", fabric_neck="#cc5c2c", lidar_red="#c9854e", glass="#d3cfc8",
        rubber="#13110f", tpu="#4e453c", phone="#080706",
        screen="#2a1d17", screen_base="#0b0807", screen_strength=0.9,
        face="#f7936e", face_strength=6.0,                 # mouth (comic) or whole face (visor): coral
        eye_white="#fff1de", eye_white_strength=6.0, pupil="#1c1311",
        floor="#dcdbd1", world="#d6d5cf"),
    "teal": dict(
        chassis="#2a3538", petg_dark="#202a2d", petg_slate="#4b6367", accent="#3f8f88",
        fabric_body="#8fa9ab", fabric_neck="#2a7f79", lidar_red="#c2553f", glass="#c9d3d6",
        rubber="#161a1b", tpu="#34454a", phone="#0b1214",
        screen="#14302f", screen_base="#06100f", screen_strength=0.9,
        face="#7fe3d6", face_strength=9.0,
        eye_white="#e8fbf7", eye_white_strength=6.0, pupil="#0b1214",
        floor="#d6dbdc", world="#cfd5d6"),
}
PAL = PALETTES[PALETTE_NAME]


def build_materials():
    M = {}
    M["chassis"] = mat_plastic("PETG_chassis", PAL["chassis"])
    M["petg_dark"] = mat_plastic("PETG_dark", PAL["petg_dark"])
    M["petg_slate"] = mat_plastic("PETG_slate", PAL["petg_slate"])
    M["accent"] = mat_plastic("PETG_accent", PAL["accent"], rough=0.5)
    M["fabric_body"] = mat_fabric("Fabric_body", PAL["fabric_body"])
    M["fabric_neck"] = mat_fabric("Fabric_neck", PAL["fabric_neck"], period_mm=1.4)
    M["lidar_red"] = mat_plastic("Lidar_red_matte", PAL["lidar_red"], rough=0.7, spec=0.3, bump=0.02)
    M["glass"] = mat_glass("Lidar_band_transparent", PAL["glass"])
    M["rubber"] = mat_rubber("Tire", PAL["rubber"])
    M["tpu"] = mat_rubber("TPU_bumper", PAL["tpu"], rough=0.6)
    M["phone"] = mat_gloss("Phone_body", PAL["phone"], rough=0.3)
    M["screen"] = mat_emissive("Screen", PAL["screen"], PAL["screen_strength"], base_hex=PAL["screen_base"])
    M["face"] = mat_emissive("LED_face", PAL["face"], PAL["face_strength"])
    # comic face: eye whites and glints glow, pupils are dark and glossy
    M["eye_white"] = mat_emissive("Eye_white", PAL["eye_white"], PAL["eye_white_strength"])
    M["glint"] = mat_emissive("Eye_glint", "#ffffff", 10.0)
    M["pupil"] = mat_gloss("Eye_pupil", PAL["pupil"], rough=0.25)
    M["cavity"] = mat_plastic("Cavity", "#050808", rough=0.9, spec=0.1, bump=0.0)
    M["sensor"] = mat_gloss("Sensor_IR", "#111416", rough=0.15, spec=0.6)
    M["led_off"] = mat_gloss("LED_off", "#0d1719", rough=0.4, spec=0.3)
    M["pcb"] = mat_plastic("PCB_matrix", "#0a0f10", rough=0.5, spec=0.3, bump=0.0)
    M["floor"] = mat_plastic("Studio", PAL["floor"], rough=0.85, spec=0.2, bump=0.0)
    return M


# ----------------------------------------------------------------------------
# Geometry utilities (everything in meters; design arguments are in mm)
# ----------------------------------------------------------------------------
def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def finish(name, me, mat, smooth_angle=40.0, register=True):
    """Create the object, assign the material, smooth shading with hard edges by angle."""
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = math.radians(smooth_angle)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) <= lim
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if hasattr(me, "use_auto_smooth"):          # Blender < 4.1
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.pi
    obj = link(bpy.data.objects.new(name, me))
    if mat is not None:
        obj.data.materials.append(mat)
    if register:
        PARTS[name] = obj
    return obj


def recalc(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()


def bake(obj):
    """Apply the modifiers (bevel, boolean) to the mesh."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    mats = list(obj.data.materials)
    old = obj.data
    obj.modifiers.clear()
    obj.data = me
    bpy.data.meshes.remove(old)
    for m in mats:
        me.materials.append(m)


def bevel(obj, width, segments=3, angle=40.0):
    md = obj.modifiers.new("Bevel", "BEVEL")
    md.width = width
    md.segments = segments
    md.limit_method = "ANGLE"
    md.angle_limit = math.radians(angle)


def resmooth(obj, angle=40.0):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = math.radians(angle)
    for e in bm.edges:
        e.smooth = (len(e.link_faces) != 2) or e.calc_face_angle(0.0) <= lim
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if hasattr(me, "use_auto_smooth"):
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.pi


def lathe(name, profile_mm, mat, segs=96, axis="Z", origin_mm=(0, 0, 0), uv_r_mm=None,
          smooth_angle=50.0):
    """Surface of revolution. profile_mm = [(r, z), ...] from bottom-center to top-center
    (normals pointing outward). axis: axis of revolution in the world ('Z', 'Y' or 'X'); the local
    z axis of the profile is mapped to that axis. UV in meters of real length (uniform weave)."""
    prof = [(r * MM, z * MM) for r, z in profile_mm]
    rmax = max(p[0] for p in prof)
    uvr = (uv_r_mm * MM) if uv_r_mm else rmax
    ox, oy, oz = (c * MM for c in origin_mm)

    def tf(x, y, z):
        if axis == "Z":
            return (ox + x, oy + y, oz + z)
        if axis == "Y":
            return (ox + x, oy + z, oz - y)
        return (ox + z, oy + y, oz - x)         # 'X'

    verts, idx, pole = [], [], []
    for r, z in prof:
        if r < 1e-9:
            idx.append([len(verts)] * segs); pole.append(True)
            verts.append(tf(0, 0, z))
        else:
            row = []
            for j in range(segs):
                a = 2 * math.pi * j / segs
                row.append(len(verts)); verts.append(tf(r * math.cos(a), r * math.sin(a), z))
            idx.append(row); pole.append(False)
    s = [0.0]
    for i in range(1, len(prof)):
        s.append(s[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
    faces, uvs = [], []
    for i in range(len(prof) - 1):
        if pole[i] and pole[i + 1]:
            continue
        v0, v1 = s[i], s[i + 1]
        for j in range(segs):
            j2 = (j + 1) % segs
            u0 = 2 * math.pi * uvr * j / segs
            u1 = 2 * math.pi * uvr * (j + 1) / segs
            um = 0.5 * (u0 + u1)
            a, b, c, d = idx[i][j], idx[i][j2], idx[i + 1][j2], idx[i + 1][j]
            if pole[i]:
                faces.append((a, c, d)); uvs.append([(um, v0), (u1, v1), (u0, v1)])
            elif pole[i + 1]:
                faces.append((a, b, c)); uvs.append([(u0, v0), (u1, v0), (um, v1)])
            else:
                faces.append((a, b, c, d)); uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", [c for f in uvs for uv in f for c in uv])
    return finish(name, me, mat, smooth_angle)


def rounded_cyl_profile(r, z0, z1, rb0=0.0, rb1=0.0, n=5):
    """Profile of a solid cylinder with rounding radii rb0 (bottom) and rb1 (top)."""
    p = [(0.0, z0)]
    if rb0 > 0:
        p.append((r - rb0, z0))
        for k in range(1, n + 1):
            a = math.pi / 2 * k / n
            p.append((r - rb0 + rb0 * math.sin(a), z0 + rb0 - rb0 * math.cos(a)))
    else:
        p.append((r, z0))
    if rb1 > 0:
        p.append((r, z1 - rb1))
        for k in range(1, n + 1):
            a = math.pi / 2 * k / n
            p.append((r - rb1 + rb1 * math.cos(a), z1 - rb1 + rb1 * math.sin(a)))
        p.append((0.0, z1))
    else:
        p += [(r, z1), (0.0, z1)]
    return p


def cyl(name, r, z0, z1, mat, rb0=0.0, rb1=0.0, axis="Z", origin=(0, 0, 0), segs=64):
    return lathe(name, rounded_cyl_profile(r, z0, z1, rb0, rb1), mat, segs=segs,
                 axis=axis, origin_mm=origin)


def box(name, x0, x1, y0, y1, z0, z1, mat, bev=0.0, bev_seg=3):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    v = [(a * MM, b * MM, c * MM) for a, b, c in v]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    recalc(me)
    obj = finish(name, me, mat)
    if bev > 0:
        bevel(obj, bev * MM, bev_seg)
        bake(obj)
        resmooth(obj)
    return obj


def solid_from_data(name, verts, faces, mat, bev=0.0, bev_seg=3):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    recalc(me)
    obj = finish(name, me, mat)
    if bev > 0:
        bevel(obj, bev * MM, bev_seg)
        bake(obj)
        resmooth(obj)
    return obj


def rrect_pts(w, h, r, n=8, cy=0.0, cz=0.0):
    """Rounded rectangle (w in Y, h in Z), mm, counterclockwise seen from +X."""
    hw, hh = w / 2 - r, h / 2 - r
    pts = []
    for (sy, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cy + sy * hw + r * math.cos(a), cz + sz * hh + r * math.sin(a)))
    return pts


def extrude_x(name, pts, x0, x1, mat, bev=0.0, bev_seg=3):
    """Convex prism: outline (y,z) in mm extruded from x0 to x1 (mm)."""
    n = len(pts)
    cy = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    v = []
    for x in (x0, x1):
        v += [(x * MM, y * MM, z * MM) for y, z in pts]
        v.append((x * MM, cy * MM, cz * MM))
    c0, c1 = n, 2 * n + 1
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append((c0, j, i))                       # rear cap (recalc fixes the winding)
        f.append((c1, n + 1 + i, n + 1 + j))       # front cap
        f.append((i, j, n + 1 + j, n + 1 + i))
    return solid_from_data(name, v, f, mat, bev, bev_seg)


def flat_poly(name, pts, x, mat):
    """Flat convex polygon in the x plane (mm) with normal +X."""
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts)))
    p = pts if area > 0 else pts[::-1]
    n = len(p)
    cy = sum(q[0] for q in p) / n
    cz = sum(q[1] for q in p) / n
    v = [(x * MM, y * MM, z * MM) for y, z in p] + [(x * MM, cy * MM, cz * MM)]
    f = [(i, (i + 1) % n, n) for i in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    return finish(name, me, mat)


def ellipse_pts(cy, cz, a, b, n=24):
    return [(cy + a * math.cos(2 * math.pi * k / n), cz + b * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def stroke_strip(name, path, width, x, mat):
    """Flat stroke of width `width` (mm) following `path` [(y,z)...] in the x plane, normal +X."""
    L, R = [], []
    for i, (y, z) in enumerate(path):
        a = path[max(i - 1, 0)]
        b = path[min(i + 1, len(path) - 1)]
        ty, tz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(ty, tz) or 1.0
        ny, nz = -tz / ln, ty / ln
        L.append((y + ny * width / 2, z + nz * width / 2))
        R.append((y - ny * width / 2, z - nz * width / 2))
    v = [(x * MM, y * MM, z * MM) for y, z in L + R]
    n = len(path)
    f = [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.update()
    if me.polygons and me.polygons[0].normal.x < 0:     # ensures normal +X
        f = [tuple(reversed(q)) for q in f]
        me.clear_geometry()
        me.from_pydata(v, [], f)
    return finish(name, me, mat)


# ----------------------------------------------------------------------------
# Perforated panels (speaker grille, rear ventilation)
# ----------------------------------------------------------------------------
def arc_solid_data(r_in, r_out, ha_deg, z0, z1, segs=24):
    """Solid in the shape of a cylindrical shell segment centered on +X (mm -> m)."""
    ha = math.radians(ha_deg)
    v = []
    for k in range(segs + 1):
        a = -ha + 2 * ha * k / segs
        c, s = math.cos(a), math.sin(a)
        for r, z in ((r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)):
            v.append((r * c * MM, r * s * MM, z * MM))
    f = []
    for k in range(segs):
        b, n = 4 * k, 4 * (k + 1)
        for i in range(4):
            j = (i + 1) % 4
            f.append((b + i, b + j, n + j, n + i))
    f.append((0, 1, 2, 3))
    f.append((4 * segs + 3, 4 * segs + 2, 4 * segs + 1, 4 * segs))
    return v, f


def cutter_mesh(holes, n=16, x0=100.0, x1=165.0):
    """Prisms along X. holes = [(y, z, semi_axis_y, semi_axis_z)] in mm."""
    v, f = [], []
    for (cy, cz, a, b) in holes:
        base = len(v)
        for x in (x0, x1):
            for k in range(n):
                t = 2 * math.pi * k / n
                v.append((x * MM, (cy + a * math.cos(t)) * MM, (cz + b * math.sin(t)) * MM))
        for k in range(n):
            k2 = (k + 1) % n
            f.append((base + k, base + k2, base + n + k2, base + n + k))
        f.append(tuple(base + k for k in range(n)))
        f.append(tuple(base + n + k for k in reversed(range(n))))
    return v, f


def perforated_panel(name, center_deg, half_w_mm, z0, z1, holes, mat, cavity_mat,
                     r_in=140.5, r_out=142.8):
    """Perforated plate over the fabric with a dark cavity behind the holes."""
    ha = math.degrees(math.asin(half_w_mm / r_out))
    v, f = arc_solid_data(r_in, r_out, ha, z0, z1)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    recalc(me)
    plate = finish(name, me, mat)
    cv, cf = cutter_mesh(holes)
    cme = bpy.data.meshes.new(name + "_cut")
    cme.from_pydata(cv, [], cf)
    recalc(cme)
    cut = link(bpy.data.objects.new(name + "_cut", cme))
    md = plate.modifiers.new("Holes", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.object = cut
    try:
        md.solver = "EXACT"
    except Exception:
        pass
    bake(plate)
    resmooth(plate)
    bpy.data.objects.remove(cut, do_unlink=True)
    bpy.data.meshes.remove(cme)
    rot = Matrix.Rotation(math.radians(center_deg), 4, "Z")
    plate.data.transform(rot)
    # dark cavity under the plate (slightly smaller so that the edge stays covered)
    pv, pf = arc_solid_data(139.9, 140.7, ha - math.degrees(0.8 / r_out), z0 + 0.8, z1 - 0.8)
    pme = bpy.data.meshes.new(name + "_cavity")
    pme.from_pydata(pv, [], pf)
    recalc(pme)
    pme.transform(rot)
    finish(name + "_cavity", pme, cavity_mat)
    return plate


# ----------------------------------------------------------------------------
# Robot construction (measurements in mm)
# ----------------------------------------------------------------------------
def neck_profile():
    z0, z1, fz0, fz1 = 224.0, 248.0, 227.0, 245.0   # short neck (24 mm): 397 mm robot
    peaks = [30.0, 29.6]                            # 2 folds, max Ø 60 mm
    p = [(0.0, z0), (24.0, z0), (24.0, fz0)]
    per = (fz1 - fz0) / len(peaks)
    for k, pk in enumerate(peaks):
        for i in range(1, 21):
            t = i / 20
            p.append((24.0 + (pk - 24.0) * abs(math.sin(math.pi * t)) ** 0.65, fz0 + per * (k + t)))
    p += [(24.0, z1), (0.0, z1)]
    return p


def ring_profile(r_in, r_out, z0, z1):
    """Closed ring (rectangular section) with normals pointing out of the material."""
    return [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0)]


def tread_ribs(name, sgn, mat, y_a, y_b, n_ribs=36):
    v, f = [], []
    for k in range(n_ribs):
        th = 2 * math.pi * k / n_ribs
        c, s = math.cos(th), math.sin(th)
        base = len(v)
        for dr in (43.4, 44.95):
            for dt in (-1.6, 1.6):
                for dy in (y_a, y_b):
                    v.append(((AXLE_X + dr * c - dt * s) * MM, dy * MM, (45.0 + dr * s + dt * c) * MM))
        f += [(base + 0, base + 2, base + 3, base + 1), (base + 4, base + 5, base + 7, base + 6),
              (base + 0, base + 1, base + 5, base + 4), (base + 2, base + 6, base + 7, base + 3),
              (base + 0, base + 4, base + 6, base + 2), (base + 1, base + 3, base + 7, base + 5)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    recalc(me)
    return finish(name, me, mat)


# ----------------------------------------------------------------------------
# Three-screen head with three branches of the main frame (Wall-E style): two phone-eyes
# upright (iPhone 7 and 6s, 138.3 x 67.1 mm) and a 128 x 32 mm LED matrix as the mouth, 20 mm in
# front of the screens and in front of the Home buttons. The main frame (spine) is the only
# part that tilts; the horizontal rotation is done by the base. Each phone has a visor that wraps
# around its upper corners and drops 10 mm. See docs/design/multi-screen-head.md.
# Phone measurements: Apple specifications of the iPhone 6s and 7 (identical outline); measure the real ones.
# ----------------------------------------------------------------------------
AXIS_Z = 224.0                             # tilt axis, at the level of the body lid
PH_W, PH_H, PH_T = 67.1, 138.3, 7.1        # iPhone 6s and 7: 67.1 x 138.3 x 7.1 mm
PH_Y = GAP / 2 + PH_W / 2                  # center of each phone in Y (current: 53.55, 40 mm between them)
PH_X0 = 26.0                               # rear face of the phone
PH_X1 = PH_X0 + PH_T                       # 33.1: plane of the screens
HEAD_ZB = 253.0                            # lower edge of the phones
HEAD_ZC = HEAD_ZB + PH_H / 2               # vertical center of the phones
HEAD_ZT = HEAD_ZB + PH_H                   # upper edge of the phones (391.3)
# Layout H: two landscape phones (138.3 in Y x 67.1 in Z) stacked; centers of the lower and the upper one
Z_LOW_C = HEAD_ZB + PH_W / 2
Z_UP_C = HEAD_ZB + PH_W + GAP + PH_W / 2
if LAYOUT == "H":
    HEAD_ZT = HEAD_ZB + 2 * PH_W + GAP     # 393.2
VIS_T, VIS_DROP = 6.0, 10.0                # visor: thickness and side drop
VIS_X0, VIS_X1 = PH_X0 - 2.0, PH_X1 + 19.0
CAP_CLR, CAP_WALL, CAP_LIP_X = 0.2, 2.0, 2.0   # cap: clearance, wall and front lip thickness
CAP_DEPTH, CAP_LIP_H = 8.0, 4.0                 # slot depth and front lip height
CAP_BRIM, CAP_BRIM_T = 10.0, 2.0                # brim: overhang in front of the tube and thickness
if CAP:
    VIS_ZTOP = HEAD_ZT + CAP_CLR + (PH_T + 2 * CAP_CLR + 2 * CAP_WALL) / 2   # with cap: 397.25
elif NO_VISORS:
    VIS_ZTOP = HEAD_ZT                          # without visors: 391.3
else:
    VIS_ZTOP = HEAD_ZT + VIS_T                  # with visors: 397.3
SCR_W, SCR_H = 58.5, 104.0                 # active area of 4.7"
X_FACE = PH_X1 + 0.4                       # plane where the eyes are drawn
LED_PITCH = 4.0
MOUTH_X = PH_X1 + 20.0                     # plane of the LEDs: 20 mm in front of the screens
EYE_DY = 0.0                               # eye centers at +-EYE_DY from the axis (layout H); otherwise on the phone center
if LAYOUT == "current":
    EYE_A, EYE_B = 15.0, 26.0              # semi-axes of the eye (Y, Z)
    EYE_ZC = 328.0                         # center of the eyes within the visible area
    EYE_ZMIN, EYE_ZMAX = 282.0, 374.0      # visible area: above the mouth and below the upper frame
    MOUTH_ZC = AXIS_Z + 40.0               # center of the mouth: 40 mm above the axis
    MOUTH_W, MOUTH_H = 128.0, 32.0         # 4 modules 8x8: 32 x 8 LEDs
elif LAYOUT == "B":
    EYE_A, EYE_B = 22.0, 22.0              # round eyes (d 44) in the upper half of the screens
    EYE_ZC = 347.5
    EYE_ZMIN, EYE_ZMAX = 321.0, 374.0      # above the mouth (top at 319) and below the upper frame
    MOUTH_ZC = 255.0 + 32.0                # mouth from z 255 to 319: covers the lower half of the phones
    MOUTH_W, MOUTH_H = 160.0, 64.0         # 5x2 modules 8x8: 40 x 16 LEDs
else:                                      # H: eyes on the upper phone, mouth drawn on the lower one
    EYE_A, EYE_B = 20.0, 20.0
    EYE_DY = 29.0
    EYE_ZC = Z_UP_C
    EYE_ZMIN, EYE_ZMAX = Z_UP_C - 29.25, Z_UP_C + 29.25
    MOUTH_ZC = Z_LOW_C                     # center of the lower screen (no LED matrix)
    MOUTH_W, MOUTH_H = 0.0, 0.0
MOUTH_COLS, MOUTH_ROWS = int(MOUTH_W // LED_PITCH), int(MOUTH_H // LED_PITCH)
SA, SB = EYE_A / 15.0, EYE_B / 26.0        # scale of the eye shapes with respect to the current design
HEAD_NAMES = []                            # head parts (to frame close-ups)
FACE = []                                  # parts of the current face (eyes and mouth)


def _w(rows):
    """Widen a 16-column pattern to 32 (each column is repeated)."""
    return tuple("".join(c * 2 for c in r) for r in rows)


MOUTH_HAPPY = _w(("................", "................", "..#..........#..", "...#........#...",
                  "....##....##....", ".....######.....", "................", "................"))
MOUTH_SAD = _w(("................", "................", ".....######.....", "....#......#....",
                   "...#........#...", "..#..........#..", "................", "................"))
MOUTH_O = _w(("................", "......####......", ".....#....#.....", ".....#....#.....",
              ".....#....#.....", ".....#....#.....", "......####......", "................"))
MOUTH_LINE = _w(("................", "................", "................", "................",
                  "......####......", "................", "................", "................"))
MOUTH_BIG = _w(("................", "................", "..############..", "...##########...",
                   "....########....", ".....######.....", "......####......", "................"))
MOUTH_OVAL = _w(("................", "................", "................", "......####......",
                 "......#..#......", "......####......", "................", "................"))
MOUTH_ANGRY = _w(("................", "................", "................", "...##########...",
                   "..#..........#..", "................", "................", "................"))


def eye_open(a=15.0, b=26.0, dy=0.0, dz=0.0, cut=None, slope=0.0, out=1):
    """Eye as an ellipse (semi-axes a in Y and b in Z). `cut` trims the upper part with an
    eyelid: z <= dz + cut - slope*out*(y-dy); slope>0 = sad, slope<0 = angry."""
    pts = ellipse_pts(dy, dz, a, b, 28)
    if cut is not None:
        pts = [(y, min(z, dz + cut - slope * out * (y - dy))) for y, z in pts]
    return ("poly", pts)


def eye_arc(w=17.0, h=14.0, dy=0.0, dz=0.0, width=6.0):
    """Closed, happy eye (arc ^)."""
    path = [(dy + w * t, dz + h * (0.5 - t * t)) for t in (i / 10.0 * 2 - 1 for i in range(11))]
    return ("stroke", path, width)


def _grid(cols, rows, inside):
    """LED pattern (rows of '#' and '.') where inside(x, y) is true; x, y in [-1, 1], y up."""
    return tuple("".join("#" if inside((j - (cols - 1) / 2.0) / (cols / 2.0),
                                       ((rows - 1) / 2.0 - i) / (rows / 2.0)) else "."
                         for j in range(cols)) for i in range(rows))


def generated_patterns(cols, rows):
    """Mouth patterns for matrices other than 32 x 8 (layout B: 40 x 16), drawn with curves."""
    def band(curve, xmax, t=0.16):
        return lambda x, y: abs(x) <= xmax and abs(y - curve(x)) <= t

    def ring(rx, ry, t=0.55):
        return lambda x, y: abs((x / rx) ** 2 + (y / ry) ** 2 - 1.0) <= t

    return {
        "happy": _grid(cols, rows, band(lambda x: -0.55 + 0.8 * (x / 0.6) ** 2, 0.6)),
        "sad": _grid(cols, rows, band(lambda x: 0.45 - 0.8 * (x / 0.6) ** 2, 0.6)),
        "surprise": _grid(cols, rows, ring(0.2, 0.65)),
        "sleepy": _grid(cols, rows, lambda x, y: abs(x) <= 0.22 and abs(y + 0.05) <= 0.08),
        "wink": _grid(cols, rows, lambda x, y: abs(x) <= 0.6 and -0.80 + 1.3 * (x / 0.6) ** 2 <= y <= 0.30),
        "listening": _grid(cols, rows, ring(0.1, 0.38, 0.6)),
        "angry": _grid(cols, rows, band(lambda x: 0.0 if abs(x) <= 0.5 else -1.6 * (abs(x) - 0.5), 0.64, 0.12)),
    }


if LAYOUT == "current":
    MOUTH_PATTERNS = {"happy": MOUTH_HAPPY, "sad": MOUTH_SAD, "surprise": MOUTH_O, "sleepy": MOUTH_LINE,
                      "wink": MOUTH_BIG, "listening": MOUTH_OVAL, "angry": MOUTH_ANGRY}
elif LAYOUT == "B":
    MOUTH_PATTERNS = generated_patterns(MOUTH_COLS, MOUTH_ROWS)
else:
    MOUTH_PATTERNS = {}


def _smile(w, k, z0, n=16):
    """Parabola from -w to +w (mm): lowest point z0, ends at z0 + k (k > 0 smile, k < 0 frown)."""
    return [(w * (2.0 * i / n - 1.0), z0 + k * (2.0 * i / n - 1.0) ** 2) for i in range(n + 1)]


# Layout H: mouth drawn on the lower screen, relative to its center: ("stroke", path, width) or ("poly", pts)
SCREEN_MOUTH = {
    "happy": ("stroke", _smile(38.0, 22.0, -12.0), 6.0),
    "sad": ("stroke", _smile(38.0, -22.0, 10.0), 6.0),
    "surprise": ("poly", ellipse_pts(0.0, 0.0, 13.0, 19.0, 28)),
    "sleepy": ("stroke", [(-18.0, 0.0), (18.0, 0.0)], 5.0),
    "wink": ("stroke", _smile(44.0, 26.0, -14.0), 9.0),
    "listening": ("poly", ellipse_pts(0.0, 0.0, 7.0, 11.0, 24)),
    "angry": ("stroke", [(-36.0, -10.0), (-28.0, 0.0), (28.0, 0.0), (36.0, -10.0)], 6.0),
}


# --- Comic face (layout H, --face-style comic): cream eyes with pupil and glint, filled smile ----------------
def _d_mouth(w, top, depth, n=20):
    """Filled smile: flat top edge at z = top and a half ellipse below it (convex)."""
    return [(w * math.cos(-math.pi * i / n), top + depth * math.sin(-math.pi * i / n)) for i in range(n + 1)]


SCREEN_MOUTH_COMIC = dict(SCREEN_MOUTH)
SCREEN_MOUTH_COMIC.update({
    "happy": ("poly", _d_mouth(33.0, 11.0, 24.0)),
    "sad": ("stroke", _smile(38.0, -22.0, 10.0), 7.0),
    "wink": ("stroke", _smile(44.0, 26.0, -14.0), 7.5),
    "listening": ("poly", ellipse_pts(0.0, 0.0, 5.5, 8.5, 24)),
})
COMIC_A, COMIC_B = 20.0, 23.0              # semi-axes (Y, Z) of the eye white; the visible screen is 58.5 mm high


def _comic_eye(a=COMIC_A, b=COMIC_B, pa=8.5, pb=9.5, pdy=0.0, pdz=-2.0, cut=None, slope=0.0, out=1,
               glint=True, lid_line=False):
    """Layers of one comic eye relative to its center: [(role, "poly", pts) or (role, "stroke", path, width)].
    Roles are material keys: eye_white, pupil, glint. `cut` trims the top with an eyelid:
    z <= cut - slope*out*y (slope > 0 sad, slope < 0 angry); the pupil is trimmed by the same lid."""
    def clip(pts):                         # Sutherland-Hodgman against the half plane below the lid
        if cut is None:
            return pts
        d = [cut - slope * out * y - z for y, z in pts]      # >= 0 below the lid
        res = []
        for i, p in enumerate(pts):
            j = (i + 1) % len(pts)
            q = pts[j]
            if d[i] >= 0:
                res.append(p)
            if (d[i] >= 0) != (d[j] >= 0):
                t = d[i] / (d[i] - d[j])
                res.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        return res

    layers = [("eye_white", "poly", clip(ellipse_pts(0.0, 0.0, a, b, 36))),
              ("pupil", "poly", clip(ellipse_pts(pdy, pdz, pa, pb, 28)))]
    if glint:                              # small highlight at the upper right of the pupil, skipped if the lid covers it
        g = ellipse_pts(pdy + 0.36 * pa, pdz + 0.40 * pb, 2.6, 2.6, 14)
        if cut is None or all(z < cut - slope * out * y - 0.5 for y, z in g):
            layers.append(("glint", "poly", g))
    if lid_line and cut is not None:       # dark line along the lid (sleepy)
        hw = a * math.sqrt(max(0.0, 1.0 - (cut / b) ** 2))
        layers.append(("pupil", "stroke", [(-hw, cut), (0.0, cut), (hw, cut)], 2.4))
    return layers


COMIC_EYES = {
    "happy": lambda o: _comic_eye(),
    "sad": lambda o: _comic_eye(b=21.0, pa=8.0, pb=9.0, pdz=-6.0, cut=8.0, slope=0.75, out=o),
    "surprise": lambda o: _comic_eye(a=21.5, b=25.0, pa=5.2, pb=6.2, pdz=0.0),
    "sleepy": lambda o: _comic_eye(pa=7.0, pb=5.0, pdz=-6.5, cut=-3.0, glint=False, lid_line=True),
    "wink": lambda o: ([("eye_white", "stroke", eye_arc(17.0, 11.0, 0.0, -3.0, 5.5)[1], 5.5)] if o < 0
                       else _comic_eye()),
    "listening": lambda o: _comic_eye(pa=9.5, pb=10.5, pdy=3.0, pdz=2.0),
    "angry": lambda o: _comic_eye(b=21.0, pa=6.5, pb=7.5, pdz=-4.0, cut=9.0, slope=-0.9, out=o),
}


def _eye(a, b, dy=0.0, dz=0.0, cut=None, slope=0.0, out=1):
    """eye_open with the numbers of the current design (semi-axes 15 x 26) scaled to the layout."""
    return eye_open(a * SA, b * SB, dy * SA, dz * SB, None if cut is None else cut * SB,
                    slope * SB / SA, out)


SURP = (19.0, 33.0) if LAYOUT == "current" else (16.8, 29.1)      # surprise: 1.12 x the base eye (round eyes)
LISTEN = (15.0, 28.0, 6.0, 6.0) if LAYOUT == "current" else (15.0, 27.0, 2.0, 3.0)
WINK_W = 17.0 if LAYOUT == "current" else 14.0

# name: (eye function by side (+1 left = +Y, -1 right = -Y), mouth key)
EXPRESSIONS = {
    "happy": (lambda o: _eye(15, 26), "happy"),
    "sad": (lambda o: _eye(15, 26, cut=8, slope=0.7, out=o), "sad"),
    "surprise": (lambda o: _eye(*SURP), "surprise"),
    "sleepy": (lambda o: _eye(16, 22, cut=-4), "sleepy"),
    "wink": (lambda o: eye_arc(WINK_W * SA, 14.0 * SB) if o < 0 else _eye(15, 26), "wink"),
    "listening": (lambda o: _eye(LISTEN[0], LISTEN[1], dy=LISTEN[2], dz=LISTEN[3]), "listening"),
    "angry": (lambda o: _eye(16, 24, cut=10, slope=-0.9, out=o), "angry"),
}


def extrude_y(name, pts_xz, y0, y1, mat, bev=0.0):
    """Convex prism: outline (x,z) in mm extruded from y0 to y1 (mm)."""
    n = len(pts_xz)
    cx = sum(p[0] for p in pts_xz) / n
    cz = sum(p[1] for p in pts_xz) / n
    v = []
    for y in (y0, y1):
        v += [(x * MM, y * MM, z * MM) for x, z in pts_xz]
        v.append((cx * MM, y * MM, cz * MM))
    c0, c1 = n, 2 * n + 1
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append((c0, j, i))
        f.append((c1, n + 1 + i, n + 1 + j))
        f.append((i, j, n + 1 + j, n + 1 + i))
    return solid_from_data(name, v, f, mat, bev)


def arch_pts(cx, zc, r, n=14):
    """Upper semicircle, from left to right."""
    return [(cx + r * math.cos(math.pi * (1 - k / n)), zc + r * math.sin(math.pi * (1 - k / n)))
            for k in range(n + 1)]


def build_cap(M):
    """Printed cap in the shape of a half tube (arc profile, axis along Y) that covers the upper
    edge of the two phones. Closed at both ends, with a divider next to each phone in the
    central gap, a low front lip (4 mm) that does not cover the camera and a 10 mm brim at the
    front. Below, a tray behind the mouth with two brackets per phone keeps the phones from
    sliding down. Returns the names of the parts."""
    c, w = CAP_CLR, CAP_WALL
    zb, zc = HEAD_ZT - CAP_DEPTH, HEAD_ZT + c            # base of the tube and start of the arc
    xb, xf = PH_X0 - c - w, PH_X1 + c + CAP_LIP_X        # outer rear and front faces
    xi0, xi1 = PH_X0 - c, PH_X1 + c                      # phone slot
    cx = 0.5 * (xb + xf)
    ro, ri = 0.5 * (xf - xb), 0.5 * (xi1 - xi0)
    yo = PH_Y + PH_W / 2 + c + w
    zl = HEAD_ZT - CAP_LIP_H                             # lower edge of the front lip
    mat = M["petg_slate"]
    names = []
    outer, inner = arch_pts(cx, zc, ro), arch_pts(cx, zc, ri)

    # hollow tube: closed profile (arc with front lip) extruded along Y
    prof = [(xb, zb)] + outer + [(xf, zl), (xi1, zl)] + inner[::-1] + [(xi0, zb)]
    n = len(prof)
    v = [(x * MM, -yo * MM, z * MM) for x, z in prof] + [(x * MM, yo * MM, z * MM) for x, z in prof]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new("cap_tube")
    me.from_pydata(v, [], f)
    finish("cap_tube", me, mat, 50.0)
    names.append("cap_tube")

    # closed ends and dividers next to each phone (solid profile)
    solid = [(xb, zb), (xf, zb)] + outer[::-1]
    for tag, sy in (("L", 1), ("R", -1)):
        y0, y1 = sorted((sy * (yo - w), sy * yo))
        extrude_y("cap_end_" + tag, solid, y0, y1, mat)
        names.append("cap_end_" + tag)
        t0, t1 = sorted((sy * (PH_Y - PH_W / 2 - c - w), sy * (PH_Y - PH_W / 2 - c)))
        extrude_y("cap_divider_" + tag, solid, t0, t1, mat)
        names.append("cap_divider_" + tag)

    # 10 mm brim at the front, along the whole tube, above the lip (away from the camera)
    box("cap_brim", xf, xf + CAP_BRIM, -yo, yo, zc - CAP_BRIM_T, zc, mat, bev=0.6)
    names.append("cap_brim")

    # lower tray: rear bar and two 4 mm brackets at the ends of each phone; the
    # rest of the lower edge stays free (Lightning connector, speaker and microphone)
    ymax = PH_Y + PH_W / 2
    box("tray_bar", 10, 22, -ymax, ymax, HEAD_ZB - 3.0, HEAD_ZB, M["petg_dark"], bev=0.6)
    names.append("tray_bar")
    for tag, sy in (("L", 1), ("R", -1)):
        c0 = sy * PH_Y
        for k, (lo, hi) in enumerate(((-PH_W / 2, -PH_W / 2 + 4.0), (PH_W / 2 - 4.0, PH_W / 2))):
            ya, yb = sorted((c0 + lo, c0 + hi))
            nm = "tray_bracket_%s%d" % (tag, k)
            box(nm, 22, PH_X1 + 1.0, ya, yb, HEAD_ZB - 3.0, HEAD_ZB, M["petg_dark"], bev=0.6)
            names.append(nm)
    return names


def build_head_stacked(M):
    """Layout H: two landscape phones one above the other (eyes on the upper one, mouth drawn
    on the lower one). Spine and one arm per phone; no LED matrix, visors or cap."""
    box("head_spine", -10, 10, -10, 10, AXIS_Z + 24.0, Z_UP_C + 8.0, M["petg_dark"], bev=1.5)
    for tag, zc in (("low", Z_LOW_C), ("up", Z_UP_C)):
        box("arm_" + tag, 0, PH_X0, -22, 22, zc - 8, zc + 8, M["petg_dark"], bev=1.0)
        extrude_x("phone_" + tag, rrect_pts(PH_H, PH_W, 9, cy=0.0, cz=zc), PH_X0, PH_X1,
                  M["phone"], bev=1.0)
        flat_poly("screen_" + tag, rrect_pts(SCR_H, SCR_W, 2.5, cy=0.0, cz=zc), PH_X1 + 0.25,
                  M["screen"])
    # front cameras at the end of the top edge of each phone (landscape). The upper phone (iPhone 7)
    # has its top toward +Y; the lower one (iPhone 6s) is rotated 180 degrees, so its camera is at -Y.
    flat_poly("cam_up", ellipse_pts(PH_H / 2 - 8.5, Z_UP_C, 2.0, 2.0, 16), PH_X1 + 0.35, M["sensor"])
    flat_poly("cam_low", ellipse_pts(-(PH_H / 2 - 8.5), Z_LOW_C, 2.0, 2.0, 16), PH_X1 + 0.35, M["sensor"])
    HEAD_NAMES[:] = ["head_spine", "arm_low", "arm_up", "phone_low", "phone_up",
                     "screen_low", "screen_up"]


def build_head(M):
    if LAYOUT == "H":
        build_head_stacked(M)
        return
    zc = HEAD_ZC
    # main frame (spine) over the neck and three branches: two for the eyes and one for the mouth
    box("head_spine", -10, 10, -10, 10, AXIS_Z + 24.0, 340, M["petg_dark"], bev=1.5)
    for tag, sy in (("L", 1), ("R", -1)):
        ya, yb = sorted((sy * 10.0, sy * 40.0))
        box("arm_" + tag, 0, PH_X0, ya, yb, zc - 8, zc + 8, M["petg_dark"], bev=1.0)
    # the mouth branch passes through the gap between the phones (40 mm in the current design;
    # in layout B it is only 10 mm wide, so the arm is 8 mm wide and taller)
    ma = min(14.0, GAP / 2.0 - 1.0)
    mz0, mz1 = (256, 272) if LAYOUT == "current" else (265, 305)
    box("mouth_arm", 10, MOUTH_X - 8, -ma, ma, mz0, mz1, M["petg_dark"], bev=1.0)
    for tag, sy in (("L", 1), ("R", -1)):
        c = sy * PH_Y
        extrude_x("phone_" + tag, rrect_pts(PH_W, PH_H, 9, cy=c, cz=zc), PH_X0, PH_X1,
                  M["phone"], bev=1.0)
        flat_poly("screen_" + tag, rrect_pts(SCR_W, SCR_H, 2.5, cy=c, cz=zc), PH_X1 + 0.25,
                  M["screen"])
        flat_poly("cam_" + tag, ellipse_pts(c, HEAD_ZT - 8.5, 2.0, 2.0, 16), PH_X1 + 0.35,
                  M["sensor"])
        if NO_VISORS or CAP:
            continue
        # visor: bar over the upper edge and legs that wrap around the corners and drop 10 mm
        yin, yout = sy * (PH_Y - PH_W / 2), sy * (PH_Y + PH_W / 2)
        ya, yb = sorted((yin - sy * 1.4, yout + sy * 2.4))
        box("visor_" + tag, VIS_X0, VIS_X1, ya, yb, HEAD_ZT, VIS_ZTOP, M["petg_slate"], bev=1.0)
        for nm, edge, th, dirn in (("in", yin, 1.4, -sy), ("out", yout, 2.4, sy)):
            y0, y1 = sorted((edge, edge + dirn * th))
            box("visor_%s_%s" % (nm, tag), PH_X0, VIS_X1, y0, y1, HEAD_ZT - VIS_DROP, HEAD_ZT,
                M["petg_slate"], bev=0.4)
    # mouth plate (LED matrix 128 x 32 mm)
    box("mouth_pcb", MOUTH_X - 8, MOUTH_X, -MOUTH_W / 2, MOUTH_W / 2,
        MOUTH_ZC - MOUTH_H / 2, MOUTH_ZC + MOUTH_H / 2, M["pcb"], bev=0.6)
    HEAD_NAMES[:] = ["head_spine", "arm_L", "arm_R", "mouth_arm", "phone_L", "phone_R",
                     "screen_L", "screen_R", "mouth_pcb"]
    if not NO_VISORS and not CAP:
        HEAD_NAMES.extend(["visor_L", "visor_R"])
    if CAP:
        HEAD_NAMES.extend(build_cap(M))


def clear_face():
    for n in FACE:
        o = PARTS.pop(n, None)
        if o is None:
            continue
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    FACE.clear()


def build_mouth(M, rows):
    if len(rows) != MOUTH_ROWS or any(len(r) != MOUTH_COLS for r in rows):
        raise ValueError("the mouth pattern must have %d rows of %d columns" % (MOUTH_ROWS, MOUTH_COLS))
    on_v, on_f, off_v, off_f = [], [], [], []
    y0 = -LED_PITCH * (MOUTH_COLS - 1) / 2.0
    for i, row in enumerate(rows):
        for j, ch in enumerate(row):
            yc = y0 + LED_PITCH * j
            zc = MOUTH_ZC + LED_PITCH * (MOUTH_ROWS - 1) / 2.0 - LED_PITCH * i
            lit = ch == "#"
            h = 1.4 if lit else 1.3
            x = (MOUTH_X + (0.15 if lit else 0.08)) * MM
            v, f = (on_v, on_f) if lit else (off_v, off_f)
            b = len(v)
            v += [(x, (yc - h) * MM, (zc - h) * MM), (x, (yc + h) * MM, (zc - h) * MM),
                  (x, (yc + h) * MM, (zc + h) * MM), (x, (yc - h) * MM, (zc + h) * MM)]
            f.append((b, b + 1, b + 2, b + 3))
    for name, v, f, mat in (("mouth_off", off_v, off_f, M["led_off"]),
                            ("mouth_on", on_v, on_f, M["face"])):
        if not f:
            continue
        me = bpy.data.meshes.new(name)
        me.from_pydata(v, [], f)
        FACE.append(finish(name, me, mat).name)


def set_expression(M, name):
    """Draw the expression `name` on the three screens (left eye, right eye and mouth)."""
    clear_face()
    eye_fn, mouth_key = EXPRESSIONS[name]
    for tag, sy in (("L", 1), ("R", -1)):
        c = sy * (EYE_DY if LAYOUT == "H" else PH_Y)
        if COMIC:                           # layers stacked 0.12 mm apart toward +X; the first one is eye_<tag>
            for k, (role, kind, data, *width) in enumerate(COMIC_EYES[name](sy)):
                nm = "eye_" + tag if k == 0 else "eye_%s_%d" % (tag, k)
                x = X_FACE + 0.12 * k
                pts = [(c + y, EYE_ZC + z) for y, z in data]
                o = (flat_poly(nm, pts, x, M[role]) if kind == "poly"
                     else stroke_strip(nm, pts, width[0], x, M[role]))
                FACE.append(o.name)
            continue
        item = eye_fn(sy)
        if item[0] == "poly":
            pts = [(c + y, EYE_ZC + z) for y, z in item[1]]
            o = flat_poly("eye_" + tag, pts, X_FACE, M["face"])
        else:
            path = [(c + y, EYE_ZC + z) for y, z in item[1]]
            o = stroke_strip("eye_" + tag, path, item[2], X_FACE, M["face"])
        FACE.append(o.name)
    if LAYOUT == "H":                       # mouth drawn on the lower screen
        kind = (SCREEN_MOUTH_COMIC if COMIC else SCREEN_MOUTH)[mouth_key]
        if kind[0] == "poly":
            o = flat_poly("mouth_screen", [(y, Z_LOW_C + z) for y, z in kind[1]], X_FACE, M["face"])
        else:
            o = stroke_strip("mouth_screen", [(y, Z_LOW_C + z) for y, z in kind[1]], kind[2],
                             X_FACE, M["face"])
        FACE.append(o.name)
    else:
        build_mouth(M, MOUTH_PATTERNS[mouth_key])
    if POSED:                               # a new expression is built unrotated: pan it like the rest of the head
        pose_head(only=set(FACE))


POSED = False                                   # True once the head has been panned (see pose_head)
POSE_PREFIXES = ("neck", "head_spine", "arm_", "phone_", "screen_", "cam_", "visor", "cap_", "tray_",
                 "mouth_", "eye_")              # parts that rotate with the head (everything above the pan servo)


def pose_head(only=None):
    """Rotate the head parts about the vertical axis by PAN_DEG (they are modeled in world coordinates
    with the object origin at the world origin, so rotating about Z turns them about the pan axis)."""
    global POSED
    POSED = True
    for name, obj in PARTS.items():
        if (only is None or name in only) and name.startswith(POSE_PREFIXES):
            obj.rotation_euler.z = math.radians(PAN_DEG)
    bpy.context.view_layer.update()


def build_robot(M):
    # --- chassis ---------------------------------------------------------------
    lathe("chassis", rounded_cyl_profile(140, 50, 120, 4, 4), M["chassis"], segs=128)
    lathe("accent_ring", rounded_cyl_profile(136, 119, 124.5, 0, 0.8), M["accent"], segs=128)
    # dark inner core (avoids seeing through the transparent band)
    lathe("core", rounded_cyl_profile(125, 124, 224), M["cavity"], segs=96)

    # --- drive wheels (Y axis, Ø90 x 30, centers y=±158, z=45, axle at x=AXLE_X) -------
    for sgn, tag in ((-1, "R"), (+1, "L")):
        ya, yb = sorted((sgn * 143.0, sgn * 173.0))
        lathe("tire_" + tag, rounded_cyl_profile(43.8, ya, yb, 6, 6), M["rubber"], segs=96,
              axis="Y", origin_mm=(AXLE_X, 0, 45))
        tread_ribs("treads_" + tag, sgn, M["rubber"], ya + 3, yb - 3)
        out = sgn * 173.0
        rim_a, rim_b = sorted((sgn * 158.0, sgn * 172.2))
        lathe("rim_" + tag, rounded_cyl_profile(38, rim_a, rim_b, 1.5, 1.5), M["petg_slate"],
              segs=72, axis="Y", origin_mm=(AXLE_X, 0, 45))
        hub_a, hub_b = sorted((sgn * 172.0, sgn * 175.5))
        lathe("hub_" + tag, rounded_cyl_profile(11, hub_a, hub_b, 0.6, 1.2), M["petg_dark"],
              segs=48, axis="Y", origin_mm=(AXLE_X, 0, 45))
        for k in range(5):                              # hub screws
            a = 2 * math.pi * k / 5
            sa, sb = sorted((sgn * 175.0, sgn * 176.2))
            lathe("hubscrew_%s%d" % (tag, k), rounded_cyl_profile(1.6, sa, sb, 0, 0.4),
                  M["chassis"], segs=16, axis="Y",
                  origin_mm=(AXLE_X + 7.2 * math.cos(a), 0, 45 + 7.2 * math.sin(a)))
        # the axle starts at the chassis wall (at x = AXLE_X the chassis is closer to the center)
        ax_in = min(134.0, math.sqrt(140.0 ** 2 - AXLE_X ** 2) - 2.0)
        ax_a, ax_b = sorted((sgn * ax_in, sgn * 146.0))
        lathe("axle_" + tag, rounded_cyl_profile(6, ax_a, ax_b), M["petg_slate"], segs=32,
              axis="Y", origin_mm=(AXLE_X, 0, 45))

    # --- rear caster wheel: pillar Ø30, z 0-50, x=-110 -------------------------------
    cyl("caster", 15, 0, 50, M["petg_dark"], rb0=2.5, rb1=1.5, origin=(-110, 0, 0))

    # --- bumper: soft block x138-152, y±80, z60-110 + mount to the chassis -----
    box("bumper", 138, 152, -80, 80, 60, 110, M["tpu"], bev=5)
    box("bumper_mount", 118, 140, -66, 66, 66, 104, M["petg_dark"], bev=1.5)

    # --- fabric capsule body: z124-224 with transparent band z130-160 ---------
    lathe("body_lower", rounded_cyl_profile(140, 124, 130, 4.5, 1.2, n=6), M["fabric_body"],
          segs=128, uv_r_mm=140)
    lathe("body_upper", rounded_cyl_profile(140, 160, 224, 1.5, 28, n=12), M["fabric_body"],
          segs=128, uv_r_mm=140)
    lathe("lidar_window", ring_profile(138.8, 140.0, 130, 160), M["glass"], segs=128)
    lathe("lidar_band", ring_profile(133.0, 136.0, 133, 157), M["lidar_red"], segs=128)

    # --- openings: speaker grille (front), ventilation (rear) ----------------
    spk = []
    for row, z in enumerate((167.0, 173.0, 179.0, 185.0)):
        off = 3.25 if row % 2 else 0.0
        y = -26.0 + off
        while y <= 26.0 + 1e-6:
            spk.append((y, z, 1.5, 1.5))
            y += 6.5
    if GRILLE:      # no grille by default: audio comes from the iPhone 7 (see docs/design/multi-screen-head.md)
        perforated_panel("speaker_grille", 0.0, 33.0, 162, 190, spk, M["petg_dark"], M["cavity"])
    vent = [(0.0, z, 30.0, 1.2) for z in (165.5, 171.0, 176.5, 182.0, 187.5)]
    perforated_panel("rear_vent", 180.0, 40.0, 162, 190, vent, M["petg_dark"], M["cavity"])

    # --- edge sensors in the base (45°, 135°, 225°, 315°), facing the floor -----------
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        c = (118 * math.cos(a), 118 * math.sin(a), 0)
        cyl("edge_bezel_%d" % ang, 7.5, 49.0, 50.5, M["petg_slate"], rb0=0.8, origin=c, segs=32)
        cyl("edge_sensor_%d" % ang, 5.2, 48.4, 50.5, M["sensor"], rb0=0.6, origin=c, segs=32)

    # --- fabric neck: Ø60, z224-248, 2 folds --------------------------------------
    lathe("neck", neck_profile(), M["fabric_neck"], segs=128, uv_r_mm=27, smooth_angle=50)
    # static ring at the lid around the rotating neck collar (pan axis: the servo sits inside the body, under the lid)
    lathe("pan_ring", ring_profile(31.0, 40.0, 224.0, 226.0), M["petg_slate"], segs=96)
    cyl("neck_collar_lo", 27, 224, 229.5, M["petg_dark"], rb1=1.5, segs=64)
    cyl("neck_collar_hi", 26, 242.5, 248, M["petg_dark"], rb0=1.5, segs=64)

    # --- three-screen head: spine, three branches, 2 phone-eyes with visor and LED mouth ------------------------------------------
    build_head(M)
    set_expression(M, EXPR_MAIN)

    # (the full head is built in build_head and set_expression)


# ----------------------------------------------------------------------------
# Geometry check (mm). The script fails if something does not fit.
# ----------------------------------------------------------------------------
EXPECT = {
    # group: (objects, (xmin,xmax,ymin,ymax,zmin,zmax)); None = not checked
    "chassis Ø280 x 70, z50-120": (["chassis"], (-140, 140, -140, 140, 50, 120)),
    "right wheel Ø90 x 30": (["tire_R", "treads_R"], (AXLE_X - 45, AXLE_X + 45, -173, -143, 0, 90)),
    "left wheel Ø90 x 30": (["tire_L", "treads_L"], (AXLE_X - 45, AXLE_X + 45, 143, 173, 0, 90)),
    "caster wheel Ø30, z0-50, x=-110": (["caster"], (-125, -95, -15, 15, 0, 50)),
    "bumper x138-152, y±80, z60-110": (["bumper"], (138, 152, -80, 80, 60, 110)),
    "fabric capsule z124-224, Ø280": (["body_lower", "body_upper"], (-140, 140, -140, 140, 124, 224)),
    "lidar band z130-160": (["lidar_window"], (-140, 140, -140, 140, 130, 160)),
    "neck Ø60, z224-248": (["neck"], (-30, 30, -30, 30, 224, 248)),
}
if LAYOUT == "H":
    EXPECT.update({
        "frame spine 20x20": (["head_spine"], (-10, 10, -10, 10, AXIS_Z + 24.0, Z_UP_C + 8.0)),
        "lower phone 138.3x67.1x7.1 (landscape)": (
            ["phone_low"], (PH_X0, PH_X1, -PH_H / 2, PH_H / 2, HEAD_ZB, HEAD_ZB + PH_W)),
        "upper phone 138.3x67.1x7.1 (landscape)": (
            ["phone_up"], (PH_X0, PH_X1, -PH_H / 2, PH_H / 2, HEAD_ZB + PH_W + GAP, HEAD_ZT)),
    })
else:
    EXPECT.update({
        "frame spine 20x20, z248-340": (["head_spine"], (-10, 10, -10, 10, 248, 340)),
        "eye phone +Y 67.1x138.3x7.1": (
            ["phone_L"], (PH_X0, PH_X1, PH_Y - PH_W / 2, PH_Y + PH_W / 2, HEAD_ZB, HEAD_ZT)),
        "eye phone -Y 67.1x138.3x7.1": (
            ["phone_R"], (PH_X0, PH_X1, -PH_Y - PH_W / 2, -PH_Y + PH_W / 2, HEAD_ZB, HEAD_ZT)),
        "visor +Y (6 mm bar)": (
            ["visor_L"], (VIS_X0, VIS_X1, PH_Y - PH_W / 2 - 1.4, PH_Y + PH_W / 2 + 2.4, HEAD_ZT, HEAD_ZT + VIS_T)),
        "visor -Y (6 mm bar)": (
            ["visor_R"], (VIS_X0, VIS_X1, -PH_Y - PH_W / 2 - 2.4, -PH_Y + PH_W / 2 + 1.4, HEAD_ZT, HEAD_ZT + VIS_T)),
        "mouth plate %dx%d, z%d-%d" % (MOUTH_W, MOUTH_H, MOUTH_ZC - MOUTH_H / 2, MOUTH_ZC + MOUTH_H / 2): (
            ["mouth_pcb"], (MOUTH_X - 8, MOUTH_X, -MOUTH_W / 2, MOUTH_W / 2,
                            MOUTH_ZC - MOUTH_H / 2, MOUTH_ZC + MOUTH_H / 2)),
    })


if NO_VISORS or CAP:
    for _k in [k for k in EXPECT if k.startswith("visor")]:
        del EXPECT[_k]
if CAP:
    EXPECT["cap: half tube and brim"] = (
        ["cap_tube", "cap_end_L", "cap_end_R", "cap_brim"],
        (PH_X0 - CAP_CLR - CAP_WALL, PH_X1 + CAP_CLR + CAP_LIP_X + CAP_BRIM,
         -(PH_Y + PH_W / 2 + CAP_CLR + CAP_WALL), PH_Y + PH_W / 2 + CAP_CLR + CAP_WALL, 383.3, 397.25))


def bbox_mm(names):
    pts = []
    for n in names:
        o = PARTS[n]
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(p[i] for p in pts) / MM for i in range(3)]
    hi = [max(p[i] for p in pts) / MM for i in range(3)]
    return (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])


def check_geometry(tol=0.8):
    bpy.context.view_layer.update()
    ok = True
    print("\n=== Geometry check (mm) ===")
    for label, (names, exp) in EXPECT.items():
        got = bbox_mm(names)
        bad = [i for i in range(6) if abs(got[i] - exp[i]) > tol]
        ok &= not bad
        print("%-40s %s  got=%s" % (label, "OK  " if not bad else "FAIL", tuple(round(g, 1) for g in got)))
    # total height and ground clearance under the chassis
    allb = bbox_mm([n for n in PARTS if not n.endswith("_cut")])
    print("total height: %.1f mm (expected %.1f; design limit <= 400)" % (allb[5], VIS_ZTOP))
    ok &= abs(allb[5] - VIS_ZTOP) <= tol and allb[5] <= 400.0
    # eyes inside the visible area of their screen
    for tag, sy in (("L", 1), ("R", -1)):
        e = bbox_mm(["eye_" + tag])
        if LAYOUT == "H":                   # the eyes share the upper screen (104 mm wide, centered on the axis)
            good = (e[2] >= -SCR_H / 2 and e[3] <= SCR_H / 2 and
                    e[4] >= EYE_ZMIN and e[5] <= EYE_ZMAX)
        else:
            c = sy * PH_Y
            good = (e[2] >= c - SCR_W / 2 and e[3] <= c + SCR_W / 2 and
                    e[4] >= EYE_ZMIN and e[5] <= EYE_ZMAX)
        ok &= good
        print("eye %s inside the visible area of its screen: %s" % (tag, "OK" if good else "FAIL"))
    if LAYOUT == "H":
        ms = bbox_mm(["mouth_screen"])
        good = (ms[2] >= -SCR_H / 2 and ms[3] <= SCR_H / 2 and
                ms[4] >= Z_LOW_C - SCR_W / 2 and ms[5] <= Z_LOW_C + SCR_W / 2)
        ok &= good
        print("mouth inside the lower screen: %s" % ("OK" if good else "FAIL"))
        pl, pu = bbox_mm(["phone_low"]), bbox_mm(["phone_up"])
        gap = pu[4] - pl[5]
        good = abs(gap - GAP) <= tol
        ok &= good
        print("gap between phones: %.1f mm (expected %.0f): %s" % (gap, GAP, "OK" if good else "FAIL"))
        cu, cl = bbox_mm(["cam_up"]), bbox_mm(["cam_low"])
        yu, zu = 0.5 * (cu[2] + cu[3]), 0.5 * (cu[4] + cu[5])
        yl, zl = 0.5 * (cl[2] + cl[3]), 0.5 * (cl[4] + cl[5])
        good = yu > 0 > yl                  # lower phone rotated 180 degrees: cameras at opposite ends
        ok &= good
        print("cameras at opposite ends, baseline %.0f mm (E, diagonal %.0f in Y, %.0f in Z): %s" % (
            math.hypot(yu - yl, zu - zl), yu - yl, zu - zl, "OK" if good else "FAIL"))
    else:
        mo = bbox_mm(["mouth_off"])
        pc = bbox_mm(["mouth_pcb"])
        good = mo[2] >= pc[2] and mo[3] <= pc[3] and mo[4] >= pc[4] and mo[5] <= pc[5]
        ok &= good
        print("mouth LEDs inside the plate: %s" % ("OK" if good else "FAIL"))
        # design spacings: gap between phones, mouth height above the axis and 20 mm in front
        pl, pr = bbox_mm(["phone_L"]), bbox_mm(["phone_R"])
        gap = pl[2] - pr[3]
        good = abs(gap - GAP) <= tol
        ok &= good
        print("gap between phones: %.1f mm (expected %.0f): %s" % (gap, GAP, "OK" if good else "FAIL"))
        mz = 0.5 * (pc[4] + pc[5]) - AXIS_Z
        good = abs(mz - (MOUTH_ZC - AXIS_Z)) <= tol
        ok &= good
        print("mouth center above the axis: %.1f mm (expected %.0f): %s" % (mz, MOUTH_ZC - AXIS_Z, "OK" if good else "FAIL"))
        sc = bbox_mm(["screen_L"])
        ahead = pc[1] - sc[1]
        good = abs(ahead - 20.0) <= 0.5
        ok &= good
        print("mouth in front of the screens: %.1f mm (expected 20): %s" % (ahead, "OK" if good else "FAIL"))
        # Home buttons (center 9 mm from the lower edge, Ø11) behind the mouth
        hz = HEAD_ZB + 9.0
        good = (pc[4] <= hz - 5.5 and hz + 5.5 <= pc[5] and
                pc[3] >= PH_Y + 5.5 and pc[2] <= -(PH_Y + 5.5))
        ok &= good
        print("Home buttons behind the mouth: %s" % ("OK" if good else "FAIL"))
    # stability: drive axle ahead of the global CoM (x = 0) and caster wheel 110 mm behind
    tr = bbox_mm(["tire_R", "treads_R"])
    ax = 0.5 * (tr[0] + tr[1])
    good = abs(ax - AXLE_X) <= tol
    ok &= good
    print("drive axle at x = %.1f mm (global CoM at x = 0); load on the caster ~%.0f %% (E): %s" % (
        ax, 100.0 * AXLE_X / (AXLE_X + 110.0), "OK" if good else "FAIL"))
    # the wheels must not touch the bumper or the chassis
    good = tr[1] < 138.0 and (tr[2] > -173.5 and tr[3] < -142.5)
    ok &= good
    print("wheels clear of the bumper (x < 138) and of the chassis: %s" % ("OK" if good else "FAIL"))
    if CAP:                                 # the front lip must not cover the camera
        cam = bbox_mm(["cam_L"])
        good = cam[5] + 1.0 <= HEAD_ZT - CAP_LIP_H
        ok &= good
        print("cap lip clears the camera: %s" % ("OK" if good else "FAIL"))
    # edge sensors: angles
    for ang in (45, 135, 225, 315):
        o = PARTS["edge_sensor_%d" % ang]
        c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
        a = math.degrees(math.atan2(c.y, c.x)) % 360
        good = abs(a - ang) < 0.5
        ok &= good
        print("edge sensor %3d°: %s (measured %.1f°, r=%.0f mm)" % (ang, "OK  " if good else "FAIL", a, math.hypot(c.x, c.y) / MM))
    # grille in front, ventilation behind
    rv = bbox_mm(["rear_vent"])
    good = rv[1] < -100
    if GRILLE:
        sg = bbox_mm(["speaker_grille"])
        good = good and sg[0] > 100
    ok &= good
    print("%sventilation on -X: %s" % ("speaker grille on +X, " if GRILLE else "", "OK" if good else "FAIL"))
    # the bumper must be joined to the chassis by its mount
    mb = bbox_mm(["bumper_mount"])
    good = mb[0] < 125 and mb[1] >= 138
    ok &= good
    print("bumper mount connects chassis and block: %s" % ("OK" if good else "FAIL"))
    return ok


# ----------------------------------------------------------------------------
# Studio: curved backdrop, world, lights, camera
# ----------------------------------------------------------------------------
def build_backdrop(mat):
    """Cyclorama: floor at z=0 that curves up into a wall behind the robot (-X)."""
    R = 0.7
    prof = [(2.8, 0.0), (1.0, 0.0), (0.0, 0.0), (-0.9, 0.0)]
    for k in range(1, 17):
        a = math.pi / 2 * k / 16
        prof.append((-0.9 - R * math.sin(a), R - R * math.cos(a)))
    prof.append((-1.6, 3.2))
    hw = 3.5
    v = []
    for x, z in prof:
        v += [(x, hw, z), (x, -hw, z)]
    f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(prof) - 1)]
    me = bpy.data.meshes.new("backdrop")
    me.from_pydata(v, [], f)
    obj = finish("backdrop", me, mat, register=False)
    return obj


def build_world():
    w = bpy.data.worlds.new("Studio")
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = hexc(PAL["world"])
    bg.inputs["Strength"].default_value = 0.35
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bpy.context.scene.world = w


def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def add_area(name, loc, target, energy, size, size_y=None, color=(1, 1, 1)):
    li = bpy.data.lights.new(name, "AREA")
    li.energy = energy
    li.shape = "RECTANGLE" if size_y else "SQUARE"
    li.size = size
    if size_y:
        li.size_y = size_y
    li.color = color
    ob = link(bpy.data.objects.new(name, li))
    ob.location = loc
    aim(ob, target)
    try:
        ob.visible_camera = False
    except Exception:
        pass
    return ob


def polar(d, az_deg, el_deg, center=(0, 0, 0)):
    az, el = math.radians(az_deg), math.radians(el_deg)
    return Vector((center[0] + d * math.cos(el) * math.cos(az),
                   center[1] + d * math.cos(el) * math.sin(az),
                   center[2] + d * math.sin(el)))


def build_lights(target):
    # Key light: large and soft, from the right side of the robot (-Y) and from above
    add_area("Key", polar(1.9, -65, 45, target), target, 900, 1.2, 0.9, (1.0, 0.97, 0.93))
    # Fill: opposite side, low and dimmer
    add_area("Fill", polar(2.4, 30, 15, target), target, 260, 1.8, 1.2, (0.92, 0.96, 1.0))
    # Soft back light: lights the curved wall for a clean gradient
    add_area("Back", Vector((0.3, 0.8, 2.2)), (-1.5, 0.0, 1.0), 120, 2.2, 1.6)


def all_corners(names=None):
    pts = []
    for o in (PARTS.values() if names is None else [PARTS[n] for n in names]):
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    return pts


def frame_camera(cam, az=-40.0, el=26.0, lens=70.0, margin=0.07, names=None):
    """Three-quarter camera: in front (+X), to the right of the robot (-Y) and from above.
    Adjusts distance and centering so that the whole robot fits with a `margin` of clearance."""
    sc = bpy.context.scene
    cam.data.lens = lens
    cam.data.sensor_width = 36.0
    cam.data.clip_start, cam.data.clip_end = 0.05, 30.0
    corners = all_corners(names)
    if names is None:
        target = Vector((0.0, 0.0, 0.19))
    else:                                   # close-up: center of the group of parts
        target = sum(corners, Vector()) / len(corners)
    aspect = sc.render.resolution_y / sc.render.resolution_x
    W = lambda d: 2 * d * math.tan(math.atan(18.0 / lens))

    def place(d):
        cam.location = polar(d, az, el, target)
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()

    def proj():
        return [world_to_camera_view(sc, cam, p) for p in corners]

    def fits(d):
        place(d)
        return all(margin <= q.x <= 1 - margin and margin <= q.y <= 1 - margin and q.z > 0
                   for q in proj())

    d = 1.5
    for _ in range(5):
        lo, hi = 0.4, 8.0
        for _ in range(30):
            d = 0.5 * (lo + hi)
            if fits(d):
                hi = d
            else:
                lo = d
        d = hi
        place(d)
        qs = proj()
        cx = 0.5 * (min(q.x for q in qs) + max(q.x for q in qs))
        cy = 0.5 * (min(q.y for q in qs) + max(q.y for q in qs))
        right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
        up = cam.matrix_world.to_3x3() @ Vector((0, 1, 0))
        target = target + right * (cx - 0.5) * W(d) + up * (cy - 0.5) * W(d) * aspect
    place(d)
    qs = proj()
    print("camera: loc=(%.2f, %.2f, %.2f) m, d=%.2f m, lens %.0f mm; framing x[%.2f..%.2f] y[%.2f..%.2f]" % (
        cam.location.x, cam.location.y, cam.location.z, d, lens,
        min(q.x for q in qs), max(q.x for q in qs), min(q.y for q in qs), max(q.y for q in qs)))
    return target, d


# ----------------------------------------------------------------------------
# Render
# ----------------------------------------------------------------------------
def setup_device(scene):
    scene.cycles.device = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
            except Exception:
                continue
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                scene.cycles.device = "GPU"
                print("Cycles device: %s (%s)" % (kind, ", ".join(d.name for d in gpus)))
                return
    except Exception as e:
        print("GPU not available, using CPU:", e)
    print("Cycles device: CPU")


def setup_render(scene):
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.use_adaptive_sampling = True
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    for attr, val in (("max_bounces", 8), ("diffuse_bounces", 3), ("glossy_bounces", 4),
                      ("transmission_bounces", 8), ("transparent_max_bounces", 8),
                      ("sample_clamp_indirect", 10.0), ("caustics_reflective", False),
                      ("caustics_refractive", False)):
        try:
            setattr(cy, attr, val)
        except Exception:
            pass
    setup_device(scene)
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    vs = scene.view_settings
    for t in ("AgX", "Filmic", "Standard"):
        try:
            vs.view_transform = t
            break
        except Exception:
            continue
    try:
        vs.look = "None"
    except Exception:
        pass


def remove_png_file_stamp(path):
    """Remove Blender's source-path text metadata; preserve every image/color chunk."""
    with open(path, "rb") as stream:
        raw = stream.read()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Expected a PNG render")
    kept = [raw[:8]]
    cursor = 8
    while cursor < len(raw):
        length = int.from_bytes(raw[cursor:cursor + 4], "big")
        end = cursor + length + 12
        if end > len(raw):
            raise ValueError("Truncated PNG render")
        kind = raw[cursor + 4:cursor + 8]
        payload = raw[cursor + 8:cursor + 8 + length]
        if not (kind == b"tEXt" and payload.split(b"\0", 1)[0] == b"File"):
            kept.append(raw[cursor:end])
        cursor = end
    sanitized = b"".join(kept)
    if sanitized != raw:
        with open(path, "wb") as stream:
            stream.write(sanitized)


def render_to(path, w, h, samples):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = path
    print("\n>>> render %dx%d, %d samples -> %s" % (w, h, samples, path))
    bpy.ops.render.render(write_still=True)
    remove_png_file_stamp(path)


def measure(path):
    """Median luminance (display value 0-1) and burnt fraction of the PNG."""
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[:, :, :3]
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    med, burn = float(np.median(lum)), float((lum > 0.985).mean())
    bpy.data.images.remove(img)
    return med, burn


def auto_exposure(w=480, h=320, spp=32):
    """Quick passes that adjust the exposure until a display median of ~0.70."""
    sc = bpy.context.scene
    for it in range(3):
        render_to(PREVIEW_PNG, w, h, spp)
        med, burn = measure(PREVIEW_PNG)
        ev = math.log2((0.70 / max(med, 1e-3)) ** 2.2)
        print("preview: display median=%.3f, burnt pixels=%.2f%%, correction=%+.2f EV" % (med, 100 * burn, ev))
        if abs(ev) < 0.12:
            break
        sc.view_settings.exposure += max(-3.0, min(3.0, ev))
    print("final exposure: %+.2f EV" % sc.view_settings.exposure)


def contact_sheet(paths, out, cols=4):
    """Sheet with all the expressions in a grid (first one at the top left)."""
    import numpy as np
    imgs = []
    for p in paths:
        im = bpy.data.images.load(p, check_existing=False)
        im.colorspace_settings.name = "Non-Color"
        w, h = im.size
        a = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        imgs.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)
    h, w = imgs[0].shape[:2]
    rows = (len(imgs) + cols - 1) // cols
    sheet = np.ones((rows * h, cols * w, 4), dtype=np.float32)
    sheet[..., :3] = 0.85
    for k, a in enumerate(imgs):
        r, c = divmod(k, cols)
        y0 = (rows - 1 - r) * h                 # Blender rows run from bottom to top
        sheet[y0:y0 + h, c * w:(c + 1) * w] = a
    oi = bpy.data.images.new("expressions_sheet", cols * w, rows * h, alpha=False)
    oi.colorspace_settings.name = "Non-Color"
    oi.pixels.foreach_set(sheet.ravel())
    oi.filepath_raw = out
    oi.file_format = "PNG"
    oi.save()
    bpy.data.images.remove(oi)


def render_expressions(cam, M, calibrate):
    """Close-up of the head with each expression: robot_face_<name>.png + contact sheet."""
    sc = bpy.context.scene
    quick = "--preview-only" in ARGS
    w, h, spp = (600, 400, 24) if quick else (1200, 800, 96)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    frame_camera(cam, az=-28.0, el=10.0, lens=85.0, margin=0.06, names=HEAD_NAMES)
    if calibrate:
        set_expression(M, EXPR_MAIN)
        auto_exposure()
    paths = []
    for name in EXPRESSIONS:
        set_expression(M, name)
        path = os.path.join(HERE, "robot_face%s_%s.png" % (SUFFIX, name))
        render_to(path, w, h, spp)
        paths.append(path)
    try:
        out = os.path.join(HERE, "robot_expressions%s.png" % SUFFIX)
        contact_sheet(paths, out)
        print("\nExpressions sheet:", out)
    except Exception as e:
        print("Could not create the contact sheet:", e)


def main():
    if EXPR_MAIN not in EXPRESSIONS:
        print("ERROR: unknown expression %r. Options: %s" % (EXPR_MAIN, ", ".join(EXPRESSIONS)))
        sys.exit(2)
    only = "--only-expressions" in ARGS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.render.resolution_x, sc.render.resolution_y = 2400, 1600

    M = build_materials()
    build_robot(M)
    build_backdrop(M["floor"])
    if not check_geometry():
        print("\nERROR: the geometry does not match the design measurements. Final render cancelled.")
        sys.exit(2)
    if PAN_DEG:
        pose_head()                         # after the geometry check, which assumes the head facing front
    build_world()
    setup_render(sc)

    cam = link(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")))
    sc.camera = cam
    target, dist = frame_camera(cam)
    assert cam.location.x > 0 and cam.location.y < 0 and cam.location.z > 0.2, "camera outside the front-right quadrant"
    build_lights(target)

    if "--save-blend" in ARGS:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "robot%s.blend" % SUFFIX))

    if not only:
        if "--skip-preview" not in ARGS:
            auto_exposure()
        if "--preview-only" not in ARGS:
            render_to(FINAL_PNG, 2400, 1600, 128)
            print("\nListo:", FINAL_PNG)
    if only or "--expressions" in ARGS:
        render_expressions(cam, M, calibrate=only and "--skip-preview" not in ARGS)


main()
