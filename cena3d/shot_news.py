"""Shot: Newspaper Headline (generic paper lands on a stack, push in, red circle draws on). Vertical."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import lib as L
from mathutils import Vector

PW, PH = 0.40, 0.55

def paper_mesh(name, mat_, seed=0, lift=0.006):
    rnd = random.Random(seed)
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=40, y_segments=56, size=0.5, calc_uvs=True)
    uvl = bm.loops.layers.uv.verify()
    for fc in bm.faces:
        for lp in fc.loops:
            lp[uvl].uv = (lp.vert.co.x + 0.5, lp.vert.co.y + 0.5)
    for v in bm.verts:
        x, y = v.co.x, v.co.y            # -0.5..0.5
        z = 0.0025 * math.exp(-(y / 0.02) ** 2)                    # centre fold ridge
        z += lift * max(0, abs(x) + abs(y) - 0.72) ** 2 * 40        # corners lift
        z += 0.0008 * math.sin(x * 9 + seed) * math.cos(y * 7)
        v.co = Vector((x * PW, y * PH, z))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); L.link(ob); me.materials.append(mat_)
    return ob

def build(spec):
    import jornal
    frames = spec.get("frames", 150)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "16")))
    tex = "/tmp/jornal.png"
    u0, v0, u1, v1 = jornal.make(tex, **spec.get("paper", {}))
    rnd = random.Random(11)
    counter = L.wood("counter", (0.03, 0.017, 0.01), (0.13, 0.065, 0.032))
    L.box("counter", (3, 3, 0.06), (0, 0, -0.03), counter)
    pm = L.image_mat("newsprint", tex, rough=0.92, bump=0.04)
    edge = L.mat("edge", (0.6, 0.58, 0.53), rough=0.95)
    H0 = 0.0
    for k in range(11):                                    # the stack beneath
        L.box(f"st{k}", (PW, PH, 0.0045), (rnd.uniform(-0.006, 0.006), rnd.uniform(-0.006, 0.006), 0.00225 + k * 0.0046), edge,
              rot=(0, 0, rnd.uniform(-0.02, 0.02)))
        H0 = (k + 1) * 0.0046
    under = paper_mesh("under", pm, 1, 0.003); under.location = (0.004, -0.003, H0 + 0.0004); under.rotation_euler = (0, 0, 0.012)
    twine = L.mat("twine", (0.35, 0.24, 0.12), rough=0.9)
    L.box("tw1", (0.004, PH + 0.012, 0.004), (0.13, 0, H0 + 0.001), twine)
    top = paper_mesh("top", pm, 2, 0.007)
    rest = Vector((0.0, 0.0, H0 + 0.0065))
    # red grease-pencil circle
    cx = ((u0 + u1) / 2 - 0.5) * PW; cy = ((v0 + v1) / 2 - 0.5) * PH
    rx = (u1 - u0) * PW / 2 * 1.16; ry = (v1 - v0) * PH / 2 * 1.5
    cu = bpy.data.curves.new("circle", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0022; cu.bevel_resolution = 2
    sp = cu.splines.new('NURBS'); N = 40; sp.points.add(N - 1)
    for i in range(N):
        a = -0.6 + i / (N - 1) * (2 * math.pi + 0.5)
        wob = 1 + 0.035 * math.sin(a * 3.1) + 0.02 * i / N
        sp.points[i].co = (cx + rx * wob * math.cos(a), cy + ry * wob * math.sin(a), 0.0022, 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    red = L.mat("red", (0.72, 0.03, 0.02), rough=0.7)
    circ = bpy.data.objects.new("circle", cu); L.link(circ); cu.materials.append(red)
    circ.parent = top
    cu.bevel_factor_end = 0.0

    # props at frame edge
    brass = L.mat("brass", (0.78, 0.55, 0.22), rough=0.3, metal=1.0)
    cup = L.cyl("cup", 0.042, 0.085, (0.33, 0.25, 0.0425), material=L.mat("cup", (0.75, 0.74, 0.7), rough=0.25, coat=0.6))
    L.cyl("coffee", 0.037, 0.002, (0.33, 0.25, 0.083), material=L.mat("coffee", (0.03, 0.015, 0.008), rough=0.1))
    for (x, y) in ((-0.3, -0.22), (-0.285, -0.2)):
        L.cyl("coin", 0.0125, 0.0022, (x, y, 0.0011), material=brass, verts=40)

    lamp = L.light("lamp", 'SPOT', (0.75, 0.35, 0.42), 60, (1.0, 0.76, 0.5), 0.05, target=(0, 0.02, 0), spot=math.radians(58), blend=0.6)
    L.light("fill", 'AREA', (-0.9, -0.6, 0.9), 7, (0.55, 0.68, 1.0), 1.2, target=(0, 0, 0))
    L.light("topfill", 'AREA', (0, 0.1, 1.3), 4, (1.0, 0.9, 0.8), 1.0, target=(0, 0, 0))

    hy = cy + 0.03                                          # headline centre
    cam, tgt = L.camera(lens=50, loc=(0.2, -1.2, 0.9), target=(0, 0, 0.02), fstop=2.8, focus=(0, hy, H0))
    focus = bpy.data.objects[cam["focus"]]
    mast_y = PH * 0.42

    def update(f):
        # drop: lands in ~0.6 s with a small slide and bounce
        t = min(1.0, (f - 1) / 17.0)
        fall = (1 - t) ** 2
        b = 0.012 * math.exp(-(f - 18) / 5.0) * abs(math.sin((f - 18) / 3.2)) if f > 18 else 0.0
        slide = 0.05 * (1 - L.smooth(min(1.0, (f - 1) / 26.0)))
        top.location = rest + Vector((0.0, slide, 0.42 * fall + b))
        top.rotation_euler = (0.25 * fall, -0.08 * fall, 0.03 + 0.12 * fall)
        k = L.smooth((f - 1) / (frames - 25))
        cam.location = Vector((0.20 - 0.18 * k, -1.20 + (0.92 + hy) * k, 0.95 + 0.10 * k))
        tgt.location = Vector((0.0, 0.0 + hy * k, 0.02))
        focus.location = Vector((0, mast_y + (hy - mast_y) * L.smooth((f - 40) / 60.0), H0))
        cu.bevel_factor_end = L.smooth((f - (frames - 34)) / 22.0)
        circ.hide_render = cu.bevel_factor_end <= 0.001
    return s, update, {}

SPEC = dict(frames=150, paper={})

if __name__ == "__main__":
    out = sys.argv[1]; s, update, info = build(SPEC)
    L.render_frames(out, [int(x) for x in sys.argv[3].split(",")], update, int(os.environ.get("SCALE", "100")))
