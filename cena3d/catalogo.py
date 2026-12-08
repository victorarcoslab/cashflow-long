"""Catálogo das tomadas 3D: o que o roteirista pode pedir, e a validação/normalização do que ele devolve."""
import re

INTRO = """
SHOT TYPES (each beat picks ONE; the picture is a real 3D scene rendered in Blender, there are NO people or
characters on screen: the story is told with objects, money, charts, paper and words):
"""

GUIAS = {'objeto': '- "objeto": one hero object on a dark desk with thin white callout lines to labels.\n  {"type":"objeto","object":"@OBJ@","title":"max 22 chars",\n   "name":"max 14 chars printed on the object (person\'s first name, or what the envelope/tag is for)",\n   "display":"max 8 chars shown on calculator/price_tag/paycheck (e.g. $1,240); a time like 6:40 on alarm_clock; a handwritten line of max 40 chars on notebook","fill":0.1-1.0 (how full: coin_jar, hourglass sand left, candle height),\n   "callouts":[{"label":"max 20 chars","sub":"max 30 chars"}, ... 2 or 3 items]}', 'stacks': '- "stacks": stacks of banknotes growing note by note, a bar chart made of cash. The LAST item is the point of the shot.\n  {"type":"stacks","title":"max 20 chars","subtitle":"max 28 chars","items":[{"label":"max 8 chars","amount":number}, ... 2 or 3 items]}', 'bars': '- "bars": tall glass bars rising one after another; one bar glows (the point of the shot).\n  {"type":"bars","title":"max 2 lines of 14 chars, use \\\\n","subtitle":"max 28 chars","fmt":"${:,}" or "{:,}" or "{}%",\n   "items":[{"label":"max 7 chars","value":number}, ... 2 to 5 items],"hero":index of the glowing bar}', 'line': '- "line": a glowing line graph drawing itself, with the live value travelling on its tip.\n  {"type":"line","title":"max 20 chars","subtitle":"max 30 chars","fmt":"${:,}","points":[4 to 8 numbers],"x_labels":["start","end"]}', 'news': '- "news": a newspaper landing on a stack, camera pushes into the headline, a red pencil circle draws around key words.\n  {"type":"news","headline":["3 lines","max 13 chars","each"],"circle":"exact word(s) from ONE headline line","sub":"max 70 chars"}', 'phone': '- "phone": a phone standing on a desk showing a banking app, with a notification card popping in above it.\n  {"type":"phone","title":"max 20 chars","header":"account name, max 14 chars","big_label":"max 16 chars","big_value":"max 8 chars, e.g. $312",\n   "rows":[{"label":"max 14 chars","value":"-$1,400 or +$3,200"}, ... 2 to 4 rows],"banner":"notification, max 24 chars","banner_sub":"max 30 chars"}', 'receipt': '- "receipt": a long till receipt on a desk; the camera travels down the items to the total, which gets circled in red.\n  {"type":"receipt","store":"generic shop name, max 16 chars","items":[{"label":"max 14 chars","value":"$6.50"}, ... 3 to 7 items],\n   "total_label":"max 8 chars","total_value":"max 8 chars"}', 'quote': '- "quote": big 3D words popping in line by line (use for the hook question, a turning point, and the final lesson).\n  {"type":"quote","lines":["2 to 4 lines","max 14 chars each"],"highlight":"one word that appears in the lines"}', 'chat': '- "chat": a phone standing on a desk showing a text-message conversation, with a notification card popping in above it.\n  {"type":"chat","title":"max 20 chars","contact":"who the chat is with, max 14 chars","messages":[{"from":"them" or "me","text":"max 60 chars"}, ... 2 to 4 messages],\n   "banner":"notification, max 24 chars","banner_sub":"max 30 chars"}'}

