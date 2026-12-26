"""Modern Japanese apartment: sunoko bed, ink on washi, cast concrete furniture.

Run:  blender -b -P apartment.py            (final, 2400x2000)
      blender -b -P apartment.py -- --preview
      blender -b -P apartment.py -- --top      (plan view, oriented like the floor plan)
      blender -b -P apartment.py -- --views    (eye-level interiors, including a face-on bedroom joinery view)
      blender -b -P apartment.py -- --pov      (standing views throughout, --eye-height=1.75 above each finished floor)
      add --living-office to --pov, --top or the isometric for the two-seat dining / living-room desk option
      add --wardrobe-office instead for a desk in the bedroom built-in; --off-duty parks the chair and lowers the screen
      use --fitted-office for the legless walnut top, wall-arm monitor and folded-clothes shelves in the same niche
      use --compact-desk for a 100 × 60 cm fitted worktop with the window corner left clear
      use --l-return for a 120 × 80 cm desk returning along the left wall at 90 degrees to the wardrobe
      use --window-wardrobe to add a hanging cabinet opposite the fitted desk; --wardrobe-open shows its doors open
      use --peninsula=4 or --peninsula=6 to replace the round dining table with an integrated kitchen peninsula and tall vitrine
      blender -b -P apartment.py -- --peninsula=4 --walk   (walkthrough at the eye height of a 187 cm person -> walk/ frames -> walkthrough.mp4;
                                                without --peninsula it walks the earlier round-table layout)
      add --night to any of these: blue hour, warm lamps + LEDs on
      add --bed=140 for a narrower platform instead of the 160; --only=bedroom renders a subset
Design stills go to renders/bed-opposite-wall/; the standing tour goes to renders/standing-pov/.
Coords in metres from the floor plan: X = north (plan right), Y = west (plan up,
windows), Z = up. Far walls (west facade + north wall) are full height, the rest
are cut at C so the furniture reads, Sims-style.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Euler, Vector
from mathutils.geometry import tessellate_polygon

PREVIEW = "--preview" in sys.argv
TOP = "--top" in sys.argv
WALK = "--walk" in sys.argv
LIVING_OFFICE = "--living-office" in sys.argv
WINDOW_WARDROBE = "--window-wardrobe" in sys.argv
COMPACT_DESK = "--compact-desk" in sys.argv
L_RETURN = "--l-return" in sys.argv
if sum((COMPACT_DESK, WINDOW_WARDROBE, L_RETURN)) > 1:
    raise ValueError("Choose one of --compact-desk, --window-wardrobe or --l-return")
WARDROBE_OPEN = "--wardrobe-open" in sys.argv
if WARDROBE_OPEN and not WINDOW_WARDROBE:
    raise ValueError("--wardrobe-open belongs to the window-wardrobe option")
FITTED_OFFICE = "--fitted-office" in sys.argv or WINDOW_WARDROBE or COMPACT_DESK or L_RETURN
WARDROBE_OFFICE = "--wardrobe-office" in sys.argv or FITTED_OFFICE
OFF_DUTY = "--off-duty" in sys.argv
OFFICE_STUDY = LIVING_OFFICE or WARDROBE_OFFICE
if LIVING_OFFICE and WARDROBE_OFFICE:
    raise ValueError("Choose one office layout")
if OFF_DUTY and not WARDROBE_OFFICE:
    raise ValueError("--off-duty is the closing detail of the wardrobe office")
if OFFICE_STUDY and WALK:
    raise ValueError("The alternative office layouts use still cameras, not the window-desk walkthrough")
OPT = dict(a[2:].split("=", 1) for a in sys.argv if a.startswith("--") and "=" in a)
PENINSULA = int(OPT.get("peninsula", 0))
if PENINSULA not in (0, 4, 6):
    raise ValueError("--peninsula must be 4 or 6 (seat count)")
if PENINSULA and LIVING_OFFICE:
    raise ValueError("--peninsula occupies the wall between the fridge and sofa; omit --living-office")
WALL_DESK = bool(PENINSULA) and not OFFICE_STUDY  # current window-end office: wall-hung desk, two screens on arms, Soji chair
LEGLESS = FITTED_OFFICE or WALL_DESK
POV = "--pov" in sys.argv or ((OFFICE_STUDY or PENINSULA) and "--views" in sys.argv)
if POV and (TOP or WALK):
    raise ValueError("Use --pov on its own or with --night, not with --top or --walk")
POV = POV or bool(WALK and PENINSULA)  # this walkthrough shares the standing stills' finishes, grading and eye height
VIEWS = "--views" in sys.argv or WALK or POV  # full-height walls + ceiling
NIGHT = "--night" in sys.argv
BED = int(OPT.get("bed", 160))
if BED not in (140, 160):
    raise ValueError("--bed must be 140 or 160 (mattress width in cm)")
SUF = (f"_bed{BED}" if BED != 160 else "") + ("_open" if WARDROBE_OPEN else "") + ("_off_duty" if OFF_DUTY else "") + ("_night" if NIGHT else "")
if POV:
    eye_height = float(OPT.get("eye-height", 1.75))             # 1.75 m = eyes of a 187 cm person, about 12 cm below the crown
    if not 0.65 <= eye_height <= 2.20:
        raise ValueError("--eye-height is the measured lens/eye height in metres (0.65–2.20)")
    if eye_height != 1.75:
        SUF += f"_eye{eye_height:g}m"
OUT = os.path.dirname(os.path.abspath(__file__))
layout_dir = "fitted-office" if FITTED_OFFICE else "wardrobe-office" if WARDROBE_OFFICE else "living-office" if LIVING_OFFICE else "standing-pov" if POV else "bed-opposite-wall"
if WINDOW_WARDROBE:
    layout_dir = "window-wardrobe"
elif COMPACT_DESK:
    layout_dir = "compact-desk"
elif L_RETURN:
    layout_dir = "l-return"
if PENINSULA:
    layout_dir = f"peninsula-{PENINSULA}"
REN = os.path.join(OUT, "renders", layout_dir)
os.makedirs(REN, exist_ok=True)
H = 2.85  # from the sales listings; the photos agree (2.7 read too low)
C = H if VIEWS else 0.9  # cutaway height; eye-level views keep walls whole
rnd = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
PARENT = None


# ---------- helpers ----------
def obj(me, mat, loc, rot=(0, 0, 0), bevel=0.0, smooth=False):
    o = bpy.data.objects.new(mat.name, me)
    scene.collection.objects.link(o)
    o.location, o.rotation_euler, o.parent = loc, rot, PARENT
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    if bevel:
        m = o.modifiers.new("bevel", "BEVEL")
        m.width, m.segments = bevel, 3
    return o


def B(x0, x1, y0, y1, z0, z1, mat, bevel=0.0, smooth=False, rot=(0, 0, 0)):
    sx, sy, sz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    me = bpy.data.meshes.new("box")
    me.from_pydata([(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    return obj(me, mat, (x0 + sx, y0 + sy, z0 + sz), rot, bevel, smooth)


def CYL(x, y, z0, z1, r, mat, r2=None, seg=40):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=z1 - z0)
    me = bpy.data.meshes.new("cyl")
    bm.to_mesh(me)
    bm.free()
    o = obj(me, mat, (x, y, (z0 + z1) / 2))
    for p in me.polygons:
        p.use_smooth = abs(p.normal.z) < 0.5
    return o


def SPH(x, y, z, r, mat, sz=1.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r)
    me = bpy.data.meshes.new("sph")
    bm.to_mesh(me)
    bm.free()
    o = obj(me, mat, (x, y, z), smooth=True)
    o.scale.z = sz
    return o


def group(x, y, rz=0.0):
    """Following parts use local coords around (x, y), rotated by rz. Nestable."""
    global PARENT
    e = bpy.data.objects.new("group", None)
    scene.collection.objects.link(e)
    e.location, e.rotation_euler.z, e.parent = (x, y, 0), rz, PARENT
    PARENT = e


def ungroup():
    global PARENT
    PARENT = PARENT.parent


def M(name, col, rough=0.6, ins=None, noise=None):
    """Principled material; noise = (colour2, mapping scale, bump strength)."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in (ins or {}).items():
        b.inputs[k].default_value = v
    if noise:
        col2, scale, bump = noise
        tc, mp, nz, cr = (N.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping",
                                             "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
        mp.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 8
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        L.new(mp.outputs["Vector"], nz.inputs["Vector"])
        L.new(nz.outputs["Fac"], cr.inputs["Fac"])
        e0, e1 = cr.color_ramp.elements
        e0.position, e1.position, e0.color, e1.color = 0.3, 0.7, (*col, 1), (*col2, 1)
        L.new(cr.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = N.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            L.new(nz.outputs["Fac"], bp.inputs["Height"])
            L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def flutes(m, axis, period, depth):
    """Vertical reeding via a wave-texture bump (fluted glass, fluted oak)."""
    N, L = m.node_tree.nodes, m.node_tree.links
    tc, wv, bp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexWave"), N.new("ShaderNodeBump")
    wv.wave_type, wv.bands_direction = "BANDS", axis
    wv.inputs["Scale"].default_value = 0.314 / period
    bp.inputs["Distance"].default_value = depth
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    L.new(wv.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], N["Principled BSDF"].inputs["Normal"])
    return m


caps = []  # section caps on cut built-ins (hidden in --top, where they read as walls)


def Bc(x0, x1, y0, y1, z0, z1, mat, bevel=0.0):
    """Tall built-in part: clipped at the cutaway height, dark section cap where cut."""
    if z0 >= C:
        return
    if z1 > C:
        z1 = C
        caps.append(B(x0, x1, y0, y1, C, C + 0.004, dark))
    return B(x0, x1, y0, y1, z0, z1, mat, bevel)


def light(loc, kind, watts, k, radius=0.0, aim=None, cone=60):
    """Night lamp: POINT/SPOT at loc (spots aimed at aim), blackbody colour at k kelvin, unseen by the camera."""
    ld = bpy.data.lights.new(kind.lower(), kind)
    ld.energy, ld.use_temperature, ld.temperature, ld.shadow_soft_size = watts, True, k, radius
    if kind == "SPOT":
        ld.spot_size, ld.spot_blend = math.radians(cone), 0.7
    o = bpy.data.objects.new(ld.name, ld)
    scene.collection.objects.link(o)
    o.location, o.parent, o.visible_camera = loc, PARENT, False
    if aim:
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if kind == "SPOT" and VIEWS and loc[2] > H - 0.1:
        CYL(loc[0], loc[1], H - 0.003, H, 0.03, glow)              # recessed downlight's lens in the ceiling
    return o


def kelvin(m, k, strength):
    """Emission from a blackbody at k kelvin (night)."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bb, b = N.new("ShaderNodeBlackbody"), N["Principled BSDF"]
    bb.inputs["Temperature"].default_value = k
    L.new(bb.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    return m


# ---------- materials ----------
plaster = M("chalk_plaster", (0.85, 0.83, 0.78), 0.92, noise=((0.88, 0.86, 0.81), (4, 4, 4), 0))
concrete = M("concrete", (0.50, 0.49, 0.47), 0.85, noise=((0.66, 0.65, 0.62), (1, 1, 1), 0.06))
oak = M("oiled_oak", (0.48, 0.34, 0.21), 0.58, noise=((0.66, 0.51, 0.33), (40, 1.5, 1.5), 0))
smoked = M("smoked_wood", (0.13, 0.083, 0.051), 0.6, noise=((0.23, 0.15, 0.092), (35, 1.5, 1.5), 0))
cast = M("cast_ash_concrete", (0.22, 0.23, 0.22), 0.85, noise=((0.37, 0.36, 0.33), (10, 10, 10), 0.015))
washi = M("washi", (0.79, 0.75, 0.65), 0.98, noise=((0.91, 0.88, 0.79), (80, 60, 32), 0))
indigo = M("washed_indigo", (0.055, 0.10, 0.13), 0.95, {"Sheen Weight": 0.2})
rush = flutes(M("woven_rush", (0.44, 0.39, 0.25), 0.97, noise=((0.58, 0.53, 0.36), (2, 65, 2), 0)),
              "Y", 0.004, 0.0007)
linen = M("linen_oat", (0.78, 0.73, 0.64), 1.0, {"Sheen Weight": 0.4})
linen_w = M("linen_white", (0.93, 0.91, 0.86), 1.0, {"Sheen Weight": 0.4})
sheer = M("sheer_linen", (0.92, 0.89, 0.82), 0.9, {"Alpha": 0.55, "Sheen Weight": 0.3})
clay = M("clay", (0.60, 0.37, 0.25), 1.0)
sage = M("sage", (0.50, 0.55, 0.44), 1.0)
leo8 = M("boucle_leo8", (0.212, 0.262, 0.235), 1.0, {"Sheen Weight": 0.5},  # swatch avg sRGB 127,140,133
        noise=((0.29, 0.35, 0.32), (40, 40, 40), 0.25))
black = M("black_metal", (0.025, 0.025, 0.025), 0.35, {"Metallic": 0.5})
alu = M("aluminium", (0.78, 0.78, 0.80), 0.3, {"Metallic": 1.0})
screen = M("screen", (0.01, 0.012, 0.02), 0.5, {"Emission Strength": 1.2, "Specular IOR Level": 0.1})
N, L = screen.node_tree.nodes, screen.node_tree.links
tc, sep, comb, brk = (N.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
                                         "ShaderNodeCombineXYZ", "ShaderNodeTexBrick"))
L.new(tc.outputs["Object"], sep.inputs[0])
L.new(sep.outputs["Y"], comb.inputs["X"])
L.new(sep.outputs["Z"], comb.inputs["Y"])
L.new(comb.outputs[0], brk.inputs["Vector"])
for k, v in {"Scale": 1, "Brick Width": 0.05, "Row Height": 0.018, "Mortar Size": 0.011,
             "Color1": (0.4, 0.6, 1, 1), "Color2": (1, 0.65, 0.35, 1), "Mortar": (0.02, 0.025, 0.04, 1)}.items():
    brk.inputs[k].default_value = v  # ponytail: brick texture = fake code lines
L.new(brk.outputs["Color"], N["Principled BSDF"].inputs["Emission Color"])
glass = M("glass", (0.9, 0.95, 1.0), 0.02, {"Alpha": 0.08})
if POV:  # Thin glazing: reflect at grazing angles without turning the view through a sunlit pane milky.
    N, L = glass.node_tree.nodes, glass.node_tree.links
    clear, fres, mix = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeFresnel"), N.new("ShaderNodeMixShader")
    polished = N["Principled BSDF"]
    polished.inputs["Alpha"].default_value = polished.inputs["Metallic"].default_value = 1
    fres.inputs["IOR"].default_value = 1.46
    L.new(fres.outputs[0], mix.inputs[0])
    L.new(clear.outputs[0], mix.inputs[1])
    L.new(polished.outputs[0], mix.inputs[2])
    back = N.new("ShaderNodeMixShader")
    L.new(N.new("ShaderNodeNewGeometry").outputs["Backfacing"], back.inputs[0])
    L.new(mix.outputs[0], back.inputs[1])
    L.new(clear.outputs[0], back.inputs[2])
    L.new(back.outputs[0], N["Material Output"].inputs["Surface"])
paper = M("paper_lantern", (0.90, 0.86, 0.76), 0.9, {"Emission Color": (1.0, 0.78, 0.5, 1), "Emission Strength": 0.55})
leaf = M("leaf", (0.12, 0.25, 0.09), 0.6, noise=((0.22, 0.36, 0.14), (3, 3, 3), 0))
olive = M("olive_leaf", (0.34, 0.40, 0.28), 0.8, noise=((0.48, 0.52, 0.40), (4, 4, 4), 0))
bark = M("bark", (0.22, 0.17, 0.12), 0.9)
terracotta = M("terracotta", (0.60, 0.35, 0.23), 0.8)
ceramic = M("ceramic", (0.92, 0.91, 0.88), 0.15)
felt = M("felt", (0.10, 0.10, 0.10), 1.0)
fabric = M("chair_fabric", (0.28, 0.28, 0.29), 0.9)
micro = M("microcement", (0.70, 0.68, 0.64), 0.6, noise=((0.80, 0.78, 0.74), (1, 1, 1), 0))
tile = M("terrace_tile", (0.68, 0.68, 0.66), 0.7)
dark = M("dark", (0.035, 0.035, 0.035), 0.8)
white = M("white_appliance", (0.9, 0.9, 0.9), 0.3)
ground = M("ground", (0.80, 0.79, 0.76), 1.0)
cord = M("paper_cord", (0.78, 0.66, 0.46), 1.0)
books = [M(f"book{i}", c, 0.8) for i, c in enumerate(
    [(0.75, 0.70, 0.60), (0.30, 0.33, 0.30), (0.55, 0.35, 0.25), (0.85, 0.83, 0.78)])]
denim = M("denim", (0.16, 0.2, 0.3), 0.9)
tv_black = M("tv_black", (0.02, 0.02, 0.022), 0.45)
tv_screen = M("tv_screen", (0.004, 0.004, 0.005), 0.03, {"Specular IOR Level": 0.6})
led = M("led_strip", (1, 1, 1), 0.5, {"Emission Color": (1.0, 0.78, 0.5, 1), "Emission Strength": 12.0})
mirror = M("mirror", (0.9, 0.9, 0.9), 0.02, {"Metallic": 1.0})
walnut = M("walnut_veneer", (0.20, 0.085, 0.035), 0.45, noise=((0.12, 0.045, 0.018), (40, 1.5, 1.5), 0))
graphite = M("graphite", (0.03, 0.032, 0.035), 0.45)
aireweave = M("mirra_seat", (0.045, 0.047, 0.05), 0.9)
triflex = M("triflex", (0.03, 0.032, 0.035), 0.4)  # perforated polymer back: brick-texture holes on UVs -> alpha
N, L = triflex.node_tree.nodes, triflex.node_tree.links
tc, brk = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexBrick")
brk.inputs["Scale"].default_value, brk.inputs["Mortar Size"].default_value = 24, 0.12
L.new(tc.outputs["UV"], brk.inputs["Vector"])
L.new(brk.outputs["Fac"], N["Principled BSDF"].inputs["Alpha"])

# oak floor: planks along Y (as in the photos) with per-plank tone + grain
floor = M("oak_floor", (0.66, 0.46, 0.27), 0.42)
N, L = floor.node_tree.nodes, floor.node_tree.links
tc, mp, gm = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N.new("ShaderNodeMapping")
mp.inputs["Rotation"].default_value = (0, 0, math.pi / 2)
gm.inputs["Scale"].default_value = (60, 1.5, 1)
nz, br = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexBrick")
L.new(tc.outputs["Object"], mp.inputs["Vector"])
L.new(tc.outputs["Object"], gm.inputs["Vector"])
L.new(gm.outputs["Vector"], nz.inputs["Vector"])
L.new(mp.outputs["Vector"], br.inputs["Vector"])
br.offset = 0.37
for k, v in {"Scale": 1, "Brick Width": 1.6, "Row Height": 0.19, "Mortar Size": 0.0015,
             "Mortar": (0.3, 0.2, 0.12, 1)}.items():
    br.inputs[k].default_value = v
for sock, (a, c) in zip(("Color1", "Color2"), (((0.72, 0.52, 0.32), (0.60, 0.41, 0.24)),
                                               ((0.66, 0.47, 0.28), (0.56, 0.38, 0.22)))):
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*a, 1), (*c, 1)
    L.new(nz.outputs["Fac"], r.inputs["Fac"])
    L.new(r.outputs["Color"], br.inputs[sock])
L.new(br.outputs["Color"], N["Principled BSDF"].inputs["Base Color"])
glow = kelvin(M("warm_led", (1, 1, 1), 0.5), 2700, 6.0)
if NIGHT:  # every lamp a warm blackbody: 1800-2000 K bulbs in the paper lamps, 2400-2700 K LEDs, 3000 K art spots
    N, L = paper.node_tree.nodes, paper.node_tree.links           # washi lit from inside by its bulb: translucent
    b, tr, mx = N["Principled BSDF"], N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeMixShader")
    b.inputs["Emission Strength"].default_value = 0
    tr.inputs["Color"].default_value, mx.inputs["Fac"].default_value = (1.0, 0.58, 0.28, 1), 0.5
    L.new(b.outputs["BSDF"], mx.inputs[1])
    L.new(tr.outputs["BSDF"], mx.inputs[2])
    L.new(mx.outputs["Shader"], N["Material Output"].inputs["Surface"])
    kelvin(led, 2400, 5.0)
    bias = kelvin(M("bias_led", (1, 1, 1), 0.5), 2700, 16.0)
    screen.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.6


# ---------- reusable pieces ----------
def wall_print(title, filename, center, width, rz=0):
    """Frameless matte print; preserve the image aspect and build the mount behind the painted face."""
    ink = M(title + " | ink on washi", (0.8, 0.77, 0.68), 0.96)
    tex = ink.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(OUT, "art", filename))
    tex.image.pack()
    tex.image.filepath = "//art/" + filename
    ink.node_tree.links.new(tex.outputs["Color"], ink.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    w, h = width / 2, width / 2 * tex.image.size[1] / tex.image.size[0]
    sheet = bpy.data.meshes.new("Painted face")
    sheet.from_pydata([(0, -w, -h), (0, w, -h), (0, w, h), (0, -w, h)], [], [(0, 1, 2, 3)])
    uv = sheet.uv_layers.new()
    for loop, co in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = co
    picture = obj(sheet, ink, center, rot=(0, 0, rz))
    picture.name = title + " | frameless print"
    sheet.materials.append(washi)
    mount = picture.modifiers.new("Edge-to-edge mount", "SOLIDIFY")
    mount.thickness, mount.material_offset, mount.material_offset_rim = 0.010, 1, 1
    return picture


def plant(x, y, h, spread, zmin, pot_r=0.2, pot=concrete, leaves=leaf, trunk=False, n=9):
    pot_h = pot_r * 1.7
    CYL(x, y, 0, pot_h, pot_r, pot, r2=pot_r * 0.8)
    if trunk:
        CYL(x, y, pot_h, h - spread * 0.5, 0.025, bark, seg=10)
    for _ in range(n * 2):
        a, r = rnd.uniform(0, 6.283), spread * rnd.uniform(0.1, 0.95)
        SPH(x + r * math.cos(a), y + r * math.sin(a), rnd.uniform(zmin, h),
            spread * rnd.uniform(0.22, 0.38), leaves, 0.7)


def lantern(x, y, z, r, cord_to=None, sz=1.0, watts=0, k=2000):
    obs = [SPH(x, y, z, r, paper, sz)]
    obs[0].modifiers.new("smooth", "SUBSURF")                  # round silhouette when it glows
    if NIGHT and watts:  # bulb inside; the paper casts no shadow, so the bulb lights the room through it
        obs[0].visible_shadow = False
        obs.append(light((x, y, z), "POINT", watts, k, r * 0.5))
    if cord_to:
        obs.append(CYL(x, y, z + r * sz, cord_to, 0.004, black, seg=6))
    return obs


def radiator(x0, n, north=False, z0=0.15, h=2.0):
    """Vertical aluminium column radiator (80 mm columns) on the west wall, or the north wall (x0 runs along Y)."""
    for i in range(n):
        a, b = x0 + i * 0.08 + 0.006, x0 + i * 0.08 + 0.074
        B(*((7.34, 7.42, a, b) if north else (a, b, 7.69, 7.77)), z0, z0 + h, white, 0.01)
    e = x0 + n * 0.08 - 0.04                                     # valve tail into the floor, corner end
    CYL(*((7.38, e) if north else (e, 7.73)), 0, z0, 0.011, alu, seg=8)


def window(x0, x1, z0, z1, f, y=7.93, open_slider=False):
    m = (x0 + x1) / 2
    for a in ((x0, x0 + f, z0, z1), (x1 - f, x1, z0, z1), (x0, x1, z0, z0 + f),
              (x0, x1, z1 - f, z1), (m - f / 2, m + f / 2, z0, z1)):
        B(a[0], a[1], y - 0.04, y + 0.04, a[2], a[3], black)
    if open_slider:  # Moving sash is parked in front of the fixed right pane; the left opening is usable.
        B(m, x1, y - 0.003, y + 0.003, z0 + f, z1 - f, glass)
        B(m - 0.055, x1 - 0.055, y - 0.058, y - 0.052, z0 + f, z1 - f, glass)
        for x in (m - 0.085, x1 - 0.105):
            B(x, x + 0.05, y - 0.085, y - 0.038, z0 + f, z1 - f, black, 0.002)
        B(m - 0.075, m - 0.055, y - 0.115, y - 0.08, 0.96, 1.16, graphite, 0.006)
    else:
        B(x0, x1, y - 0.003, y + 0.003, z0, z1, glass)


def curtain(x0, x1, y, folds, amp=0.045):
    """Sheer wave-fold curtain along X at depth y, floor to the ceiling track."""
    bm, n = bmesh.new(), folds * 8
    vs = [[bm.verts.new((x0 + (x1 - x0) * i / n, y + amp * math.sin(2 * math.pi * i / 8), z)) for z in (0.01, H - 0.02)]
          for i in range(n + 1)]
    for i in range(n):
        bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]))
    me = bpy.data.meshes.new("curtain")
    bm.to_mesh(me)
    bm.free()
    obj(me, sheer, (0, 0, 0), smooth=True)


def vessel(x, y, z, profile, mat):
    """Revolve the section from the outside foot, over the lip and back to the inside floor."""
    n = 48
    ring = [(math.cos(i * math.tau / n), math.sin(i * math.tau / n)) for i in range(n)]
    verts = [(r * a, r * b, h) for r, h in profile for a, b in ring]
    faces = [(j+i, j+(i+1)%n, j+n+(i+1)%n, j+n+i) for j in range(0, len(verts)-n, n) for i in range(n)]
    me = bpy.data.meshes.new("stoneware")
    me.from_pydata(verts, [], [tuple(reversed(range(n))), *faces, tuple(range(len(verts)-n, len(verts)))])
    return obj(me, mat, (x, y, z), smooth=True)


def dining_chair(x, y, rz):  # oak underframe, oat upholstery; faces local +X
    group(x, y, rz)
    for lx, half, h in ((-0.16, 0.155, 0.69), (0.18, 0.18, 0.43)):
        for ly in (-half, half):
            B(lx - 0.016, lx + 0.016, ly - 0.016, ly + 0.016, 0, h, oak, 0.003)
    B(-0.215, 0.215, -0.212, 0.212, 0.423, 0.483, linen, 0.03, True)
    verts, faces = [], []
    for i in range(25):                                        # tapered curve wraps around the seat instead of adding arms
        t = i / 12 - 1
        a = math.radians(74) * t
        for r, h in ((0.192, 0.62), (0.247, 0.62), (0.247, 0.77), (0.192, 0.77)):
            verts.append((-r * math.cos(a), r * math.sin(a), h - (0.055 if h == 0.62 else 0.12) * t*t))
        if i:
            for j in range(4):
                k, e = 4*(i-1), (j+1)%4
                faces.append((k+j, k+e, k+4+e, k+4+j))
    me = bpy.data.meshes.new("Wrap back")
    me.from_pydata(verts, [], [(3,2,1,0), *faces, tuple(range(len(verts)-4, len(verts)))])
    obj(me, linen, (0, 0, 0), bevel=0.012, smooth=True)
    ungroup()


def counter_stool(x, y, rz, wood, z0=0.002):  # counter-height stool (64 cm seat) with curved wood back rail; faces local +X
    group(x, y, rz)
    stool = PARENT
    stool.name = "Counter stool"
    for lx, half, h in ((-0.165, 0.165, 0.812), (0.165, 0.175, 0.580)):
        for ly in (-half, half):
            B(lx - 0.014, lx + 0.014, ly - 0.014, ly + 0.014, z0, h, wood, 0.004)
    for a in ((0.154, 0.176, -0.175, 0.175), (-0.176, -0.154, -0.165, 0.165),
              (-0.165, 0.165, -0.180, -0.160), (-0.165, 0.165, 0.160, 0.180)):
        B(*a, 0.205, 0.228, wood, 0.003)                        # perimeter footrest stretchers
    B(-0.175, 0.175, -0.185, 0.185, 0.555, 0.585, wood, 0.004)  # under-seat apron
    B(-0.195, 0.195, -0.210, 0.210, 0.585, 0.640, linen, 0.025, True)
    for name, mat, deg, r0, r1, z0, z1, drop0, drop1, bev in (
        ("Stool back cushion", linen, 70, 0.182, 0.226, 0.745, 0.892, 0.045, 0.095, 0.010),
        ("Stool wood rail", wood, 76, 0.226, 0.246, 0.805, 0.840, 0.055, 0.060, 0.004),
    ):
        verts, faces = [], []
        for i in range(25):
            t = i / 12 - 1
            a = math.radians(deg) * t
            for r, h, d in ((r0, z0, drop0), (r1, z0, drop0), (r1, z1, drop1), (r0, z1, drop1)):
                verts.append((-r * math.cos(a), r * math.sin(a), h - d * t * t))
            if i:
                for j in range(4):
                    k, e = 4 * (i - 1), (j + 1) % 4
                    faces.append((k + j, k + e, k + 4 + e, k + 4 + j))
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], [(3, 2, 1, 0), *faces, tuple(range(len(verts) - 4, len(verts)))])
        obj(me, mat, (0, 0, 0), bevel=bev, smooth=True)
    ungroup()
    return stool


def lounge_chair(x, y, rz):  # slab-sided oak lounge chair; faces local +X
    group(x, y, rz)
    for s in (-1, 1):
        B(-0.36, 0.36, s * 0.34 - 0.03, s * 0.34 + 0.03, 0, 0.55, oak, 0.01)
    B(-0.33, 0.33, -0.31, 0.31, 0.12, 0.2, oak, 0.005)
    B(-0.28, 0.33, -0.31, 0.31, 0.2, 0.36, linen_w, 0.04, True)
    B(-0.36, -0.2, -0.31, 0.31, 0.25, 0.8, linen_w, 0.05, True, (0, -0.2, 0))
    B(-0.05, 0.25, -0.15, 0.15, 0.36, 0.42, clay, 0.02, True)
    ungroup()


def mirra2(x, y, rz):  # Herman Miller Mirra 2, graphite, TriFlex back; faces local +X
    group(x, y, rz)
    for k in range(5):                                             # 5-star base on casters
        t = k * 2 * math.pi / 5 + math.pi
        cx, cy = 0.16 * math.cos(t), 0.16 * math.sin(t)
        B(cx - 0.16, cx + 0.16, cy - 0.022, cy + 0.022, 0.06, 0.095, graphite, 0.01, rot=(0, 0, t))
        SPH(0.31 * math.cos(t), 0.31 * math.sin(t), 0.03, 0.03, graphite)
    CYL(0, 0, 0.05, 0.11, 0.05, graphite)
    CYL(0, 0, 0.11, 0.37, 0.022, graphite, seg=16)                 # gas cylinder
    B(-0.13, 0.12, -0.12, 0.12, 0.36, 0.43, graphite, 0.02)        # tilt mechanism
    B(-0.2, 0.25, -0.245, 0.245, 0.43, 0.49, aireweave, 0.03, True)   # seat with FlexFront edge
    B(-0.33, -0.1, -0.03, 0.03, 0.37, 0.42, graphite, 0.012)       # spine: back under the seat...
    B(-0.36, -0.31, -0.035, 0.035, 0.4, 0.8, graphite, 0.015, rot=(0, -0.22, 0))   # ...and up behind the back
    for s in (-1, 1):                                              # height-adjustable T-arms
        B(-0.05, 0.03, s * 0.25 - 0.02, s * 0.25 + 0.02, 0.4, 0.45, graphite)
        B(-0.04, 0.0, s * 0.27 - 0.018, s * 0.27 + 0.018, 0.42, 0.66, graphite, 0.01)
        B(-0.14, 0.12, s * 0.275 - 0.045, s * 0.275 + 0.045, 0.66, 0.69, graphite, 0.015, True)
    bm, nu, nv, g, uvs = bmesh.new(), 16, 12, {}, {}               # curved TriFlex back, solid rim
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = i / nu * 2 - 1, j / nv
            hw = 0.205 + 0.03 * v + 0.012 * math.sin(math.pi * v)  # butterfly outline, wider at the shoulders
            bx = -0.27 - 0.12 * v + 0.05 * u * u + 0.022 * math.sin(math.pi * min(v / 0.6, 1))   # recline, wrap, lumbar
            g[i, j] = bm.verts.new((bx, hw * u, 0.56 + 0.46 * v))
            uvs[g[i, j]] = (u * 0.25, v * 0.46)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
            f.material_index = int(i in (0, nu - 1) or j in (0, nv - 1))
    uvl = bm.loops.layers.uv.new()
    for f in bm.faces:
        for lp in f.loops:
            lp[uvl].uv = uvs[lp.vert]
    me = bpy.data.meshes.new("triflex")
    bm.to_mesh(me)
    bm.free()
    obj(me, triflex, (0, 0, 0), smooth=True).modifiers.new("solid", "SOLIDIFY").thickness = 0.012
    me.materials.append(graphite)
    chair = PARENT
    ungroup()
    return chair


def rounded(x, y, rings, mat):
    """Closed soft-cornered body lofted through rounded rectangles (z, half-x, half-y, corner radius), bottom to top."""
    verts = []
    for z, hx, hy, rad in rings:
        for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(9):
                a = (i + j / 8) * math.pi / 2
                verts.append((sx * (hx - rad) + rad * math.cos(a), sy * (hy - rad) + rad * math.sin(a), z))
    faces = [(k + j, k + (j + 1) % 36, k + 36 + (j + 1) % 36, k + 36 + j) for k in range(0, len(verts) - 36, 36) for j in range(36)]
    me = bpy.data.meshes.new("rounded")
    me.from_pydata(verts, [], [tuple(reversed(range(36))), *faces, tuple(range(len(verts) - 36, len(verts)))])
    o = obj(me, mat, (x, y, 0), smooth=True)
    me.set_sharp_from_angle(angle=math.radians(50))
    return o


def strut(a, b, s0, s1, mat, across=None, bevel=0.005):
    """Tapered bar from a to b; s0 and s1 are its (across, thick) sections. across defaults to the horizontal normal."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = Vector(across) if across else d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d)
    me = bpy.data.meshes.new("strut")
    me.from_pydata([p + side * w * i / 2 + up * h * j / 2 for p, (w, h) in ((a, s0), (b, s1)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                   [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    return obj(me, mat, (0, 0, 0), bevel=bevel, smooth=True)


def soji(x, y, rz):
    """Haworth Soji as sold by emu.rs: navy mesh, white frame, dotted black/white seat, aluminium base; faces local +X.
    Maker's envelope: 65-73 wide, 68.6 deep, 99-112 high, seat 42-53 cm."""
    shell = M("Soji | white frame", (0.80, 0.81, 0.81), 0.42)
    pad = M("Soji | arm pad", (0.56, 0.60, 0.62), 0.55)
    mesh = M("Soji | navy mesh", (0.012, 0.026, 0.062), 0.85, {"Alpha": 0.90, "Specular IOR Level": 0.0})  # ponytail: weave is sub-pixel, so plain alpha
    seat = M("Soji | dotted seat fabric", (0.3, 0.3, 0.3), 0.95, {"Sheen Weight": 0.3})
    N, L = seat.node_tree.nodes, seat.node_tree.links
    tc, dots = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexChecker")
    dots.inputs["Scale"].default_value = 210
    dots.inputs["Color1"].default_value, dots.inputs["Color2"].default_value = (0.46, 0.46, 0.45, 1), (0.055, 0.058, 0.065, 1)
    L.new(tc.outputs["Object"], dots.inputs["Vector"])
    L.new(dots.outputs["Color"], N["Principled BSDF"].inputs["Base Color"])

    group(x, y, rz)
    chair = PARENT
    chair.name = "Soji"
    CYL(0, 0, 0.092, 0.152, 0.042, alu, r2=0.031)
    CYL(0, 0, 0.065, 0.21, 0.024, black, seg=24)
    CYL(0, 0, 0.21, 0.39, 0.014, alu, seg=24)
    for k in range(5):
        t = k * math.tau / 5 + math.pi
        c, w = math.cos(t), math.sin(t)
        strut((0.025 * c, 0.025 * w, 0.126), (0.318 * c, 0.318 * w, 0.080), (0.054, 0.044), (0.030, 0.024), alu)
        yaw = t + 0.5 + 1.3 * k                                    # casters never settle in the same direction
        CYL(0.31 * c, 0.31 * w, 0.045, 0.075, 0.008, graphite, seg=12)
        for off in (-0.013, 0.013):
            wx, wy = 0.31 * c - off * math.sin(yaw), 0.31 * w + off * math.cos(yaw)
            for r, half, mat in ((0.029, 0.0075, graphite), (0.020, 0.0085, pad)):
                CYL(wx, wy, 0.031 - half, 0.031 + half, r, mat, seg=28).rotation_euler = (math.pi / 2, 0, yaw)
    B(-0.13, 0.13, -0.105, 0.105, 0.372, 0.424, graphite, 0.018)       # synchro mechanism and its two paddles
    B(0.035, 0.062, 0.09, 0.262, 0.386, 0.400, black, 0.005)
    B(-0.055, -0.030, -0.255, -0.09, 0.386, 0.400, black, 0.005)
    rounded(0.045, 0, ((0.415, 0.205, 0.205, 0.11), (0.424, 0.232, 0.236, 0.12), (0.444, 0.247, 0.251, 0.125), (0.466, 0.247, 0.251, 0.125),
                    (0.485, 0.228, 0.232, 0.12), (0.494, 0.180, 0.185, 0.10), (0.491, 0.08, 0.08, 0.05)), seat).name = "Soji | seat"

    def lean(y, z):  # recline, lumbar bulge, flared top edge and side wrap
        v = (z - 0.46) / 0.58
        return -0.262 - 0.10 * v * v + 0.036 * math.exp(-((v - 0.32) / 0.22) ** 2) - 0.018 * max(0, v) ** 8 + 0.9 * y * y

    def half(z):  # narrower at the shoulders, rounded in at the seat
        return 0.188 + 0.113 * (1.04 - z) if z > 0.58 else 0.240 - 1.5 * (0.58 - z) ** 2

    def edge(z, z0, z1, inset, r):
        d = max(0, r - (z - z0), r - (z1 - z))
        return half(z) - inset - r + math.sqrt(max(0, r * r - d * d))

    def loop(z0, z1, inset, r, n=32):
        rows = [(z0 + z1) / 2 - (z1 - z0) / 2 * math.cos(math.pi * i / n) for i in range(n + 1)]
        ring = [(edge(z, z0, z1, inset, r), z) for z in rows]
        ring += [(-w, z) for w, z in reversed(ring)]
        out = []
        for (ya, za), (yb, zb) in zip(ring, ring[1:] + ring[:1]):      # short segments, so the outline follows the curve
            k = max(1, round(math.hypot(yb - ya, zb - za) / 0.02))
            out += [(ya + (yb - ya) * i / k, za + (zb - za) * i / k) for i in range(k)]
        return out

    def curved(verts, faces, thick, mat, bevel=0.0):
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in verts]
        for f in faces:
            bm.faces.new([vs[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(mat.name)
        bm.to_mesh(me)
        bm.free()
        o = obj(me, mat, (0, 0, 0), smooth=True)
        if thick:
            solid = o.modifiers.new("solid", "SOLIDIFY")
            solid.thickness, solid.offset = thick, 0
        if bevel:
            b = o.modifiers.new("bevel", "BEVEL")
            b.width, b.segments, b.limit_method, b.angle_limit = bevel, 3, "ANGLE", math.radians(50)
        return o

    def plate(loops, dx, thick, mat, bevel):
        tris = tessellate_polygon([[Vector((w, z, 0)) for w, z in l] for l in loops])
        return curved([(lean(w, z) + dx, w, z) for l in loops for w, z in l], tris, thick, mat, bevel)

    plate((loop(0.445, 1.04, 0, 0.06), loop(0.738, 1.012, 0.028, 0.04), loop(0.500, 0.694, 0.034, 0.075)), -0.012, 0.019, shell, 0.005).name = "Soji | back frame"
    for k in range(4):                                             # nested loops of the lumbar pad behind the mesh
        plate((loop(0.640 + 0.015 * k, 0.796 - 0.015 * k, 0.095 + 0.024 * k, 0.034 - 0.006 * k),
               loop(0.648 + 0.015 * k, 0.788 - 0.015 * k, 0.106 + 0.024 * k, 0.028 - 0.006 * k)), 0.020, 0.004, shell, 0)
    B(-0.262, -0.222, -0.022, 0.022, 0.682, 0.742, shell, 0.006)       # its slide on the crossbar, and the height paddle
    B(-0.290, -0.268, -0.070, 0.070, 0.664, 0.672, shell, 0.003)
    rows = [0.7475 - 0.2925 * math.cos(math.pi * i / 30) for i in range(31)]
    grid = [(lean(edge(z, 0.455, 1.04, 0.004, 0.055), z) - 0.006 * (1 - u * u), u * edge(z, 0.455, 1.04, 0.004, 0.055), z)
            for z in rows for u in (i / 5 - 1 for i in range(11))]     # taut between the side rails, not wrapped round the frame
    quads = [(k, k + 1, k + 12, k + 11) for i in range(30) for k in range(11 * i, 11 * i + 10)]
    curved(grid, quads, 0, mesh).name = "Soji | mesh"
    neck = ((-0.272, 0.480, 0.196), (-0.264, 0.452, 0.176), (-0.236, 0.428, 0.138), (-0.188, 0.412, 0.098), (-0.120, 0.402, 0.074), (-0.06, 0.400, 0.062))
    curved([(px + 0.9 * (u * w) ** 2, u * w, z) for px, z, w in neck for u in (i / 5 - 1 for i in range(11))],
           [(k, k + 1, k + 12, k + 11) for i in range(5) for k in range(11 * i, 11 * i + 10)], 0.020, shell, 0.005).name = "Soji | neck"

    for m in (-1, 1):                                              # arms root in the neck, clear the seat, then rise
        strut((-0.185, m * 0.085, 0.404), (-0.095, m * 0.292, 0.404), (0.070, 0.034), (0.074, 0.036), shell, bevel=0.010)
        strut((-0.095, m * 0.292, 0.392), (-0.062, m * 0.301, 0.582), (0.078, 0.036), (0.050, 0.032), shell, across=(1, 0, 0), bevel=0.010)
        strut((-0.063, m * 0.301, 0.570), (-0.050, m * 0.301, 0.660), (0.036, 0.020), (0.040, 0.020), shell, across=(1, 0, 0))
        rounded(-0.030, m * 0.300, ((0.652, 0.085, 0.030, 0.028), (0.660, 0.120, 0.045, 0.040), (0.673, 0.126, 0.048, 0.043),
                                 (0.681, 0.118, 0.041, 0.037), (0.684, 0.085, 0.018, 0.016)), pad).name = "Soji | arm pad"
    ungroup()
    return chair


def code_screen(name, h, panes, seed, mirrored=False):
    """Lit screen with an anonymous code editor drawn into a small picture: 2 mm per texel, a text row every four texels."""
    rng, w = random.Random(seed), panes[-1][1]
    px = [0.012, 0.015, 0.023, 1.0] * (w * h)
    tints = [(0.42, 0.46, 0.52)] * 3 + [(0.14, 0.32, 0.62), (0.52, 0.27, 0.11), (0.17, 0.40, 0.24), (0.36, 0.21, 0.50)]

    def bar(x0, x1, y0, y1, tint):
        for ty in range(y0, y1):
            for tx in range(x0, x1):
                k = 4 * (ty * w + (w - 1 - tx if mirrored else tx))
                px[k:k + 3] = tint

    for x0, x1 in panes:
        bar(x1 - 1, x1, 0, h, (0.045, 0.052, 0.07))
        bar(x0, x1 - 1, h - 9, h, (0.026, 0.031, 0.045))         # tab strip
        for y in range(5, h - 14, 4):
            tx, end = x0 + 6 + 5 * rng.choice((0, 1, 1, 2, 2, 3)), x0 + rng.uniform(0.35, 0.92) * (x1 - x0)
            for _ in range(rng.choice((0, 2, 3, 4, 6, 8, 10))):
                n = rng.randint(2, 9)
                if tx + n > end:
                    break
                bar(tx, tx + n, y, y + 2, rng.choice(tints))
                tx += n + 1
    face = M(name, (0.01, 0.012, 0.02), 0.5, {"Emission Strength": 0.6 if NIGHT else 1.2, "Specular IOR Level": 0.1})
    N, L = face.node_tree.nodes, face.node_tree.links
    tc, axes, uv, tex = (N.new("ShaderNode" + t) for t in ("TexCoord", "SeparateXYZ", "CombineXYZ", "TexImage"))
    tex.image = bpy.data.images.new(name, w, h)
    tex.image.pixels = px
    tex.image.pack()
    L.new(tc.outputs["Generated"], axes.inputs[0])
    L.new(axes.outputs["Y"], uv.inputs["X"])
    L.new(axes.outputs["Z"], uv.inputs["Y"])
    L.new(uv.outputs[0], tex.inputs["Vector"])
    L.new(tex.outputs["Color"], N["Principled BSDF"].inputs["Emission Color"])
    return face


def ultrawide(x, y, rz, on_stand=True, face=None):  # ASUS PG34WCDN, 81.3 x 37.3 cm, R1800; faces local -X
    group(x, y, rz)
    for w, z0, z1, dx, mat in ((0.8128, 0.865, 1.238, 0.0, graphite), (0.797, 0.887, 1.23, -0.001, face or screen)):
        bm, n, vs = bmesh.new(), 24, []
        for i in range(n + 1):                                     # arc on R 1.8 m: the ends come 4.6 cm toward you
            a = (i / n - 0.5) * w / 1.8
            vs.append([bm.verts.new((1.8 * math.cos(a) - 1.8 + dx, 1.8 * math.sin(a), z)) for z in (z0, z1)])
        for i in range(n):
            bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1]))
        me = bpy.data.meshes.new("ultrawide")
        bm.to_mesh(me)
        bm.free()
        o = obj(me, mat, (0, 0, 0), smooth=True)
        if mat is graphite:                                        # 9 mm panel, grown backwards (normals face +X)
            sm = o.modifiers.new("solid", "SOLIDIFY")
            sm.thickness, sm.offset = 0.009, 1
    B(0.0, 0.05 if on_stand else 0.062, -0.2, 0.2, 0.92, 1.17, graphite, 0.02)
    if on_stand:
        B(0.045, 0.095, -0.035, 0.035, 0.765, 1.07, graphite, 0.01)
        B(0.03, 0.11, -0.045, 0.045, 0.75, 0.785, graphite, 0.01)
        for ex, ey in ((-0.12, 0.27), (-0.12, -0.27), (0.15, 0.0)):
            dx, L = ex - 0.07, math.hypot(ex - 0.07, ey)
            B(0.07 + dx / 2 - L / 2, 0.07 + dx / 2 + L / 2, ey / 2 - 0.012, ey / 2 + 0.012, 0.75, 0.768, graphite, 0.005,
              rot=(0, 0, math.atan2(ey, dx)))
    ungroup()


def upright_monitor(x, y, rz):  # 27-inch 16:9 panel turned to portrait, 36.3 x 61.1 cm; faces local +X
    group(x, y, rz)
    B(-0.012, 0, -0.1815, 0.1815, 0.8445, 1.4555, graphite, 0.003).name = "Upright display | 27 inch"
    B(-0.0005, 0.0006, -0.1745, 0.1745, 0.8515, 1.4485, code_screen("Upright display | code", 298, ((0, 174),), 5))
    B(-0.040, -0.010, -0.11, 0.11, 1.03, 1.27, graphite, 0.012)
    ungroup()


def macbook_and_mini(x, y):
    """Closed 14-inch MacBook Pro (31.3 x 22.1 x 1.55 cm) and Mac mini (12.7 x 12.7 x 5 cm), side by side along Y; fronts face +X."""
    shell = M("Anodised aluminium", (0.76, 0.77, 0.78), 0.42, {"Metallic": 0.55})
    for dx in (-0.09, 0.09):
        for dy in (-0.135, 0.135):
            CYL(x + dx, y - 0.0885 + dy, 0.75, 0.7525, 0.008, dark, seg=20)
    hx, hy, r = 0.1106, 0.1563, 0.012
    rounded(x, y - 0.0885, ((0.752, hx - 0.007, hy - 0.007, 0.008), (0.755, hx, hy, r), (0.7608, hx, hy, r)), shell).name = "MacBook Pro | base"
    rounded(x, y - 0.0885, ((0.7605, hx - 0.0012, hy - 0.0012, r), (0.7617, hx - 0.0012, hy - 0.0012, r)), dark)      # shadow gap under the lid
    rounded(x, y - 0.0885, ((0.7615, hx, hy, r), (0.7645, hx, hy, r), (0.7655, hx - 0.001, hy - 0.001, r)), shell).name = "MacBook Pro | lid"
    my = y + 0.1563 + 0.025
    rounded(x, my, ((0.750, 0.048, 0.048, 0.022), (0.7545, 0.048, 0.048, 0.022)), dark)
    rounded(x, my, ((0.7545, 0.058, 0.058, 0.026), (0.758, 0.0635, 0.0635, 0.030), (0.798, 0.0635, 0.0635, 0.030), (0.800, 0.0615, 0.0615, 0.028)), shell).name = "Mac mini"
    for dy in (-0.022, -0.008):                                    # two front USB-C ports
        B(x + 0.0630, x + 0.0638, my + dy - 0.0042, my + dy + 0.0042, 0.7760, 0.7786, dark, 0.0004)


def monitor_arm(setback=0.0, head=None, yaw=0.0):
    """Local X points out of the cabinet. Fold the two fixed-length links back on the shallower desk.
    A head position swaps them for one straight link, with the VESA plate at its height and swivelled by yaw."""
    group(0, 0)
    PARENT.name = "Wall arm | fixed to backing through oak"
    backing = B(-0.090, -0.025, -0.01, 0.30, 0.95, 1.42, oak)
    backing.name = "Concealed wall backing | verify substrate"
    backing.hide_render = (L_RETURN or WALL_DESK) and not VIEWS
    B(-0.027, 0.018, 0.085, 0.195, 1.00, 1.37, graphite, 0.003)
    B(0.016, 0.043, 0.08, 0.20, 0.99, 1.38, graphite, 0.007)
    B(0.042, 0.055, 0.121, 0.159, 1.012, 1.358, black, 0.003)
    B(0.050, 0.097, 0.099, 0.181, 1.027, 1.128, graphite, 0.008)
    elbow = (0.0511, 0.3569, 1.08) if setback else (0.178, 0.342, 1.08)
    joints = [Vector(v) for v in ((0.09, 0.14, 1.08), *((head,) if head else (elbow, (0.188-setback, 0.60, 1.15))))]
    for a, b in zip(joints, joints[1:]):
        v, mid = b-a, (a+b)/2
        link = B(mid.x-v.length/2, mid.x+v.length/2, mid.y-0.018, mid.y+0.018, mid.z-0.020, mid.z+0.020, graphite, 0.008)
        link.rotation_euler = v.to_track_quat("X", "Z").to_euler()
    for p in joints:
        CYL(p.x, p.y, p.z-0.030, p.z+0.030, 0.027, black)
        CYL(p.x, p.y, p.z+0.030, p.z+0.033, 0.015, alu)
    group(joints[-1].x, joints[-1].y, yaw)
    PARENT.location.z = joints[-1].z - 1.15
    B(-0.004, 0.016, -0.024, 0.024, 1.124, 1.176, graphite, 0.004)
    B(0.014, 0.025, -0.062, 0.062, 1.088, 1.212, graphite, 0.003).name = "VESA plate | 100 x 100"
    for y in (-0.05, 0.05):
        for z in (1.10, 1.20):
            CYL(0.013, y, z-0.0025, z+0.0025, 0.0045, black, seg=12).rotation_euler.y = math.pi/2
    ungroup()
    ungroup()


def shirt_shelves(opening):
    """Three columns behind the existing blind. The two shelves sit below the original overhead cupboards."""
    bottom, middle, front, depth = 1.61, 1.84, 4.48, 0.36
    B(0.02, 0.02+opening, front-depth-0.012, front-depth, bottom, 2.10, niche_oak, 0.001)
    for z in (bottom, middle):
        B(0.02, 0.02+opening, front-depth-0.012, front, z, z+0.020, oak, 0.003).name = "Shirt shelf | oak"
    div = 0.018
    width = (opening-2*div)/3
    for k in range(3):
        x0 = 0.02+k*(width+div)
        if k:
            for z0, z1 in ((bottom+0.020, middle), (middle+0.020, 2.10)):
                B(x0-div, x0, front-depth, front, z0, z1, oak, 0.002)
        cx, cy = x0+width/2, front-0.169
        pal = ((linen_w, linen, linen_w), (indigo, denim, fabric), (sage, linen, sage))[k]
        for j in range((5, 4, 5)[k]):
            top = bottom+0.020+j*0.026
            dx = (0, 0.003, -0.003)[j%3]
            mat = pal[j%3]
            tee = B(cx-0.142+dx, cx+0.142+dx, cy-0.145, cy+0.142, top, top+0.026, mat, 0.009)
            tee.name = "Folded tee | jersey"
            B(cx-0.121+dx, cx+0.121+dx, cy+0.139, cy+0.144, top+0.007, top+0.010, mat, 0.001)
        # A low-sided lift-out box has four actual sides, a floor and a front loop within reach.
        z, half = middle+0.020, min(0.174, (width-0.032)/2)
        for a in ((cx-half, cx+half, cy-0.150, cy+0.150, z, z+0.008),
                  (cx-half, cx-half+0.008, cy-0.15, cy+0.15, z+0.008, z+0.160),
                  (cx+half-0.008, cx+half, cy-0.15, cy+0.15, z+0.008, z+0.160),
                  (cx-half+0.008, cx+half-0.008, cy-0.15, cy-0.142, z+0.008, z+0.160),
                  (cx-half+0.008, cx+half-0.008, cy+0.142, cy+0.150, z+0.008, z+0.147)):
            B(*a, linen, 0.003)
        B(cx-0.014, cx+0.014, cy+0.150, cy+0.158, z+0.093, z+0.146, smoked, 0.003)


def window_wardrobe():
    group(0.025, 7.19)
    cabinet = PARENT
    cabinet.name = "Window wardrobe | 60 x 60"
    chalk = M("Wardrobe | warm chalk lacquer", (0.74, 0.72, 0.66), 0.70)
    B(0.012, 0.588, 0.058, 0.589, 0.002, 0.076, smoked, 0.002)
    for a, b in ((0, 0.018), (0.582, 0.60)):
        Bc(a, b, 0.021, 0.60, 0.076, H, chalk, 0.002)
    Bc(0.018, 0.582, 0.584, 0.60, 0.076, H, oak)
    for z in (0.076, 0.302, 2.10, 2.48, H-0.020):
        Bc(0.018, 0.582, 0.022, 0.584, z, z+0.020, oak, 0.002)
    B(0.073, 0.361, 0.072, 0.427, 0.096, 0.240, linen, 0.008)
    B(0.184, 0.249, 0.068, 0.073, 0.184, 0.204, smoked, 0.003)
    if VIEWS:
        for j, mat in enumerate((linen_w, linen, sage)):
            B(0.069+j%2*0.008, 0.526, 0.065+j%2*0.008, 0.473, 2.120+j*0.050, 2.170+j*0.050, mat, 0.016)

    group(0.006, 0.020, -math.pi/2 if WARDROBE_OPEN else 0)
    hinge = PARENT
    hinge.name = "Window wardrobe | wall-side hinges"
    Bc(0, 0.590, -0.020, -0.010, 2.104, H-0.016, chalk, 0.002)
    Bc(0, 0.590, -0.010, -0.001, 2.104, H-0.016, oak, 0.001)
    Bc(0, 0.590, -0.010, -0.001, 0.080, 2.097, oak, 0.001)
    # A finger notch reveals the oak edge; no projecting knob to foul the side wall at 90 degrees.
    for z0, z1, edge in ((0.080, 0.94, 0.590), (0.94, 1.10, 0.565), (1.10, 2.097, 0.590)):
        Bc(0, edge, -0.020, -0.010, z0, z1, chalk, 0.001)
    if VIEWS:
        for z in (0.24, 0.94, 1.93, 2.23, 2.69):
            B(0, 0.041, -0.001, 0.002, z-0.025, z+0.025, graphite, 0.002)
            CYL(0.002, 0.002, z-0.027, z+0.027, 0.004, graphite, seg=12)
    ungroup()

    if VIEWS:
        bar = CYL(0.30, 0.307, 1.84-0.282, 1.84+0.282, 0.012, graphite)
        bar.rotation_euler.y, bar.name = math.pi/2, "Window wardrobe | 56.4 cm rail"
    for i, (hem, mat) in enumerate(((0.54, linen), (0.74, indigo), (0.90, linen_w), (0.62, sage),
                                    (0.84, denim), (0.99, linen_w), (0.52, fabric))):
        x = 0.072 + i*0.076
        if VIEWS:
            hook = bpy.data.curves.new("Hanger hook", "CURVE")
            hook.dimensions, hook.bevel_depth, hook.bevel_resolution = "3D", 0.002, 2
            coords = ((x, 0.307, 1.767), (x, 0.307, 1.802), (x, 0.327, 1.830),
                      (x, 0.319, 1.851), (x, 0.302, 1.854), (x, 0.292, 1.842))
            line = hook.splines.new("BEZIER")
            line.bezier_points.add(len(coords)-1)
            for p, co in zip(line.bezier_points, coords):
                p.co = co
                p.handle_left_type = p.handle_right_type = "AUTO"
            h = bpy.data.objects.new("Hanger", hook)
            scene.collection.objects.link(h)
            h.parent = cabinet
            hook.materials.append(alu)
        if hem >= C:
            continue
        profile = [(hem, 0.031, 0.208), (1.35, 0.022, 0.190), (1.57, 0.031, 0.224),
                   (1.69, 0.030, 0.195), (1.772, 0.017, 0.045)]
        if not VIEWS:
            t = (C-hem)/(1.35-hem)
            profile = [profile[0], (C, 0.031-t*0.009, 0.208-t*0.018)]
        n = 24
        angles = [j*math.tau/n for j in range(n)]
        verts = [(x+rx*math.cos(a)*(1+0.13*math.cos(6*a+i)), 0.307+ry*math.sin(a),
                  z + (0.012*math.sin(3*a+i) if z == hem else 0)) for z, rx, ry in profile for a in angles]
        faces = [tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))]
        faces.extend((k+j, k+(j+1)%n, k+n+(j+1)%n, k+n+j) for k in range(0,len(verts)-n,n) for j in range(n))
        if VIEWS:
            for side in (-1, 1):
                base = len(verts)
                for z, dx, dy, rx, ry in ((1.12+0.024*(i%3), 0.018, 0.219, 0.019, 0.028),
                                          (1.34, 0.015, 0.218, 0.025, 0.041),
                                          (1.57, 0.002, 0.199, 0.032, 0.05),
                                          (1.70, 0.0, 0.154, 0.026, 0.041)):
                    verts.extend((x+dx+rx*math.cos(a), 0.307+side*dy+ry*math.sin(a), z+0.009*math.sin(a)) for a in angles)
                faces.extend((k+j, k+(j+1)%n, k+n+(j+1)%n, k+n+j) for k in range(base, len(verts)-n, n) for j in range(n))
                faces.extend((tuple(reversed(range(base,base+n))), tuple(range(len(verts)-n,len(verts)))))
        me = bpy.data.meshes.new("Hanging garment")
        me.from_pydata(verts, [], faces)
        obj(me, mat, (0, 0, 0), smooth=True)
    if VIEWS and WARDROBE_OPEN:
        B(0.04, 0.56, 0.048, 0.062, 2.097, 2.10, glow, 0.002)
        light((0.30, 0.065, 2.075), "SPOT", 8, 3200, 0.065, aim=(0.30, 0.32, 0.98), cone=90)
    ungroup()
    return cabinet, hinge


# ---------- shell ----------
poly = [(0, 1.27), (1.84, 1.27), (1.84, 0), (7.44, 0), (7.44, 7.8), (0, 7.8)]
me = bpy.data.meshes.new("floor")
me.from_pydata([(x, y, 0.002) for x, y in poly], [], [list(range(len(poly)))])
obj(me, floor, (0, 0, 0))
if not POV:
    B(-40, 40, -40, 40, -0.32, -0.3, ground)  # presentation plinth, not an actual view outside the windows
for a in ((-0.3, 7.74, 0.9, 8.15), (1.84, 7.74, -0.3, 0.9)):
    B(*a, -0.3, 0, concrete)

walls = [
    # west facade - full height, bedroom window + terrace slider
    (-0.3, 0.83, 7.8, 8.15, 0, H), (0.83, 2.57, 7.8, 8.15, 0, 0.37), (0.83, 2.57, 7.8, 8.15, 2.48, H),
    (2.57, 4.03, 7.8, 8.15, 0, H), (4.03, 6.82, 7.8, 8.15, 2.55, H), (6.82, 7.44, 7.8, 8.15, 0, H),
    # cut walls
    (-0.3, 0, 0.9, 7.8, 0, C),                                   # south facade
    (3.1, 3.2, -0.3, 0, 0, C), (4.2, 7.44, -0.3, 0, 0, C),       # east facade + entrance door
    (1.84, 3.1, -0.3, 0.9, 0, C), (-0.3, 1.84, 0.9, 1.27, 0, C),
    (3.3, 3.45, 3.85, 7.8, 0, C),                                # bedroom | living
    (0, 2.35, 3.85, 4.0, 0, C), (3.2, 3.3, 3.85, 4.0, 0, C),     # bedroom door
    (1.69, 1.84, 1.27, 3.05, 0, C),                              # bathroom door above
    (1.84, 3.1, 2.8, 2.95, 0, C), (2.95, 3.1, 0.85, 1.0, 0, C), (2.95, 3.1, 2.6, 2.95, 0, C),
]
for w in walls:
    B(*w, plaster)
    if w[5] == C < H:
        B(*w[:4], C, C + 0.004, dark)  # section poche
B(7.44, 7.74, -0.3, 8.15, 0, H, plaster)
if VIEWS:
    B(-0.3, 7.74, -0.3, 8.15, H, H + 0.25, plaster)  # ceiling + closed front door, eye-level views only
    B(3.2, 4.2, -0.3, -0.25, 2.1, H, plaster)
    B(3.2, 4.2, -0.25, -0.2, 0, 2.1, dark)
if POV:  # assumed 2.10 m door heads give the first-person views a familiar scale cue
    for jamb in ((2.35, 3.20, 3.85, 4.0), (1.69, 1.84, 3.05, 3.85), (2.95, 3.10, 1.0, 2.60)):
        B(*jamb, 2.10, H, plaster)
        B(*jamb, 2.082, 2.10, oak)
    B(3.30, 3.335, -0.20, -0.188, 0.96, 1.09, black, 0.004)
    B(3.306, 3.328, -0.188, -0.138, 1.015, 1.033, black, 0.004)
    B(3.313, 3.427, -0.146, -0.128, 1.015, 1.033, black, 0.004)

window(0.83, 2.57, 0.37, 2.48, 0.06)   # sill/head heights read off the bedroom photo
window(4.03, 6.82, 0.0, 2.55, 0.08, open_slider=POV)    # slider head read off the living-room photo
if WARDROBE_OFFICE and VIEWS:  # adjustable shade for the west window
    B(0.84, 2.56, 7.804, 7.868, 2.408, 2.475, plaster, 0.008)
    hem = 0.40 if NIGHT else 1.24
    B(0.852, 2.548, 7.830, 7.832, hem, 2.42, sheer)
    B(0.85, 2.55, 7.825, 7.837, hem-0.017, hem, linen, 0.003)
radiator(2.66, 7)               # bedroom: pier between the partition and the window (developer plan)
radiator(7.14, 7, north=True)   # living: concrete north wall, in the window corner (developer plan)

# terrace 3.8 x 1.4
B(3.62, 7.74, 8.15, 9.5, -0.3, -0.02, tile)
B(3.62, 7.74, 9.44, 9.46, -0.02, 1.05, glass)
B(7.72, 7.74, 8.15, 9.44, -0.02, 1.05, glass)
B(3.62, 7.74, 9.42, 9.5, -0.02, 0.05, black)
B(5.9, 7.6, 9.05, 9.38, -0.02, 0.42, concrete, 0.01)
lounge_chair(4.6, 8.8, -0.4)
if not POV:
    for i in range(8):
        SPH(6.0 + i * 0.2, 9.2, 0.62, 0.17, olive, 1.5)
    plant(6.35, 8.6, 1.5, 0.32, 0.9, pot_r=0.22, leaves=olive, trunk=True, n=22)
else:
    for bounds in ((3.62, 7.74, 9.433, 9.467), (7.713, 7.747, 8.15, 9.44)):
        B(*bounds, 1.047, 1.065, alu, 0.006)
    for x in (4.22, 4.82, 5.42, 6.02, 6.62, 7.22):
        B(x, x+0.002, 8.15, 9.44, -0.020, -0.019, micro)
    for y in (8.53, 9.13):
        B(3.62, 7.72, y, y+0.002, -0.020, -0.019, micro)
    soil = M("Potting earth", (0.048, 0.032, 0.023), 0.98)
    blade = M("Sedge | leaf", (0.105, 0.17, 0.057), 0.75)
    olive_leaf = M("Olive | narrow leaf", (0.115, 0.19, 0.087), 0.65)
    rng = random.Random(43)
    verts, faces = [], []

    def leaf_mesh(a, b, width, sag):
        d = b-a
        side = Vector((-d.y, d.x, 0)).normalized()*width
        mid = a+d*0.49
        mid.z += sag
        k = len(verts)
        verts.extend((a, mid+side, mid+Vector((0, 0, width*0.25)), mid-side, b))
        faces.extend(((k,k+1,k+2), (k,k+2,k+3), (k+2,k+1,k+4), (k+3,k+2,k+4)))

    def finish_foliage(label, mat):
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(verts, [], faces)
        obj(mesh, mat, (0, 0, 0), smooth=True).name = label
        verts.clear()
        faces.clear()

    B(5.93, 7.57, 9.08, 9.35, 0.42, 0.425, soil)
    for i in range(9):
        for j in range(64):
            a = Vector((5.99+i*0.19+rng.uniform(-0.035, 0.035), 9.21+rng.uniform(-0.038, 0.038), 0.423))
            yaw, reach = rng.uniform(0, math.tau), rng.uniform(0.035, 0.17)
            b = a + Vector((reach*math.cos(yaw), reach*math.sin(yaw), rng.uniform(0.17, 0.34)))
            leaf_mesh(a, b, rng.uniform(0.003, 0.009), 0.065)
    finish_foliage("Terrace | sedges", blade)
    vessel(6.35, 8.60, -0.02, [(0.157, 0), (0.208, 0.37), (0.193, 0.375), (0.178, 0.346)], concrete)
    CYL(6.35, 8.6, 0.327, 0.33, 0.18, soil)

    def twig(a, b, r0, r1):
        c, d = (a+b)/2, b-a
        stem = CYL(c.x, c.y, c.z-d.length/2, c.z+d.length/2, r0, bark, r1, seg=8)
        stem.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

    root = Vector((6.35, 8.60, 0.33))
    fork = root + Vector((-0.034, 0.012, 0.46))
    twig(root, fork, 0.021, 0.016)
    for i in range(10):
        yaw, reach = i*2.40, rng.uniform(0.16, 0.31)
        end = fork + Vector((reach*math.cos(yaw), reach*math.sin(yaw), rng.uniform(0.39, 0.68)))
        twig(fork, end, 0.012, 0.003)
        for j in range(8):
            start = fork.lerp(end, rng.uniform(0.32, 0.98))
            az = yaw+rng.uniform(-1.6, 1.6)
            tip = start + Vector((0.105*math.cos(az), 0.105*math.sin(az), rng.uniform(0.045, 0.19)))
            twig(start, tip, 0.004, 0.001)
            for k in range(6):
                base = start.lerp(tip, (k+0.5)/6)
                for sign in (-1, 1):
                    angle = az + sign*rng.uniform(0.65, 1.35)
                    leaf_mesh(base, base+Vector((0.061*math.cos(angle), 0.061*math.sin(angle),
                              rng.uniform(-0.022, 0.028))), 0.007, 0.005)
    finish_foliage("Terrace | olive canopy", olive_leaf)
    if NIGHT:
        CYL(6.35, 8.72, 0.329, 0.35, 0.027, graphite)
        light((6.35, 8.72, 0.36), "SPOT", 7, 2700, 0.025, aim=(6.32, 8.59, 1.33), cone=80)

# ---------- living: lounge ----------
LS = 1.24  # sofa in the window corner as on the developer plan: chaise end 41 cm from the glass
group(-0.14, LS)  # everything up to ungroup() is offset; 14 cm off the north wall so the radiator behind the chaise breathes
B(4.85, 7.0, 3.8, 5.95, 0.002, 0.010, rush)
for y in (3.80, 5.92):
    B(4.85, 7.0, y, y + 0.03, 0.010, 0.012, smoked)
# Geppetto Brisel corner sofa 260 x 190, Leo 8 boucle, natural feet (dims from the maker's drawing).
# Back toward the north wall, chaise on the window side.
SX, SY = 7.42, 3.55  # back outer face, east end; depth runs -X, length +Y


def S(d0, d1, l0, l1, z0, z1, mat=leo8, bevel=0.035):
    B(SX - d1 / 100, SX - d0 / 100, SY + l0 / 100, SY + l1 / 100, z0, z1, mat, bevel, True)


S(0, 23, 0, 260, 0.04, 0.78)                                  # back
for l0, l1 in ((29, 92), (95, 158), (163, 230)):
    S(1, 21, l0, l1, 0.78, 0.9, bevel=0.04)                   # headrests
S(0, 103, 0, 27, 0.04, 0.62)                                  # arm, kitchen end
S(23, 103, 27, 160, 0.04, 0.3, bevel=0.02)                    # seat base
S(23, 104, 27, 93.5, 0.3, 0.47, bevel=0.05)                   # seat cushions
S(23, 104, 93.5, 160, 0.3, 0.47, bevel=0.05)
S(23, 190, 160, 260, 0.04, 0.3, bevel=0.02)                   # chaise base
S(23, 191, 160, 260, 0.3, 0.47, bevel=0.05)                   # chaise cushion
S(0, 96, 233, 260, 0.04, 0.62)                                # chaise arm (stops short, as on the Brisel)
for d, l in ((8, 4), (95, 4), (8, 252), (88, 252), (182, 165), (182, 252)):
    S(d - 4, d + 4, l - 3, l + 3, 0, 0.04, oak, 0.003)        # natural wood feet
B(6.98, 7.16, 3.9, 4.35, 0.47, 0.87, indigo, 0.07, True, (0, 0.25, 0.2))
B(5.62, 5.98, 5.17, 6.12, 0.47, 0.5, linen, 0.01, True)       # folded throw on the chaise
# Open from the sofa side: the concrete bridge casts a shadow without filling the whole mat.
for y in (4.02, 4.64):
    B(5.47, 5.91, y, y + 0.09, 0.010, 0.25, cast, 0.006)
B(5.42, 5.96, 3.90, 4.84, 0.25, 0.315, cast, 0.008).name = "Bridge table | cast top"
vessel(5.67, 4.52, 0.315, [(0.055, 0), (0.12, 0.026), (0.135, 0.043), (0.128, 0.044), (0.055, 0.009)], dark)
ungroup()
# One narrow timber bay by the curtain; most of the TV wall stays plaster.
Bc(3.45, 3.46, 6.96, 7.64, 0, H, smoked)
for i in range(14):
    y = 6.97 + i * 0.048
    Bc(3.46, 3.47, y, y + 0.032, 0, H, oak)
CT = 0.34                                                      # console top
B(3.49, 3.86, 3.87, 7.56, 0, 0.03, dark)                       # recessed plinth
B(3.47, 3.88, 3.85, 7.58, 0.03, CT, smoked, 0.004)
for i in range(4):
    y0 = 3.85 + i * 0.9325
    B(3.88, 3.90, y0 + 0.003, y0 + 0.9295, 0.035, CT - 0.012, smoked, 0.002)
TY = 5.1 + LS  # centred on the sofa's seat/chaise seam
B(3.45, 3.495, TY - 0.33, TY + 0.33, 0.92, 1.37, black)
B(3.495, 3.522, TY - 0.9505, TY + 0.9505, 0.6, 1.686, tv_black, 0.004)   # Samsung QE85Q8FAAU 190.1x108.6x2.7
B(3.522, 3.5225, TY - 0.945, TY + 0.945, 0.606, 1.68, tv_screen)
# Turntable and reading lamp at the hall end.
B(3.54, 3.84, 4.86, 5.28, CT, CT + 0.07, oak, 0.005)            # turntable
CYL(3.69, 5.07, CT + 0.07, CT + 0.076, 0.15, dark)
CYL(3.68, 4.10, CT, CT + 0.01, 0.06, black)                    # Akari-style table lamp
CYL(3.68, 4.10, CT + 0.01, CT + 0.16, 0.006, black, seg=6)
lantern(3.68, 4.10, CT + 0.32, 0.12, sz=1.4, watts=15, k=1800)
if NIGHT:
    if VIEWS:  # bias-light strip round the back of the TV, 2 cm in from its edges: a warm halo on the slats
        for a in ((TY - 0.93, TY + 0.93, 1.656, 1.666), (TY - 0.93, TY + 0.93, 0.62, 0.63),
                  (TY - 0.935, TY - 0.925, 0.63, 1.656), (TY + 0.925, TY + 0.935, 0.63, 1.656)):
            B(3.478, 3.494, *a, bias).visible_camera = False
if VIEWS:
    B(3.45, 3.65, 4.04, 4.92, 1.27, 1.30, oak, 0.003)
    for i, mat in enumerate((books[0], books[1])):
        B(3.47, 3.64, 4.51, 4.77, 1.30 + i * 0.03, 1.33 + i * 0.03, mat)
# sheer oat-linen curtains on a ceiling track, stacked open beside the slider so the light stays
curtain(3.48, 4.12, 7.72, 8)
curtain(6.72, 7.30, 7.72, 7)                                   # stops short of the corner radiator
if VIEWS:
    B(3.47, 7.32, 7.70, 7.74, H - 0.02, H, white)               # ceiling track
# In the living-office option the reading light takes the former bedroom desk corner.
lamp_xy = (0.28, 7.43) if LIVING_OFFICE else ((7.22, 4.60) if PENINSULA else (7.12, 4.42))
CYL(*lamp_xy, 0, 0.012, 0.13, black)
CYL(*lamp_xy, 0.012, 0.98, 0.006, black, seg=8)
lantern(*lamp_xy, 1.22, 0.14 if PENINSULA else 0.18, sz=1.4, watts=30)
sofa_y = SY + LS + 1.30
sofa_art = wall_print("Ebb", "ebb.png", (7.422, sofa_y, 1.52), 1.60, math.pi)
if NIGHT:
    light((6.70, sofa_y, H - 0.025), "SPOT", 15, 2900, 0.06, aim=(7.42, sofa_y, 1.52), cone=72)

# ---------- dining ----------
pendant = []
if not PENINSULA:
    # Ø90 table 13 cm from the developer plan's spot (5.73, 3.28): 89 cm to the entrance unit, 77 cm past
    # the fridge, 95 cm to the sofa, 1.5 m to the coffee table, 1.17 m to the TV-wall console corner.
    DX, DY, ROT = 5.6, 3.3, 30
    foot = CYL(DX, DY, 0.002, 0.71, 0.22, cast, r2=0.135, seg=8)
    for face in foot.data.polygons:
        face.use_smooth = False                                    # keep the cast facets legible
    CYL(DX, DY, 0.71, 0.745, 0.45, oak, seg=80)
    for k in ((1, 3) if LIVING_OFFICE else range(4)):  # opposing seats at 120°/300° leave the desk side free
        t = math.radians(ROT + 90 * k)
        dining_chair(DX + 0.45 * math.cos(t), DY + 0.45 * math.sin(t), t + math.pi)
    CYL(DX, DY, 0.745, 0.77, 0.055, dark)
    vessel(DX, DY, 0.77, [(0.054, 0), (0.105, 0.019), (0.128, 0.048), (0.121, 0.05), (0.048, 0.012)], ceramic)
    pendant = lantern(DX, DY, 1.757, 0.174, sz=0.26, watts=14, k=2850)
    pendant[0].data.materials[0] = kelvin(M("pendant | opal lens", (0.90, 0.90, 0.87), 0.34), 3000, 1.15)
    rim = M("pendant | smoked glass", (0.83, 0.80, 0.74), 0.07, {"Transmission Weight": 1.0, "IOR": 1.47})
    shade = vessel(DX, DY, 1.698, [(0.19, 0), (0.215, 0.011), (0.223, 0.037), (0.221, 0.077),
                   (0.209, 0.098), (0.201, 0.101), (0.195, 0.095), (0.212, 0.071),
                   (0.212, 0.038), (0.203, 0.020), (0.19, 0.008)], rim)
    shade.visible_shadow = False
    pendant += [shade, CYL(DX, DY, 1.799, 1.811, 0.198, graphite), CYL(DX, DY, H-0.026, H, 0.094, dark)]
    for x in (DX-0.068, DX+0.068):
        pendant.append(CYL(x, DY, 1.811, H-0.026, 0.0018, black, seg=8))

    # One seasonally changeable stem on a display ledge; the table and the rest of the plaster stay bare.
    ledge_y, ledge_top = (4.12, 1.735) if LIVING_OFFICE else (DY, 1.13)
    ledge = B(7.21, 7.44, ledge_y - 0.49, ledge_y + 0.49, ledge_top - 0.035, ledge_top, smoked, 0.004)
    vase = vessel(7.32, ledge_y + 0.18, ledge_top, [(0.050, 0), (0.075, 0.045), (0.079, 0.115),
                  (0.040, 0.177), (0.029, 0.220), (0.022, 0.220), (0.025, 0.18), (0.035, 0.027)], graphite)
    twig = bpy.data.curves.new("Winter stem", "CURVE")
    twig.dimensions, twig.resolution_u, twig.bevel_depth = "3D", 8, 0.005
    for points in (((0, 0, .16), (.01, -.025, .28), (-.01, -.14, .42), (0, -.19, .56), (.025, -.32, .66)),
                   ((-.01, -.14, .42), (.02, -.24, .45), (.03, -.34, .51)),
                   ((0, -.19, .56), (-.015, -.16, .61), (-.025, -.18, .70))):
        spline = twig.splines.new("BEZIER")
        spline.bezier_points.add(len(points)-1)
        for i, (p, co) in enumerate(zip(spline.bezier_points, points)):
            p.co, p.radius = co, 1 - 0.88 * i / (len(points)-1)
            p.handle_left_type = p.handle_right_type = "AUTO"
    stem = bpy.data.objects.new("Winter stem", twig)
    scene.collection.objects.link(stem)
    stem.parent = vase
    twig.materials.append(bark)
    if LIVING_OFFICE and TOP:  # overhead shelf would conceal the workstation on the plan
        for o in (ledge, vase, stem):
            o.hide_render = True
    if NIGHT:
        light((6.81, ledge_y, H - 0.025), "SPOT", 24, 2800, 0.04, aim=(7.36, ledge_y, ledge_top + 0.24), cone=46)

# ---------- kitchen ----------
fumed = M("kitchen | rift-cut smoked oak", (0.235, 0.193, 0.156), 0.56,
          noise=((0.352, 0.292, 0.238), (38, 38, 1.4), 0))
putty = M("kitchen | warm greige lacquer", (0.50, 0.455, 0.405), 0.68)
basalt = M("kitchen | honed charcoal stone", (0.042, 0.042, 0.039), 0.45,
           noise=((0.062, 0.063, 0.060), (65, 65, 65), 0))
sand = M("kitchen | sand limestone", (0.65, 0.60, 0.52), 0.76,
         noise=((0.74, 0.70, 0.62), (10, 10, 14), 0))
strip = kelvin(M("kitchen | opal diffuser", (1, 1, 1), 0.65), 3000, 4.5)
split = 2.175                                                   # common datum across upper doors and tall panels

# Door fronts stop short of the top: the recessed dark carcasses form the finger pulls.
# In --peninsula: full 2.30 x 2.40 m plan footprint; back wall follows the plan order:
# 60 cm fridge (5.14..5.74) -> 60 cm sink (5.74..6.34) -> 45 cm dishwasher (6.34..6.79) -> 5 cm corner filler.
back_x0 = 5.74 if PENINSULA else 5.14
sink_x = 6.06 if PENINSULA else 6.00
k_y1 = 2.28 if PENINSULA else 1.80
hob_y0 = 1.18 if PENINSULA else 0.80
hob_y1 = hob_y0 + 0.60
base = B(5.74, 6.34, 0, 0.580, 0.10, 0.90, dark) if PENINSULA else B(5.14, 7.44, 0, 0.580, 0.10, 0.90, dark)
if PENINSULA:
    B(6.79, 7.44, 0, 0.580, 0.10, 0.90, dark)                  # corner carcass behind filler (leaves 6.34..6.79 hollow for DW)
B(6.86, 7.44, 0.580, k_y1, 0.10, 0.90, dark)
back_doors = ((5.74, 6.34, 0.10, 0.877), (6.79, 6.84, 0.10, 0.877)) if PENINSULA else (
    (5.14, 5.70, 0.10, 0.445), (5.14, 5.70, 0.464, 0.877),
    (5.70, 6.30, 0.10, 0.877), (6.30, 6.84, 0.10, 0.877))
for x0, x1, z0, z1 in back_doors:
    B(x0 + 0.002, x1 - 0.002, 0.580, 0.60, z0, z1, fumed, 0.002)
north_doors = ((0.60, hob_y0, 0.10, 0.877), (hob_y0, hob_y1, 0.10, 0.265),
               (hob_y1, k_y1, 0.10, 0.445), (hob_y1, k_y1, 0.464, 0.877)) if PENINSULA else (
    (0.60, 0.80, 0.10, 0.877), (0.80, 1.40, 0.10, 0.265), (1.40, 1.80, 0.10, 0.877))
for y0, y1, z0, z1 in north_doors:
    B(6.84, 6.86, y0 + 0.002, y1 - 0.002, z0, z1, fumed, 0.002)
B(5.16, 7.44, 0, 0.55, 0, 0.10, dark)
B(6.89, 7.44, 0.55, k_y1 - 0.02 if PENINSULA else 2.43, 0, 0.10, dark)
slab = B(back_x0, 7.44, 0, 0.62, 0.90, 0.92, basalt, 0.0015)
B(6.82, 7.44, 0.62, k_y1, 0.90, 0.92, basalt, 0.0015)
if PENINSULA:                                                   # plaster divider wing wall closing the 2.40 m kitchen
    B(6.80, 7.44, k_y1, k_y1 + 0.12, 0, C, plaster)
    if C < H:
        B(6.80, 7.44, k_y1, k_y1 + 0.12, C, C + 0.004, dark)   # section poche in plan / isometric

# Undermount basin: cut the stone AND the carcass so there is a real well below the rim.
steel = M("sink | brushed steel", (0.25, 0.26, 0.25), 0.40, {"Metallic": 0.85})
basin = B(sink_x - 0.25, sink_x + 0.25, 0.10, 0.50, 0.755, 0.96, steel, 0.018)
basin.name, basin.display_type, basin.hide_render = "Sink recess | cutter", "WIRE", True
basin.hide_set(True)
for part in (slab, base):
    cut = part.modifiers.new("Sink recess", "BOOLEAN")
    cut.operation, cut.object, cut.material_mode = "DIFFERENCE", basin, "TRANSFER"
CYL(sink_x, 0.23, 0.755, 0.757, 0.030, alu)
CYL(sink_x, 0.23, 0.757, 0.758, 0.019, dark)
CYL(sink_x, 0.060, 0.92, 1.06, 0.018, black)
spout = bpy.data.curves.new("Gooseneck", "CURVE")
spout.dimensions, spout.bevel_depth, spout.bevel_resolution = "3D", 0.009, 3
path = [(0, 0, 1.055)] + [(0, 0.105 * (1-math.cos(i*math.pi/24)), 1.19 + 0.105 * math.sin(i*math.pi/24))
                            for i in range(25)] + [(0, 0.210, 1.15)]
line = spout.splines.new("POLY")
line.points.add(len(path)-1)
for p, co in zip(line.points, path):
    p.co = (*co, 1)
tap = bpy.data.objects.new("Mixer | matte black", spout)
scene.collection.objects.link(tap)
tap.location, tap.rotation_euler.z = (sink_x, 0.06, 0), math.radians(-24)
spout.materials.append(black)
B(sink_x + 0.012, sink_x + 0.068, 0.053, 0.067, 1.015, 1.025, black, 0.003)

if PENINSULA:  # 45 cm integrated dishwasher on the far side of the sink (X=6.34..6.79), away from the fridge, cracked 20° ajar
    dw_x0, dw_x1 = 6.34, 6.79
    dw_cx = (dw_x0 + dw_x1) / 2
    for a in ((dw_x0, dw_x1, 0.06, 0.09, 0.12, 0.89), (dw_x0, dw_x0 + 0.025, 0.09, 0.58, 0.12, 0.89),
              (dw_x1 - 0.025, dw_x1, 0.09, 0.58, 0.12, 0.89), (dw_x0 + 0.025, dw_x1 - 0.025, 0.09, 0.58, 0.12, 0.145),
              (dw_x0 + 0.025, dw_x1 - 0.025, 0.09, 0.58, 0.865, 0.89)):
        B(*a, steel)
    # Upper wire basket + ceramic plates visible inside the cracked stainless tub
    for a in ((dw_x0 + 0.04, dw_x1 - 0.04, 0.52, 0.54, 0.58, 0.65), (dw_x0 + 0.04, dw_x1 - 0.04, 0.16, 0.18, 0.58, 0.65),
              (dw_x0 + 0.04, dw_x0 + 0.055, 0.16, 0.54, 0.58, 0.65), (dw_x1 - 0.055, dw_x1 - 0.04, 0.16, 0.54, 0.58, 0.65),
              (dw_x0 + 0.04, dw_x1 - 0.04, 0.16, 0.54, 0.58, 0.592)):
        B(*a, graphite)
    for dx in (-0.125, -0.055, 0.015, 0.085):
        CYL(dw_cx + dx, 0.42, 0.66 - 0.006, 0.66 + 0.006, 0.085, ceramic, seg=24).rotation_euler.y = math.pi / 2
    dw_hinge = bpy.data.objects.new("Dishwasher | 45 cm door (20 deg ajar)", None)
    scene.collection.objects.link(dw_hinge)
    dw_hinge.location, dw_hinge.rotation_euler.x = (dw_cx, 0.580, 0.105), -math.radians(20)
    prev_parent, PARENT = PARENT, dw_hinge
    dw_door = B(-0.223, 0.223, 0.002, 0.022, 0, 0.772, fumed, 0.002)
    B(-0.215, 0.215, -0.020, 0.002, 0.010, 0.766, steel, 0.001)
    B(-0.215, 0.215, -0.020, 0.002, 0.766, 0.774, graphite, 0.001)  # top-edge control fascia
    for bx in (-0.06, -0.02, 0.02):
        B(bx - 0.007, bx + 0.007, -0.012, -0.004, 0.773, 0.776, led)
    PARENT = prev_parent

# Keep the full fridge column. The oven takes the 60 cm module directly beneath the existing induction hob.
if PENINSULA:                                                   # full-height fridge next to the sink & hall storage
    B(5.14, 5.74, 0, 0.580, 0.10, H, fumed, 0.002)
    for z0, z1 in ((0.10, 0.754), (0.772, split - 0.002), (split + 0.002, H)):
        B(5.142, 5.738, 0.580, 0.60, z0, z1, fumed, 0.002)
else:
    B(6.858, 7.44, 1.80, 2.45, 0.10, H, fumed, 0.002)
    for z0, z1 in ((0.10, 0.754), (0.772, split - 0.002), (split + 0.002, H)):
        B(6.84, 6.858, 1.802, 2.448, z0, z1, fumed, 0.002)
B(6.836, 6.86, hob_y0 + 0.003, hob_y1 - 0.003, 0.272, 0.870, graphite, 0.003)
B(6.832, 6.836, hob_y0 + 0.027, hob_y1 - 0.027, 0.300, 0.725, tv_screen, 0.003)
for y in (hob_y0 + 0.084, hob_y1 - 0.084):
    B(6.813, 6.836, y - 0.009, y + 0.009, 0.743, 0.759, black, 0.003)
    CYL(6.832, y, 0.807, 0.821, 0.016, alu, seg=24).rotation_euler.y = math.pi / 2
B(6.803, 6.815, hob_y0 + 0.059, hob_y1 - 0.059, 0.741, 0.761, black, 0.004)
B(6.90, 7.36, hob_y0, hob_y1, 0.920, 0.926, tv_black, 0.003)
for x, dy, radius in ((7.015, 0.152, 0.087), (7.25, 0.152, 0.078), (7.015, 0.447, 0.098), (7.25, 0.447, 0.084)):
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=6, major_radius=radius,
                                     minor_radius=0.0006, location=(x, hob_y0 + dy, 0.9262))
    bpy.context.object.data.materials.append(graphite)

# Two 67.5 cm modules fit between the sink-side fridge and corner; three 65 cm modules in the default layout.
Bc(back_x0, 7.44, 0, 0.332, 1.50, H, putty)
upper_doors = ((5.74, 6.415), (6.415, 7.09)) if PENINSULA else tuple((5.14 + 0.65 * i, 5.14 + 0.65 * (i + 1)) for i in range(3))
for x0, x1 in upper_doors:
    for z0, z1 in ((1.50, split - 0.002), (split + 0.002, H)):
        Bc(x0 + 0.002, x1 - 0.002, 0.332, 0.35, z0, z1, putty, 0.002)
Bc(back_x0, 7.44, 0, 0.015, 0.92, 1.50, sand)
Bc(back_x0 + 0.02, 7.25, 0.16, 0.19, 1.496, 1.50, strip)
for y0, y1, under in ((0.332, hob_y0, 1.50), (hob_y0, hob_y1, 1.65), (hob_y1, k_y1, 1.50)):
    B(7.425, 7.44, 0.015 if y0 == 0.332 else y0, y1, 0.92, under, sand)
    if not TOP:
        B(7.108, 7.44, y0, y1, under, H, putty)
        for z0, z1 in ((under, split - 0.002), (split + 0.002, H)):
            B(7.09, 7.108, y0 + 0.002, y1 - 0.002, z0, z1, putty, 0.002)
        if under == 1.50:
            B(7.25, 7.28, 0.16 if y0 == 0.332 else y0, y1, under - 0.004, under, strip)
if not TOP:
    B(7.015, 7.35, hob_y0 + 0.01, hob_y1 - 0.01, 1.638, 1.65, graphite, 0.003)  # pull-out extractor beneath matching door
    B(7.18, 7.20, hob_y0 + 0.06, hob_y1 - 0.06, 1.635, 1.638, strip)

# ponytail: veneer the kitchen side of the existing hall storage rather than lose an aisle to a second tower.
for z0, z1 in ((0.004, split - 0.002), (split + 0.002, H)):
    Bc(5.13, 5.14, 0, 1.85, z0, z1, fumed, 0.0015)
    Bc(4.40, 5.14, 1.85, 1.858, z0, z1, fumed, 0.0015)
cup_x = 6.56 if PENINSULA else 6.60
vessel(cup_x, 0.22, 0.92, [(0.039, 0), (0.049, 0.018), (0.046, 0.080),
       (0.034, 0.093), (0.028, 0.092), (0.028, 0.012)], indigo)
sock_x0 = 6.49 if PENINSULA else 6.55
Bc(sock_x0, sock_x0 + 0.15, 0.015, 0.023, 1.12, 1.19, graphite, 0.004)
track_x0 = 5.80 if PENINSULA else 5.20
if VIEWS:
    for x in (sock_x0 + 0.04, sock_x0 + 0.11):
        CYL(x, 0.024, 1.154, 1.156, 0.019, dark, seg=24).rotation_euler.x = math.pi/2
    B(track_x0, 6.59, 1.02, 1.045, H - 0.006, H, dark)
    B(6.565, 6.59, 1.045, 2.20 if PENINSULA else 2.25, H - 0.006, H, dark)
    B(track_x0 + 0.02, 6.57, 1.029, 1.036, H - 0.008, H - 0.006, strip)
wash = bpy.data.lights.new("Kitchen | linear downlight", "AREA")
wash.shape, wash.size, wash.size_y = "RECTANGLE", 6.57 - track_x0 - 0.02, 0.016
wash.energy, wash.use_temperature, wash.temperature = (9 if NIGHT else 22), True, (3200 if NIGHT else 3700)
fixture = bpy.data.objects.new(wash.name, wash)
scene.collection.objects.link(fixture)
fixture.location, fixture.rotation_euler.x = ((track_x0 + 6.59) / 2, 1.033, H - 0.021), -0.25
if NIGHT:
    light((3.70, 1.20, H - 0.02), "SPOT", 30, 2700, 0.03, aim=(3.70, 1.20, 0), cone=100)   # hall downlight

if PENINSULA:
    # Integrated counter-height (92 cm) peninsula anchored straight to a thin ceiling-height smoked-oak wall panel
    # (no deep side cabinet, reclaiming ~58 cm of living-room corridor). Fridge sits beside the sink on the back wall.
    pen_stone = M("peninsula | honed limestone", (0.76, 0.72, 0.65), 0.42,
                  noise=((0.82, 0.79, 0.73), (12, 12, 12), 0.005))

    pen_y0, pen_y1 = 3.08, 3.88
    pen_yc = (pen_y0 + pen_y1) / 2
    pen_wall = 7.422                                           # 18 mm smoked-oak wall panel on the north wall (X = 7.44)
    pen_out = 6.02 if PENINSULA == 4 else 5.50                 # 140 cm (4 seats) or 192 cm (6 seats) projection
    stool_xs = (6.42, 7.02) if PENINSULA == 4 else (5.88, 6.46, 7.04)
    pendant_xs = (6.32, 6.72, 7.12) if PENINSULA == 4 else (5.82, 6.24, 6.66, 7.08)

    # Full-height vertical smoked-oak wall panel matching the bedroom headwall rhythm (7 boards × 19.5 cm, reeded edges).
    wp_pitch, wp_count = 0.195, 7
    wp_start = pen_yc - wp_count * wp_pitch / 2                # 2.5425..3.9075, centred cleanly behind the peninsula
    B(7.434, 7.44, wp_start + 0.012, wp_start + wp_count * wp_pitch - 0.012, 0, H, smoked)
    for i in range(wp_count):
        y = wp_start + i * wp_pitch
        reeded = i in (0, wp_count - 1)
        B(7.427 if reeded else 7.422, 7.434, y + 0.003, y + wp_pitch - 0.003, 0, H, fumed, 0.001)
        if reeded:
            for j in range(5):
                rib = y + 0.015 + j * 0.036
                B(7.422, 7.427, rib, rib + 0.018, 0, H, fumed, 0.001)
    if NIGHT:                                                  # concealed vertical edge wash onto adjacent chalk plaster
        for edge in (wp_start + 0.008, wp_start + wp_count * wp_pitch - 0.010):
            B(7.434, 7.438, edge, edge + 0.002, 0.025, H - 0.025, glow).visible_camera = False

    # Slim floating display ledge above seated head height carrying the apartment's winter stem vase.
    ledge_top = 1.59
    B(7.27, pen_wall, pen_y0, pen_y1, ledge_top - 0.030, ledge_top, smoked, 0.003)
    vase = vessel(7.35, pen_yc + 0.18, ledge_top, [(0.044, 0), (0.066, 0.040), (0.070, 0.102),
                  (0.035, 0.156), (0.025, 0.194), (0.019, 0.194), (0.022, 0.158), (0.031, 0.024)], graphite)
    twig = bpy.data.curves.new("Winter stem", "CURVE")
    twig.dimensions, twig.resolution_u, twig.bevel_depth = "3D", 8, 0.004
    for points in (((0, 0, .14), (.01, -.025, .25), (-.01, -.12, .38), (0, -.17, .50), (.02, -.28, .59)),
                   ((-.01, -.12, .38), (.02, -.21, .41), (.03, -.30, .46)),
                   ((0, -.17, .50), (-.015, -.14, .55), (-.025, -.16, .63))):
        spline = twig.splines.new("BEZIER")
        spline.bezier_points.add(len(points) - 1)
        for i, (p, co) in enumerate(zip(spline.bezier_points, points)):
            p.co, p.radius = co, 1 - 0.88 * i / (len(points) - 1)
            p.handle_left_type = p.handle_right_type = "AUTO"
    stem = bpy.data.objects.new("Winter stem", twig)
    scene.collection.objects.link(stem)
    stem.parent = vase
    twig.materials.append(bark)
    if NIGHT:
        light((6.88, pen_yc + 0.24, H - 0.025), "SPOT", 20, 2800, 0.04, aim=(7.35, pen_yc + 0.12, ledge_top + 0.22), cone=46)

    # Low-pile flatweave wool-sisal dining rug (6 mm) protecting the oak floor under sliding counter stools.
    pen_rug = flutes(M("peninsula | flatweave rug", (0.34, 0.31, 0.27), 0.98, {"Sheen Weight": 0.1},
                       noise=((0.46, 0.42, 0.36), (45, 110, 2), 0.06)), "X", 0.005, 0.0012)
    rug_bind = M("peninsula | rug border", (0.20, 0.17, 0.14), 0.95)
    rug_x0, rug_x1, rug_y0, rug_y1 = pen_out - 0.28, 7.38, 2.52, 4.44
    rug_top = 0.0085
    pen_mat = B(rug_x0, rug_x1, rug_y0, rug_y1, 0.0025, rug_top, pen_rug, 0.002)
    pen_mat.name = f"Peninsula | flatweave rug ({round((rug_x1-rug_x0)*100)} x {round((rug_y1-rug_y0)*100)} cm)"
    for a in ((rug_x0, rug_x1, rug_y0, rug_y0 + 0.028), (rug_x0, rug_x1, rug_y1 - 0.028, rug_y1),
              (rug_x0, rug_x0 + 0.028, rug_y0 + 0.028, rug_y1 - 0.028),
              (rug_x1 - 0.028, rug_x1, rug_y0 + 0.028, rug_y1 - 0.028)):
        B(*a, rug_top - 0.001, rug_top + 0.0008, rug_bind, 0.0008)

    # Peninsula slab + solid fumed-oak waterfall end leg (0.92 m counter height, open underneath for opposing stools).
    pen_waterfall = B(pen_out, pen_out + 0.045, pen_y0, pen_y1, rug_top, 0.920, fumed, 0.003)
    pen_waterfall.name = "Peninsula | waterfall oak end"
    pen_top = B(pen_out + 0.045, pen_wall, pen_y0, pen_y1, 0.885, 0.920, pen_stone, 0.002)
    pen_top.name = f"Peninsula | {PENINSULA}-seat honed limestone top"
    B(pen_out + 0.045, pen_wall, pen_y0 + 0.14, pen_y1 - 0.14, 0.850, 0.885, graphite, 0.002)  # recessed steel bearer
    B(pen_wall - 0.055, pen_wall, pen_y0 + 0.06, pen_y1 - 0.06, 0.850, 0.885, smoked, 0.002)   # wall ledger cleat
    pen_cx = (pen_out + 0.045 + pen_wall) / 2
    CYL(pen_cx, pen_yc, 0.920, 0.945, 0.055, dark)             # ceramic bowl carried over from the round table
    vessel(pen_cx, pen_yc, 0.945, [(0.054, 0), (0.105, 0.019), (0.128, 0.048), (0.121, 0.05), (0.048, 0.012)], ceramic)

    pen_stools = []
    for sx in stool_xs:
        pen_stools.append(counter_stool(sx, pen_y0 - 0.06, math.pi / 2, fumed, z0=rug_top))
        pen_stools.append(counter_stool(sx, pen_y1 + 0.06, -math.pi / 2, fumed, z0=rug_top))

    # Matte-black ceiling track + slim cylindrical black pendant tubes along peninsula centreline.
    pendant.append(B(pendant_xs[0] - 0.18, pendant_xs[-1] + 0.18, pen_yc - 0.016, pen_yc + 0.016, H - 0.018, H, black, 0.002))
    for px in pendant_xs:
        pendant.append(CYL(px, pen_yc, 2.02, H - 0.018, 0.002, black, seg=8))
        pendant.append(CYL(px, pen_yc, 1.72, 2.02, 0.018, black, seg=32))
        pendant.append(CYL(px, pen_yc, 1.719, 1.724, 0.014, strip, seg=24))
        if VIEWS:
            pendant.append(light((px, pen_yc, 1.71), "SPOT", 18 if NIGHT else 10, 2850, 0.025,
                                 aim=(px, pen_yc, 0.92), cone=68))

# ---------- entrance + servis ----------
# entrance built-in on the floor-plan footprint: coat wardrobe + open shoe-rack bench niche
# (old shoe bench removed: it blocked the servis door)
Bc(4.4, 5.13, 0.0, 0.95, 0, H, oak, 0.003)                     # coat wardrobe, 2 push-open doors
Bc(4.397, 4.4, 0.473, 0.477, 0, H, dark)                       # door seam
Bc(4.78, 5.13, 0.95, 1.85, 0, H, oak, 0.003)                   # closed storage behind the niche
Bc(4.4, 4.78, 1.83, 1.85, 0, H, oak)                           # niche side
Bc(4.4, 4.78, 0.95, 1.83, 2.05, H, oak, 0.003)                 # top cupboard
Bc(4.42, 4.76, 0.97, 1.81, 2.03, 2.04, led)                    # LED under the cupboard
Bc(4.765, 4.78, 1.1, 1.68, 0.95, 1.95, mirror)                 # mirror
B(4.4, 4.78, 0.95, 1.83, 0.42, 0.46, oak, 0.003)               # bench seat
B(4.42, 4.78, 0.95, 1.83, 0.2, 0.22, oak)                      # shoe shelf
for y in (1.21, 1.32):
    B(4.45, 4.73, y, y + 0.09, 0.22, 0.30, dark, 0.02)
B(4.42, 4.75, 1.10, 1.68, 0.46, 0.485, rush, 0.008)
B(3.10, 4.40, 0, 1.83, 0.002, 0.003, tile)                    # genkan: material change, no step across the entry
B(1.84, 2.95, 0.85, 2.8, 0, 0.006, micro)
B(1.9, 2.5, 0.95, 1.55, 0, 0.85, white, 0.02)                  # washer + dryer
B(1.9, 2.5, 1.6, 2.2, 0, 0.85, white, 0.02)
B(1.9, 2.55, 0.92, 2.25, 0.85, 0.88, oak, 0.003)
if POV:  # the utility was previously only seen as a cutaway: finish the two existing appliance fronts
    for y in (1.25, 1.90):
        for x, radius, mat in ((2.505, 0.195, alu), (2.516, 0.178, graphite), (2.527, 0.145, tv_screen)):
            CYL(x, y, 0.373, 0.385, radius, mat, seg=64).rotation_euler.y = math.pi / 2
        B(2.5, 2.508, y - 0.255, y - 0.075, 0.694, 0.785, white, 0.004)
        B(2.503, 2.513, y + 0.045, y + 0.225, 0.710, 0.755, graphite, 0.003)
        CYL(2.515, y - 0.005, 0.73, 0.752, 0.030, alu).rotation_euler.y = math.pi / 2
    light((2.65, 1.82, H-0.025), "SPOT", 24, 3500, 0.08, aim=(2.18, 1.62, 0.63), cone=110)

# ---------- bathroom: microcement + oak ----------
B(0, 1.69, 1.27, 3.85, 0, 0.006, micro)
if not POV:
    for a in ((0, 1.69, 1.27, 1.97, 0, 0.1), (0, 0.08, 1.27, 1.97, 0.1, 0.55), (1.61, 1.69, 1.27, 1.97, 0.1, 0.55),
              (0, 1.69, 1.27, 1.35, 0.1, 0.55), (0, 1.69, 1.89, 1.97, 0.1, 0.55)):
        B(*a, ceramic, 0.01)
B(0, 0.48, 3.0, 3.75, 0.45, 0.85, oak, 0.004)                  # vanity
if POV:
    # One continuous enamel shell: rim, sloping well, and a flat floor under the waste.
    bath_verts, bath_faces = [], []
    for z, hx, hy, rad in ((0.006,.842,.348,.016), (.544,.842,.348,.016), (.550,.835,.340,.022),
                           (.550,.780,.285,.100), (.537,.772,.277,.106), (.206,.656,.204,.149),
                           (.171,.621,.188,.150), (.158,.595,.173,.148)):
        for i, (sx, sy) in enumerate(((1,1), (-1,1), (-1,-1), (1,-1))):
            for j in range(9):
                a = (i+j/8)*math.pi/2
                bath_verts.append((0.845+sx*(hx-rad)+rad*math.cos(a), 1.62+sy*(hy-rad)+rad*math.sin(a), z))
    for k in range(0, len(bath_verts)-36, 36):
        bath_faces.extend((k+j, k+(j+1)%36, k+36+(j+1)%36, k+36+j) for j in range(36))
    me = bpy.data.meshes.new("Bath | rolled rim")
    me.from_pydata(bath_verts, [], [*bath_faces, tuple(range(len(bath_verts)-36, len(bath_verts)))])
    obj(me, ceramic, (0, 0, 0), smooth=True)
    CYL(0.315, 1.62, 0.158, 0.162, 0.032, alu)
    nickel = M("Brushed nickel", (0.29, 0.32, 0.31), 0.30, {"Metallic": 0.85})
    B(0.22, 0.68, 1.275, 1.375, 1.017, 1.032, nickel, 0.003)
    for x, h, finish in ((0.31, 0.133, clay), (0.392, 0.154, graphite)):
        CYL(x, 1.327, 1.032, 1.032+h, 0.027, finish)
        CYL(x, 1.327, 1.032+h, 1.052+h, 0.014, black)
    vessel(0.25, 2.58, 0.20, [(0.081, 0), (0.136, 0.054), (0.172, 0.15), (0.177, 0.194),
           (0.152, 0.196), (0.085, 0.055)], ceramic).scale.x = 1.43
    SPH(0.25, 2.58, 0.404, 0.178, ceramic, 0.075).scale.x = 1.42
    B(0, 0.010, 2.48, 2.68, 0.95, 1.07, alu, 0.004)
    for y, rad in ((2.55, 0.028), (2.62, 0.019)):
        CYL(0.012, y, 1.005, 1.009, rad, graphite).rotation_euler.y = math.pi / 2
    vessel(0.25, 3.375, 0.85, [(0.096, 0), (0.153, 0.04), (0.177, 0.102), (0.172, 0.11),
           (0.160, 0.104), (0.079, 0.016)], ceramic).scale.y = 1.25
    CYL(0.25, 3.375, 0.866, 0.867, 0.019, alu)
    B(0, 0.22, 3.366, 3.384, 1.062, 1.078, black, 0.004)
    B(0.014, 0.021, 3.03, 3.72, 1.15, 2.08, mirror, 0.003)
    B(0.018, 0.054, 3.09, 3.66, 2.115, 2.135, glow, 0.003)
    CYL(0.042, 1.62, 0.90, 2.18, 0.011, nickel)
    B(0.039, 0.22, 1.612, 1.628, 2.158, 2.174, nickel, 0.003)
    CYL(0.215, 1.62, 2.137, 2.160, 0.085, nickel)
    B(0, 0.068, 1.49, 1.75, 0.866, 0.906, nickel, 0.01)
    B(0.060, 0.195, 1.605, 1.635, 0.857, 0.885, nickel, 0.008)
    light((0.83, 2.52, H-0.025), "SPOT", 65, 3800, 0.09, aim=(0.68, 2.03, 0.40), cone=115)
else:
    B(0, 0.5, 2.4, 2.76, 0.22, 0.42, ceramic, 0.06, True)
    B(0.08, 0.42, 3.15, 3.6, 0.85, 0.96, ceramic, 0.03)
B(0.8, 1.4, 2.05, 2.5, 0.006, 0.02, linen_w, 0.01)
plant(1.45, 3.6, 0.6, 0.12, 0.35, pot_r=0.09, n=5)

# ---------- bedroom ----------
# Preserve the door-end hanging bay. Only the wardrobe-office study gives the blind end to the desk.
desk_width, desk_depth = (1.00, 0.60) if COMPACT_DESK else (1.20, 0.80)
side_fill = 0 if COMPACT_DESK or L_RETURN or WALL_DESK else 0.02
niche_width = desk_width + 2*side_fill
niche_end = 0.02+niche_width
return_y = 4.02
clothes_start = 1.48 if L_RETURN else niche_end+0.02
clothes_mid = (clothes_start+2.28)/2
sides = ((0, 0.02, 4.6), (niche_end, clothes_start, 4.6), (2.28, 2.3, 4.6)) if WARDROBE_OFFICE else (
    (0, 0.02, 4.6), (0.78, 0.8, 4.53), (1.52, 1.54, 4.53), (2.28, 2.3, 4.6))
if L_RETURN:
    # Step the inner bay back beside the seated person's left shoulder. Its walnut ledge meets the desk.
    sides = ((clothes_start-0.02, clothes_start, 4.60), (2.28, 2.30, 4.60))
    B(0.82, 0.84, 4.02, 4.28, 0.004, 0.725, oak, 0.002)
    B(0.84, 1.46, 4.02, 4.25, 0.004, 0.07, smoked, 0.002)
    B(0.84, 1.46, 4.02, 4.25, 0.07, 0.088, oak, 0.002)
    B(0.84, 1.46, 4.02, 4.23, 0.38, 0.398, oak, 0.002)
    for x0, x1, y in ((0.842, 1.166, 4.254), (1.144, 1.458, 4.232)):
        Bc(x0, x1, y, y+0.017, 0.09, 0.72, oak, 0.002)
    B(0.82, 1.46, 4.02, 4.28, 0.725, 0.75, walnut, 0.002).name = "Corner ledge | flush with desk"
    # The upper row turns too. Its last cheek stops above the worktop to admit light from the window.
    end = return_y+desk_width
    Bc(0.016, 0.58, 4.599, end, 2.10, 2.126, oak)
    Bc(0.016, 0.58, 4.6, end, H-0.06, H, oak)
    Bc(0.560, 0.580, 4.602, end-0.002, 2.130, H-0.064, oak, 0.002)
    Bc(0.016, 0.58, end, end+0.018, 1.61, H, oak, 0.002)
for x0, x1, y1 in sides:
    wardrobe_end = Bc(x0, x1, 4.0, y1, 0, H, oak)                # sides + dividers; the last one faces the bedroom door
Bc(0, 2.3, 4.0, 4.02, 0, H, oak)                                 # back
Bc(0, 2.3, 4.02, 4.6, H - 0.06, H, oak)                         # top fascia
wardrobe_plinth = B(clothes_start if WARDROBE_OFFICE else 0.02, 2.28, 4.02, 4.6, 0, 0.06, oak)
g = random.Random(3)
cols = (linen_w, linen, dark, sage, denim, clay, fabric)
if WARDROBE_OFFICE:
    Bc(0.02, 2.28, 4.02, 4.599, 2.10, 2.126, oak)
    high_start = 0.58 if L_RETURN else 0.02
    upper_split = clothes_start-0.01
    upper_mids = ((high_start+upper_split)/2 if L_RETURN else 0.02+niche_width/2, (upper_split+2.28)/2)
    for x in upper_mids:
        Bc(x-0.009, x+0.009, 4.02, 4.569, 2.126, H-0.06, oak)
    breaks = (high_start, upper_mids[0], upper_split, upper_mids[1], 2.28)
    for x0, x1 in zip(breaks, breaks[1:]):
        Bc(x0+0.002, x1-0.002, 4.578, 4.598, 2.130, H-0.064, oak, 0.002)
    if L_RETURN:
        group(-4.0, return_y+niche_end, -math.pi/2)
        PARENT.name = "Return | blind and shelf light"
    # The blind hangs in front of both the shelves and the screen, clear of the keys.
    Bc(0.024, niche_end-0.004, 4.500, 4.578, 2.029, 2.10, oak, 0.004)
    blind_hem = 0.777 if OFF_DUTY else 2.012
    shade_mat = flutes(M("Closet screen | woven flax", (0.64, 0.58, 0.45), 0.96,
                       noise=((0.82, 0.78, 0.66), (40, 4, 45), 0)), "Z", 0.006, 0.0006)
    Bc(0.034, niche_end-0.014, 4.540, 4.543, blind_hem+0.012, 2.035, shade_mat)
    Bc(0.03, niche_end-0.010, 4.534, 4.551, blind_hem, blind_hem+0.014, smoked, 0.003)
    if not OFF_DUTY:
        light_z = 1.61 if FITTED_OFFICE else 2.10
        Bc(0.085, niche_end-0.065, 4.455, 4.469, light_z-0.003, light_z, glow)
        if VIEWS:
            wash = bpy.data.lights.new("Desk niche | recessed strip", "AREA")
            wash.shape, wash.size, wash.size_y = "RECTANGLE", niche_width-0.13, 0.014
            wash.energy, wash.use_temperature, wash.temperature = 7, True, 3200
            fixture = bpy.data.objects.new(wash.name, wash)
            scene.collection.objects.link(fixture)
            fixture.parent = PARENT
            fixture.location, fixture.rotation_euler.x = (0.02+niche_width/2, 4.462, light_z-0.007), -0.22
    if L_RETURN:
        ungroup()
    Bc(clothes_mid-0.01, clothes_mid+0.01, 4.02, 4.53, 0.06, 2.10, oak)
    Bc(clothes_mid+0.01, 2.28, 4.022, 4.515, 0.26, 0.28, oak)
    rails = ((clothes_start, clothes_mid-0.01), (clothes_mid+0.01, 2.28))
    Bc(clothes_start, clothes_mid-0.01, 4.29, 4.31, 1.00, 1.02, alu)
    for j in range(4 if L_RETURN else 5):                       # folded trousers on the lower short-hang rail
        x = clothes_start+0.03 + j*0.082
        Bc(x, x+0.042, 4.11, 4.46, 0.38+j%2*0.04, 1.025, cols[j], 0.008)
    leaves = ((clothes_start, clothes_mid+0.016, 4.57), (clothes_mid-0.016, 2.28, 4.545))
    door_head = 2.092
else:
    for i in range(4):
        drawer = B(0.05, 0.72, 4.04, 4.51, 0.08 + i * 0.2, 0.265 + i * 0.2, oak, 0.003)
    for z in (1.15, 1.55, 1.95, 2.3):
        Bc(0.02, 0.78, 4.02, 4.5, z, z + 0.02, oak)
        for j in range(2):
            Bc(0.05 + j * 0.34, 0.35 + j * 0.34, 4.12, 4.45, z + 0.02, z + g.uniform(0.1, 0.24), g.choice(cols), 0.02)
    rails = ((0.81, 1.51), (1.56, 2.26))
    leaves = tuple((x, x+0.77, y) for x, y in ((0.02, 4.57), (0.765, 4.545), (1.51, 4.57)))
    door_head = H-0.07
for x0, x1 in rails:
    Bc(x0, x1, 4.29, 4.31, 1.99, 2.01, alu)
    x = x0 + 0.02
    while x < x1 - 0.1:
        w = g.uniform(0.04, 0.08)
        hem_z = g.uniform(1.10 if WARDROBE_OFFICE else 1.0, 1.45)
        if WARDROBE_OFFICE and x0 == rails[-1][0]:
            hem_z -= 0.42
        Bc(x, x + w, 4.08, 4.5, hem_z, 1.97, g.choice(cols), 0.01)
        x += w + 0.012
    for k in range(int((x1-x0)/0.31)):
        m, sx = g.choice((dark, linen_w, clay)), x0 + 0.06 + k * 0.33
        for dx in (0, 0.1):
            B(sx + dx, sx + dx + 0.09, 4.16, 4.46, 0.06, 0.15, m, 0.02)
for x0, x1, yd in leaves:                                        # doors on two tracks
    mid = (x0+x1)/2
    for a in ((x0, x0 + 0.02, 0.07, door_head), (x1 - 0.02, x1, 0.07, door_head),
              (x0, x1, 0.07, 0.09), (x0, x1, door_head-0.02, door_head)):
        Bc(a[0], a[1], yd, yd + 0.02, a[2], a[3], oak)
    Bc(x0 + 0.02, x1 - 0.02, yd + 0.003, yd + 0.008, 0.09, door_head-0.02, washi)
    Bc(mid-0.005, mid+0.005, yd + 0.008, yd + 0.014, 0.09, door_head-0.02, oak)
    for z in ((0.63, 1.17, 1.71) if WARDROBE_OFFICE else (0.63, 1.17, 1.71, 2.25)):
        Bc(x0 + 0.02, x1 - 0.02, yd + 0.014, yd + 0.021, z, z + 0.013, oak)

pitch = 0.195
panel_oak = M("desk_oak_vertical", (0.48, 0.34, 0.21), 0.60, noise=((0.66, 0.51, 0.33), (2, 45, 1.4), 0))
nodes = panel_oak.node_tree.nodes
panel_oak.node_tree.links.new(nodes.new("ShaderNodeNewGeometry").outputs["Position"], nodes["Mapping"].inputs["Vector"])
niche_oak = panel_oak
if WALL_DESK:
    wardrobe_end.data.materials[0] = panel_oak                  # upright grain: the walkthrough passes 40 cm from this panel
if WARDROBE_OFFICE and not L_RETURN:
    niche_oak = panel_oak.copy()
    niche_oak.name = "Niche | vertical oak on return wall"
    niche_oak.node_tree.nodes["Mapping"].inputs["Scale"].default_value = (45, 2, 1.4)
if FITTED_OFFICE and VIEWS:
    if L_RETURN:
        group(-4.0, return_y+niche_end, -math.pi/2)
        PARENT.name = "Return | six shirt cubbies"
    shirt_shelves(niche_width)
    if L_RETURN:
        ungroup()
if WINDOW_WARDROBE:
    window_cabinet, window_hinge = window_wardrobe()


def panel_bay(start, count, build=Bc, wood=panel_oak):
    build(0, 0.008, start + 0.014, start + count*pitch - 0.014, 0, H, smoked)
    for i in range(count):
        y = start + i*pitch
        reeded = i % 6 == 0
        build(0.008, 0.011 if reeded else 0.016, y + 0.003, y + pitch - 0.003, 0, H, wood, 0.001)
        if reeded:
            for j in range(5):
                rib = y + 0.015 + j * 0.036
                build(0.011, 0.016, rib, rib + 0.018, 0, H, wood, 0.001)


half = BED/200 + 0.02                                           # platform extends 2 cm past the mattress
yc = (4.60 + 7.69)/2 if LIVING_OFFICE else 5.14 + half         # centre between wardrobe and radiator once the desk moves
if WARDROBE_OFFICE:
    yc = (4.84 + 7.69)/2                                        # retain the bed position from the 80 cm-deep wardrobe-office layout
group(3.30, yc, math.pi)                                        # local +X runs from the partition towards the old head wall
head_anchor = PARENT
head_anchor.name = "Platform and headwall | living-room partition"
head_count = math.ceil(2*half / pitch)
head_start = -head_count*pitch/2
panel_bay(head_start, head_count)
for y in (-half + 0.10, -0.025, half - 0.15):
    B(0.12, 1.97, y, y + 0.05, 0.002, 0.114, smoked, 0.004)
for y in (-half, half - 0.034):
    B(0.065, 2.025, y, y + 0.034, 0.066, 0.14, oak, 0.004)
for x in (0.025, 2.025):
    end_board = B(x, x + 0.04, -half, half, 0.066, 0.14, oak, 0.004)
for i in range(24):
    x = 0.069 + i * 0.0824
    B(x, x + 0.058, -half + 0.034, half - 0.034, 0.114, 0.14, oak, 0.002)
mattress = B(0.045, 2.045, -half + 0.02, half - 0.02, 0.14, 0.32, linen_w, 0.032, True)
mattress.name = f"Sunoko | {BED} x 200 mattress"
duvet = B(0.50, 2.055, -half + 0.012, half - 0.012, 0.285, 0.361, linen, 0.036, True)
throw = B(1.57, 1.92, -half + 0.008, half - 0.008, 0.352, 0.370, indigo, 0.009)
if POV:
    folds = bpy.data.textures.new("Linen | shallow folds", type="CLOUDS")
    folds.noise_scale, folds.noise_depth = 0.21, 1
    for cover in (duvet, throw):
        mesh = cover.modifiers.new("Fabric surface", "SUBSURF")
        mesh.subdivision_type, mesh.levels, mesh.render_levels = "SIMPLE", 3, 4
        ripple = cover.modifiers.new("Shared drape", "DISPLACE")
        ripple.texture, ripple.texture_coords, ripple.direction, ripple.strength = folds, "GLOBAL", "Z", 0.027
for y0, y1 in ((-half + 0.09, -0.028), (0.028, half - 0.09)):
    pillow = B(0.07, 0.49, y0, y1, 0.319, 0.429, linen_w, 0.05, True)
if VIEWS:
    wall_print("After rain", "after-rain.png", (0.032, 0, 1.385), 1.10)  # 6 mm behind the mount clears the oak
for y in (-half + 0.09, half - 0.09):
    B(0.016, 0.085, y - 0.014, y + 0.014, 0.670, 0.690, smoked)
    lantern(0.110, y, 0.680, 0.055, sz=1.3, watts=4, k=2350)
if NIGHT:
    for edge in (head_start + 0.010, -head_start - 0.012):        # old top-edge uplight now washes the plaster at the sides
        B(0.002, 0.006, edge, edge + 0.002, 0.025, min(C, H - 0.025), glow).visible_camera = False
    light((0.74, -0.12, H - 0.03), "SPOT", 17, 2700, 0.06, aim=(0.032, 0, 1.385), cone=54)
ungroup()

desk_wall, desk_dir, desk_y0 = (7.44, -1, 4.72) if LIVING_OFFICE else (0, 1, 6.60)
if L_RETURN:
    group(0, return_y)
elif WARDROBE_OFFICE:
    group(niche_end-side_fill, 4.02, math.pi/2)
else:
    group(desk_wall, desk_y0, math.pi if LIVING_OFFICE else 0)
desk_anchor = PARENT
desk_anchor.name = "Office | wardrobe niche" if WARDROBE_OFFICE else "Office | between fridge and sofa" if LIVING_OFFICE else "Office | window end"
if L_RETURN:
    desk_anchor.name = "Office | perpendicular return"
panel_bay(0.015, 5 if COMPACT_DESK else 6, B if LIVING_OFFICE else Bc, niche_oak)
top_front = 0.02+desk_depth
desk = B(0.12, top_front, 0, desk_width, 0.725, 0.75, walnut, 0.003)
desk.name = "Fitted walnut | 100 x 60" if COMPACT_DESK else "MITTZON | worktop"
if L_RETURN:
    desk.name = "Fitted walnut | 120 x 80 return"
if WALL_DESK:
    desk.name = "Wall-hung walnut | 120 x 80"
cable_strip = B(0.02, 0.12, 0, desk_width, 0.725, 0.75, walnut if LEGLESS else white, 0.003)
cable_strip.name = "Desk | rear cable strip"
B(0.047, 0.097, desk_width/2-0.20, desk_width/2+0.05, 0.75, 0.752, dark)
B(0.04, 0.10, desk_width-0.44, desk_width-0.20, 0.744, 0.751, felt)
if LEGLESS:
    if side_fill:
        for lo, hi in ((-side_fill, 0), (desk_width, desk_width+side_fill)):
            B(0.02, 0.58, lo, hi, 0.725, 0.75, walnut, 0.001).name = "Scribed walnut return"
    if WALL_DESK:                                                # the window pier carries the right-hand end as well
        B(0.045, 0.80, desk_width-0.018, desk_width, 0.690, 0.725, smoked, 0.002).name = "Desk | ledger on the west pier"
    if L_RETURN or WALL_DESK:
        # No outer cheek below the desktop: all three concealed brackets root into the long wall.
        B(-0.085, 0, 0.025, desk_width-0.025, 0.49, 0.726, oak).name = "Return | bracket backing (verify wall)"
        for ly in (0.036, desk_width/2, desk_width-0.036):
            B(-0.02, 0.045, ly-0.022, ly+0.022, 0.53, 0.723, graphite, 0.002)
        B(0.045, top_front-0.025, desk_width/2-0.015, desk_width/2+0.015, 0.696, 0.725, graphite, 0.002)
    else:
        for lo, hi in ((-side_fill, 0.061), (desk_width-0.061, desk_width+side_fill)):
            B(0.02, 0.58, lo, hi, 0.668, 0.696, smoked, 0.002).name = "Carcass | side ledger"
    B(0.014, 0.045, 0.024, desk_width-0.024, 0.692, 0.725, smoked, 0.002).name = "Carcass | rear ledger"
    for ly in (0.036, desk_width-0.036):
        B(0.045, top_front-0.025, ly-0.015, ly+0.015, 0.696, 0.725, graphite, 0.002).name = "Top | inset steel bearer"
    B(top_front-0.078, top_front-0.048, 0.051, desk_width-0.051, 0.696, 0.725, graphite, 0.002).name = "Top | recessed front rail"
    B(0.045, 0.14, 0.41, 0.83, 0.641, 0.681, graphite, 0.004).name = "Rear cable trough"
    for ly in (0.418, 0.816):
        B(0.027, 0.059, ly-0.007, ly+0.007, 0.679, 0.695, graphite, 0.001)
else:
    for ly in (0.07, 1.13):                                    # height-adjustable T-legs
        B(0.08, 0.78, ly - 0.03, ly + 0.03, 0, 0.035, white, 0.006)
        B(0.30, 0.36, ly - 0.025, ly + 0.025, 0.035, 0.45, white, 0.004)
        B(0.305, 0.355, ly - 0.02, ly + 0.02, 0.45, 0.69, white, 0.004)
        B(0.08, 0.76, ly - 0.022, ly + 0.022, 0.69, 0.725, white, 0.004)
    B(0.16, 0.20, 0.07, 1.13, 0.665, 0.705, white)
    B(0.08, 0.28, 0.45, 0.85, 0.56, 0.665, felt, 0.01)
offset = -0.065 if COMPACT_DESK else (0.14 if WARDROBE_OFFICE or WALL_DESK else 0)
if WALL_DESK:                                                    # both computers sit under the main screen, behind the desk mat
    macbook_and_mini(0.27, 0.60+offset)
else:
    mini_back = 0.105 if COMPACT_DESK else 0.13
    B(mini_back, mini_back+0.13, desk_width-0.16, desk_width-0.03, 0.75, 0.80, alu, 0.01)
if L_RETURN:
    offset = 0.04
if WALL_DESK:                                                    # its right edge meets the ultrawide's left end; all of it stays over the desk
    turn = math.radians(32)
    head = Vector((0.325, 0.318)) + 0.1815*Vector((math.sin(turn), -math.cos(turn)))
    upright_monitor(*head, turn)
    for hx, hy, yaw, root in ((0.188, 0.60+offset, 0, 0.60+offset),
                              (head.x-0.065*math.cos(turn), head.y-0.065*math.sin(turn), turn, 0.12)):
        group(0, root-0.14)
        PARENT.location.z = -0.12                                # wall plates stay hidden behind the panels, heads at 1.15 m
        monitor_arm(head=(hx, hy-root+0.14, 1.27), yaw=yaw)
        ungroup()
if WARDROBE_OFFICE or WALL_DESK:
    group(0, offset)
if COMPACT_DESK:
    group(-0.22, 0)                                              # move the inputs, not the wall arm, to the new working edge
B(0.46, 0.76, 0.20, 1.00, 0.75, 0.753, felt)                   # desk mat
B(0.58, 0.72, 0.43, 0.77, 0.753, 0.765, white, 0.003)          # keyboard, centred on the screen
if POV:
    B(0.585, 0.714, 0.438, 0.762, 0.764, 0.766, alu, 0.003)
    for row in range(6):
        x = 0.589 + row*0.021
        keys = [1]*15 if row < 5 else [1, 1, 1, 6, 1, 1, 1, 1, 1, 1]
        y = 0.443
        for width in keys:
            B(x, x+0.017, y, y+width*0.021-0.003, 0.766, 0.768, white, 0.002)
            y += width*0.021
B(0.56, 0.70, 0.82, 0.96, 0.753, 0.758, white, 0.002)          # trackpad
if COMPACT_DESK:
    ungroup()
if LEGLESS:
    setback = 0.05 if COMPACT_DESK else 0
    if not WALL_DESK:
        monitor_arm(setback)
    group(-0.025-setback, 0)
    PARENT.location.z, PARENT.name = 0.10, "Display | arm-mounted panel and light bar"
ultrawide(0.30, 0.60, math.pi, on_stand=not LEGLESS,
          face=code_screen("Main display | code", 172, ((0, 66), (66, 238), (238, 398)), 11, mirrored=True) if WALL_DESK else None)
# light bar on the screen's top edge (curved-screen kind): asymmetric beam onto the desk, so no glare on the gloss
B(0.30, 0.33, 0.35, 0.85, 1.245, 1.27, graphite, 0.008)
B(0.27, 0.31, 0.57, 0.63, 1.20, 1.25, graphite, 0.005)         # clip + counterweight behind the panel
if NIGHT and not OFF_DUTY:
    light((0.335, 0.60, 1.24), "SPOT", 10, 2700, 0.01, aim=(0.65, 0.60, 0.75), cone=70)
if LEGLESS:
    ungroup()
if WARDROBE_OFFICE or WALL_DESK:
    ungroup()
    if OFF_DUTY:
        screen.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0
if VIEWS and not OFFICE_STUDY:
    B(0.016, 0.20, 0.15, 1.05, 1.70, 1.73, oak, 0.003)
    for i, mat in enumerate((books[0], books[1], books[3])):
        B(0.03, 0.18, 0.22 + i * 0.034, 0.25 + i * 0.034, 1.73, 1.91 + i * 0.012, mat)
chair_x = (0.60 if OFF_DUTY else 1.00) if WARDROBE_OFFICE else 1.12
if COMPACT_DESK:
    chair_x -= 0.20
if WALL_DESK:
    # With no legs in the way the chair tucks right in; the walkthrough parks it, since passing the foot of the bed needs that gap.
    chair = soji(*((0.60, 0.60+offset, math.pi) if WALK else (1.10, 0.60+offset, math.pi-0.45)))
else:
    chair = mirra2(chair_x, 0.60+offset, math.pi)
    chair.name = "Mirra 2"
ungroup()
bpy.context.view_layer.update()
assert sofa_art.location.z - sofa_art.dimensions.z/2 > 0.90 and sofa_y + sofa_art.dimensions.y/2 < 7.14  # headrests / radiator
wardrobe_face = wardrobe_plinth.location.y + wardrobe_plinth.dimensions.y/2
foot = end_board.matrix_world.translation.x - end_board.dimensions.x/2
bed_start = end_board.matrix_world.translation.y - end_board.dimensions.y/2
bed_end = bed_start + end_board.dimensions.y
assert abs(foot - 1.235) < 1e-4
if not WARDROBE_OFFICE:
    assert drawer.location.x + drawer.dimensions.x/2 < foot
assert pillow.matrix_world.translation.x > mattress.matrix_world.translation.x > foot
assert (mattress.dimensions - Vector((2.0, BED/100, 0.18))).length < 1e-4
assert abs(mattress.location.z + mattress.dimensions.z/2 - 0.32) < 1e-4
chair_pts = [o.matrix_world @ Vector(v) for o in chair.children_recursive if o.type == "MESH" for v in o.bound_box]
if L_RETURN:
    corners = [o.matrix_world @ Vector(v) for o in (desk, cable_strip) for v in o.bound_box]
    front, end = max(v.x for v in corners), max(v.y for v in corners)
    assert abs(front-min(v.x for v in corners)-desk_depth) < 1e-4 and abs(end-min(v.y for v in corners)-desk_width) < 1e-4
    assert abs(end-wardrobe_face-0.62) < 1e-4 and abs(min(v.y for v in corners)-return_y) < 1e-4
    assert max(p.y for p in chair_pts) < bed_start and min(p.y for p in chair_pts) > 4.28 and max(p.x for p in chair_pts) < clothes_start-0.02
elif WARDROBE_OFFICE:
    corners = [o.matrix_world @ Vector(v) for o in (desk, cable_strip) for v in o.bound_box]
    nose = max(v.y for v in corners)
    assert abs(nose-min(v.y for v in corners)-desk_depth) < 1e-4
    assert abs(max(v.x for v in corners)-min(v.x for v in corners)-desk_width) < 1e-4
    assert abs(nose-wardrobe_face-(desk_depth-0.56)) < 1e-4 and abs(bed_start+bed_end-4.84-7.69) < 1e-4
    assert abs(min(v.x for v in corners)-0.02-side_fill) < 1e-4 and max(v.x for v in chair_pts) < foot
elif LIVING_OFFICE:
    assert abs((bed_start - wardrobe_face) - (7.69 - bed_end)) < 1e-4 and bed_start - wardrobe_face > 0.72
    d = desk.matrix_world.translation
    assert abs(d.x - desk.dimensions.x/2 - 6.62) < 1e-4 and 2.45 < d.y - 0.60 < d.y + 0.60 < SY + LS
    assert min(p.x for p in chair_pts) > DX and max(p.y for p in chair_pts) < SY + LS
else:
    assert abs(bed_start - wardrobe_face - 0.54) < 1e-4
    assert desk.matrix_world.translation.x + desk.dimensions.x/2 < foot and bed_end <= 7.69 - 0.90
    assert min(p.y for p in chair_pts) > bed_end + 0.08
# ponytail: sample both bays just below the ceiling (or cut plane); matching ribs alone don't prove full height.
dg = bpy.context.evaluated_depsgraph_get()
if LEGLESS:
    for ly in (0.07, desk_width-0.07):
        here = desk_anchor.matrix_world @ Vector((0.33, ly, 0.664))
        hit, p, *_ = scene.ray_cast(dg, here, Vector((0, 0, -1)))
        assert hit and abs(p.z - 0.002) < 0.001, "Floor under the former T-legs must remain clear"
    if VIEWS:
        screen_group = bpy.data.objects["Display | arm-mounted panel and light bar"]
        bounds = [o.matrix_world @ Vector(v) for o in screen_group.children_recursive if o.type == "MESH" for v in o.bound_box]
        if L_RETURN:
            assert max(p.x for p in bounds) < 0.534 and return_y < min(p.y for p in bounds) < max(p.y for p in bounds) < return_y+desk_width
        elif WALL_DESK:
            def span(*names):
                pts = [o.matrix_world @ Vector(v) for n in names for o in (bpy.data.objects[n],) for v in o.bound_box]
                return [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]
            top, upright = span(desk.name, cable_strip.name), span("Upright display | 27 inch")
            computers = span("MacBook Pro | base", "MacBook Pro | lid", "Mac mini")
            assert abs(top[0][1]-top[0][0]-0.80) < 1e-4 and abs(top[1][1]-top[1][0]-1.20) < 1e-4, "Desk stays 120 x 80"
            assert upright[2][1]-upright[2][0] > 0.60 and upright[2][0] > top[2][1]+0.08 and top[1][0] < upright[1][0] < upright[1][1] < min(p.y for p in bounds)+0.02
            assert max(p.y for p in bounds) < top[1][1] and computers[2][0] >= 0.75 and computers[2][1] < min(p.z for p in bounds)-0.10
            assert min(p.y for p in bounds) < computers[1][0] and computers[1][1] < max(p.y for p in bounds), "Both computers under the main screen"
            assert max((o.matrix_world @ Vector(v)).z for o in chair.children if "arm pad" in o.name for v in o.bound_box) < 0.690, "Arms tuck under the desk"
        else:
            assert max(p.y for p in bounds) < 4.534 and min(p.x for p in bounds) > 0.02 and max(p.x for p in bounds) < niche_end
        assert max(p.z for p in bounds) < 1.61
if COMPACT_DESK or L_RETURN:
    assert bpy.data.objects.get("Window wardrobe | 60 x 60") is None
    for x, y in ((0.08, 7.25), (0.32, 7.45), (0.60, 7.74)):
        hit, p, *_ = scene.ray_cast(dg, Vector((x, y, 2.0)), Vector((0, 0, -1)))
        assert hit and abs(p.z-0.002) < 1e-4, "Former window-side cabinet footprint must be open floor"
if WINDOW_WARDROBE:
    for angle in range(0, 91, 5):
        window_hinge.rotation_euler.z = -math.radians(angle)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(v) for o in window_cabinet.children_recursive if o.type == "MESH" for v in o.bound_box]
        assert min(p.x for p in pts) > 0 and max(p.x for p in pts) < 0.83-0.20     # side wall and window reveal
        assert foot-max(p.x for p in pts) > 0.60 and min(p.y for p in pts)-max(p.y for p in chair_pts) > 1.15
    window_hinge.rotation_euler.z = -math.pi/2 if WARDROBE_OPEN else 0
    bpy.context.view_layer.update()
