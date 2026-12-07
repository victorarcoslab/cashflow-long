"""Shot: Palito (boneco de palito 3D feito de tubos lisos, sem rosto, agindo na cena). Vertical.
O boneco não usa armature: cada quadro calcula as juntas por conta (IK de 2 ossos) e estica tubos entre elas.
História: sentado e abatido num maço de notas -> uma moeda rola até ele -> ele pega -> levanta e ergue a moeda
enquanto as barras de vidro sobem atrás."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib as L
from mathutils import Vector, Quaternion

V = Vector
UP = V((0, 0, 1))

# ---------- medidas do boneco (1,0 de altura em pé) ----------
R_LIMB, R_BODY, R_HEAD = 0.018, 0.022, 0.082
LEG, ARM, SPINE, NECK = 0.235, 0.18, 0.31, 0.035
HIP_W, SH_W = 0.036, 0.05


def ik(a, b, l1, l2, pole):
    """junta do meio de uma cadeia de 2 ossos de a até b, dobrando para o lado de `pole`"""
    d = b - a; dist = d.length
    dist = max(1e-5, min(dist, (l1 + l2) * 0.999))
    dn = d.normalized()
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = pole - dn * pole.dot(dn)
    p = p.normalized() if p.length > 1e-6 else UP
    return a + dn * x + p * h, a + dn * dist


class Tubo:
    def __init__(self, name, r, material):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=1.0, vertices=24)
        self.ob = bpy.context.object; self.ob.name = name
        bpy.ops.object.shade_smooth()
        self.ob.rotation_mode = 'QUATERNION'
        self.ob.data.materials.append(material)

    def set(self, a, b):
        d = b - a
        self.ob.location = (a + b) / 2
        self.ob.scale = (1, 1, max(1e-4, d.length))
        self.ob.rotation_quaternion = d.to_track_quat('Z', 'Y')


def bola(name, r, material, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2)
    ob = bpy.context.object; ob.name = name
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(material)
    return ob


class Palito:
    """pose = dict(hip, lean (graus p/ frente), curve, head (graus), hand_r, hand_l, foot_r, foot_l) ; olha para +X"""
    def __init__(self, material):
        m = material
        self.t = {n: Tubo(n, R_LIMB, m) for n in ("uar", "far", "ual", "fal", "ulr", "llr", "ull", "lll", "ftr", "ftl")}
        self.t.update({n: Tubo(n, R_BODY, m) for n in ("sp1", "sp2", "neck")})
        self.j = {n: bola("j_" + n, R_LIMB, m, 16) for n in ("elr", "ell", "knr", "knl", "anr", "anl", "tor", "tol")}
        self.j.update({n: bola("j_" + n, R_BODY, m, 16) for n in ("hip", "mid", "chest")})
        self.j.update({n: bola("j_" + n, R_LIMB * 1.45, m, 20) for n in ("hr", "hl")})
        self.head = bola("head", R_HEAD, m, 48)

    def pose(self, p):
        hip = V(p["hip"]); a = math.radians(p["lean"])
        sd = V((math.sin(a), 0, math.cos(a)))                       # direção da coluna
        perp = V((-math.cos(a), 0, math.sin(a)))                    # costas
        chest = hip + sd * SPINE
        mid = hip + sd * SPINE * 0.5 + perp * p.get("curve", 0.0)
        ha = math.radians(p["lean"] * 0.55 + p["head"])
        hd = V((math.sin(ha), 0, math.cos(ha)))
        neck_top = chest + hd * NECK
        head = neck_top + hd * (R_HEAD * 0.93)
        self.t["sp1"].set(hip, mid); self.t["sp2"].set(mid, chest); self.t["neck"].set(chest, neck_top)
        self.j["hip"].location = hip; self.j["mid"].location = mid; self.j["chest"].location = chest
        self.head.location = head
        for s, sg in (("r", -1), ("l", 1)):                         # r = lado da câmera (y negativo)
            sh = chest - sd * 0.015 + V((0, sg * SH_W, 0))
            el, hand = ik(sh, V(p["hand_" + s]), ARM, ARM, V(p.get("epole_" + s, (-0.6, sg * 0.5, -0.6))))
            self.t["ua" + s].set(sh, el); self.t["fa" + s].set(el, hand)
            self.j["el" + s].location = el; self.j["h" + s].location = hand
            hp = hip + V((0, sg * HIP_W, 0))
            an = V(p["foot_" + s])
            kn, an = ik(hp, an, LEG, LEG, V(p.get("kpole", (1, 0, 0.35))))
            toe = an + V((0.075, 0, -0.012))
            self.t["ul" + s].set(hp, kn); self.t["ll" + s].set(kn, an); self.t["ft" + s].set(an, toe)
            self.j["kn" + s].location = kn; self.j["an" + s].location = an; self.j["to" + s].location = toe
        self.hand_r = V(p["hand_r"]); self.head_pos = head; self.chest = chest
        return head


def lerp(a, b, t):
    if isinstance(a, (int, float)): return a + (b - a) * t
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def at(keys, f):
    """keys: lista ordenada de (quadro, pose); mistura suave entre vizinhos"""
    if f <= keys[0][0]: return dict(keys[0][1])
    for (f0, p0), (f1, p1) in zip(keys, keys[1:]):
        if f <= f1:
            t = L.smooth((f - f0) / (f1 - f0))
            return {k: lerp(p0[k], p1[k], t) for k in p0}
    return dict(keys[-1][1])


def glass(name, color, rough=0.06, emit=None, es=0.0):
    return L.mat(name, color, rough=rough, transmission=1.0, ior=1.45, emit=emit, emit_strength=es)


def build(spec):
    import prep
    frames = spec.get("frames", 330)
    q = frames / 330.0
    s = L.reset(frames=frames, samples=int(os.environ.get("SAMPLES", "16")))
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.006, 0.008, 0.014, 1)

    # ---------- palco: mesmo do estilo aprovado (chão escuro brilhante, parede com grade) ----------
    floor_m = L.mat("floor", (0.012, 0.013, 0.016), rough=0.12); L.add_noise_rough(floor_m, 9, 0.07, 0.22)
    L.plane("floor", 8, 8, (0, 1, 0), material=floor_m)
    wall_m = L.mat("wall", (0.016, 0.02, 0.03), rough=0.95)
    L.plane("wall", 8, 4, (0, 2.6, 2.0), (math.pi / 2, 0, 0), wall_m)
    gm = L.emit_mat("grid", (0.45, 0.6, 0.9), 0.12)
    for k in range(0, 10):
        L.box(f"gl{k}", (4.4, 0.002, 0.0025), (0, 2.59, k * 0.2875), gm)
    for k in range(-7, 8):
        L.box(f"gv{k}", (0.0025, 0.002, 2.8), (k * 0.2875, 2.59, 1.4), gm)

    # ---------- maço de notas (assento) ----------
    tex = prep.nota()
    face_m = L.image_mat("note_face", tex, rough=0.7, bump=0.03)
    edge_m = L.mat("note_edge", (0.74, 0.72, 0.62), rough=0.9); L.add_noise_rough(edge_m, 500, 0.7, 0.95, bump=0.25)
    band_m = L.mat("band", (0.62, 0.42, 0.16), rough=0.75)
    import random
    rnd = random.Random(3)
    NB, BH = 8, 0.03
    for k in range(NB):
        rz = rnd.gauss(0, 0.035)
        L.box(f"maco{k}", (0.17, 0.36, BH - 0.002), (rnd.uniform(-0.004, 0.004), 0.02 + rnd.uniform(-0.006, 0.006), BH * (k + 0.5)),
              edge_m, bevel=0.002, rot=(0, 0, rz))
        L.box(f"cinta{k}", (0.174, 0.05, BH - 0.0015), (0, 0.02, BH * (k + 0.5)), band_m, rot=(0, 0, rz))
    L.plane("maco_topo", 0.36, 0.17, (0, 0.02, BH * NB + 0.0004), (0, 0, math.pi / 2 + rz), face_m)
    SEAT = BH * NB

    # ---------- barras de vidro atrás ----------
    grey = glass("smoke", (0.42, 0.47, 0.55), 0.08)
    gold = glass("gold", (1.0, 0.66, 0.18), 0.1, emit=(1.0, 0.5, 0.08), es=0.25)
    core_m = L.emit_mat("core", (0.4, 0.6, 1.0), 0.8)
    gcore_m = L.emit_mat("gcore", (1.0, 0.5, 0.1), 3.0)
    BX = [-0.34, -0.13, 0.08, 0.29, 0.50]; BHT = [0.22, 0.38, 0.58, 0.84, 1.28]; BY, BW = 1.05, 0.15
    bars, cores = [], []
    for i, x in enumerate(BX):
        hero = i == len(BX) - 1
        bars.append(L.box(f"bar{i}", (BW, BW, 1.0), (x, BY, 0), gold if hero else grey, bevel=0.008))
        cores.append(L.box(f"core{i}", (BW * 0.18, BW * 0.18, 1.0), (x, BY, 0), gcore_m if hero else core_m))
    glow = L.light("glow", 'POINT', (BX[-1], BY - 0.2, 0.5), 0, (1.0, 0.6, 0.2), 0.1)
    glow.visible_camera = False; glow.visible_glossy = False; glow.visible_transmission = False

    # ---------- moeda ----------
    CR, CT = 0.062, 0.009
    coin_m = L.mat("coin", (1.0, 0.72, 0.25), rough=0.22, metal=1.0, emit=(1.0, 0.55, 0.12), emit_strength=0.08)
    L.add_noise_rough(coin_m, 60, 0.16, 0.3)
    coin = L.cyl("coin", CR, CT, material=coin_m, verts=64)
    md = coin.modifiers.new("bev", "BEVEL"); md.width = 0.002; md.segments = 2
    rim = L.cyl("coin_rim", CR * 0.78, CT * 1.25, verts=64,
                material=L.mat("coin_in", (1.0, 0.7, 0.22), rough=0.42, metal=1.0, emit=(1.0, 0.55, 0.12), emit_strength=0.12))
    rim.parent = coin
    coin.rotation_mode = 'QUATERNION'
    coin_l = L.light("coin_l", 'POINT', (0, 0, 0), 0, (1.0, 0.62, 0.22), 0.05)
    coin_l.visible_camera = False; coin_l.visible_glossy = False

    # ---------- boneco ----------
    body_m = L.mat("palito", (0.9, 0.9, 0.92), rough=0.62, emit=(0.9, 0.93, 1.0), emit_strength=0.22)
    man = Palito(body_m)

    FR, FL = (0.335, -HIP_W, 0.022), (0.30, HIP_W, 0.022)
    COIN_REST = V((0.50, -0.075, CT / 2 + 0.001))
    sit = dict(hip=(0.05, 0, SEAT + 0.022), lean=34, curve=0.035, head=38,
               hand_r=(0.325, -0.045, 0.495), hand_l=(0.29, 0.045, 0.275), foot_r=FR, foot_l=FL,
               epole_r=(0.5, -0.1, -1.0), epole_l=(-0.6, 0.5, -0.6))
    look = dict(sit, lean=22, curve=0.02, head=-4, hand_r=(0.30, -0.045, 0.30), hand_l=(0.27, 0.045, 0.29),
                epole_r=(-0.3, -0.4, -0.8))
    EP = dict(epole_r=(-0.6, -0.5, -0.6), epole_l=(-0.6, 0.5, -0.6))
    reach = dict(hip=(0.20, 0, 0.225), lean=66, curve=0.03, head=20,
                 hand_r=(COIN_REST.x - 0.005, COIN_REST.y, 0.035), hand_l=(0.33, 0.06, 0.21), foot_r=FR, foot_l=FL, **EP)
    hold = dict(hip=(0.31, 0, 0.482), lean=3, curve=0.0, head=18,
                hand_r=(0.50, -0.07, 0.60), hand_l=(0.37, 0.07, 0.50), foot_r=FR, foot_l=FL, **EP)
    lift = dict(hip=(0.32, 0, 0.486), lean=-2, curve=-0.012, head=-38,
                hand_r=(0.43, -0.085, 1.115), hand_l=(0.20, 0.10, 0.44), foot_r=FR, foot_l=FL,
                epole_r=(-0.8, -0.3, 0.2), epole_l=(-0.6, 0.5, -0.6))
    keys = [(1, sit), (78 * q, sit), (104 * q, look), (124 * q, look), (160 * q, reach), (170 * q, reach),
            (214 * q, hold), (236 * q, hold), (272 * q, lift), (frames, lift)]
    F_ROLL0, F_ROLL1, F_FLAT, F_PICK = 28 * q, 100 * q, 118 * q, 166 * q

    L.light("key", 'AREA', (-0.9, -2.6, 1.5), 120, (1.0, 0.93, 0.84), 2.6, target=(0.25, 0, 0.5))
    fill = L.light("fill", 'AREA', (1.2, -2.4, 0.7), 32, (0.8, 0.88, 1.0), 2.0, target=(0.25, 0, 0.5))
    fill.data.use_shadow = False
    L.light("rim", 'AREA', (-1.2, 1.2, 1.5), 240, (0.45, 0.65, 1.0), 0.7, target=(0.2, 0, 0.6))
    L.light("rim2", 'AREA', (1.5, 0.9, 0.9), 150, (0.5, 0.7, 1.0), 0.6, target=(0.25, 0, 0.5))
    L.light("top", 'AREA', (0.2, 0.6, 2.8), 70, (0.85, 0.92, 1.0), 1.6, target=(0.2, 0.6, 0.3))
    L.light("wash", 'SPOT', (0, 0.9, 0.05), 6, (0.25, 0.4, 0.9), 0.3, target=(0, 2.6, 1.3), spot=math.radians(115), blend=1.0)

    cam, tgt = L.camera(lens=85, loc=(-0.5, -2.8, 0.4), target=(0.25, 0, 0.35), fstop=2.2, focus=(0.2, 0, 0.5))
    focus = bpy.data.objects[cam["focus"]]

    QX = Quaternion((1, 0, 0), math.pi / 2)            # moeda em pé, face para a câmera

    def coin_pose(f, hand):
        if f < F_PICK:
            t = max(0.0, min(1.0, (f - F_ROLL0) / (F_ROLL1 - F_ROLL0)))
            e = 1 - (1 - t) ** 2.2                                           # desacelera
            x = 1.25 + (COIN_REST.x - 1.25) * e
            y = COIN_REST.y + 0.10 * (1 - e)
            roll = -(x - 1.25) / CR                                          # gira sem escorregar
            tf = L.smooth((f - F_ROLL1 + 6 * q) / (F_FLAT - F_ROLL1 + 6 * q))   # tomba
            wob = math.sin(f * 0.9) * 0.10 * (1 - tf) * max(0.0, t - 0.75) * 4
            tilt = (math.pi / 2) * tf + wob
            z = CR * math.cos(tilt) + (CT / 2) * abs(math.sin(tilt)) + 0.001
            qz = Quaternion((0, 0, 1), 0.5 * tf)
            return V((x, y + CR * math.sin(tilt) * 0.3, z)), qz @ Quaternion((1, 0, 0), math.pi / 2 - tilt) @ Quaternion((0, 0, 1), roll)
        t = L.smooth((f - F_PICK) / (40 * q))
        qf = Quaternion((1, 0, 0), 0).slerp(QX, t)
        spin = Quaternion((0, 0, 1), 0.5 * (1 - t) + 0.35 * math.sin((f - F_PICK) * 0.045) * t)
        return hand + V((0.012 * t, -0.012 * t, 0.012 + (CR * 0.75) * t)), spin @ qf

    def update(f):
        p = at(keys, f)
        br = math.sin(f * 0.11) * 0.004                                       # respiração
        p["hip"] = (p["hip"][0], p["hip"][1], p["hip"][2] + br * 0.4)
        p["lean"] += math.sin(f * 0.11) * 0.8
        if f > 272 * q:                                                       # pequeno balanço no fim
            k = (f - 272 * q)
            p["hand_r"] = (p["hand_r"][0] + 0.006 * math.sin(k * 0.09), p["hand_r"][1], p["hand_r"][2] + 0.008 * math.sin(k * 0.13))
        head = man.pose(p)
        loc, rot = coin_pose(f, man.hand_r)
        coin.location = loc; coin.rotation_quaternion = rot
        up = L.smooth((f - 236 * q) / (40 * q))
        coin_l.location = loc + V((-0.06, -0.14, 0.0)); coin_l.data.energy = 0.6 + 2.2 * up
        for i in range(len(BX)):
            hero = i == len(BX) - 1
            f0 = (176 + i * 15 + (6 if hero else 0)) * q; d = (30 + (22 if hero else 0)) * q
            t = (f - f0) / d
            k = L.overshoot(t, 0.04) if t > 0 else 0.0
            h = max(1e-4, BHT[i] * k)
            for ob, wz in ((bars[i], 1.0), (cores[i], 0.985)):
                ob.scale.z = h * wz; ob.location.z = h * wz / 2; ob.hide_render = t <= 0
            if hero:
                surge = max(0.0, 1 - abs((f - (f0 + d + 6)) / 14.0))
                glow.data.energy = (16 + 26 * surge) * min(1.0, max(0.0, t))
                gcore_m.node_tree.nodes["Emission"].inputs[1].default_value = 3.0 + 5 * surge
        # câmera: recua e sobe devagar, girando alguns graus
        t = L.smooth((f - 1) / (frames - 1))
        t2 = L.smooth((f - 105 * q) / (175 * q))                              # o recuo acontece quando ele levanta
        a = math.radians(-13 + 19 * t)
        dist = 2.75 + 0.95 * t2
        cx = 0.115 + 0.55 * man.chest.x
        cam.location = V((cx + math.sin(a) * dist, -math.cos(a) * dist, 0.30 + 0.28 * t2))
        tgt.location = V((cx, 0, 0.36 + 0.30 * t2))
        focus.location = V((man.chest.x, -0.02, man.chest.z))
    return s, update, {}


SPEC = dict(frames=330)

if __name__ == "__main__":
    out = sys.argv[1]; mode = sys.argv[2]
    s, update, info = build(SPEC)
    sc = int(os.environ.get("SCALE", "100"))
    if mode == "test": L.render_frames(out, [int(x) for x in sys.argv[3].split(",")], update, sc)
    else:
        a, b = (int(x) for x in sys.argv[3].split("-")); L.render_frames(out, range(a, b + 1), update, sc)
