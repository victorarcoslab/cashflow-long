"""Shot: Money Stacks (bar chart made of cash). Vertical 1080x1920."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import lib as L
from mathutils import Vector

def build(spec, tex_path=None):
    import prep
    tex_path = tex_path or prep.nota()
    frames = spec.get("frames", 150)
    s = L.reset(frames=frames, samples=spec.get("samples", int(os.environ.get("SAMPLES", "14"))))
    rnd = random.Random(7)
    items = spec["items"]           # [{label, amount}] ; last one is the point of the shot
    unit = spec.get("unit", 20)     # money per note
    NW, NL, NT = 0.068, 0.160, 0.003
    gap = 0.135
    xs = [(-1 + i) * gap for i in range(len(items))]

    # desk + backdrop
    desk = L.box("desk", (3.0, 2.4, 0.06), (0, 0.3, -0.03), L.wood())
    wallm = L.mat("wall", (0.035, 0.04, 0.05), rough=0.85); L.add_noise_rough(wallm, 6, 0.7, 0.95, bump=0.05)
    L.plane("wall", 6, 3, (0, 1.6, 1.0), (math.pi/2, 0, 0), wallm)

    # note mesh (shared)
    L.box("note_src", (NW, NL, NT), (0, 0, -5))
    src = bpy.context.object
    face_m = L.image_mat("note_face", tex_path, rough=0.7, bump=0.03)
    # rotate texture on top face: map via UV of cube (top face full image). Long axis = Y, so rotate uv 90deg
    edge_m = L.mat("note_edge", (0.74, 0.72, 0.62), rough=0.9)
    src.data.materials.append(face_m); src.data.materials.append(edge_m)
    bm = bmesh.new(); bm.from_mesh(src.data); bm.normal_update(); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if abs(f.normal.z) > 0.9:
            f.material_index = 0
            for lp in f.loops:
                co = lp.vert.co
                lp[uv].uv = (co.y / NL + 0.5, 0.5 - co.x / NW)
        else: f.material_index = 1
    bm.to_mesh(src.data); bm.free()
    md = src.modifiers.new("bev", "BEVEL"); md.width = 0.0006; md.segments = 1
    band_m = L.mat("band", (0.62, 0.42, 0.16), rough=0.75)

    stacks = []
    for i, it in enumerate(items):
        n = max(1, round(it["amount"] / unit))
        notes = []
        for k in range(n):
            ob = bpy.data.objects.new(f"n{i}_{k}", src.data); L.link(ob)
            for m in src.modifiers:
                mm = ob.modifiers.new(m.name, m.type); mm.width = m.width; mm.segments = m.segments
            ob.location = (xs[i] + rnd.uniform(-0.0018, 0.0018), rnd.uniform(-0.0025, 0.0025), NT * (k + 0.5))
            ob.rotation_euler = (0, 0, rnd.gauss(0, 0.018))
            ob["z"] = ob.location.z
            notes.append(ob)
            if k % 25 == 12 and n - k > 6:
                b = L.box(f"band{i}_{k}", (NW + 0.0024, 0.026, NT * 12 + 0.001), (xs[i], 0, NT * (k + 0.5)), band_m)
                b["z"] = b.location.z; b["band_top"] = k + 6; notes.append(b)
        stacks.append(notes)
        it["n"] = n

    # label cards on desk in front
    card_m = L.mat("card", (0.85, 0.82, 0.74), rough=0.75); L.add_noise_rough(card_m, 200, 0.6, 0.9, bump=0.02)
    ink = L.mat("ink", (0.03, 0.03, 0.035), rough=0.6)
    cards = []
    for i, it in enumerate(items):
        cy = -0.155
        c = L.box(f"card{i}", (0.112, 0.062, 0.0012), (xs[i], cy, 0.0008), card_m, rot=(0, 0, rnd.uniform(-0.05, 0.05)))
        t = L.text(f"lab{i}", it["label"].upper(), 0.028, (xs[i], cy, 0.0018), (0, 0, c.rotation_euler.z), ink, "Inter-ExtraBold.otf")
        cards += [c]
    # floating amounts above each stack (real objects, emissive warm white)
    num_m = L.emit_mat("num", (1.0, 0.93, 0.8), 2.2)
    gold_m = L.emit_mat("numgold", (1.0, 0.72, 0.25), 3.5)
    nums = []
    for i, it in enumerate(items):
        t = L.text(f"num{i}", "$0", 0.04, (xs[i], 0, 0.05), (math.radians(78), 0, 0),
                   gold_m if i == len(items) - 1 else num_m, "Inter-Bold.otf")
        nums.append(t)
    # title, standing behind
    tm = L.emit_mat("title", (1, 1, 1), 1.6)
    title = L.text("title", spec["title"].upper(), 0.05, (0, 0.25, 0.545), (math.radians(84), 0, 0), tm, "Inter-ExtraBold.otf", spacing=1.02)
    sub = L.text("sub", spec.get("subtitle", ""), 0.026, (0, 0.25, 0.485), (math.radians(84), 0, 0),
                 L.emit_mat("subm", (0.75, 0.8, 0.9), 1.0), "Inter-Medium.otf")

    # props: brass lamp out of focus behind, pen, coin
    brass = L.mat("brass", (0.78, 0.55, 0.22), rough=0.28, metal=1.0); L.add_noise_rough(brass, 30, 0.2, 0.42)
    L.cyl("lamp_base", 0.07, 0.015, (-0.33, 0.62, 0.0075), material=brass)
    L.cyl("lamp_stem", 0.008, 0.36, (-0.33, 0.62, 0.19), material=brass)
    bpy.ops.mesh.primitive_cone_add(radius1=0.105, radius2=0.045, depth=0.11, location=(-0.33, 0.62, 0.40), vertices=48)
    shade = bpy.context.object; shade.data.materials.append(L.mat("shade", (0.05, 0.25, 0.16), rough=0.3, coat=0.5))
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, location=(-0.33, 0.62, 0.365))
    bpy.context.object.data.materials.append(L.emit_mat("bulb", (1.0, 0.75, 0.42), 28))
    L.light("lamp_glow", 'POINT', (-0.33, 0.62, 0.33), 6, (1.0, 0.72, 0.4), 0.03)
    pen_m = L.mat("pen", (0.02, 0.02, 0.025), rough=0.2, coat=1.0)
    L.cyl("pen", 0.0048, 0.14, (0.3, -0.07, 0.0048), (math.pi/2, 0, math.radians(24)), pen_m)
    L.cyl("pen_clip", 0.0052, 0.03, (0.3 - 0.0224, -0.07 + 0.0503, 0.0048), (math.pi/2, 0, math.radians(24)), brass)
    for (cx, cy, cz) in ((-0.265, -0.11, 0.002), (-0.25, -0.085, 0.002), (-0.262, -0.107, 0.0062)):
        L.cyl("coin", 0.0125, 0.0022, (cx, cy, cz), material=brass, verts=40)

    # lights
    key = L.light("key", 'AREA', (-0.9, -0.55, 0.85), 55, (1.0, 0.80, 0.58), 0.35, target=(0, 0, 0.1))
    rim = L.light("rim", 'AREA', (0.9, 0.9, 0.55), 30, (0.55, 0.72, 1.0), 0.5, target=(0, 0, 0.12))
    fill = L.light("fill", 'AREA', (0.5, -1.6, 0.5), 5, (0.6, 0.7, 1.0), 1.2, target=(0, 0, 0.1))
    wallwash = L.light("wash", 'SPOT', (0.9, 0.6, 0.15), 22, (0.35, 0.5, 0.85), 0.2, target=(-0.1, 1.6, 0.75), spot=math.radians(80), blend=0.9)
    spot = L.light("spot", 'SPOT', (xs[-1] + 0.15, -0.35, 0.75), 0, (1.0, 0.86, 0.6), 0.02, target=(xs[-1], 0, 0.0), spot=math.radians(13), blend=0.5)

    cam, tgt = L.camera(lens=85, loc=(0.28, -2.25, 0.08), target=(0, 0, 0.16), fstop=3.2, focus=(0, -0.03, 0.1))
    focus = bpy.data.objects[cam["focus"]]

    g0 = 8
    rate = spec.get("rate") or max(it["n"] for it in items) / (frames * 0.6)   # notes per frame
    last = len(items) - 1
    def update(f):
        # stacks
        for i, notes in enumerate(stacks):
            n = items[i]["n"]
            raw = max(0.0, (f - g0) * rate); shown = min(n, raw)
            for ob in notes:
                if "band_top" in ob:
                    vis = shown >= min(ob["band_top"], n); ob.hide_render = not vis; continue
                k = int(ob.name.split("_")[1])
                d = raw - k
                ob.hide_render = d <= 0
                drop = max(0.0, 1 - d / 2.5)        # falls the last 2 cm
                ob.location.z = ob["z"] + 0.03 * drop * drop
            val = items[i]["amount"] if shown >= n else int(shown * unit)
            nums[i].data.body = "${:,}".format(int(round(val)))
            nums[i].location.z = NT * shown + 0.046
            sc = 1.0
            if shown >= n:
                fe = g0 + n / rate; sc = 1 + 0.16 * max(0, 1 - (f - fe) / 9.0)
            nums[i].scale = (sc, sc, sc)
        # camera: rise + gentle push toward the small stack
        t = L.smooth((f - 1) / (frames - 1))
        cam.location = Vector((0.26 - 0.14 * t, -2.45 + 0.30 * t, 0.07 + 0.36 * t))
        tgt.location = Vector((0.0 + 0.012 * t, 0, 0.235 - 0.015 * t))
        focus.location = Vector((0.0 + xs[last] * t, -0.03, 0.08))
        # last second: light narrows onto the small stack
        u = L.smooth((f - (frames - 40)) / 30.0)
        spot.data.energy = 26 * u
        key.data.energy = 55 * (1 - 0.45 * u)
        fill.data.energy = 5 * (1 - 0.5 * u)
        # title flicker-on
        on = f >= 14 and f not in (16, 17, 20)
        title.hide_render = not on; sub.hide_render = f < 26
    return s, update, dict(labels=nums + [title, sub] + cards)

SPEC = dict(title="Where $4,200 went", subtitle="one month, one paycheck", unit=20, frames=150,
            items=[dict(label="Rent", amount=1850), dict(label="Car", amount=640), dict(label="Saved", amount=60)])

if __name__ == "__main__":
    out = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else "test"
    import nota; nota.make("/tmp/nota.png")
    s, update, info = build(SPEC, "/tmp/nota.png")
    sc = int(os.environ.get("SCALE", "100"))
    if mode == "test":
        fr = [int(x) for x in sys.argv[3].split(",")]
        L.render_frames(out, fr, update, sc)
    else:
        a, b = (int(x) for x in sys.argv[3].split("-"))
        L.render_frames(out, range(a, b + 1), update, sc)