for offset, depth in ((0.024, 0.016), (0.042, 0.011), (pitch, 0.008), (1.5*pitch, 0.016)):
    for anchor, start in ((head_anchor, head_start), (desk_anchor, 0.015)):
        matrix = anchor.matrix_world
        h = min(C-0.01, 1.47 if FITTED_OFFICE else 1.85) if WARDROBE_OFFICE and anchor == desk_anchor else C-0.01
        hit, p, _, _, face, _ = scene.ray_cast(dg, matrix @ Vector((0.04, start+offset, h)), matrix.to_3x3() @ Vector((-1, 0, 0)))
        wood = niche_oak if anchor == desk_anchor else panel_oak
        assert hit and abs((matrix.inverted() @ p).x-depth) < 1e-4 and face.active_material == (smoked if offset == pitch else wood)
# A vertical ray beside the drain must find the basin floor, not the worktop or an uncut cabinet.
hit, surface, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((sink_x + 0.09, 0.30, 1.02)), Vector((0, 0, -1)))
assert hit and abs(surface.z - 0.755) < 0.001, surface
if PENINSULA:
    # Verify 2.30 x 2.40 m kitchen footprint, divider wall, cracked dishwasher, peninsula, rug and clearances.
    assert len(pen_stools) == PENINSULA
    assert abs(pen_top.location.z + pen_top.dimensions.z / 2 - 0.920) < 1e-4
    assert abs(pen_wall - pen_out - (1.402 if PENINSULA == 4 else 1.922)) < 1e-4
    assert pen_out - 3.88 >= (2.13 if PENINSULA == 4 else 1.61), "Expanded main corridor past TV console"
    assert pen_out > 5.14 + (0.85 if PENINSULA == 4 else 0.35), "Peninsula stops short of hall-storage line"
    stool_pts = [o.matrix_world @ Vector(v) for s in pen_stools for o in s.children_recursive if o.type == "MESH" for v in o.bound_box]
    assert min(p.y for p in stool_pts) - (k_y1 + 0.12) > 0.36, "Clearance behind kitchen-side stools to 2.40 m divider wall"
    assert (SY + LS) - max(p.y for p in stool_pts) > 0.59, "Clearance to sofa arm"
    assert min(p.x for p in stool_pts) > pen_out + 0.045 + 0.08 and max(p.x for p in stool_pts) < pen_wall - 0.12
    # Confirm divider wall at Y=2.28..2.40 (full 2.40 m kitchen) and open floor past it at Y=2.50.
    hit, p, _, _, face, _ = scene.ray_cast(dg, Vector((7.10, 2.55, 0.50)), Vector((0, -1, 0)))
    assert hit and abs(p.y - 2.40) < 1e-3 and face.active_material == plaster, "Plaster divider wall at 2.40 m"
    hit, p, *_ = scene.ray_cast(dg, Vector((7.10, 2.46, 2.0)), Vector((0, 0, -1)))
    assert hit and abs(p.z - 0.002) < 1e-4, "Open oak floor between divider wall and rug"
    # Confirm cracked 45 cm dishwasher door sits on the far side of the sink (away from the fridge) and clears the hob counter.
    dw_pts = [dw_door.matrix_world @ Vector(v) for v in dw_door.bound_box]
    assert max(p.y for p in dw_pts) > 0.82 and min(p.x for p in dw_pts) >= 6.34 and max(p.x for p in dw_pts) <= 6.79
    assert 5.74 < sink_x < min(p.x for p in dw_pts), "Sink separates fridge and dishwasher"
    # Confirm flatweave protective rug extends >=25 cm past tucked stool backs (>=33 cm past rear legs) and clears wall/lamp/sofa.
    assert rug_y0 > 2.40 + 0.10 and rug_y1 < 4.46 and rug_x0 > 5.14 and rug_x1 < pen_wall
    assert min(p.y for p in stool_pts) - rug_y0 > 0.24 and rug_y1 - max(p.y for p in stool_pts) > 0.24

