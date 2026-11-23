"""Modern Japanese apartment: sunoko bed, ink on washi, cast concrete furniture.

Run:  blender -b -P apartment.py            (final, 2400x2000)
      blender -b -P apartment.py -- --preview
      blender -b -P apartment.py -- --top      (plan view, oriented like the floor plan)
      blender -b -P apartment.py -- --views    (eye-level interiors, including a face-on bedroom joinery view)
      blender -b -P apartment.py -- --walk     (eye-level walkthrough -> walk/ frames -> walkthrough.mp4)
      add --night to any of these: blue hour, warm lamps + LEDs on, writes *_night.png
      add --bed=140 for a narrower platform instead of the 160; --only=bedroom renders a subset
Images go to renders/bed-at-window/. The final daytime joinery view also saves the full-height .blend.
Coords in metres from the floor plan: X = north (plan right), Y = west (plan up,
windows), Z = up. Far walls (west facade + north wall) are full height, the rest
are cut at C so the furniture reads, Sims-style.
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector

PREVIEW = "--preview" in sys.argv
TOP = "--top" in sys.argv
WALK = "--walk" in sys.argv
VIEWS = "--views" in sys.argv or WALK  # full-height walls + ceiling
NIGHT = "--night" in sys.argv
OPT = dict(a[2:].split("=", 1) for a in sys.argv if a.startswith("--") and "=" in a)
BED = int(OPT.get("bed", 160))
if BED not in (140, 160):
    raise ValueError("--bed must be 140 or 160 (mattress width in cm)")
SUF = (f"_bed{BED}" if BED != 160 else "") + ("_night" if NIGHT else "")
OUT = os.path.dirname(os.path.abspath(__file__))
REN = os.path.join(OUT, "renders", "bed-at-window")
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
    B(x0, x1, y0, y1, z0, z1, mat, bevel)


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


def window(x0, x1, z0, z1, f, y=7.93):
    m = (x0 + x1) / 2
    for a in ((x0, x0 + f, z0, z1), (x1 - f, x1, z0, z1), (x0, x1, z0, z0 + f),
              (x0, x1, z1 - f, z1), (m - f / 2, m + f / 2, z0, z1)):
        B(a[0], a[1], y - 0.04, y + 0.04, a[2], a[3], black)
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


def ultrawide(x, y, rz):  # ASUS ROG Swift OLED PG34WCDN: 34" 21:9, 1800R, 81.3 x 37.3 cm, tripod stand; faces local -X
    group(x, y, rz)
    for w, z0, z1, dx, mat in ((0.8128, 0.865, 1.238, 0.0, graphite), (0.797, 0.887, 1.23, -0.001, screen)):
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
    B(0.0, 0.05, -0.2, 0.2, 0.92, 1.17, graphite, 0.02)            # rear electronics housing
    B(0.045, 0.095, -0.035, 0.035, 0.765, 1.07, graphite, 0.01)    # height-adjustable neck
    B(0.03, 0.11, -0.045, 0.045, 0.75, 0.785, graphite, 0.01)      # hub
    for ex, ey in ((-0.12, 0.27), (-0.12, -0.27), (0.15, 0.0)):    # tripod feet, 27.6 cm deep overall
        dx, L = ex - 0.07, math.hypot(ex - 0.07, ey)
        B(0.07 + dx / 2 - L / 2, 0.07 + dx / 2 + L / 2, ey / 2 - 0.012, ey / 2 + 0.012, 0.75, 0.768, graphite, 0.005,
          rot=(0, 0, math.atan2(ey, dx)))
    ungroup()


# ---------- shell ----------
poly = [(0, 1.27), (1.84, 1.27), (1.84, 0), (7.44, 0), (7.44, 7.8), (0, 7.8)]
me = bpy.data.meshes.new("floor")
me.from_pydata([(x, y, 0.002) for x, y in poly], [], [list(range(len(poly)))])
obj(me, floor, (0, 0, 0))
B(-40, 40, -40, 40, -0.32, -0.3, ground)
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

window(0.83, 2.57, 0.37, 2.48, 0.06)   # sill/head heights read off the bedroom photo
window(4.03, 6.82, 0.0, 2.55, 0.08)    # slider head read off the living-room photo
radiator(2.66, 7)               # bedroom: pier between the partition and the window (developer plan)
radiator(7.14, 7, north=True)   # living: concrete north wall, in the window corner (developer plan)

# terrace 3.8 x 1.4
B(3.62, 7.74, 8.15, 9.5, -0.3, -0.02, tile)
B(3.62, 7.74, 9.44, 9.46, -0.02, 1.05, glass)
B(7.72, 7.74, 8.15, 9.44, -0.02, 1.05, glass)
B(3.62, 7.74, 9.42, 9.5, -0.02, 0.05, black)
B(5.9, 7.6, 9.05, 9.38, -0.02, 0.42, concrete, 0.01)
for i in range(8):
    SPH(6.0 + i * 0.2, 9.2, 0.62, 0.17, olive, 1.5)
lounge_chair(4.6, 8.8, -0.4)
plant(6.35, 8.6, 1.5, 0.32, 0.9, pot_r=0.22, leaves=olive, trunk=True, n=22)   # olive tree behind the fixed glass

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
# The reading light and radiator flank the print, which is centred on the 2.60 m sofa back.
CYL(7.12, 4.42, 0, 0.012, 0.13, black)
CYL(7.12, 4.42, 0.012, 0.98, 0.006, black, seg=8)
lantern(7.12, 4.42, 1.22, 0.18, sz=1.4, watts=30)
sofa_y = SY + LS + 1.30
sofa_art = wall_print("Ebb", "ebb.png", (7.422, sofa_y, 1.52), 1.60, math.pi)
if NIGHT:
    light((6.70, sofa_y, H - 0.025), "SPOT", 15, 2900, 0.06, aim=(7.42, sofa_y, 1.52), cone=72)

# ---------- dining ----------
# Ø90 table 13 cm from the developer plan's spot (5.73, 3.28): 89 cm to the entrance unit, 77 cm past
# the fridge, 95 cm to the sofa, 1.5 m to the coffee table, 1.17 m to the TV-wall console corner.
DX, DY, ROT = 5.6, 3.3, 30
foot = CYL(DX, DY, 0.002, 0.71, 0.22, cast, r2=0.135, seg=8)
for face in foot.data.polygons:
    face.use_smooth = False                                    # keep the cast facets legible
CYL(DX, DY, 0.71, 0.745, 0.45, oak, seg=80)
for k in range(4):  # tucked in at r = 0.45, layout turned ROT degrees (CCW in plan)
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
B(7.21, 7.44, DY - 0.49, DY + 0.49, 1.095, 1.13, smoked, 0.004)
vase = vessel(7.32, DY + 0.18, 1.13, [(0.050, 0), (0.075, 0.045), (0.079, 0.115),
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
if NIGHT:
    light((6.81, DY, H - 0.025), "SPOT", 24, 2800, 0.04, aim=(7.36, DY, 1.37), cone=46)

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
base = B(5.14, 7.44, 0, 0.580, 0.10, 0.90, dark)
B(6.86, 7.44, 0.580, 1.80, 0.10, 0.90, dark)
for x0, x1, z0, z1 in ((5.14, 5.70, 0.10, 0.445), (5.14, 5.70, 0.464, 0.877),
                       (5.70, 6.30, 0.10, 0.877), (6.30, 6.84, 0.10, 0.877)):
    B(x0 + 0.002, x1 - 0.002, 0.580, 0.60, z0, z1, fumed, 0.002)
for y0, y1, z1 in ((0.60, 0.80, 0.877), (0.80, 1.40, 0.265), (1.40, 1.80, 0.877)):
    B(6.84, 6.86, y0 + 0.002, y1 - 0.002, 0.10, z1, fumed, 0.002)
B(5.16, 7.44, 0, 0.55, 0, 0.10, dark)
B(6.89, 7.44, 0.55, 2.43, 0, 0.10, dark)
slab = B(5.14, 7.44, 0, 0.62, 0.90, 0.92, basalt, 0.0015)
B(6.82, 7.44, 0.62, 1.80, 0.90, 0.92, basalt, 0.0015)

# Undermount basin: cut the stone AND the carcass so there is a real well below the rim.
steel = M("sink | brushed steel", (0.25, 0.26, 0.25), 0.40, {"Metallic": 0.85})
basin = B(5.75, 6.25, 0.10, 0.50, 0.755, 0.96, steel, 0.018)
basin.name, basin.display_type, basin.hide_render = "Sink recess | cutter", "WIRE", True
basin.hide_set(True)
for part in (slab, base):
    cut = part.modifiers.new("Sink recess", "BOOLEAN")
    cut.operation, cut.object, cut.material_mode = "DIFFERENCE", basin, "TRANSFER"
CYL(6.0, 0.23, 0.755, 0.757, 0.030, alu)
CYL(6.0, 0.23, 0.757, 0.758, 0.019, dark)
CYL(6.0, 0.060, 0.92, 1.06, 0.018, black)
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
tap.location, tap.rotation_euler.z = (6.0, 0.06, 0), math.radians(-24)
spout.materials.append(black)
B(6.012, 6.068, 0.053, 0.067, 1.015, 1.025, black, 0.003)

# Keep the full fridge column. The oven takes the 60 cm module directly beneath the existing induction hob.
B(6.858, 7.44, 1.80, 2.45, 0.10, H, fumed, 0.002)
for z0, z1 in ((0.10, 0.754), (0.772, split - 0.002), (split + 0.002, H)):
    B(6.84, 6.858, 1.802, 2.448, z0, z1, fumed, 0.002)
B(6.836, 6.86, 0.803, 1.397, 0.272, 0.870, graphite, 0.003)
B(6.832, 6.836, 0.827, 1.373, 0.300, 0.725, tv_screen, 0.003)
for y in (0.884, 1.316):
    B(6.813, 6.836, y - 0.009, y + 0.009, 0.743, 0.759, black, 0.003)
    CYL(6.832, y, 0.807, 0.821, 0.016, alu, seg=24).rotation_euler.y = math.pi / 2
B(6.803, 6.815, 0.859, 1.341, 0.741, 0.761, black, 0.004)
B(6.90, 7.36, 0.80, 1.40, 0.920, 0.926, tv_black, 0.003)
for x, y, radius in ((7.015, 0.952, 0.087), (7.25, 0.952, 0.078), (7.015, 1.247, 0.098), (7.25, 1.247, 0.084)):
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=6, major_radius=radius,
                                     minor_radius=0.0006, location=(x, y, 0.9262))
    bpy.context.object.data.materials.append(graphite)

# Three 65 cm modules fit the actual sink wall. Use the same two-row grid on the extractor return.
Bc(5.14, 7.44, 0, 0.332, 1.50, H, putty)
for i in range(3):
    x = 5.14 + 0.65*i
    for z0, z1 in ((1.50, split - 0.002), (split + 0.002, H)):
        Bc(x + 0.002, x + 0.648, 0.332, 0.35, z0, z1, putty, 0.002)
Bc(5.14, 7.44, 0, 0.015, 0.92, 1.50, sand)
Bc(5.15, 7.25, 0.16, 0.19, 1.496, 1.50, strip)
for y0, y1, under in ((0.332, 0.80, 1.50), (0.80, 1.40, 1.65), (1.40, 1.80, 1.50)):
    B(7.425, 7.44, 0.015 if y0 == 0.332 else y0, y1, 0.92, under, sand)
    if not TOP:
        B(7.108, 7.44, y0, y1, under, H, putty)
        for z0, z1 in ((under, split - 0.002), (split + 0.002, H)):
            B(7.09, 7.108, y0 + 0.002, y1 - 0.002, z0, z1, putty, 0.002)
        if under == 1.50:
            B(7.25, 7.28, 0.16 if y0 == 0.332 else y0, y1, under - 0.004, under, strip)
if not TOP:
    B(7.015, 7.35, 0.81, 1.39, 1.638, 1.65, graphite, 0.003)  # pull-out extractor beneath a matching door
    B(7.18, 7.20, 0.86, 1.34, 1.635, 1.638, strip)

# ponytail: veneer the kitchen side of the existing hall storage rather than lose an aisle to a second tower.
for z0, z1 in ((0.004, split - 0.002), (split + 0.002, H)):
    Bc(5.13, 5.14, 0, 1.85, z0, z1, fumed, 0.0015)
    Bc(4.40, 5.14, 1.85, 1.858, z0, z1, fumed, 0.0015)
vessel(6.60, 0.22, 0.92, [(0.039, 0), (0.049, 0.018), (0.046, 0.080),
       (0.034, 0.093), (0.028, 0.092), (0.028, 0.012)], indigo)
Bc(6.55, 6.70, 0.015, 0.023, 1.12, 1.19, graphite, 0.004)
if VIEWS:
    for x in (6.59, 6.66):
        CYL(x, 0.024, 1.154, 1.156, 0.019, dark, seg=24).rotation_euler.x = math.pi/2
    B(5.20, 6.59, 1.02, 1.045, H - 0.006, H, dark)
    B(6.565, 6.59, 1.045, 2.25, H - 0.006, H, dark)
    B(5.22, 6.57, 1.029, 1.036, H - 0.008, H - 0.006, strip)
wash = bpy.data.lights.new("Kitchen | linear downlight", "AREA")
wash.shape, wash.size, wash.size_y = "RECTANGLE", 1.35, 0.016
wash.energy, wash.use_temperature, wash.temperature = (9 if NIGHT else 22), True, (3200 if NIGHT else 3700)
fixture = bpy.data.objects.new(wash.name, wash)
scene.collection.objects.link(fixture)
fixture.location, fixture.rotation_euler.x = (5.895, 1.033, H - 0.021), -0.25
if NIGHT:
    light((3.70, 1.20, H - 0.02), "SPOT", 30, 2700, 0.03, aim=(3.70, 1.20, 0), cone=100)   # hall downlight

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

# ---------- bathroom: microcement + oak ----------
B(0, 1.69, 1.27, 3.85, 0, 0.006, micro)
for a in ((0, 1.69, 1.27, 1.97, 0, 0.1), (0, 0.08, 1.27, 1.97, 0.1, 0.55), (1.61, 1.69, 1.27, 1.97, 0.1, 0.55),
          (0, 1.69, 1.27, 1.35, 0.1, 0.55), (0, 1.69, 1.89, 1.97, 0.1, 0.55)):
    B(*a, ceramic, 0.01)
B(0, 0.5, 2.4, 2.76, 0.22, 0.42, ceramic, 0.06, True)          # wall-hung WC
B(0, 0.48, 3.0, 3.75, 0.45, 0.85, oak, 0.004)                  # vanity
B(0.08, 0.42, 3.15, 3.6, 0.85, 0.96, ceramic, 0.03)
B(0.8, 1.4, 2.05, 2.5, 0.006, 0.02, linen_w, 0.01)
plant(1.45, 3.6, 0.6, 0.12, 0.35, pot_r=0.09, n=5)

# ---------- bedroom ----------
# Both still face the solid south wall: desk on the wardrobe side, bed's long edge beside the west window.
# The 60 cm wardrobe stays in its niche. The paper-faced sliding doors need no swing clearance.
for x0, x1, y1 in ((0, 0.02, 4.6), (0.78, 0.8, 4.53), (1.52, 1.54, 4.53), (2.28, 2.3, 4.6)):
    Bc(x0, x1, 4.0, y1, 0, H, oak)                               # sides + dividers
Bc(0, 2.3, 4.0, 4.02, 0, H, oak)                                 # back
Bc(0, 2.3, 4.02, 4.6, H - 0.06, H, oak)                         # top fascia
wardrobe_plinth = B(0.02, 2.28, 4.02, 4.6, 0, 0.06, oak)
for i in range(4):                                              # door-end bay, clear of the desk and the stacked sliding doors
    drawer = B(1.58, 2.25, 4.04, 4.51, 0.08 + i * 0.2, 0.265 + i * 0.2, oak, 0.003)
g = random.Random(3)
cols = (linen_w, linen, dark, sage, denim, clay, fabric)
for z in (1.15, 1.55, 1.95, 2.3):                                # shelves + folded stacks
    Bc(1.54, 2.28, 4.02, 4.5, z, z + 0.02, oak)
    for j in range(2):
        Bc(1.58 + j * 0.34, 1.88 + j * 0.34, 4.12, 4.45, z + 0.02, z + g.uniform(0.1, 0.24), g.choice(cols), 0.02)
for x0, x1 in ((0.04, 0.76), (0.81, 1.51)):                     # rails, hanging clothes, shoes
    Bc(x0, x1, 4.29, 4.31, 1.99, 2.01, alu)
    x = x0 + 0.02
    while x < x1 - 0.1:
        w = g.uniform(0.04, 0.08)
        Bc(x, x + w, 4.08, 4.5, g.uniform(1.0, 1.45), 1.97, g.choice(cols), 0.01)
        x += w + 0.012
    for k in range(2):
        m, sx = g.choice((dark, linen_w, clay)), x0 + 0.06 + k * 0.33
        for dx in (0, 0.1):
            B(sx + dx, sx + dx + 0.09, 4.16, 4.46, 0.06, 0.15, m, 0.02)
for x0, yd in ((0.02, 4.57), (0.765, 4.545), (1.51, 4.57)):      # doors on two tracks
    x1 = x0 + 0.77
    for a in ((x0, x0 + 0.02, 0.07, H - 0.07), (x1 - 0.02, x1, 0.07, H - 0.07),
              (x0, x1, 0.07, 0.09), (x0, x1, H - 0.09, H - 0.07)):
        Bc(a[0], a[1], yd, yd + 0.02, a[2], a[3], oak)
    Bc(x0 + 0.02, x1 - 0.02, yd + 0.003, yd + 0.008, 0.09, H - 0.09, washi)
    Bc(x0 + 0.38, x0 + 0.39, yd + 0.008, yd + 0.014, 0.09, H - 0.09, oak)
    for z in (0.63, 1.17, 1.71, 2.25):
        Bc(x0 + 0.02, x1 - 0.02, yd + 0.014, yd + 0.021, z, z + 0.013, oak)

# Freestanding sunoko: the deck extends 2 cm past the mattress on all four sides.
bed_y1 = 7.80 - 0.08                                             # leave bedding clear of the window wall; not a passage
bed_y0 = bed_y1 - BED / 100 - 0.04
desk_y0 = bed_y0 - 0.04 - 1.20
yc = (bed_y0 + bed_y1) / 2
for y in (bed_y0 + 0.10, yc - 0.025, bed_y1 - 0.15):
    B(0.12, 1.97, y, y + 0.05, 0.002, 0.114, smoked, 0.004)
for y in (bed_y0, bed_y1 - 0.034):
    B(0.065, 2.025, y, y + 0.034, 0.066, 0.14, oak, 0.004)
for x in (0.025, 2.025):
    end_board = B(x, x + 0.04, bed_y0, bed_y1, 0.066, 0.14, oak, 0.004)
for i in range(24):
    x = 0.069 + i * 0.0824
    B(x, x + 0.058, bed_y0 + 0.034, bed_y1 - 0.034, 0.114, 0.14, oak, 0.002)
mattress = B(0.045, 2.045, bed_y0 + 0.02, bed_y1 - 0.02, 0.14, 0.32, linen_w, 0.032, True)
mattress.name = f"Sunoko | {BED} x 200 mattress"
B(0.50, 2.055, bed_y0 + 0.012, bed_y1 - 0.012, 0.285, 0.361, linen, 0.036, True)
B(1.57, 1.92, bed_y0 + 0.008, bed_y1 - 0.008, 0.352, 0.370, indigo, 0.009)
for y0, y1 in ((bed_y0 + 0.09, yc - 0.028), (yc + 0.028, bed_y1 - 0.09)):
    B(0.07, 0.49, y0, y1, 0.319, 0.429, linen_w, 0.05, True)
if VIEWS:  # above the cut line in the plan and isometric
    wall_print("After rain", "after-rain.png", (0.018, yc, 1.385), 1.10)

# The tall desk bay is now left of the low boards. Keep one grid across the step.
step_y, pitch, low_top = desk_y0 + 1.20 - 0.015, 0.195, 0.86
low_count = math.ceil((bed_y1 - step_y) / pitch)
band_right = step_y + low_count * pitch
panel_oak = M("desk_oak_vertical", (0.48, 0.34, 0.21), 0.60, noise=((0.66, 0.51, 0.33), (2, 45, 1.4), 0))
nodes = panel_oak.node_tree.nodes                                # register the grain to the wall, not each board's centre
panel_oak.node_tree.links.new(nodes.new("ShaderNodeNewGeometry").outputs["Position"], nodes["Mapping"].inputs["Vector"])
Bc(0, 0.008, step_y, band_right, 0, low_top - 0.018, smoked)
B(0.0065, 0.008, step_y, band_right, low_top - 0.018, low_top, smoked)  # shield the LED at the open joints
Bc(0, 0.008, step_y - 6*pitch, step_y, 0, H, smoked)
for i in range(-6, low_count):
    y = step_y + i * pitch
    top = H if i < 0 else low_top
    reeded = (i + 1) % 6 == 0
    Bc(0.008, 0.011 if reeded else 0.016, y + 0.003, y + pitch - 0.003, 0, top, panel_oak, 0.001)
    if reeded:
        for j in range(5):
            rib = y + 0.015 + j * 0.036
            Bc(0.011, 0.016, rib, rib + 0.018, 0, top, panel_oak, 0.001)
if NIGHT:  # concealed uplight stops at the plaster edge, not behind the monitor
    B(0.001, 0.006, step_y + 0.018, band_right - 0.018, low_top - 0.018, low_top - 0.016, glow).visible_camera = False
for y in (bed_y0 + 0.09, bed_y1 - 0.09):
    B(0.016, 0.085, y - 0.014, y + 0.014, 0.670, 0.690, smoked)
    lantern(0.110, y, 0.680, 0.055, sz=1.3, watts=4, k=2350)
group(0, desk_y0)
PARENT.name = "Office | wardrobe end"
desk = B(0.12, 0.82, 0, 1.20, 0.725, 0.75, walnut, 0.003)
desk.name = "MITTZON | worktop"
B(0.02, 0.12, 0, 1.20, 0.725, 0.75, white, 0.003)               # white cable/accessory strip
B(0.047, 0.097, 0.40, 0.65, 0.75, 0.752, dark)                 # cable lid
B(0.04, 0.10, 0.76, 1.00, 0.744, 0.751, felt)                  # pen tray
for ly in (0.07, 1.13):                                        # height-adjustable T-legs
    B(0.08, 0.78, ly - 0.03, ly + 0.03, 0, 0.035, white, 0.006)
    B(0.30, 0.36, ly - 0.025, ly + 0.025, 0.035, 0.45, white, 0.004)
    B(0.305, 0.355, ly - 0.02, ly + 0.02, 0.45, 0.69, white, 0.004)
    B(0.08, 0.76, ly - 0.022, ly + 0.022, 0.69, 0.725, white, 0.004)
B(0.16, 0.20, 0.07, 1.13, 0.665, 0.705, white)                 # underframe beam
B(0.08, 0.28, 0.45, 0.85, 0.56, 0.665, felt, 0.01)             # cable basket
B(0.46, 0.76, 0.20, 1.00, 0.75, 0.753, felt)                   # desk mat
B(0.58, 0.72, 0.43, 0.77, 0.753, 0.765, white, 0.003)          # keyboard, centred on the screen
B(0.56, 0.70, 0.82, 0.96, 0.753, 0.758, white, 0.002)          # trackpad
B(0.13, 0.26, 1.04, 1.17, 0.75, 0.80, alu, 0.01)               # Mac mini
ultrawide(0.30, 0.60, math.pi)
# light bar on the screen's top edge (curved-screen kind): asymmetric beam onto the desk, so no glare on the gloss
B(0.30, 0.33, 0.35, 0.85, 1.245, 1.27, graphite, 0.008)
B(0.27, 0.31, 0.57, 0.63, 1.20, 1.25, graphite, 0.005)         # clip + counterweight behind the panel
if NIGHT:
    light((0.335, 0.60, 1.24), "SPOT", 10, 2700, 0.01, aim=(0.65, 0.60, 0.75), cone=70)
if VIEWS:                                                       # shelf on the desk panels, not beside the pillows
    B(0.016, 0.20, 0.15, 1.05, 1.70, 1.73, oak, 0.003)
    for i, mat in enumerate((books[0], books[1], books[3])):
        B(0.03, 0.18, 0.22 + i * 0.034, 0.25 + i * 0.034, 1.73, 1.91 + i * 0.012, mat)
chair = mirra2(1.12, 0.60, math.pi)
chair.name = "Mirra 2"
ungroup()
if NIGHT:
    light((0.74, yc - 0.12, H - 0.03), "SPOT", 17, 2700, 0.06, aim=(0.02, yc, 1.4), cone=54)
bpy.context.view_layer.update()
assert sofa_art.location.z - sofa_art.dimensions.z/2 > 0.90 and sofa_y + sofa_art.dimensions.y/2 < 7.14  # headrests / radiator
# ponytail: check the working position against the model; the 8 cm at the window is not a second aisle.
wardrobe_face = wardrobe_plinth.location.y + wardrobe_plinth.dimensions.y/2
desk_start = desk.matrix_world.translation.y - desk.dimensions.y/2
bed_start = end_board.location.y - end_board.dimensions.y/2
assert abs(desk_start - wardrobe_face - (0.24 if BED == 160 else 0.44)) < 1e-4
assert abs(bed_start - desk_start - desk.dimensions.y - 0.04) < 1e-4
assert abs(7.80 - bed_start - end_board.dimensions.y - 0.08) < 1e-4
assert (mattress.dimensions - Vector((2.0, BED/100, 0.18))).length < 1e-4
assert abs(mattress.location.z + mattress.dimensions.z/2 - 0.32) < 1e-4
chair_pts = [o.matrix_world @ Vector(v) for o in chair.children_recursive if o.type == "MESH" for v in o.bound_box]
assert min(p.y for p in chair_pts) > wardrobe_face + 0.50 and max(p.y for p in chair_pts) < bed_start - 0.30
assert max(p.x for p in chair_pts) < drawer.location.x - drawer.dimensions.x/2 and drawer.location.y + 1.5*drawer.dimensions.y < bed_start
# Sample a rib, its groove, a joint and a plain face: same profile on both sides, unbroken above desk height.
dg = bpy.context.evaluated_depsgraph_get()
for offset, depth in ((0.024, 0.016), (0.042, 0.011), (pitch, 0.008), (1.5*pitch, 0.016)):
    faces = []
    for edge, z in ((step_y + 6*pitch, 0.79), (step_y, 0.79), (step_y, C - 0.01)):
        hit, p, _, _, face, _ = scene.ray_cast(dg, Vector((0.04, edge - offset, z)), Vector((-1, 0, 0)))
        assert hit and abs(p.x - depth) < 0.0001 and face.active_material == (smoked if offset == pitch else panel_oak)
        faces.append(face)
    assert faces[1] == faces[2]
# A vertical ray beside the drain must find the basin floor, not the worktop or an uncut cabinet.
hit, surface, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((6.09, 0.30, 1.02)), Vector((0, 0, -1)))
assert hit and abs(surface.z - 0.755) < 0.001, surface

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
KEYS = [  # walkthrough stops (time s, eye, look-at), timed for <= 0.75 m/s and <= 36°/s turns
    (0.0, (3.70, 0.40, 1.62), (3.80, 3.60, 1.40)),   # front door, down the hall
    (3.2, (3.75, 2.15, 1.62), (5.40, 4.50, 1.20)),   # hall opens up on the right: dining, sofa, terrace light
    (5.5, (3.25, 3.30, 1.62), (2.00, 6.60, 1.20)),   # bear left to the bedroom (a dead end, so it comes first)
    (6.9, (2.80, 3.75, 1.62), (0.60, 6.40, 1.00)),   # doorway: bed, desk + window beyond
    (8.7, (2.70, 4.75, 1.62), (0.30, desk_y0 + 0.60, 1.08)),  # desk on the wardrobe side
    (11.9, (2.62, 6.50, 1.62), (0.18, yc, 0.86)),             # headboard beside the window
    (16.8, (2.62, 6.50, 1.62), (3.25, 4.40, 1.40)),  # turn right: slat panel wall, toward the door
    (19.9, (2.62, 5.70, 1.62), (1.00, 4.30, 1.30)),  # wardrobe across the bed, 3/4
    (22.0, (2.72, 4.75, 1.62), (2.95, 2.20, 1.40)),  # out the door
    (24.5, (2.85, 3.45, 1.62), (6.80, 2.00, 1.10)),  # lobby: kitchen + dining ahead
    (28.4, (4.25, 3.40, 1.62), (4.90, 7.80, 1.15)),  # long view: TV wall left, sofa right, terrace ahead
    (31.8, (4.55, 5.25, 1.62), (6.90, 6.40, 0.95)),  # sofa, chaise, corner radiator
    (33.9, (4.95, 6.35, 1.62), (5.45, 9.60, 1.15)),  # terrace, whole slider in frame
    (35.5, (4.95, 6.35, 1.62), (5.45, 9.60, 1.15)),  # hold
]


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

    def m(j):  # finite-difference tangent, zero at the ends = ease in/out
        if j in (0, len(ks) - 1):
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
scene.cycles.samples = 48 if PREVIEW else 384
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
r.image_settings.file_format = "PNG"
r.use_stamp_filename = False  # keep the .blend path (and the user's home folder) out of the PNG metadata
shots = {"render_topdown" if TOP else "render_isometric": None}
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
             "render_bedroom": ((3.18, 4.78, 1.24), (0.62, 6.40, 0.99)),
             "render_bedroom_joinery": ((3.22, 6.93, 1.00), (0.02, 6.45, 0.76)),
             "render_bedroom_office": ((3.18, 7.02, 1.31), (0.10, desk_y0 + 0.63, 1.24)),
             "render_dining": ((5.20, 7.12, 1.55), (6.02, 1.0, 1.12)),
             "render_kitchen": ((4.99, 3.03, 1.60), (6.55, 1.00, 1.39)),
             "render_entrance": ((3.25, 2.8, 1.55), (4.45, 0.7, 1.0))}
    if WALK:  # frames go to walk/; existing ones are skipped so a killed run resumes (delete walk/ after path edits)
        r.resolution_x, r.resolution_y = (640, 360) if PREVIEW else (1920, 1080)
        scene.cycles.samples = 16 if PREVIEW else 64
        r.use_persistent_data = True  # only the camera moves between frames
        step = FPS if PREVIEW else 1
        shots = {f"walk/{f:04d}": walk(f / FPS) for f in range(0, round(KEYS[-1][0] * FPS) + 1, step)}
if "only" in OPT:  # e.g. --only=bedroom renders render_bedroom + render_bedroom_office
    shots = {k: v for k, v in shots.items() if any(s in k for s in OPT["only"].split(","))}
for name, pose in shots.items():
    if pose:
        cam.location = pose[0]
        cam.rotation_euler = (Vector(pose[1]) - Vector(pose[0])).to_track_quat("-Z", "Y").to_euler()
        if not WALK:
            long_edge = 1200 if PREVIEW else 2400
            portrait = name == "render_dining"
            r.resolution_x, r.resolution_y = (long_edge*3//4, long_edge) if portrait else (long_edge, long_edge*2//3)
            if name == "render_bedroom_joinery":
                r.resolution_y = long_edge
            cam.data.lens = {"render_dining": 38, "render_bedroom_joinery": 19}.get(name, 18)
            if not NIGHT:
                scene.view_settings.use_white_balance = name in ("render_kitchen", "render_dining")
                scene.view_settings.white_balance_temperature = 4650
    r.filepath = os.path.join(REN, ("preview_" if PREVIEW else "") + name + SUF + ".png")
    if name == "render_bedroom_joinery" and not (PREVIEW or NIGHT) and BED == 160:
        r.filepath = "//renders/bed-at-window/render_bedroom_joinery.png"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.object.select_all(action="DESELECT")
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.color_type = "TEXTURE"
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "bed-at-window.blend"), relative_remap=False)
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
