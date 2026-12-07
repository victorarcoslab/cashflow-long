"""Shot: Kinetic Quote. Extruded words popping in line by line in a dark studio; one highlighted word. Vertical."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib as L
from mathutils import Vector

def build(spec):
    frames = spec.get("frames", 120)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "14")))
    pal = L.paleta(spec); L.studio(pal, grid=False)
    lines = [str(x).upper() for x in spec["lines"]][:4]
    hi = str(spec.get("highlight", "")).upper().strip()
    white = L.mat("txt", (0.86, 0.87, 0.9), rough=0.35, emit=(0.9, 0.92, 1.0), emit_strength=0.35)
    gold = L.mat("hi", pal["accent"], rough=0.3, emit=pal["accent"], emit_strength=2.2)
    n = len(lines); size = 0.17; lh = 0.215
    top = 0.62 + (n - 1) * lh / 2 + 0.25
    objs = []
    for i, ln in enumerate(lines):
        is_hi = bool(hi) and hi in ln
        t = L.text(f"l{i}", ln, size, (0, 0, top - i * lh), (math.radians(90), 0, 0), gold if is_hi else white,
                   "Inter-ExtraBold.otf", extrude=0.018)
        t.data.bevel_depth = 0.0025
        L.fit_width(t, 1.02); t["s"] = t.scale.x
        objs.append((t, is_hi))
    glow = L.light("glow", 'POINT', (0, -0.5, top - (n - 1) * lh / 2), 0, pal["accent"], 0.2)
    glow.visible_camera = False; glow.visible_glossy = False
    # thin accent rule under the block
    rule = L.box("rule", (1.0, 0.004, 0.006), (0, 0, top - n * lh + 0.07), L.emit_mat("rule", pal["accent"], 3.0))
    cam, tgt = L.camera(lens=85, loc=(0.3, -6.2, 0.9), target=(0, 0, 0.72), fstop=5.6, focus=(0, 0, 0.8))
    q = frames / 120.0
    def update(f):
        for i, (t, is_hi) in enumerate(objs):
            f0 = (6 + i * 13) * q
            k = L.overshoot((f - f0) / (10 * q), 0.07) if f > f0 else 0.0
            t.hide_render = k <= 0.001
            sc = t["s"] * max(k, 0.001); t.scale = (sc, sc, sc)
        e = L.smooth((f - (6 + n * 13) * q) / (12 * q))
        rule.scale.x = max(0.001, e); rule.hide_render = e <= 0.001
        glow.data.energy = 18 * e
        t = L.smooth((f - 1) / (frames - 1)); a = math.radians(5 - 10 * t); d = 6.2 - 0.9 * t
        cam.location = Vector((math.sin(a) * d, -math.cos(a) * d, 0.95 - 0.05 * t))
        tgt.location = Vector((0, 0, 0.74))
    return s, update, {}

SPEC = dict(frames=120, lines=["The amount", "was never", "the secret.", "Starting was."], highlight="Starting", seed=0)