# ---------- light: west sun, late afternoon ----------
el, az = math.radians(24), math.radians(255)  # azimuth from north, clockwise
to_sun = Vector((math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), math.sin(el)))
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
scene.collection.objects.link(sun)
sun.data.energy, sun.data.color, sun.data.angle = 5.5, (1.0, 0.83, 0.65), math.radians(1.5)
sun.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()

world = bpy.data.worlds.new("sky")
scene.world = world
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.62, 0.74, 0.95, 1), 0.65
if POV and not NIGHT:
    N, L = world.node_tree.nodes, world.node_tree.links
    sky = N.new("ShaderNodeTexSky")
    sky.sun_disc, sky.sun_elevation, sky.sun_rotation = False, el, math.atan2(to_sun.y, to_sun.x)
    L.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.19
    # Keep physical sky illumination, but show an anonymous atmospheric gradient rather than a false site view.
    direction, axes, height = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeMath")
    height.operation = "MULTIPLY_ADD"
    height.inputs[1].default_value = height.inputs[2].default_value = 0.5
    L.new(direction.outputs["Normal"], axes.inputs[0])
    L.new(axes.outputs["Z"], height.inputs[0])
    haze = N.new("ShaderNodeValToRGB")
    ramp = haze.color_ramp
    ramp.elements[0].color, ramp.elements[1].color = (0.25, 0.29, 0.31, 1), (0.35, 0.59, 0.85, 1)
    ramp.elements.new(0.48).color = (0.77, 0.81, 0.80, 1)
    ramp.interpolation = "EASE"
    L.new(height.outputs[0], haze.inputs[0])
    outside, mx = N.new("ShaderNodeBackground"), N.new("ShaderNodeMixShader")
    outside.inputs["Strength"].default_value = 1.65
    L.new(haze.outputs[0], outside.inputs["Color"])
    path, seen = N.new("ShaderNodeLightPath"), N.new("ShaderNodeMath")
    seen.operation = "MAXIMUM"
    L.new(path.outputs["Is Camera Ray"], seen.inputs[0])
    L.new(path.outputs["Is Glossy Ray"], seen.inputs[1])
    L.new(seen.outputs[0], mx.inputs[0])
    L.new(bg.outputs[0], mx.inputs[1])
    L.new(outside.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["World Output"].inputs["Surface"])
