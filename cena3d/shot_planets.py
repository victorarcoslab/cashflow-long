"""Shot: Planets. One to three bodies floating in space, sized to compare, slowly turning, with labels. Vertical."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib as L
from mathutils import Vector

LOOK = {  # base colours (two tones), banded?, emission
    "earth": ((0.02, 0.12, 0.45), (0.1, 0.4, 0.12), 0, 0), "moon": ((0.25, 0.25, 0.26), (0.55, 0.55, 0.56), 0, 0), "mars": ((0.45, 0.13, 0.05), (0.75, 0.35, 0.18), 0, 0),
    "venus": ((0.7, 0.5, 0.2), (0.9, 0.8, 0.55), 1, 0), "mercury": ((0.3, 0.27, 0.25), (0.55, 0.5, 0.47), 0, 0), "jupiter": ((0.55, 0.33, 0.18), (0.9, 0.78, 0.6), 1, 0),
    "saturn": ((0.6, 0.48, 0.28), (0.92, 0.84, 0.62), 1, 0), "uranus": ((0.35, 0.7, 0.75), (0.6, 0.88, 0.9), 1, 0), "neptune": ((0.05, 0.15, 0.6), (0.2, 0.4, 0.9), 1, 0),
    "pluto": ((0.4, 0.3, 0.25), (0.75, 0.68, 0.6), 0, 0), "sun": ((1.0, 0.35, 0.03), (1.0, 0.8, 0.25), 0, 6.0), "star": ((0.6, 0.75, 1.0), (1.0, 1.0, 1.0), 0, 7.0),
    "red_dwarf": ((0.8, 0.08, 0.02), (1.0, 0.35, 0.1), 0, 4.0), "neutron_star": ((0.5, 0.7, 1.0), (0.9, 0.95, 1.0), 0, 12.0), "black_hole": ((0, 0, 0), (0, 0, 0), 0, 0),
    "asteroid": ((0.12, 0.1, 0.09), (0.35, 0.3, 0.27), 0, 0), "comet": ((0.5, 0.6, 0.65), (0.9, 0.95, 1.0), 0, 0.6), "gas_giant": ((0.3, 0.2, 0.5), (0.8, 0.6, 0.75), 1, 0),
    "planet": ((0.1, 0.3, 0.35), (0.5, 0.6, 0.4), 0, 0),
}

def body_mat(name, kind, seed):
    a, b, band, em = LOOK.get(kind, LOOK["planet"])
    m = L.mat(name, a, rough=0.75); nt = m.node_tree; bs = L.bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.6, 0.6, 9.0) if band else (1, 1, 1); mp.inputs["Location"].default_value = (seed * 1.7, seed * 0.3, seed)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.2 if band else (3.2 if kind != "asteroid" else 6.0)
    n.inputs["Detail"].default_value = 9; n.inputs["Distortion"].default_value = 0.6 if band else 0.2
    r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = 0.4; r.color_ramp.elements[0].color = a + (1,)
    r.color_ramp.elements[1].position = 0.62; r.color_ramp.elements[1].color = b + (1,)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], n.inputs["Vector"]); nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], bs.inputs["Base Color"])
    if em:
        nt.links.new(r.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = em
    elif kind in ("moon", "mercury", "asteroid", "mars", "pluto"):
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    return m

def build(spec):
    frames = spec.get("frames", 120)
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "14")))
    pal = L.paleta(spec); seed = int(spec.get("seed", 0)); rnd = random.Random(seed)
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.005, 0.012, 1)
    sm = L.emit_mat("stars", (0.9, 0.93, 1.0), 2.2)
    for k in range(170):                                         # star field on a far shell
        a, e = rnd.uniform(-1.3, 1.3), rnd.uniform(-0.9, 1.2); d = rnd.uniform(9, 12)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.choice((0.008, 0.012, 0.012, 0.02)), location=(math.sin(a) * d, math.cos(a) * d, e * 5 + 1))
        bpy.context.object.data.materials.append(sm)
    bodies = (spec.get("bodies") or [{"type": "earth", "name": "Earth"}])[:3]
    sizes = [max(0.02, float(b.get("size") or 1)) for b in bodies]; mx = max(sizes)
    rad = [max(0.07, 0.42 * (z / mx) ** 0.5) if len(bodies) > 1 else 0.5 for z in sizes]     # square root so the small one stays visible
    n = len(bodies); zs = [1.25] if n == 1 else ([1.62, 0.78] if n == 2 else [1.85, 1.2, 0.62])
    if n > 1:                                                    # biggest in the middle/top, stack vertically (frame is tall)
        gap = 0.1; tot = sum(2 * r for r in rad) + gap * (n - 1); z = 1.25 + tot / 2; zs = []
        for r in rad: zs.append(z - r); z -= 2 * r + gap
    white = L.emit_mat("lab", (1, 1, 1), 1.6); obs = []
    for k, b in enumerate(bodies):
        kind = str(b.get("type", "planet")); r = rad[k]; x = (0 if n == 1 else (-0.12, 0.12, -0.08)[k])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=(x, 0, zs[k])); ob = bpy.context.object
        bpy.ops.object.shade_smooth(); ob.data.materials.append(body_mat(f"b{k}", kind, seed + k)); ob.rotation_euler = (math.radians(12), 0, k); obs.append(ob)
        if kind == "saturn" or kind == "black_hole":
            bpy.ops.mesh.primitive_circle_add(vertices=96, radius=r * 2.1, fill_type='NOTHING', location=(x, 0, zs[k]), rotation=(math.radians(74), 0, 0.2)); ring = bpy.context.object
            sol = ring.modifiers.new("s", "SOLIDIFY"); bpy.ops.object.convert(target='MESH')
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.extrude_edges_move(); bpy.ops.transform.resize(value=(0.62, 0.62, 0.62)); bpy.ops.object.mode_set(mode='OBJECT')
            ring.data.materials.append(L.emit_mat("acc", (1.0, 0.55, 0.15), 5.0) if kind == "black_hole" else L.mat("ring", (0.75, 0.66, 0.5), rough=0.8, alpha=0.85))
        nm = str(b.get("name", "")).strip()
        if nm:
            t = L.text(f"n{k}", nm.upper(), 0.085, (x + r * 0.0, -r - 0.02, zs[k] - r - 0.085 if n == 1 else zs[k]), (math.radians(90), 0, 0), white, "Inter-ExtraBold.otf")
            if n > 1: t.location = (0.0, -r - 0.05, zs[k] - r + 0.02); 
            L.fit_width(t, 0.75)
    tt = str(spec.get("title", "")).strip().upper()
    if tt:
        t = L.text("title", tt, 0.11, (0, 0.3, 2.3), (math.radians(90), 0, 0), L.emit_mat("tt", pal["accent"], 2.2), "Inter-ExtraBold.otf"); L.fit_width(t, 1.0)
    L.light("sunl", 'SUN', (-3, -2, 2), 4.5, (1.0, 0.96, 0.9), rot=(math.radians(62), 0, math.radians(-58)))
    L.light("rim", 'AREA', (2.2, 1.6, 1.2), 160, pal["cool"], 1.5, target=(0, 0, 1.25))
    cam, tgt = L.camera(lens=50, loc=(0, -5.2, 1.2), target=(0, 0, 1.22))
    def update(f):
        k = L.smooth((f - 1) / max(frames - 1, 1)); a = math.radians(-7 + 14 * k); d = 4.5 - 0.45 * k
        cam.location = Vector((math.sin(a) * d, -math.cos(a) * d, 1.15 + 0.12 * k))
        for i, ob in enumerate(obs): ob.rotation_euler = (math.radians(12), 0, i + 0.5 * k)
    return s, update, {}

SPEC = dict(frames=96, title="How big is it?", seed=2, bodies=[dict(type="jupiter", name="Jupiter", size=11), dict(type="earth", name="Earth", size=1)])
