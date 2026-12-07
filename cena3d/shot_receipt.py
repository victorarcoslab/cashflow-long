"""Shot: Receipt. A long till receipt on a dark desk; the camera travels down the items to the total, which gets
circled in red. Vertical."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import lib as L, prep
from mathutils import Vector

RW, RH = 0.16, 0.40

def build(spec):
    frames = spec.get("frames", 132)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "14")))
    pal = L.paleta(spec); seed = int(spec.get("seed", 0))
    tex, (u0, v0, u1, v1) = prep.recibo(spec)
    woods = [((0.03, 0.017, 0.01), (0.13, 0.065, 0.032)), ((0.02, 0.02, 0.022), (0.07, 0.07, 0.075)), ((0.05, 0.03, 0.015), (0.2, 0.12, 0.06))]
    L.box("desk", (3, 3, 0.06), (0, 0, -0.03), L.wood("desk", *woods[seed % 3]))
    me = bpy.data.meshes.new("rec"); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=16, y_segments=60, size=0.5)
    uvl = bm.loops.layers.uv.verify()
    for fc in bm.faces:
        for lp in fc.loops: lp[uvl].uv = (lp.vert.co.x + 0.5, lp.vert.co.y + 0.5)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        z = 0.004 * math.sin(y * 9.0) ** 2 + 0.012 * max(0, y - 0.3) ** 2 * 20 + 0.02 * max(0, -y - 0.38) ** 2 * 30   # gentle curl
        v.co = Vector((x * RW, y * RH, z + 0.0012))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    rec = bpy.data.objects.new("rec", me); L.link(rec); me.materials.append(L.image_mat("recm", tex, rough=0.85, bump=0.03))
    rec.rotation_euler = (0, 0, math.radians(-4))
    cx = ((u0 + u1) / 2 - 0.5) * RW; cy = ((v0 + v1) / 2 - 0.5) * RH
    rx = (u1 - u0) * RW / 2 * 1.25; ry = (v1 - v0) * RH / 2 * 1.7
    cu = bpy.data.curves.new("circle", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0013; cu.bevel_resolution = 2
    sp = cu.splines.new('NURBS'); N = 40; sp.points.add(N - 1)
    for i in range(N):
        a = -0.6 + i / (N - 1) * (2 * math.pi + 0.5); wob = 1 + 0.035 * math.sin(a * 3.1) + 0.02 * i / N
        sp.points[i].co = (cx + rx * wob * math.cos(a), cy + ry * wob * math.sin(a), 0.0075, 1)
    sp.use_endpoint_u = True; sp.order_u = 4
    circ = bpy.data.objects.new("circle", cu); L.link(circ); cu.materials.append(L.mat("red", (0.72, 0.03, 0.02), rough=0.7)); circ.parent = rec
    cu.bevel_factor_end = 0
    brass = L.mat("brass", (0.78, 0.55, 0.22), rough=0.3, metal=1.0)
    for (x, y) in ((0.14, -0.1), (0.155, -0.075), (-0.15, 0.12)): L.cyl("coin", 0.0125, 0.0022, (x, y, 0.0011), material=brass, verts=40)
    L.cyl("pen", 0.0048, 0.14, (-0.16, -0.06, 0.0048), (math.pi / 2, 0, math.radians(-18)), L.mat("pen", (0.02, 0.02, 0.025), rough=0.2, coat=1.0))
    L.light("lamp", 'SPOT', (0.6, 0.3, 0.38), 22, (1.0, 0.78, 0.52), 0.05, target=(0, 0, 0), spot=math.radians(58), blend=0.6)
    L.light("fill", 'AREA', (-0.7, -0.5, 0.8), 4, pal["cool"], 1.0, target=(0, 0, 0))
    cam, tgt = L.camera(lens=50, loc=(0.1, -0.5, 0.6), target=(0, 0.1, 0), fstop=2.8, focus=(0, 0.1, 0))
    focus = bpy.data.objects[cam["focus"]]
    def update(f):
        k = L.smooth((f - 1) / (frames * 0.72))
        ty = 0.11 + (cy + 0.035 - 0.11) * k                         # travel from the header down to the total
        cam.location = Vector((0.07 - 0.05 * k, ty - 0.30, 0.52 - 0.06 * k))
        tgt.location = Vector((0, ty, 0)); focus.location = Vector((0, ty, 0.003))
        cu.bevel_factor_end = L.smooth((f - frames * 0.72) / (frames * 0.16))
        circ.hide_render = cu.bevel_factor_end <= 0.001
    return s, update, {}

SPEC = dict(frames=132, store="Corner Market", total_label="Total", total_value="$87.40", seed=1,
            items=[dict(label="Coffee", value="$6.50"), dict(label="Lunch bowl", value="$14.90"), dict(label="Snacks", value="$9.00"),
                   dict(label="Delivery fee", value="$7.00"), dict(label="Groceries", value="$50.00")])