if NIGHT:  # blue hour: deep-blue sky, a faint cool moon on the same bearing
    sun.data.energy, sun.data.color = 0.05, (0.65, 0.75, 1.0)
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.03, 0.05, 0.12, 1), 0.35

# ---------- camera: orthographic iso from south-east ----------
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type, cam.data.ortho_scale = "ORTHO", 13.2
cam.data.shift_x, cam.data.shift_y = 0.025, 0.035
e = math.radians(40)
view = Vector((math.cos(e) / math.sqrt(2), math.cos(e) / math.sqrt(2), -math.sin(e)))
target = Vector((3.75, 4.55, 0.6))
cam.location = target - view * 40
cam.rotation_euler = view.to_track_quat("-Z", "Y").to_euler()
cam.data.clip_end = 200
if TOP:  # terrace up, north right; pendant hidden so the dining table reads
    cam.location, cam.rotation_euler = (3.72, 4.6, 30), (0, 0, 0)
    cam.data.ortho_scale, cam.data.shift_x, cam.data.shift_y = 10.6, 0, 0
    for o in pendant + caps:
        o.hide_render = o.type != "LIGHT"                          # its bulb stays on at night
if VIEWS:
    cam.data.type, cam.data.lens, cam.data.clip_start = "PERSP", 20 if WALK else 18, 0.05
    cam.data.shift_x = cam.data.shift_y = 0

