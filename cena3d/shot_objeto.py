"""Shot: Hero Object with callouts (the 'Station Nine' look): one prop on a dark desk, thin white leader lines
to labels (bold + lighter sub-line), title on top. Props are hard-surface objects built from primitives. Vertical."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib as L
from mathutils import Vector

def _brass(): 
    m = L.mat("brass", (0.83, 0.6, 0.25), rough=0.28, metal=1.0); L.add_noise_rough(m, 40, 0.2, 0.4); return m

def credit_card(pal, spec):
    body = L.mat("cardm", (0.03, 0.05, 0.11), rough=0.32, metal=0.6, coat=0.6); L.add_noise_rough(body, 120, 0.25, 0.42)
    R = (math.radians(72), 0, math.radians(-14)); C = Vector((0, 0, 0.062)); Rb = (R[0] - math.pi / 2, 0, R[2])
    L.box("card", (0.150, 0.0022, 0.094), C, body, bevel=0.0009, rot=Rb)
    import mathutils
    M = mathutils.Euler(Rb).to_matrix()
    def at(x, z, off=-0.0016): return C + M @ Vector((x, off, z))
    L.box("chip", (0.020, 0.0008, 0.015), at(-0.045, 0.010), _brass(), rot=Rb)
    stripe = L.box("stripe", (0.150, 0.0006, 0.006), at(0, -0.030), L.emit_mat("st", pal["accent"], 1.2), rot=Rb)
    wm = L.mat("emb", (0.75, 0.78, 0.84), rough=0.3, metal=0.8)
    L.text("no", "0000  0000  0000  0000", 0.0085, at(-0.005, -0.012, -0.002), R, wm, "Inter-SemiBold.otf", extrude=0.0003)
    L.text("nm", str(spec.get("name", "TALE CARD")).upper()[:18], 0.0085, at(0.062, 0.034, -0.002), R, wm, "Inter-ExtraBold.otf", align='RIGHT', extrude=0.0003)
    return [at(-0.045, 0.010), at(0.045, -0.012), at(0.02, 0.036)], 0.062

def coin_jar(pal, spec):
    g = L.mat("glass", (0.92, 0.96, 1.0), rough=0.04, transmission=1.0, ior=1.45)
    jar = L.cyl("jar", 0.048, 0.12, (0, 0, 0.061), material=g, verts=64)
    md = jar.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.003
    L.cyl("lid", 0.05, 0.012, (0, 0, 0.128), material=L.mat("lid", (0.5, 0.52, 0.55), rough=0.35, metal=1.0), verts=64)
    br = _brass(); rnd = random.Random(int(spec.get("seed", 0)) + 5)
    fill = max(0.15, min(1.0, float(spec.get("fill", 0.6))))
    n = int(110 * fill); top = 0.004
    for k in range(n):
        a = rnd.uniform(0, 6.28); r = 0.036 * math.sqrt(rnd.random()); z = 0.006 + (0.105 * fill) * (k / n)
        L.cyl("c", 0.0105, 0.0019, (r * math.cos(a), r * math.sin(a), z), (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), 0), br, verts=20); top = z
    return [Vector((0.0, -0.048, top * 0.6)), Vector((0.03, -0.038, 0.128)), Vector((-0.035, -0.035, 0.02))], 0.065

def envelope(pal, spec):
    import prep
    pm = L.mat("env", (0.72, 0.62, 0.45), rough=0.85); L.add_noise_rough(pm, 160, 0.7, 0.95, bump=0.03)
    R = (math.radians(74), 0, math.radians(10)); C = Vector((0, 0, 0.055)); Rb = (R[0] - math.pi / 2, 0, R[2])
    L.box("envb", (0.17, 0.004, 0.095), C, pm, bevel=0.001, rot=Rb)
    import mathutils
    M = mathutils.Euler(Rb).to_matrix()
    def at(x, z, off=-0.003): return C + M @ Vector((x, off, z))
    nm = L.image_mat("note", prep.nota(), rough=0.7)
    for k in range(4):
        L.box(f"nt{k}", (0.150 - k * 0.004, 0.0006, 0.06), at(0.004 * k - 0.004, 0.046 + 0.004 * k, 0.0005 + 0.0009 * k), L.mat("ne", (0.74, 0.72, 0.62), rough=0.9),
              rot=(Rb[0], 0, Rb[2] + 0.02 * k))
    face = L.plane("nface", 0.146, 0.062, at(-0.004, 0.05, -0.0012), R, nm)
    L.text("lbl", str(spec.get("name", "RENT")).upper()[:14], 0.02, at(0, -0.01, -0.0005), R, L.mat("ink", (0.05, 0.04, 0.03), rough=0.8), "Inter-ExtraBold.otf")
    return [at(0.03, 0.07), at(-0.05, -0.01), at(0.06, -0.03)], 0.06

def calculator(pal, spec):
    R = (math.radians(66), 0, math.radians(-10)); C = Vector((0, 0, 0.06)); Rb = (R[0] - math.pi / 2, 0, R[2])
    import mathutils
    M = mathutils.Euler(Rb).to_matrix()
    def at(x, z, off=-0.006): return C + M @ Vector((x, off, z))
    L.box("calc", (0.095, 0.011, 0.15), C, L.mat("calcb", (0.035, 0.037, 0.045), rough=0.5), bevel=0.003, rot=Rb)
    L.box("disp", (0.08, 0.002, 0.03), at(0, 0.052), L.mat("dispb", (0.01, 0.03, 0.02), rough=0.15, emit=(0.1, 0.5, 0.3), emit_strength=0.5), rot=Rb)
    L.text("dv", str(spec.get("display", "0"))[:9], 0.02, at(0.035, 0.052, -0.0075), R, L.emit_mat("dvm", (0.55, 1.0, 0.7), 3.0), "Inter-Bold.otf", align='RIGHT')
    km = L.mat("key", (0.16, 0.17, 0.2), rough=0.45); ka = L.mat("keya", pal["accent"], rough=0.4)
    for r in range(4):
        for c in range(4):
            L.box("k", (0.017, 0.004, 0.017), at(-0.0315 + c * 0.021, 0.018 - r * 0.022, -0.0075), ka if (c == 3 and r == 3) else km, bevel=0.0015, rot=Rb)
    return [at(-0.036, 0.052), at(0.0315, -0.048), at(-0.045, 0.0)], 0.06

def price_tag(pal, spec):
    R = (math.radians(72), 0, math.radians(12)); C = Vector((0, 0, 0.065)); Rb = (R[0] - math.pi / 2, 0, R[2])
    import mathutils
    M = mathutils.Euler(Rb).to_matrix()
    def at(x, z, off=-0.002): return C + M @ Vector((x, off, z))
    pm = L.mat("tag", (0.86, 0.82, 0.72), rough=0.8); L.add_noise_rough(pm, 200, 0.65, 0.9, bump=0.03)
    L.box("tag", (0.085, 0.002, 0.125), C, pm, bevel=0.0008, rot=Rb)
    L.cyl("hole", 0.006, 0.0024, at(0, 0.048, 0.0), (R[0], 0, R[2]), _brass(), verts=32)
    ink = L.mat("ink", (0.05, 0.04, 0.04), rough=0.8)
    L.text("pv", str(spec.get("display", "$0"))[:8], 0.026, at(0, 0.0, -0.0015), R, L.mat("red", (0.62, 0.05, 0.04), rough=0.7), "Inter-ExtraBold.otf")
    L.text("pn", str(spec.get("name", "PRICE")).upper()[:12], 0.011, at(0, 0.028, -0.0015), R, ink, "Inter-SemiBold.otf")
    L.box("rule", (0.06, 0.0005, 0.0012), at(0, -0.022, -0.0005), ink, rot=Rb)
    return [at(0.034, 0.0), at(0, 0.048), at(-0.03, -0.04)], 0.065

def paycheck(pal, spec):
    R = (math.radians(70), 0, math.radians(-8)); C = Vector((0, 0, 0.05)); Rb = (R[0] - math.pi / 2, 0, R[2])
    import mathutils
    M = mathutils.Euler(Rb).to_matrix()
    def at(x, z, off=-0.0012): return C + M @ Vector((x, off, z))
    pm = L.mat("chk", (0.78, 0.84, 0.82), rough=0.8); L.add_noise_rough(pm, 220, 0.65, 0.9, bump=0.02)
    L.box("chk", (0.19, 0.0012, 0.085), C, pm, rot=Rb)
    ink = L.mat("ink", (0.04, 0.05, 0.07), rough=0.8)
    L.text("t1", "PAY STATEMENT", 0.0095, at(-0.085, 0.03), R, ink, "Inter-ExtraBold.otf", align='LEFT')
    L.text("t2", str(spec.get("name", "MONTHLY PAY")).upper()[:20], 0.0075, at(-0.085, 0.014), R, ink, "Inter-Medium.otf", align='LEFT')
    L.box("bx", (0.066, 0.0004, 0.022), at(0.052, -0.012, -0.0002), L.mat("bxm", (0.68, 0.76, 0.74), rough=0.8), rot=Rb)
    L.text("amt", str(spec.get("display", "$0"))[:9], 0.014, at(0.052, -0.012, -0.0008), R, ink, "Inter-ExtraBold.otf")
    for k in range(3): L.box("ln", (0.08, 0.0004, 0.0009), at(-0.045, -0.006 - k * 0.011, -0.0003), ink, rot=Rb)
    return [at(0.088, -0.012), at(-0.09, 0.03), at(-0.088, -0.02)], 0.05

PROPS = dict(credit_card=credit_card, coin_jar=coin_jar, envelope=envelope, calculator=calculator, price_tag=price_tag, paycheck=paycheck)

def build(spec):
    frames = spec.get("frames", 132)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "14")))
    pal = L.paleta(spec); seed = int(spec.get("seed", 0))
    woods = [((0.035, 0.018, 0.01), (0.16, 0.075, 0.035)), ((0.02, 0.02, 0.022), (0.07, 0.07, 0.075)), ((0.05, 0.03, 0.015), (0.22, 0.13, 0.06))]
    L.box("desk", (3, 2.4, 0.06), (0, 0.3, -0.03), L.wood("desk", *woods[seed % 3]))
    wm = L.mat("wall", tuple(c * 2.2 for c in pal["wall"]), rough=0.9); L.add_noise_rough(wm, 6, 0.7, 0.95, bump=0.05)
    L.plane("wall", 6, 3, (0, 1.3, 1.0), (math.pi / 2, 0, 0), wm)
    anchors, zc = PROPS.get(spec.get("object"), credit_card)(pal, spec)
    L.light("key", 'AREA', (-0.5, -0.45, 0.6), 13, (1.0, 0.82, 0.62), 0.25, target=(0, 0, zc))
    L.light("rim", 'AREA', (0.55, 0.6, 0.4), 16, pal["cool"], 0.3, target=(0, 0, zc))
    L.light("fill", 'AREA', (0.4, -1.0, 0.3), 2.0, (0.6, 0.7, 1.0), 0.8, target=(0, 0, zc))
    L.light("wash", 'SPOT', (0.6, 0.5, 0.1), 9, tuple(c * 0.9 for c in pal["cool"]), 0.2, target=(-0.1, 1.3, 0.6), spot=math.radians(80), blend=0.9)
    cam, tgt = L.camera(lens=85, loc=(0.1, -1.05, 0.36), target=(0, 0, zc + 0.075), fstop=4.0, focus=(0, -0.01, zc))
    # callouts: labels stacked above the object, leader lines never cross (left labels take the left anchors)
    white = L.emit_mat("co", (1, 1, 1), 2.4); subm = L.emit_mat("cos", (0.72, 0.78, 0.9), 1.4)
    top = zc + 0.085
    slots = [(-0.100, top + 0.105, 'LEFT'), (0.100, top + 0.075, 'RIGHT'), (-0.100, top + 0.045, 'LEFT')]
    cs = (spec.get("callouts") or [])[:3]
    byx = sorted(anchors, key=lambda v: v.x)
    amap = {0: byx[0], 2: byx[1], 1: byx[2]} if len(cs) == 3 else {0: byx[0], 1: byx[-1]}
    if len(cs) == 3 and amap[0].z < amap[2].z: amap[0], amap[2] = amap[2], amap[0]
    calls = []
    tilt = (math.radians(82), 0, 0)
    for i, c in enumerate(cs):
        lx, lz, al = slots[i]; a = amap[i]
        t1 = L.text(f"cl{i}", str(c.get("label", "")).upper()[:22], 0.0115, (lx, -0.03, lz), tilt, white, "Inter-ExtraBold.otf", align=al)
        t2 = L.text(f"cs{i}", str(c.get("sub", ""))[:34], 0.0082, (lx, -0.03, lz - 0.0135), tilt, subm, "Inter-Medium.otf", align=al)
        L.fit_width(t1, 0.098); L.fit_width(t2, 0.098)
        ex = lx + (0.02 if al == 'LEFT' else -0.02)
        cu = bpy.data.curves.new(f"ln{i}", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.00045
        sp = cu.splines.new('POLY'); sp.points.add(2)
        for p, v in zip(sp.points, (a + Vector((0, -0.004, 0)), Vector((ex, -0.03, lz - 0.021)), Vector((lx, -0.03, lz - 0.021)))): p.co = (v.x, v.y, v.z, 1)
        ln = bpy.data.objects.new(f"ln{i}", cu); L.link(ln); cu.materials.append(white); cu.bevel_factor_end = 0
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0018, location=a + Vector((0, -0.004, 0))); mk = bpy.context.object; mk.data.materials.append(white)
        calls.append((cu, ln, mk, t1, t2))
    tm = L.emit_mat("title", (1, 1, 1), 1.8)
    title = L.text("title", str(spec.get("title", "")).upper(), 0.02, (0, 0.03, zc + 0.245), (math.radians(84), 0, 0), tm, "Inter-ExtraBold.otf")
    L.fit_width(title, 0.2)
    q = frames / 132.0
    def update(f):
        for i, (cu, ln, mk, t1, t2) in enumerate(calls):
            f0 = (20 + i * 22) * q
            e = L.smooth((f - f0) / (14 * q)); cu.bevel_factor_end = max(e, 0.0005)
            ln.hide_render = mk.hide_render = f < f0
            on = f >= f0 + 12 * q and int(f) not in (int(f0 + 13 * q), int(f0 + 15 * q))
            t1.hide_render = not on; t2.hide_render = f < f0 + 18 * q
        t = L.smooth((f - 1) / (frames - 1)); a = math.radians(7 - 13 * t); d = 1.08 - 0.1 * t
        cam.location = Vector((math.sin(a) * d, -math.cos(a) * d, 0.34 + 0.03 * t))
        title.hide_render = f < 5 or int(f) in (7, 8)
    return s, update, {}

SPEC = dict(frames=132, object="credit_card", title="Dana's credit card", name="Dana R.", display="$9,000", seed=0,
            callouts=[dict(label="Balance $9,000", sub="two years of small swipes"), dict(label="24% interest", sub="about $180 every month"),
                      dict(label="Minimum $190", sub="only $10 touches the debt")])