BP_OBJECTS = ["suspension_bridge", "truss_bridge", "arch_bridge", "skyscraper", "dam", "airplane", "ship", "rocket", "walkway", "storage_tank", "crane", "train", "beam", "house"]
MAP_REGIONS = ["africa", "antarctica", "arctic", "asia", "atlantic", "balkans", "berlin", "caribbean", "caucasus", "central america", "cuba", "east asia", "eastern europe", "europe", "india",
               "korean peninsula", "mediterranean", "middle east", "north america", "oceania", "pacific", "scandinavia", "south america", "southeast asia", "western europe", "world"]
BODIES = ["sun", "star", "red_dwarf", "neutron_star", "black_hole", "earth", "moon", "mars", "venus", "mercury", "jupiter", "saturn", "uranus", "neptune", "pluto", "asteroid", "comet", "planet", "gas_giant"]
GUIAS.update({
 "map": '- "map": a printed map lying on a desk under a lamp, with a compass and a magnifier; countries highlighted, pins on cities, arrows for routes (today\'s borders and names).\n  {"type":"map","title":"max 22 chars","focus":"one region (' + "|".join(MAP_REGIONS) + ') OR a list of 1 to 4 country names in English",\n   "highlight":["country names, 0 to 3"],"pins":["city names, 0 to 3"],"arrows":[["from place","to place"], ... 0 to 2]}',
 "blueprint": '- "blueprint": a blueprint sheet on a drafting table with ruler and pencil: the structure as a white line drawing, arrows for the forces, the crack in red.\n  {"type":"blueprint","title":"max 22 chars","object":"' + "|".join(BP_OBJECTS) + '","forces":[{"type":"wind|load|water|heat|vibration|pressure","from":"left|right|top|bottom"}, ... 0 to 2],\n   "crack":true or false,"callouts":["max 3 words", ... 0 to 3],"dims":"optional measurement said in the narration, e.g. 853 m span"}',
 "document": '- "document": a typewritten declassified memo on a manila folder, with a red stamp (an illustration, never a real file).\n  {"type":"document","title":"max 22 chars","agency":"who wrote it, generic, max 28 chars","date":"e.g. 14 OCT 1962","heading":"max 5 words","stamp":"TOP SECRET|CLASSIFIED|DECLASSIFIED|CONFIDENTIAL"}',
 "planets": '- "planets": one to three bodies floating in space, drawn to compare their sizes, slowly turning.\n  {"type":"planets","title":"max 20 chars","bodies":[{"type":"' + "|".join(BODIES) + '","name":"label, max 12 chars","size":relative radius (number, e.g. Earth 1, Jupiter 11)}, ... 1 to 3 bodies]}',
})

OBJECTS_ALL = ["credit_card", "coin_jar", "envelope", "calculator", "price_tag", "paycheck", "hourglass", "candle", "mug", "alarm_clock", "notebook"]
OBJECTS = OBJECTS_ALL[:6]
TYPES = ["objeto", "stacks", "bars", "line", "news", "quote", "phone", "receipt"]


def guia(cfg=None):
    """shot guide for the scriptwriter, limited to the channel's shot types and objects (shorts.json "tipos"/"objetos")"""
    cfg = cfg or {}
    tipos = [t for t in cfg.get("tipos", TYPES) if t in GUIAS]; objs = [o for o in cfg.get("objetos", OBJECTS) if o in OBJECTS_ALL]
    return INTRO + "\n" + "\n".join(GUIAS[t] for t in tipos).replace("@OBJ@", "|".join(objs)) + "\n"


GUIA = guia()
ERROS = []      # motivos das tomadas inválidas da última validação (o roteirista recebe de volta)


def _s(v, n):
    t = re.sub(r"\s+", " ", str(v if v is not None else "")).strip()
    if len(t) <= n: return t
    c = t[:n + 1].rsplit(" ", 1)[0].rstrip(" ,;:-")          # corta em palavra inteira, nunca no meio
    return c if len(c) >= n * 0.4 else t[:n]


def _num(v):
    if isinstance(v, (int, float)): return float(v)
    m = re.sub(r"[^0-9.\-]", "", str(v))
    return float(m) if m not in ("", "-", ".") else None