FPS = 24
KEYS = [  # walkthrough stops (time s, eye, look-at)
    (0.0, (3.70, 0.40, 1.62), (3.80, 3.60, 1.40)),   # front door, down the hall
    (3.2, (3.75, 2.15, 1.62), (5.40, 4.50, 1.20)),   # hall opens up on the right: dining, sofa, terrace light
    (5.5, (3.25, 3.30, 1.62), (2.00, 6.60, 1.20)),   # bear left to the bedroom (a dead end, so it comes first)
    (6.9, (2.80, 3.75, 1.62), (0.60, 6.40, 1.00)),   # doorway: bed, desk + window beyond
    (8.7, (2.70, 4.84, 1.62), (0.70, 5.85, 1.03)),
    (9.4, (2.38, 4.87, 1.62), (1.565, 5.391, 1.365)), # centre of the dressing aisle
    (11.25, (1.27, 4.87, 1.62), (0.799, 5.722, 1.390)),
    (11.9, (1.00, 4.87, 1.62), (0.30, desk_y0 + 0.60, 1.08)),
    (16.8, (0.71, 5.94, 1.62), (3.27, yc, 1.38)),     # across the platform to the full-height panel
    (19.25, (0.96, 4.93, 1.62), (2.80, 4.45, 1.35)),  # back around the foot
    (19.75, (1.21, 4.87, 1.62), (2.115, 4.466, 1.483)),
    (21.6, (2.34, 4.87, 1.62), (2.494, 3.886, 1.530)),
    (22.4, (2.72, 4.75, 1.62), (2.95, 2.20, 1.40)),  # out the door
    (24.9, (2.85, 3.45, 1.62), (6.80, 2.00, 1.10)),  # lobby: kitchen + dining ahead
    (28.8, (4.25, 3.40, 1.62), (4.90, 7.80, 1.15)),  # long view: TV wall left, sofa right, terrace ahead
    (32.2, (4.55, 5.25, 1.62), (6.90, 6.40, 0.95)),  # sofa, chaise, corner radiator
    (34.3, (4.95, 6.35, 1.62), (5.45, 9.60, 1.15)),  # terrace, whole slider in frame
    (35.9, (4.95, 6.35, 1.62), (5.45, 9.60, 1.15)),  # hold
]
if PENINSULA and WALK:  # hall, kitchen, peninsula, living room to the terrace door, back past the TV wall, bedroom, new desk
    KEYS = [(t, (x, y, eye_height), look) for t, (x, y), look in (
        (0.0, (3.70, 0.42), (4.05, 4.20, 1.30)),
        (2.6, (3.78, 2.05), (5.30, 4.60, 1.20)),
        (4.4, (4.60, 2.62), (6.60, 1.20, 1.15)),      # kitchen
        (5.9, (4.90, 2.78), (6.60, 1.45, 1.10)),
        (7.9, (4.68, 3.95), (6.70, 4.00, 1.05)),      # along the peninsula
        (9.8, (4.58, 5.15), (6.90, 6.35, 1.10)),      # sofa and print
        (11.9, (4.82, 6.45), (5.45, 9.50, 0.75)),     # terrace
        (12.9, (4.92, 6.60), (5.40, 9.60, 0.75)),
        (15.1, (4.98, 6.55), (3.50, 6.55, 1.25)),     # turn left past the TV wall
        (17.3, (4.80, 6.00), (5.40, 2.95, 1.05)),     # peninsula and kitchen from the living side
        (18.9, (4.52, 4.85), (5.20, 2.00, 1.10)),
        (20.7, (4.14, 3.72), (2.70, 3.35, 1.30)),
        (22.3, (3.36, 3.40), (2.75, 5.30, 1.20)),
        (23.5, (2.80, 3.75), (2.20, 6.50, 1.10)),     # bedroom door
        (25.0, (2.66, 4.70), (1.00, 7.00, 1.00)),
        (26.6, (1.90, 4.87), (1.75, 7.20, 1.00)),     # dressing aisle
        (27.7, (1.30, 4.88), (2.60, 6.60, 0.95)),
        (28.9, (0.95, 5.14), (3.27, 6.10, 1.05)),     # headwall across the bed
        (30.7, (0.99, 6.02), (0.42, 7.20, 1.05)),     # desk
        (31.7, (1.0275, 6.52), (0.34, 7.25, 1.12)),   # the pinch: 41.5 cm between desk edge and platform
        (32.4, (1.04, 6.84), (0.32, 7.28, 1.12)),
        (33.1, (1.18, 7.03), (0.32, 7.28, 1.10)),
        (35.0, (2.05, 7.22), (0.30, 7.20, 1.00)),     # both screens from behind the chair
        (36.5, (2.05, 7.22), (0.30, 7.20, 1.00)),
    )]


