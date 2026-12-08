"""cena3d: helpers for cinematic Blender shots rendered headless on CPU (Cycles)."""
import bpy, math, os, random
from mathutils import Vector

FONT_DIR = "/usr/share/fonts/opentype/inter/"
_fonts = {}

def font(name="Inter-SemiBold.otf"):
    if name not in _fonts:
        p = name if os.path.isabs(name) else FONT_DIR + name
        if not os.path.exists(p):
            import glob
            hits = glob.glob("/usr/share/fonts/**/" + name, recursive=True) or \
                   glob.glob("/usr/share/fonts/**/" + name.replace(".otf", ".ttf"), recursive=True) or \
                   glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf", recursive=True)
            p = hits[0]
        _fonts[name] = bpy.data.fonts.load(p)
    return _fonts[name]

def reset(w=1080, h=1920, fps=30, frames=150, samples=48):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _fonts.clear()
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    if os.environ.get("CENA3D_GPU") == "1":
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for kind in ("OPTIX", "CUDA"):
                try:
                    prefs.compute_device_type = kind; prefs.get_devices()
                    devs = [d for d in prefs.devices if d.type == kind]
                    if devs:
                        for d in prefs.devices: d.use = d.type == kind
                        s.cycles.device = 'GPU'; print("cena3d GPU:", kind, [d.name for d in devs], flush=True); break
                except Exception as e: print("gpu", kind, e)
        except Exception as e: print("gpu prefs", e)
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.05
    s.cycles.use_denoising = True
    try: s.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception as e: print("denoiser", e)
    s.cycles.max_bounces = 6
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 3
    s.cycles.transmission_bounces = 6
    s.cycles.transparent_max_bounces = 8
    s.cycles.volume_bounces = 0
    s.cycles.sample_clamp_indirect = 4.0
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.fps = fps
    s.frame_start, s.frame_end = 1, frames
    s.render.image_settings.file_format = 'PNG'
    s.render.threads_mode = 'AUTO'
    s.view_settings.view_transform = 'AgX'
    try: s.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e: print("look", e)
    w_ = bpy.data.worlds.new("W"); s.world = w_
    w_.use_nodes = True
    bg = w_.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.012, 0.014, 0.02, 1)
    bg.inputs[1].default_value = 1.0
    return s

def link(ob):
    bpy.context.scene.collection.objects.link(ob); return ob