def _linhas(words):
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 > 15 and cur:
            lines.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    return lines


def quote_from_text(text, highlight=""):
    """always-valid fallback: a complete short phrase from the sentence in 2-4 lines (never cut mid-thought)"""
    clean = re.sub(r"[^\w$%,.;:'’\- ]", "", text).strip()
    cands = [clean.rstrip(".")] + [c.strip().rstrip(".") for c in re.split(r"[,;:]\s+|\s+-\s+|\s+but\s+|\s+because\s+|\s+so\s+", clean) if c.strip()]
    def ok(c):
        l = _linhas(c.split()); return 1 <= len(l) <= 4 and all(len(x) <= 16 for x in l) and len(c.split()) >= 2
    fit = [c for c in cands if ok(c)]
    if fit:
        best = fit[0] if fit[0] == cands[0] else max(fit, key=lambda c: (bool(re.search(r"\d", c)), len(c)))
    else:                                              # nothing fits: the closing words of the sentence
        ws = [w[:16] for w in clean.rstrip(".").split()]; best = ""
        for n in range(len(ws), 0, -1):
            if len(_linhas(ws[-n:])) <= 4: best = " ".join(ws[-n:]); break
    words = best.split() or ["..."]
    lines = _linhas(words)[:4]
    nums = [w for w in words if re.search(r"\d", w)]
    hi = highlight or (nums[0] if nums else max(words, key=len, default=""))
    if not any(hi.upper() in l.upper() for l in lines): hi = lines[-1].split()[-1]
    return {"type": "quote", "lines": lines, "highlight": hi}