def walk(t):
    """Eye + look-at at time t: Catmull-Rom/Hermite through KEYS on (eye, heading, pitch), so turns stay even."""
    ks, h0 = [], 0.0
    for tk, e, l in KEYS:
        d = Vector(l) - Vector(e)
        h = math.atan2(d.y, d.x)
        h0 = h + 2 * math.pi * round((h0 - h) / (2 * math.pi))  # unwrap: always the shortest turn
        ks.append((tk, (*e, h0, math.atan2(d.z, d.xy.length))))
    i = max(j for j in range(len(ks) - 1) if ks[j][0] <= t)
    h, s = ks[i + 1][0] - ks[i][0], (t - ks[i][0]) / (ks[i + 1][0] - ks[i][0])

    def m(j):  # finite-difference tangent, zero at the ends = ease in/out; a repeated last stop is a true hold
        if j in (0, len(ks) - 1) or ks[j][1] == ks[j + 1][1]:
            return (0,) * 5
        return [(a - b) / (ks[j + 1][0] - ks[j - 1][0]) for a, b in zip(ks[j + 1][1], ks[j - 1][1])]
    w = (2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, 3 * s**2 - 2 * s**3, s**3 - s**2)
    x, y, z, hd, p = (w[0] * a + w[1] * h * b + w[2] * c + w[3] * h * d
                      for a, b, c, d in zip(ks[i][1], m(i), ks[i + 1][1], m(i + 1)))
    return (x, y, z), (x + math.cos(hd) * math.cos(p), y + math.sin(hd) * math.cos(p), z + math.sin(p))


