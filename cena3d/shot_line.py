"""Shot: Line Graph Draw. A glowing line draws itself over a grid wall; a head dot carries the live value. Vertical."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib as L
from mathutils import Vector

def build(spec):
    frames = spec.get("frames", 144)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "14")))
    pal = L.paleta(spec); L.studio(pal, gap=0.26)
    pts = [float(v) for v in spec["points"]][:10]
    fmt = spec.get("fmt", "${:,}")
    vmin, vmax = min(pts + [0.0]), max(pts)
    X0, X1, Z0, Z1, Y = -0.42, 0.42, 0.42, 1.22, 0.6
    def P(i, v):
        return Vector((X0 + (X1 - X0) * i / (len(pts) - 1), Y, Z0 + (Z1 - Z0) * (v - vmin) / max(vmax - vmin, 1e-9)))
    P3 = [P(i, v) for i, v in enumerate(pts)]
    cu = bpy.data.curves.new("line", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.008; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(P3) - 1)
    for p, v in zip(sp.points, P3): p.co = (v.x, v.y, v.z, 1)
    line = bpy.data.objects.new("line", cu); L.link(line)
    cu.materials.append(L.emit_mat("linem", pal["accent"], 2.2)); cu.bevel_factor_end = 0
    # baseline + axis ticks
    axm = L.emit_mat("ax", (0.6, 0.68, 0.8), 0.6)
    L.box("base", (X1 - X0 + 0.08, 0.003, 0.004), (0, Y, Z0 - 0.02), axm)
    labm = L.emit_mat("lab", (0.72, 0.78, 0.9), 1.2)
    xl = spec.get("x_labels") or ["", ""]
    L.text("x0", str(xl[0]), 0.045, (X0, Y - 0.01, Z0 - 0.085), (math.radians(90), 0, 0), labm, "Inter-SemiBold.otf", align='LEFT')
    L.text("x1", str(xl[-1]), 0.045, (X1, Y - 0.01, Z0 - 0.085), (math.radians(90), 0, 0), labm, "Inter-SemiBold.otf", align='RIGHT')
    head = bpy.data.objects.new("head", None)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=P3[0]); dot = bpy.context.object
    dot.data.materials.append(L.emit_mat("dot", (1, 1, 1), 5.0)); bpy.ops.object.shade_smooth()
    hl = L.light("hl", 'POINT', P3[0], 4, pal["accent"], 0.03); hl.visible_camera = False
    num = L.text("num", "", 0.075, (0, Y - 0.05, 0), (math.radians(90), 0, 0), L.emit_mat("numm", pal["accent"], 2.0), "Inter-Bold.otf")
    tm = L.emit_mat("title", (1, 1, 1), 1.8)
    title = L.text("title", str(spec.get("title", "")).upper(), 0.075, (X0, Y - 0.02, 1.62), (math.radians(90), 0, 0), tm, "Inter-ExtraBold.otf", align='LEFT')
    L.fit_width(title, 0.9)
    sub = L.text("sub", str(spec.get("subtitle", "")), 0.042, (X0, Y - 0.02, 1.47), (math.radians(90), 0, 0),
                 L.emit_mat("subm", (0.62, 0.7, 0.85), 1.1), "Inter-Medium.otf", align='LEFT')
    L.fit_width(sub, 0.9)
    # segment lengths for arc-length parameterisation
    seg = [(P3[i + 1] - P3[i]).length for i in range(len(P3) - 1)]; tot = sum(seg)
    def at(fr):
        d = fr * tot
        for i, sl in enumerate(seg):
            if d <= sl or i == len(seg) - 1:
                u = min(1.0, d / sl) if sl else 0
                return P3[i].lerp(P3[i + 1], u), pts[i] + (pts[i + 1] - pts[i]) * u
            d -= sl
    cam, tgt = L.camera(lens=85, loc=(-0.3, -4.9, 1.0), target=(0, Y, 0.86), fstop=4.5, focus=(0, Y, 0.8))
    f0, f1 = 10 * frames / 144.0, frames * 0.74
    def update(f):
        fr = L.smooth((f - f0) / (f1 - f0))
        cu.bevel_factor_end = max(fr, 0.0005)
        p, v = at(fr)
        dot.location = p; hl.location = p + Vector((0, -0.05, 0))
        done = fr >= 1.0
        num.data.body = L.money(pts[-1] if done else v, fmt)
        num.location = Vector((min(max(p.x, X0 + 0.16), X1 - 0.16), Y - 0.05, p.z + 0.075))
        pulse = max(0.0, 1 - abs((f - (f1 + 5)) / 9.0))
        sc = 1 + 0.25 * pulse; num.scale = (sc, sc, sc); hl.data.energy = 4 + 14 * pulse
        t = L.smooth((f - 1) / (frames - 1)); a = math.radians(-5 + 9 * t); d = 4.9 - 0.5 * t
        cam.location = Vector((math.sin(a) * d, Y - math.cos(a) * d, 1.12 - 0.06 * t))
        title.hide_render = f < 4; sub.hide_render = f < 12
    return s, update, {}

SPEC = dict(frames=144, title="Her card balance", subtitle="paying only the minimum", points=[9000, 8950, 8890, 8840, 8780, 8700],
            x_labels=["Month 1", "Month 24"], seed=2)