def mat(name, color=(0.8,0.8,0.8), rough=0.5, metal=0.0, emit=None, emit_strength=0.0,
        transmission=0.0, coat=0.0, ior=1.45, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = tuple(color) + (1,) if len(color) == 3 else color
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["IOR"].default_value = ior
    if transmission: b.inputs["Transmission Weight"].default_value = transmission
    if coat: b.inputs["Coat Weight"].default_value = coat
    if emit is not None:
        b.inputs["Emission Color"].default_value = tuple(emit) + (1,)
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1: b.inputs["Alpha"].default_value = alpha
    return m

def bsdf(m): return m.node_tree.nodes["Principled BSDF"]

def add_noise_rough(m, scale=40, lo=0.25, hi=0.6, bump=0.0, detail=6):
    """procedural roughness + bump variation so surfaces don't read as CG-clean"""
    nt = m.node_tree; b = bsdf(m)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = lo; mr.inputs["To Max"].default_value = hi
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def wood(name="wood", dark=(0.035,0.018,0.01), light=(0.16,0.075,0.035)):
    m = mat(name, rough=0.35, coat=0.3)
    nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.2, 14, 14)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.0
    n.inputs["Detail"].default_value = 10; n.inputs["Distortion"].default_value = 1.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = dark + (1,)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = light + (1,)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.22; mr.inputs["To Max"].default_value = 0.5
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
    nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def image_mat(name, path, rough=0.6, emit=0.0, bump=0.0):
    m = mat(name, rough=rough)
    nt = m.node_tree; b = bsdf(m)
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 300
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def box(name, size, loc=(0,0,0), material=None, bevel=0.0, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name; ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        md = ob.modifiers.new("bev", "BEVEL"); md.width = bevel; md.segments = 3
        bpy.ops.object.shade_smooth()
        try: ob.data.use_auto_smooth = True
        except Exception: pass
    if material: ob.data.materials.append(material)
    return ob

def plane(name, sx, sy, loc=(0,0,0), rot=(0,0,0), material=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name; ob.scale = (sx, sy, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material: ob.data.materials.append(material)
    return ob

def cyl(name, r, depth, loc=(0,0,0), rot=(0,0,0), material=None, verts=48, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.object; ob.name = name
    if smooth:
        bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, "shade_auto_smooth") else bpy.ops.object.shade_smooth()
    if material: ob.data.materials.append(material)
    return ob

def text(name, body, size=0.1, loc=(0,0,0), rot=(math.pi/2,0,0), material=None, fnt="Inter-SemiBold.otf",
         align='CENTER', extrude=0.0, valign='CENTER', spacing=1.0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size
    cu.font = font(fnt); cu.align_x = align; cu.align_y = valign; cu.extrude = extrude
    cu.space_character = spacing
    ob = bpy.data.objects.new(name, cu); link(ob)
    ob.location = loc; ob.rotation_euler = rot
    if material: cu.materials.append(material)
    return ob

def emit_mat(name, color=(1,1,1), strength=2.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = tuple(color)+(1,); e.inputs[1].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    return m

def light(name, kind, loc, energy, color=(1,1,1), size=1.0, rot=None, target=None, spot=None, blend=0.4, size_y=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA':
        ld.size = size
        if size_y: ld.shape = 'RECTANGLE'; ld.size_y = size_y
    elif kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'SPOT' and spot: ld.spot_size = spot; ld.spot_blend = blend
    ob = bpy.data.objects.new(name, ld); link(ob); ob.location = loc
    if rot: ob.rotation_euler = rot
    if target is not None: look_at(ob, target)
    return ob

def look_at(ob, target):
    d = Vector(target) - Vector(ob.location)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def camera(lens=85, loc=(0,-3,1), target=(0,0,0.5), fstop=None, focus=None):
    cd = bpy.data.cameras.new("Cam"); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    cam = bpy.data.objects.new("Cam", cd); link(cam); cam.location = loc
    tgt = bpy.data.objects.new("CamTarget", None); link(tgt); tgt.location = target
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        fo = bpy.data.objects.new("Focus", None); link(fo); fo.location = focus or target
        cd.dof.focus_object = fo
        cam["focus"] = fo.name
    bpy.context.scene.camera = cam
    return cam, tgt

def haze(size=(8,8,5), loc=(0,0,2), density=0.012, color=(0.8,0.85,1.0)):
    ob = box("haze", size, loc)
    m = bpy.data.materials.new("haze"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    v = nt.nodes.new("ShaderNodeVolumeScatter"); v.inputs["Density"].default_value = density
    v.inputs["Color"].default_value = tuple(color)+(1,)
    try: v.inputs["Anisotropy"].default_value = 0.4
    except Exception: pass
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(v.outputs[0], o.inputs["Volume"])
    ob.data.materials.append(m)
    return ob

def key(ob, path, frame, value=None, index=-1):
    if value is not None:
        if index >= 0:
            v = getattr(ob, path); v[index] = value
        else: setattr(ob, path, value)
    ob.keyframe_insert(path, frame=frame, index=index)

def fcurves_of(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action: return []
    if hasattr(ad.action, "fcurves"): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(bag.fcurves) if bag else []

def ease(idblock, interp='BEZIER', easing='AUTO'):
    for fc in fcurves_of(idblock):
        for k in fc.keyframe_points:
            k.interpolation = interp
            if interp != 'BEZIER': k.easing = easing

def smooth(t):  # smootherstep 0..1
    t = max(0.0, min(1.0, t)); return t*t*t*(t*(6*t-15)+10)

def overshoot(t, amt=0.08):
    """0..1 with slight overshoot then settle"""
    t = max(0.0, min(1.0, t))
    if t < 0.7: return (1+amt) * smooth(t/0.7)
    return 1 + amt * (1 - smooth((t-0.7)/0.3))

def in_frame_report(objs, frames, margin=0.03):
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene; bad = []
    for f in frames:
        s.frame_set(f)
        for ob in objs:
            for corner in ob.bound_box:
                x, y, z = world_to_camera_view(s, s.camera, ob.matrix_world @ Vector(corner))
                if not (margin < x < 1-margin and margin < y < 1-margin and z > 0):
                    bad.append((ob.name, f, round(x,2), round(y,2))); break
    return bad

def render_frames(outdir, frames=None, update=None, scale=100):
    """render frame by frame; update(frame) lets shots change text bodies etc."""
    import time
    s = bpy.context.scene; os.makedirs(outdir, exist_ok=True)
    s.render.resolution_percentage = scale
    frames = frames or range(s.frame_start, s.frame_end + 1)
    t0 = time.time()
    for i, f in enumerate(frames):
        p = os.path.join(outdir, f"{f:04d}.png")
        if os.path.exists(p): continue
        s.frame_set(f)
        if update: update(f)
        s.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"frame {f} done, {time.time()-t0:.0f}s total", flush=True)


# ------------------------------------------------------------------ paletas e estúdio (variação dentro do estilo)
PALETAS = [
    dict(nome="ouro",   accent=(1.0, 0.62, 0.16), cool=(0.45, 0.65, 1.0), wall=(0.016, 0.02, 0.03),  key=(0.85, 0.92, 1.0)),
    dict(nome="menta",  accent=(0.25, 0.95, 0.62), cool=(0.55, 0.6, 1.0),  wall=(0.014, 0.022, 0.024), key=(0.9, 0.95, 1.0)),
    dict(nome="coral",  accent=(1.0, 0.36, 0.26), cool=(0.4, 0.7, 0.95),  wall=(0.024, 0.017, 0.02),  key=(1.0, 0.92, 0.86)),
    dict(nome="ciano",  accent=(0.2, 0.8, 1.0),   cool=(0.75, 0.6, 1.0),  wall=(0.012, 0.018, 0.03),  key=(0.9, 0.93, 1.0)),
    dict(nome="ambar",  accent=(1.0, 0.78, 0.3),  cool=(0.5, 0.75, 0.9),  wall=(0.026, 0.02, 0.014),  key=(1.0, 0.9, 0.78)),
]

def paleta(spec):
    return PALETAS[int(spec.get("seed", 0)) % len(PALETAS)]

def studio(pal, wall_y=2.4, grid=True, gap=0.26, floor_rough=0.12):
    """dark glossy floor + lit back wall with a faint grid + key/rim lights. Never pure black."""
    s = bpy.context.scene
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.006, 0.008, 0.014, 1)
    fm = mat("floor", (0.012, 0.013, 0.016), rough=floor_rough); add_noise_rough(fm, 9, floor_rough * 0.6, floor_rough * 1.8)
    plane("floor", 10, 10, (0, 1, 0), material=fm)
    plane("wall", 10, 5, (0, wall_y, 2.5), (math.pi / 2, 0, 0), mat("wall", pal["wall"], rough=0.95))
    if grid:
        gm = emit_mat("grid", pal["cool"], 0.10)
        for k in range(0, 12): box(f"gl{k}", (6.0, 0.002, 0.0025), (0, wall_y - 0.01, k * gap), gm)
        for k in range(-11, 12): box(f"gv{k}", (0.0025, 0.002, 3.2), (k * gap, wall_y - 0.01, 1.6), gm)
    light("top", 'AREA', (0, -0.6, 2.6), 90, pal["key"], 1.6, target=(0, 0, 0.4))
    light("rim", 'AREA', (-1.3, 1.0, 1.2), 120, pal["cool"], 0.7, target=(0, 0, 0.5))
    light("rim2", 'AREA', (1.4, 0.9, 0.5), 60, pal["cool"], 0.5, target=(0, 0, 0.4))
    light("wash", 'SPOT', (0, 0.4, 0.05), 5, tuple(c * 0.8 for c in pal["cool"]), 0.3, target=(0, wall_y, 1.2), spot=math.radians(110), blend=1.0)

def fit_width(ob, maxw):
    """scale a text object down so it is at most maxw wide"""
    bpy.context.view_layer.update()
    w = ob.dimensions.x
    if w > maxw and w > 0:
        k = maxw / w; ob.scale = (ob.scale.x * k, ob.scale.y * k, ob.scale.z * k)
    return ob

def money(v, fmt="${:,}"):
    """number as text; from a million up it is shortened ($6.05B, 4.2M) so it never runs off the frame"""
    try:
        a = abs(float(v))
        for lim, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
            if a >= lim:
                t = f"{float(v) / lim:.2f}".rstrip("0").rstrip(".") + suf
                return ("$" + t) if fmt.startswith("$") else (t + "%" if fmt.endswith("%") else t)
        return fmt.format(int(round(v)))
    except Exception: return str(v)