assert all((Vector(walk(k[0])[0]) - Vector(k[1])).length < 1e-9 for k in KEYS)  # path hits every stop

# ---------- render ----------
r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = (1200, 1000) if PREVIEW else (2400, 2000)
if TOP:
    r.resolution_x, r.resolution_y = r.resolution_y, r.resolution_x
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "METAL"
scene.cycles.device = "GPU"
scene.cycles.samples = 48 if PREVIEW else (160 if (OFFICE_STUDY or PENINSULA) else 384)
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
r.image_settings.file_format = "PNG"
r.use_stamp_filename = False  # keep the .blend path (and the user's home folder) out of the PNG metadata
shots = {"render_topdown" if TOP else "render_isometric": None}
if (WINDOW_WARDROBE or COMPACT_DESK or L_RETURN) and TOP:
    shots["render_bedroom_topdown"] = None
if PENINSULA and TOP:
    shots["render_kitchen_topdown"] = None
if VIEWS:
    scene.view_settings.exposure = 1.0
    r.resolution_y = r.resolution_x * 2 // 3
if NIGHT:  # camera white-balanced to 3500 K like a night interior shot: 2700 K reads warm white, the sky deep blue
    vs = scene.view_settings
    vs.use_white_balance, vs.white_balance_temperature, vs.exposure = True, 3500, -1.0 if VIEWS else -0.4
