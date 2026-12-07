"""Shot: Bar Chart Rise (glass bars on a glossy dark floor, one gold accent bar). Vertical."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib as L
from mathutils import Vector

def glass(name, color, rough=0.06, emit=None, es=0.0):
    m = L.mat(name, color, rough=rough, transmission=1.0, ior=1.45, emit=emit, emit_strength=es)
    return m

def build(spec):
    frames = spec.get("frames", 150)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "16")))
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.006, 0.008, 0.014, 1)
    items = spec["items"]; n = len(items)
    vmax = max(i["value"] for i in items); HMAX = 0.80
    bw, gap = 0.105, 0.165
    xs = [(i - (n - 1) / 2) * gap for i in range(n)]

    floor_m = L.mat("floor", (0.012, 0.013, 0.016), rough=0.12); L.add_noise_rough(floor_m, 9, 0.07, 0.22)
    L.plane("floor", 8, 8, (0, 1, 0), material=floor_m)
    wall_m = L.mat("wall", (0.016, 0.02, 0.03), rough=0.95)
    L.plane("wall", 8, 4, (0, 2.4, 2.0), (math.pi/2, 0, 0), wall_m)
    # faint grid on the back wall
    gm = L.emit_mat("grid", (0.45, 0.6, 0.9), 0.12)
    for k in range(0, 9):
        z = k * 0.2875
        L.box(f"gl{k}", (4.4, 0.002, 0.0025), (0, 2.39, z), gm)
    for k in range(-7, 8):
        L.box(f"gv{k}", (0.0025, 0.002, 2.4), (k * gap * 1.6, 2.39, 1.2), gm)

    grey = glass("smoke", (0.42, 0.47, 0.55), 0.08)
    gold = glass("gold", (1.0, 0.66, 0.18), 0.1, emit=(1.0, 0.5, 0.08), es=0.25)
    core_m = L.emit_mat("core", (0.4, 0.6, 1.0), 0.8)
    gcore_m = L.emit_mat("gcore", (1.0, 0.5, 0.1), 3.0)
    num_m = L.emit_mat("num", (0.92, 0.95, 1.0), 2.0)
    gnum_m = L.emit_mat("gnum", (1.0, 0.74, 0.28), 4.0)
    lab_m = L.emit_mat("lab", (0.7, 0.76, 0.88), 1.2)
    hero = n - 1 if spec.get("hero") is None else spec["hero"]
    bars, cores, nums = [], [], []
    for i, it in enumerate(items):
        h = HMAX * it["value"] / vmax
        it["h"] = h
        b = L.box(f"bar{i}", (bw, bw, 1.0), (xs[i], 0, 0), gold if i == hero else grey, bevel=0.006)
        c = L.box(f"core{i}", (bw * 0.18, bw * 0.18, 1.0), (xs[i], 0, 0), gcore_m if i == hero else core_m)
        bars.append(b); cores.append(c)
        t = L.text(f"num{i}", "0", 0.04 if i != hero else 0.07, (xs[i], -0.02, 0.1), (math.radians(86), 0, 0),
                   gnum_m if i == hero else num_m, "Inter-Bold.otf")
        nums.append(t)
        L.text(f"lab{i}", it["label"], 0.038, (xs[i], -0.27, 0.022), (math.radians(35), 0, 0), lab_m, "Inter-SemiBold.otf")
    glow = L.light("glow", 'POINT', (xs[hero], -0.12, 0.25), 0, (1.0, 0.6, 0.2), 0.08)
    glow.visible_camera = False; glow.visible_glossy = False; glow.visible_transmission = False

    tm = L.emit_mat("title", (1, 1, 1), 1.8)
    title = L.text("title", spec["title"], 0.07, (-0.4, 0.3, 1.17), (math.radians(88), 0, 0), tm, "Inter-ExtraBold.otf", align='LEFT')
    sub = L.text("sub", spec.get("subtitle", ""), 0.04, (-0.4, 0.3, 1.0), (math.radians(88), 0, 0),
                 L.emit_mat("subm", (0.62, 0.7, 0.85), 1.1), "Inter-Medium.otf", align='LEFT')

    L.light("top", 'AREA', (0, -0.6, 2.6), 90, (0.85, 0.92, 1.0), 1.6, target=(0, 0, 0.4))
    L.light("rim", 'AREA', (-1.3, 1.0, 1.2), 120, (0.45, 0.65, 1.0), 0.7, target=(0, 0, 0.5))
    L.light("rim2", 'AREA', (1.4, 0.9, 0.5), 60, (0.5, 0.7, 1.0), 0.5, target=(0, 0, 0.4))
    L.light("wash", 'SPOT', (0, 0.4, 0.05), 5, (0.25, 0.4, 0.9), 0.3, target=(0, 2.4, 1.2), spot=math.radians(110), blend=1.0)

    cam, tgt = L.camera(lens=100, loc=(-0.25, -5.6, 0.75), target=(0, 0, 0.82), fstop=4.0, focus=(0, 0, 0.5))
    focus = bpy.data.objects[cam["focus"]]

    q = frames / 150.0
    start, dur, stag = 10 * q, 20 * q, 16 * q
    def fmt(v):
        return spec.get("fmt", "${:,}").format(int(round(v)))
    def update(f):
        for i, it in enumerate(items):
            f0 = start + i * stag + (8 * q if i == hero else 0)
            d = dur + (14 * q if i == hero else 0)
            t = (f - f0) / d
            k = L.overshoot(t, 0.05) if t > 0 else 0.0
            h = max(1e-4, it["h"] * k)
            for ob, wz in ((bars[i], 1.0), (cores[i], 0.985)):
                ob.scale.z = h * wz; ob.location.z = h * wz / 2
                ob.hide_render = t <= 0
            v = it["value"] * min(1.0, L.smooth(max(0.0, t)))
            nums[i].data.body = fmt(it["value"] if t >= 1 else v)
            nums[i].location.z = h + (0.06 if i != hero else 0.075)
            nums[i].hide_render = t <= 0
            if i == hero:
                surge = max(0.0, 1 - abs((f - (f0 + d + 4)) / 10.0))
                glow.data.energy = (14 + 30 * surge) * min(1.0, max(0.0, t))
                gcore_m.node_tree.nodes["Emission"].inputs[1].default_value = 3.0 + 6 * surge
        t = L.smooth((f - 1) / (frames - 1))
        a = math.radians(-4 + 9 * t)                    # drift a few degrees to the right
        dist = 5.6 - 0.7 * t
        cam.location = Vector((math.sin(a) * dist, -math.cos(a) * dist, 1.08 - 0.1 * t))
        tgt.location = Vector((0.02 * t, 0, 0.42))
        focus.location = Vector((xs[hero] * t, 0, 0.5))
        title.hide_render = f < 6 or f in (8, 9, 12); sub.hide_render = f < 18
    return s, update, {}

SPEC = dict(title="$60 A MONTH,\nINVESTED", subtitle="7% a year, never touched", frames=150,
            items=[dict(label="1 yr", value=745), dict(label="5 yrs", value=4300), dict(label="10 yrs", value=10400),
                   dict(label="20 yrs", value=31000), dict(label="30 yrs", value=73000)])

if __name__ == "__main__":
    out = sys.argv[1]; mode = sys.argv[2]
    s, update, info = build(SPEC)
    sc = int(os.environ.get("SCALE", "100"))
    if mode == "test": L.render_frames(out, [int(x) for x in sys.argv[3].split(",")], update, sc)
    else:
        a, b = (int(x) for x in sys.argv[3].split("-")); L.render_frames(out, range(a, b + 1), update, sc)
