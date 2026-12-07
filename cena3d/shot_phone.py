"""Shot: Phone Screen (invented bank app) standing on a dark desk; a notification card pops in beside it. Vertical."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import lib as L, prep
from mathutils import Vector

def build(spec):
    frames = spec.get("frames", 120)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "14")))
    pal = L.paleta(spec); seed = int(spec.get("seed", 0))
    woods = [((0.02, 0.02, 0.022), (0.07, 0.07, 0.075)), ((0.035, 0.018, 0.01), (0.16, 0.075, 0.035)), ((0.05, 0.03, 0.015), (0.2, 0.12, 0.06))]
    L.box("desk", (3, 2.4, 0.06), (0, 0.3, -0.03), L.wood("desk", *woods[seed % 3]))
    wm = L.mat("wall", tuple(c * 2.0 for c in pal["wall"]), rough=0.9); L.add_noise_rough(wm, 6, 0.7, 0.95, bump=0.05)
    L.plane("wall", 6, 3, (0, 1.3, 1.0), (math.pi / 2, 0, 0), wm)
    PW, PH = 0.075, 0.158
    R = (math.radians(76), 0, math.radians(-12)); Rb = (R[0] - math.pi / 2, 0, R[2]); C = Vector((0, 0, PH / 2 + 0.004))
    M = mathutils.Euler(Rb).to_matrix()
    def at(x, z, off): return C + M @ Vector((x, off, z))
    body = L.mat("phone", (0.02, 0.022, 0.028), rough=0.25, metal=0.8, coat=0.5)
    L.box("phone", (PW, 0.008, PH), C, body, bevel=0.0035, rot=Rb)
    scr = L.image_mat("screen", prep.tela(spec), rough=0.08, emit=1.15)
    L.plane("screen", PW - 0.006, PH - 0.006, at(0, 0, -0.0042), R, scr)
    # notification card floating beside the phone (real object, catches light)
    card = L.box("note", (0.1, 0.0015, 0.03), (0, 0, 0), L.mat("notem", (0.9, 0.91, 0.94), rough=0.5, emit=(0.9, 0.92, 1.0), emit_strength=0.25), bevel=0.003, rot=(Rb[0], 0, 0))
    dot = L.box("ndot", (0.007, 0.001, 0.007), (0, 0, 0), L.emit_mat("ndot", pal["accent"], 3.0), rot=(Rb[0], 0, 0))
    ink = L.mat("ink", (0.04, 0.045, 0.06), rough=0.7)
    b1 = L.text("b1", str(spec.get("banner", ""))[:26], 0.0078, (0, 0, 0), (R[0], 0, 0), ink, "Inter-Bold.otf", align='LEFT'); L.fit_width(b1, 0.076)
    b2 = L.text("b2", str(spec.get("banner_sub", ""))[:32], 0.0058, (0, 0, 0), (R[0], 0, 0), L.mat("ink2", (0.25, 0.27, 0.32), rough=0.7), "Inter-Medium.otf", align='LEFT'); L.fit_width(b2, 0.076)
    has_banner = bool(str(spec.get("banner", "")).strip())
    tm = L.emit_mat("title", (1, 1, 1), 1.8)
    title = L.text("title", str(spec.get("title", "")).upper(), 0.0145, (0, 0.02, 0.243), (math.radians(84), 0, 0), tm, "Inter-ExtraBold.otf"); L.fit_width(title, 0.14)
    L.light("key", 'AREA', (-0.45, -0.5, 0.55), 9, (1.0, 0.84, 0.66), 0.25, target=(0, 0, 0.08))
    L.light("rim", 'AREA', (0.5, 0.55, 0.38), 14, pal["cool"], 0.3, target=(0, 0, 0.08))
    L.light("wash", 'SPOT', (0.6, 0.5, 0.1), 8, tuple(c * 0.9 for c in pal["cool"]), 0.2, target=(-0.1, 1.3, 0.6), spot=math.radians(80), blend=0.9)
    cam, tgt = L.camera(lens=85, loc=(0.08, -0.74, 0.25), target=(0, 0, 0.118), fstop=4.0, focus=(0, -0.01, 0.08))
    q = frames / 120.0
    def update(f):
        k = L.overshoot((f - 30 * q) / (12 * q), 0.08) if f > 30 * q else 0.0
        base = Vector((0.004, -0.004, 0.199))
        for ob, off in ((card, Vector((0, 0, 0))), (dot, Vector((-0.041, -0.0016, 0))), (b1, Vector((-0.032, -0.0016, 0.0045))), (b2, Vector((-0.032, -0.0016, -0.0065)))):
            ob.hide_render = (not has_banner) or k <= 0.001
            ob.location = base + off * max(k, 0.001) + Vector((0, 0, -0.012 * (1 - min(k, 1))))
            if ob in (card, dot): ob.scale = (max(k, 0.001),) * 3
        t = L.smooth((f - 1) / (frames - 1)); a = math.radians(-8 + 13 * t); d = 0.76 - 0.07 * t
        cam.location = Vector((math.sin(a) * d, -math.cos(a) * d, 0.24 + 0.02 * t))
        title.hide_render = f < 5
    return s, update, {}

SPEC = dict(frames=120, title="Dana's account", header="Checking", big_label="Available", big_value="$312", seed=0,
            rows=[dict(label="Rent", value="-$1,400"), dict(label="Card minimum", value="-$190"), dict(label="Paycheck", value="+$3,200")],
            banner="Card payment due", banner_sub="Minimum $190 by Friday")