def validar(shot, say=""):
    """returns a normalised spec; anything invalid becomes a quote built from the narration (never fails)"""
    try:
        t = shot.get("type")
        if t == "objeto":
            cs = [{"label": _s(c.get("label"), 22), "sub": _s(c.get("sub"), 34)} for c in (shot.get("callouts") or []) if _s(c.get("label"), 22)][:3]
            assert shot.get("object") in OBJECTS_ALL, f"object must be one of the listed objects, got {shot.get('object')!r}"
            assert len(cs) >= 1, "needs 2 or 3 callouts with a label"
            return {"type": t, "object": shot["object"], "title": _s(shot.get("title"), 24), "name": _s(shot.get("name"), 14) or "TALE",
                    "display": _s(shot.get("display"), 44 if shot["object"] == "notebook" else 9) or ("" if shot["object"] in OBJECTS_ALL[6:] else "$0"), "fill": max(0.1, min(1.0, float(shot.get("fill") or 0.6))), "callouts": cs}
        if t == "stacks":
            items = [{"label": _s(i.get("label"), 9), "amount": _num(i.get("amount"))} for i in (shot.get("items") or [])][:3]
            assert len(items) >= 2 and all(i["amount"] is not None and i["amount"] > 0 and i["label"] for i in items)
            mx = max(i["amount"] for i in items)
            unit = mx / 90.0
            for u in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000):
                if mx / u <= 95: unit = u; break
            assert min(i["amount"] for i in items) / unit >= 0.5
            return {"type": t, "title": _s(shot.get("title"), 22), "subtitle": _s(shot.get("subtitle"), 30), "unit": unit, "items": items}
        if t == "bars":
            items = [{"label": _s(i.get("label"), 8), "value": _num(i.get("value"))} for i in (shot.get("items") or [])][:5]
            assert len(items) >= 2 and all(i["value"] is not None and i["value"] > 0 and i["label"] for i in items), "needs 2 to 5 items, each with a label and a value above 0"
            fmt = shot.get("fmt") if shot.get("fmt") in ("${:,}", "{:,}", "{}%") else "${:,}"
            hero = shot.get("hero"); hero = int(hero) if isinstance(hero, (int, float)) and 0 <= int(hero) < len(items) else len(items) - 1
            title = "\n".join(_s(x, 15) for x in str(shot.get("title", "")).replace("\\n", "\n").split("\n")[:2])
            return {"type": t, "title": title.upper(), "subtitle": _s(shot.get("subtitle"), 30), "fmt": fmt, "items": items, "hero": hero}
        if t == "line":
            pts = [_num(v) for v in (shot.get("points") or [])][:8]
            assert len(pts) >= 3 and all(p is not None and p >= 0 for p in pts) and max(pts) > 0
            xl = [_s(x, 10) for x in (shot.get("x_labels") or ["", ""])][:2] + ["", ""]
            fmt = shot.get("fmt") if shot.get("fmt") in ("${:,}", "{:,}", "{}%") else "${:,}"
            return {"type": t, "title": _s(shot.get("title"), 22), "subtitle": _s(shot.get("subtitle"), 32), "fmt": fmt, "points": pts, "x_labels": xl[:2]}
        if t == "news":
            hl = [_s(x, 14).upper() for x in (shot.get("headline") or []) if _s(x, 14)][:3]
            assert len(hl) >= 2
            circ = _s(shot.get("circle"), 14).upper()
            if not any(circ and circ in l for l in hl): circ = hl[-1]
            return {"type": t, "paper": {"headline": hl, "circle": circ, "sub": _s(shot.get("sub"), 72)}}
        if t == "phone":
            rows = [{"label": _s(r.get("label"), 16), "value": _s(r.get("value"), 10)} for r in (shot.get("rows") or []) if _s(r.get("label"), 16)][:4]
            assert rows and _s(shot.get("big_value"), 10)
            return {"type": t, "title": _s(shot.get("title"), 22), "header": _s(shot.get("header"), 16) or "Checking", "big_label": _s(shot.get("big_label"), 18) or "Available",
                    "big_value": _s(shot.get("big_value"), 10), "rows": rows, "banner": _s(shot.get("banner"), 26), "banner_sub": _s(shot.get("banner_sub"), 32)}
        if t == "chat":
            ms = [{"from": "me" if str(m.get("from")).lower() == "me" else "them", "text": _s(m.get("text"), 64)} for m in (shot.get("messages") or []) if _s(m.get("text"), 64)][:4]
            assert len(ms) >= 1, "needs messages with text"
            return {"type": t, "title": _s(shot.get("title"), 22), "header": _s(shot.get("contact"), 16) or "Messages", "messages": ms,
                    "banner": _s(shot.get("banner"), 26), "banner_sub": _s(shot.get("banner_sub"), 32)}
        if t == "receipt":
            items = [{"label": _s(r.get("label"), 16), "value": _s(r.get("value"), 9)} for r in (shot.get("items") or []) if _s(r.get("label"), 16)][:7]
            assert len(items) >= 2 and _s(shot.get("total_value"), 9)
            return {"type": t, "store": _s(shot.get("store"), 18) or "Corner Market", "items": items, "total_label": _s(shot.get("total_label"), 10) or "Total",
                    "total_value": _s(shot.get("total_value"), 9)}
        if t in ("map", "blueprint", "document"):
            L = lambda v, n, c: [_s(x, c) for x in (v if isinstance(v, list) else []) if isinstance(x, str) and _s(x, c)][:n]
            if t == "map":
                fo = shot.get("focus"); fo = L(fo, 4, 40) if isinstance(fo, list) else (_s(fo, 40).lower() or "world")
                if isinstance(fo, str) and fo not in MAP_REGIONS: fo = [fo.title()]
                assert fo, "map needs a focus"
                ar = [[_s(a[0], 30), _s(a[1], 30)] for a in (shot.get("arrows") or []) if isinstance(a, list) and len(a) == 2][:2]
                dr = {"kind": "map", "focus": fo, "highlight": L(shot.get("highlight"), 3, 40), "pins": L(shot.get("pins"), 3, 30), "arrows": ar}
            elif t == "blueprint":
                assert shot.get("object") in BP_OBJECTS, f"blueprint object must be one of the listed objects, got {shot.get('object')!r}"
                fs = [{"type": f.get("type"), "from": f.get("from")} for f in (shot.get("forces") or []) if isinstance(f, dict) and f.get("type") in ("wind", "load", "water", "heat", "vibration", "pressure") and f.get("from") in ("left", "right", "top", "bottom")][:2]
                dr = {"kind": "blueprint", "object": shot["object"], "forces": fs, "crack": bool(shot.get("crack")), "callouts": L(shot.get("callouts"), 3, 22), "dims": _s(shot.get("dims"), 20)}
            else:
                st = str(shot.get("stamp", "")).upper(); st = st if st in ("TOP SECRET", "CLASSIFIED", "DECLASSIFIED", "CONFIDENTIAL") else "DECLASSIFIED"
                assert _s(shot.get("heading") or shot.get("title"), 40), "document needs a heading"
                dr = {"kind": "document", "agency": _s(shot.get("agency"), 30) or "Intelligence Directorate", "date": _s(shot.get("date"), 14), "title": _s(shot.get("heading") or shot.get("title"), 40), "stamp": st, "lines": 8}
            return {"type": "folha", "kind": t, "title": _s(shot.get("title"), 24), "draw": dr}
        if t == "folha" and isinstance(shot.get("draw"), dict): return shot
        if t == "planets":
            bs = [{"type": b.get("type") if b.get("type") in BODIES else "planet", "name": _s(b.get("name"), 13), "size": max(0.01, _num(b.get("size")) or 1.0)} for b in (shot.get("bodies") or []) if isinstance(b, dict)][:3]
            assert bs, "planets needs 1 to 3 bodies"
            return {"type": t, "title": _s(shot.get("title"), 22), "bodies": bs}
        if t == "quote":
            lines = [_s(x, 16) for x in (shot.get("lines") or []) if _s(x, 16)][:4]
            assert len(lines) >= 1
            hi = _s(shot.get("highlight"), 16)
            if not any(hi and hi.upper() in l.upper() for l in lines): hi = lines[-1].split()[-1]
            return {"type": t, "lines": lines, "highlight": hi}
    except Exception as e:
        ERROS.append(f"{shot.get('type') if isinstance(shot, dict) else shot}: {type(e).__name__} {e}"[:160])
        return quote_from_text(say)
    ERROS.append(f"unknown shot type {shot.get('type')!r}")
    return quote_from_text(say)