if VIEWS:
    shots = {"render_living_tv": ((7.2, TY - 0.05, 1.35), (3.45, TY + 0.1, 1.0)),
             "render_sofa": ((3.66, 6.55, 1.14), (7.23, 6.18, 0.82)),
             "render_living_length": ((3.95, 2.3, 1.55), (4.55, 7.8, 1.3)),   # the 5.9 m run, like the living-room photo
             "render_bedroom": ((0.13, 4.89, 1.12), (2.65, 6.48, 0.81)),
             "render_bedroom_joinery": ((0.09, yc - 0.03, 1.00), (3.27, yc, 0.74)),
             "render_bedroom_office": ((2.64, 4.64, 1.51), (1.67, 7.65, 1.04)),
             "render_dining": ((5.20, 7.12, 1.55), (6.02, 1.0, 1.12)),
             "render_kitchen": ((4.99, 3.03, 1.60), (6.55, 1.00, 1.39)),
             "render_entrance": ((3.25, 2.8, 1.55), (4.45, 0.7, 1.0))}
    if POV:
        cam.data.sensor_fit, cam.data.sensor_width, cam.data.lens = "HORIZONTAL", 36, 32
        r.resolution_x, r.resolution_y = (960, 640) if PREVIEW else (2160, 1440)
        r.image_settings.file_format, r.image_settings.quality = "JPEG", 94
        r.use_persistent_data = True
        scene.cycles.samples = 32 if PREVIEW else 160
        scene.view_settings.look = "None"
        scene.view_settings.use_white_balance = True
        scene.view_settings.white_balance_temperature = 3500 if NIGHT else 5200
        scene.view_settings.exposure = -0.15 if NIGHT else 0.85
        shots = {}
        poses = (
            ("01_entry", (3.65, 0.48), (4.35, 4.22, 1.32)),
            ("01b_entry_storage", (3.48, 2.78), (4.33, 1.09, 1.00)),
            ("02_laundry", (3.95, 1.60), (2.32, 1.57, 0.75)),
            ("03_bath", (1.52, 3.28), (0.74, 1.54, 0.69)),
            ("04_vanity", (1.45, 2.26), (0.18, 2.99, 0.94)),
            ("05_living_length", (4.03, 2.05), (5.15, 7.62, 1.22)),
            ("06_dining", (4.83, 6.95), (5.90, 2.27, 1.12)),
            ("07_kitchen", (4.65, 3.11), (6.46, 1.02, 1.21)),
            ("08_sofa", (4.20, 7.31), (6.79, 5.69, 1.02)),
            ("09_tv_wall", (6.67, 4.30), (3.54, 6.20, 1.13)),
            ("10_bedroom_entry", (2.75, 4.56), (1.36, 6.99, 1.08)),
            ("11_bedroom", (0.47, 4.96), (2.63, 6.05, 0.86)),
            ("12_office", (2.99, 7.43), (0.62, 6.79, 0.71)),
            ("12b_wardrobe", (0.57, 6.29), (1.56, 4.54, 1.00)),
            ("13_terrace", (4.04, 9.04), (6.75, 8.78, 0.98)),
            ("14_terrace_return", (5.04, 8.25), (5.27, 4.20, 1.08)),
        )
        if LIVING_OFFICE:
            poses = (
                ("01_living_office", (4.20, 7.31), (6.99, 4.07, 1.02)),
                ("02_terrace_route", (5.04, 8.25), (5.27, 4.20, 1.08)),
                ("03_from_entry", (3.55, 2.41), (6.81, 4.80, 1.00)),
                ("04_bedroom", (0.43, 7.08), (2.80, 5.94, 0.80)),
                ("05_window_corner", (2.75, 4.56), (1.36, 6.99, 1.08)),
            )
        elif WARDROBE_OFFICE:
            poses = (
                ("01_wardrobe_office", (1.04, 7.52), (1.10, 4.40, 1.35)),
                ("02_bed_and_office", (2.80, 7.45), (1.10, 4.85, 0.88)),
                ("03_bedroom", (0.40, 5.96), (2.79, 6.21, 0.95)),
                ("04_living", (4.20, 7.31), (6.99, 4.07, 1.02)),
            )
            if FITTED_OFFICE:
                poses = (*poses[:2], ("03_arm_detail", (1.86, 5.19), (0.63, 4.32, 1.15)))
            if COMPACT_DESK:
                poses = (*poses[:2], ("03_window_corner", (2.85, 4.75), (0.77, 7.38, 1.29)))
            if WINDOW_WARDROBE:
                poses = (("01_window_wardrobe", (2.85, 4.75), (0.77, 7.38, 1.29)),
                         ("02_hanging_bay", (0.97, 5.78), (0.37, 7.40, 1.35)))
            if L_RETURN:
                poses = (("01_l_return", (2.80, 7.45), (0.91, 4.56, 1.12)),
                         ("02_side_wall", (2.94, 5.10), (0.20, 4.72, 1.15)))
        if PENINSULA:
            poses = (
                ("01_peninsula", (4.76, 6.90), (6.10, 2.55, 1.24)),
                ("02_from_entry", (3.85, 2.30), (6.20, 3.45, 1.12)),
                ("03_from_kitchen", (5.95, 1.50), (5.95, 4.40, 1.12)),
                ("04_corridor", (4.45, 5.20), (6.55, 2.95, 1.18)),
            )
            if WALL_DESK:
                poses += (("05_office", (2.99, 7.43), (0.62, 6.79, 0.71)),  # same spot as 12_office in the standing tour
                          ("06_office_side", (0.90, 4.87), (0.55, 7.20, 0.78)))

        def standing(label, x, y, reach):
            """Eye level above the floor here. Everything up to the crown has to be clear over the whole footprint, not just at the eye."""
            for dx, dy in [(reach*math.cos(i*math.tau/8), reach*math.sin(i*math.tau/8)) for i in range(8)] + [(0, 0)]:
                ok, p, normal, *_ = scene.ray_cast(dg, Vector((x+dx, y+dy, eye_height+0.12)), Vector((0, 0, -1)), distance=eye_height+0.18)
                assert ok and -0.025 <= p.z <= 0.035 and normal.z > 0.98, (label, dx, dy, p)
            return p.z + eye_height

        if WALK:
            poses = ()
            for i in range(round(KEYS[-1][0]*6) + 1):                # six body checks a second; 40 cm wide, the desk/bed gap allows no more
                standing(f"walkthrough at {i/6:.1f} s", *walk(i/6)[0][:2], 0.20)
        for name, (x, y), aim in poses:
            # ponytail: sample a 44 cm standing footprint, not just an eye hovering above a table or bed.
            shots[name] = ((x, y, standing(name, x, y, 0.22)), aim)
        # Binding the stops to timeline markers also makes the saved .blend a browsable set of still cameras.
        pov_frames = {name: i for i, name in enumerate(shots, 1)}
        scene.frame_end = len(shots)
        for name, (eye, target) in shots.items():
            idx = pov_frames[name]
            view = cam if idx == 1 else bpy.data.objects.new(name, cam.data)
            if idx != 1:
                scene.collection.objects.link(view)
            view.name = "Standing | " + name
            view.location = eye
            view.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
            scene.timeline_markers.new(name, frame=idx).camera = view
    if WALK:  # frames go to walk/; existing ones are skipped so a killed run resumes (delete walk/ after path edits)
        r.resolution_x, r.resolution_y = (640, 360) if PREVIEW else (1920, 1080)
        r.image_settings.file_format, cam.data.lens = "PNG", 20
        scene.cycles.samples, scene.cycles.denoising_use_gpu = 16 if PREVIEW else 24, True  # 24 denoised samples match 256 at video size
        r.use_persistent_data = True  # only the camera moves between frames
        r.fps, r.use_motion_blur, r.motion_blur_shutter = FPS, True, 0.5  # 180-degree shutter: pans blur instead of strobing
        step, last, turn = FPS if PREVIEW else 1, round(KEYS[-1][0] * FPS), Euler()
        for f in range(last + 1):
            eye, look = walk(f / FPS)
            turn = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler("XYZ", turn)  # stay continuous for the blur
            cam.location, cam.rotation_euler = eye, turn
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)
        if PENINSULA and not NIGHT:                              # eyes adapt on the way into the dimmer bedroom
            for t, ev in ((22.3, 0.85), (25.5, 1.30)):
                scene.view_settings.exposure = ev
                scene.keyframe_insert("view_settings.exposure", frame=round(t * FPS))
        shots = {f"walk/{f:04d}": f for f in range(0, last + 1, step)}
if "only" in OPT:  # e.g. --only=bedroom renders render_bedroom + render_bedroom_office
    shots = {k: v for k, v in shots.items() if any(s in k for s in OPT["only"].split(","))}
for name, pose in shots.items():
    if name == "render_bedroom_topdown":
        cam.location.x, cam.location.y, cam.data.ortho_scale = 1.565, 5.98, 4.42
        r.resolution_x, r.resolution_y = (750, 860) if PREVIEW else (1500, 1720)
    elif name == "render_kitchen_topdown":
        cam.location.x, cam.location.y, cam.data.ortho_scale = 5.55, 3.25, 6.20
        r.resolution_x, r.resolution_y = (800, 900) if PREVIEW else (1600, 1800)
    if WALK:
        scene.frame_set(pose)
    elif POV:
        scene.frame_set(pov_frames[name])
        if WARDROBE_OFFICE or PENINSULA:                        # same horizontal field; include upper joinery and stool feet
            width, height = {"01_wardrobe_office": (1, 1), "02_bed_and_office": (5, 4),
                             "01_l_return": (5, 4), "02_side_wall": (1, 1),
                             "01_window_wardrobe": (1, 1), "03_window_corner": (1, 1), "02_hanging_bay": (4, 5),
                             "01_peninsula": (5, 4), "04_corridor": (5, 4)}.get(name, (3, 2))
            r.resolution_y = r.resolution_x * height // width
    elif pose:
        cam.location = pose[0]
        cam.rotation_euler = (Vector(pose[1]) - Vector(pose[0])).to_track_quat("-Z", "Y").to_euler()
        long_edge = 1200 if PREVIEW else 2400
        portrait = name == "render_dining"
        r.resolution_x, r.resolution_y = (long_edge*3//4, long_edge) if portrait else (long_edge, long_edge*2//3)
        if name == "render_bedroom_joinery":
            r.resolution_y = long_edge
        cam.data.lens = {"render_dining": 38, "render_bedroom_joinery": 22}.get(name, 18)
        if not NIGHT:
            scene.view_settings.use_white_balance = name in ("render_kitchen", "render_dining")
            scene.view_settings.white_balance_temperature = 4650
    r.filepath = os.path.join(REN, ("preview_" if PREVIEW else "") + name + SUF + (".jpg" if POV and not WALK else ".png"))
    if name in ("render_bedroom_joinery", "11_bedroom", "01_living_office", "01_wardrobe_office", "01_window_wardrobe", "01_l_return", "01_peninsula") and not PREVIEW and not SUF:
        r.filepath = "//" + os.path.relpath(r.filepath, OUT)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.object.select_all(action="DESELECT")
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.color_type = "TEXTURE"
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, os.path.basename(REN) + ".blend"), relative_remap=False)
    if WALK and os.path.exists(r.filepath):
        continue
    bpy.ops.render.render(write_still=True)
    print("saved", r.filepath)
if WALK:  # encode with Blender's bundled FFmpeg (no system ffmpeg on this Mac)
    wd = os.path.join(REN, ("preview_" if PREVIEW else "") + "walk")
    frames = sorted(f for f in os.listdir(wd) if f[4:] == SUF + ".png")   # 0123.png, 0123_night.png, 0123_bed140.png
    ed = bpy.data.scenes.new("edit")
    ed.view_settings.view_transform = "Standard"  # frames are already AgX-graded
    st = ed.sequence_editor_create().strips.new_image("walk", os.path.join(wd, frames[0]), 1, 1)
    for f in frames[1:]:
        st.elements.append(f)
    er = ed.render
    ed.frame_end, er.fps, er.resolution_x, er.resolution_y = len(frames), FPS // step, r.resolution_x, r.resolution_y
    er.image_settings.media_type, er.image_settings.file_format = "VIDEO", "FFMPEG"
    er.ffmpeg.format, er.ffmpeg.codec, er.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
    er.filepath = os.path.join(REN, ("preview_" if PREVIEW else "") + "walkthrough" + SUF + ".mp4")
    bpy.ops.render.render(animation=True, scene=ed.name)
    print("saved", er.filepath)
