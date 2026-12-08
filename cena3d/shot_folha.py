"""Shot: Sheet. A printed sheet (map, blueprint, declassified document) lying on a desk under a lamp, with the tools of
the trade around it; the camera drifts and pushes in. The picture on the sheet is drawn by the channel's `quadro`
engine in the prep job (spec["tex"]). Vertical."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib as L
from mathutils import Vector

def build(spec):
    frames = spec.get("frames", 120)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "14")))
    pal = L.paleta(spec); seed = int(spec.get("seed", 0)); kind = spec.get("kind", "map")
    img = bpy.data.images.load(spec["tex"]); asp = img.size[0] / max(img.size[1], 1)
    SW = 0.25 if asp >= 1 else 0.2; SH = SW / asp
    woods = [((0.03, 0.017, 0.01), (0.13, 0.065, 0.032)), ((0.02, 0.02, 0.022), (0.07, 0.07, 0.075)), ((0.05, 0.03, 0.015), (0.2, 0.12, 0.06))]
    if kind == "blueprint":
        dm = L.mat("board", (0.03, 0.045, 0.05), rough=0.6); L.add_noise_rough(dm, 30, 0.45, 0.75, bump=0.02)
        L.box("desk", (3, 3, 0.06), (0, 0, -0.03), dm)
    else:
        L.box("desk", (3, 3, 0.06), (0, 0, -0.03), L.wood("desk", *woods[seed % 3]))
    rz = math.radians((-5, 4, -3, 6)[seed % 4])
    if kind == "document":                                   # manila folder under the page
        L.box("folder", (SW * 1.22, SH * 1.12, 0.0016), (0.012, -0.008, 0.0008), L.mat("manila", (0.55, 0.4, 0.2), rough=0.8), rot=(0, 0, rz + math.radians(5)))
    else:                                                   # white print margin
        L.box("margin", (SW + 0.012, SH + 0.012, 0.0006), (0, 0, 0.0011 if kind != "document" else 0.002), L.mat("paper", (0.82, 0.8, 0.74), rough=0.8), rot=(0, 0, rz))
    m = L.image_mat("sheet", spec["tex"], rough=0.55 if kind == "blueprint" else 0.8, bump=0.02)
    L.plane("sheet", SW, SH, (0, 0, 0.0026), (0, 0, rz), m)
    black = L.mat("black", (0.02, 0.02, 0.025), rough=0.25, coat=1.0); brass = L.mat("brass", (0.78, 0.55, 0.22), rough=0.3, metal=1.0)
    ex, ey = SW / 2, SH / 2
    L.cyl("pencil", 0.0038, 0.15, (ex + 0.035, -0.02, 0.0038), (math.pi / 2, 0, math.radians(14)), L.mat("pencil", (0.75, 0.52, 0.08), rough=0.4))
    if kind == "blueprint":
        L.box("ruler", (0.26, 0.022, 0.002), (-0.01, -ey - 0.035, 0.001), L.mat("ruler", (0.7, 0.72, 0.74), rough=0.3, metal=0.9), rot=(0, 0, math.radians(-3)))
        L.cyl("roll", 0.016, 0.3, (0.02, ey + 0.105, 0.016), (0, math.pi / 2, math.radians(4)), L.mat("roll", (0.05, 0.14, 0.4), rough=0.6))
    elif kind == "document":
        L.box("stamp", (0.05, 0.022, 0.016), (-ex - 0.05, 0.03, 0.008), L.mat("rubber", (0.35, 0.03, 0.03), rough=0.6), bevel=0.002, rot=(0, 0, math.radians(20)))
        L.cyl("handle", 0.008, 0.035, (-ex - 0.05, 0.03, 0.033), material=L.wood("hw"))
        L.cyl("pen", 0.0048, 0.14, (0.03, -ey - 0.04, 0.0048), (math.pi / 2, 0, math.radians(80)), black)
    else:                                                   # compass and magnifier ring
        L.cyl("compass", 0.026, 0.008, (-ex - 0.045, -0.03, 0.004), material=brass)
        L.cyl("face", 0.022, 0.0005, (-ex - 0.045, -0.03, 0.0083), material=L.mat("face", (0.9, 0.88, 0.8), rough=0.3))
        L.box("needle", (0.034, 0.003, 0.0006), (-ex - 0.045, -0.03, 0.009), L.mat("needle", (0.7, 0.05, 0.03), rough=0.4), rot=(0, 0, math.radians(35 + seed * 40)))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.003, location=(ex + 0.02, ey + 0.045, 0.004)); bpy.context.object.data.materials.append(brass)
        bpy.ops.object.shade_smooth()
        L.cyl("mh", 0.0045, 0.07, (ex + 0.02 + 0.055, ey + 0.045 + 0.03, 0.0045), (math.pi / 2, 0, math.radians(-62)), black)
    tt = str(spec.get("title", "")).strip().upper()
    if tt:                                                  # typed label strip above the sheet
        strip = L.box("strip", (0.2, 0.034, 0.0008), (0, ey + 0.04, 0.0008), L.mat("strip", (0.86, 0.84, 0.78), rough=0.8), rot=(0, 0, rz * 0.5))
        t = L.text("title", tt, 0.017, (0, ey + 0.04, 0.0014), (0, 0, rz * 0.5), L.mat("ink", (0.05, 0.05, 0.06), rough=0.7), "Inter-ExtraBold.otf"); L.fit_width(t, 0.185)
    L.light("lamp", 'SPOT', (0.5, 0.25, 0.5), 30, (1.0, 0.8, 0.56), 0.06, target=(0, 0, 0), spot=math.radians(62), blend=0.7)
    L.light("fill", 'AREA', (-0.7, -0.5, 0.9), 7, pal["cool"], 1.0, target=(0, 0, 0))
    cam, tgt = L.camera(lens=50, loc=(0.05, -0.42, 0.62), target=(0, -0.04, 0), fstop=3.2, focus=(0, 0, 0.003))
    sx = (-1, 1)[seed % 2]
    def update(f):
        k = L.smooth((f - 1) / max(frames - 1, 1))
        cam.location = Vector((sx * (0.05 - 0.07 * k), -0.44 + 0.05 * k, 0.7 - 0.09 * k))
        tgt.location = Vector((sx * (0.01 - 0.015 * k), -0.055 + 0.02 * k, 0))
    return s, update, {}

SPEC = dict(frames=96, kind="map", title="The strangest border", tex="/tmp/q/3_1600.jpg", seed=1)