def numeros(spec):
    """every number that will be on screen (for the consistency check against the narration)"""
    out = []
    def walk(v):
        if isinstance(v, dict): [walk(x) for k, x in v.items() if k not in ("fill", "hero", "unit", "seed", "frames", "size", "tex", "lines")]
        elif isinstance(v, list): [walk(x) for x in v]
        elif isinstance(v, (int, float)): out.append(float(v))
        elif isinstance(v, str):
            for m in re.findall(r"\d[\d,]*\.?\d*", v):
                try: out.append(float(m.replace(",", "")))
                except ValueError: pass
    walk(spec)
    return out


MULT = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9, "b": 1e9, "trillion": 1e12}

def falados(text):
    """numbers the narration says, also expanded (4.2 million -> 4200000)"""
    out = set()
    for m in re.finditer(r"(\d[\d,]*\.?\d*)\s*(thousand|million|billion|trillion|bn|k|m|b)?\b", str(text), re.I):
        try: v = float(m.group(1).replace(",", "").rstrip("."))
        except ValueError: continue
        out.add(v)
        if m.group(2): out.add(v * MULT[m.group(2).lower()])
    return out

def nao_ditos(spec, said):
    """chart values (bars, stacks; last point of a line) that the narration has not said"""
    t = spec.get("type")
    vals = [i.get("value", i.get("amount")) for i in spec.get("items", [])] if t in ("bars", "stacks") else ([spec["points"][-1]] if t == "line" else [])
    return [v for v in vals if v is not None and not any(abs(v - x) <= 0.011 * max(abs(x), 1e-9) for x in said)]
