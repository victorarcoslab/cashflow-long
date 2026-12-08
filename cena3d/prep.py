"""Texturas feitas fora do Blender (PIL). Dentro do Blender oficial (sem PIL) usa o cache gravado por `python prep.py`."""
import os, json, hashlib
CACHE = os.environ.get("CENA3D_CACHE", "/tmp/cena3d_cache")

def nota():
    p = os.path.join(CACHE, "nota.png")
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True); import nota as N; N.make(p)
    return p

def jornal(paper=None):
    paper = paper or {}
    key = hashlib.md5(json.dumps(paper, sort_keys=True).encode()).hexdigest()[:10]
    p = os.path.join(CACHE, f"jornal_{key}.png"); j = p + ".json"
    if not (os.path.exists(p) and os.path.exists(j)):
        os.makedirs(CACHE, exist_ok=True); import jornal as J
        json.dump(list(J.make(p, **paper)), open(j, "w"))
    return p, tuple(json.load(open(j)))

if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    papers = [json.loads(a) for a in sys.argv[1:]] or [{}]
    print(nota()); [print(jornal(x)) for x in papers]


def tela(spec):
    """phone screen UI (invented bank app) as a PNG; returns path"""
    key = hashlib.md5(json.dumps({k: spec.get(k) for k in ("header", "big_label", "big_value", "rows", "seed", "messages")}, sort_keys=True).encode()).hexdigest()[:10]
    p = os.path.join(CACHE, f"tela_{key}.png")
    if os.path.exists(p): return p
    os.makedirs(CACHE, exist_ok=True)
    from PIL import Image, ImageDraw, ImageFont
    import glob
    def F(name, size):
        hits = glob.glob("/usr/share/fonts/**/" + name, recursive=True) or glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf", recursive=True)
        return ImageFont.truetype(hits[0], size)
    accents = [(255, 170, 60), (70, 235, 160), (255, 100, 80), (70, 200, 255), (255, 200, 90)]
    ac = accents[int(spec.get("seed", 0)) % len(accents)]
    W, H = 900, 1900
    im = Image.new("RGB", (W, H), (13, 16, 24)); d = ImageDraw.Draw(im)
    d.text((60, 70), "9:41", font=F("Inter-SemiBold.otf", 40), fill=(230, 232, 240))
    d.rounded_rectangle([W - 150, 76, W - 60, 112], 12, outline=(230, 232, 240), width=4); d.rectangle([W - 142, 84, W - 90, 104], fill=(230, 232, 240))
    d.ellipse([60, 190, 150, 280], fill=ac); d.text((105, 235), (str(spec.get("header") or "T")[:1]).upper(), font=F("Inter-ExtraBold.otf", 56), fill=(13, 16, 24), anchor="mm")
    d.text((180, 205), str(spec.get("header", "Checking"))[:18], font=F("Inter-Bold.otf", 56), fill=(240, 242, 248))
    if spec.get("messages"):                       # conversa por mensagens (canais que não são de finanças)
        import textwrap
        d.line([50, 330, W - 50, 330], fill=(34, 40, 56), width=3); y = 400; f = F("Inter-Medium.otf", 50)
        for m in spec["messages"][:4]:
            me = m.get("from") == "me"; lines = textwrap.wrap(str(m.get("text", "")), 24)[:4] or [""]
            bw = int(max(d.textlength(l, font=f) for l in lines)) + 90; bh = 66 * len(lines) + 64
            x0 = W - 60 - bw if me else 60
            d.rounded_rectangle([x0, y, x0 + bw, y + bh], 44, fill=ac if me else (30, 36, 52))
            for k, l in enumerate(lines): d.text((x0 + 45, y + 30 + 66 * k), l, font=f, fill=(13, 16, 24) if me else (232, 234, 242))
            y += bh + 44
        d.rounded_rectangle([50, H - 230, W - 50, H - 120], 55, outline=(48, 56, 76), width=4)
        d.text((100, H - 200), "Message", font=F("Inter-Medium.otf", 44), fill=(110, 120, 140))
        d.rounded_rectangle([W / 2 - 170, H - 60, W / 2 + 170, H - 46], 7, fill=(200, 204, 214))
        im.save(p)
        return p
    d.rounded_rectangle([50, 360, W - 50, 800], 46, fill=(24, 29, 42))
    d.text((100, 420), str(spec.get("big_label", "Available"))[:22].upper(), font=F("Inter-SemiBold.otf", 38), fill=(150, 160, 180))
    bv = str(spec.get("big_value", "$0"))[:10]; size = 190
    while d.textlength(bv, font=F("Inter-ExtraBold.otf", size)) > W - 200 and size > 80: size -= 10
    d.text((100, 500), bv, font=F("Inter-ExtraBold.otf", size), fill=ac)
    d.rounded_rectangle([100, 730, W - 100, 746], 8, fill=(40, 48, 66)); d.rounded_rectangle([100, 730, 100 + int((W - 200) * 0.34), 746], 8, fill=ac)
    y = 880
    d.text((70, y), "RECENT", font=F("Inter-SemiBold.otf", 34), fill=(130, 140, 160)); y += 80
    for r in (spec.get("rows") or [])[:5]:
        d.rounded_rectangle([50, y, W - 50, y + 150], 34, fill=(20, 24, 35))
        d.ellipse([84, y + 35, 164, y + 115], fill=(38, 46, 64))
        d.text((196, y + 48), str(r.get("label", ""))[:16], font=F("Inter-SemiBold.otf", 46), fill=(232, 234, 242))
        v = str(r.get("value", ""))[:10]
        d.text((W - 90, y + 48), v, font=F("Inter-Bold.otf", 46), fill=(255, 120, 100) if v.startswith("-") else (110, 230, 160), anchor="ra")
        y += 172
    d.rounded_rectangle([W / 2 - 170, H - 60, W / 2 + 170, H - 46], 7, fill=(200, 204, 214))
    im.save(p)
    return p


def recibo(spec):
    """generic till receipt as PNG; returns (path, bbox uv of the total value)"""
    key = hashlib.md5(json.dumps({k: spec.get(k) for k in ("store", "items", "total_label", "total_value")}, sort_keys=True).encode()).hexdigest()[:10]
    p = os.path.join(CACHE, f"recibo_{key}.png"); j = p + ".json"
    if os.path.exists(p) and os.path.exists(j): return p, tuple(json.load(open(j)))
    os.makedirs(CACHE, exist_ok=True)
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import glob, random
    def F(name, size):
        hits = glob.glob("/usr/share/fonts/**/" + name, recursive=True) or glob.glob("/usr/share/fonts/**/DejaVuSansMono-Bold.ttf", recursive=True)
        return ImageFont.truetype(hits[0], size)
    W, H = 800, 2000; ink = (38, 38, 42)
    im = Image.new("RGB", (W, H), (232, 230, 222)); d = ImageDraw.Draw(im)
    mono, monob = F("DejaVuSansMono.ttf", 44), F("DejaVuSansMono-Bold.ttf", 50)
    d.text((W / 2, 110), str(spec.get("store", "CORNER MARKET")).upper()[:18], font=F("DejaVuSansMono-Bold.ttf", 64), fill=ink, anchor="mm")
    d.text((W / 2, 190), "THANK YOU FOR SHOPPING", font=F("DejaVuSansMono.ttf", 32), fill=ink, anchor="mm")
    y = 270; d.text((W / 2, y), "- " * 22, font=mono, fill=ink, anchor="mm"); y += 80
    items = (spec.get("items") or [])[:9]
    step = min(120, int(1050 / max(len(items), 1)))
    for it in items:
        d.text((60, y), str(it.get("label", ""))[:16].upper(), font=mono, fill=ink)
        d.text((W - 60, y), str(it.get("value", ""))[:9], font=mono, fill=ink, anchor="ra"); y += step
    y += 20; d.text((W / 2, y), "- " * 22, font=mono, fill=ink, anchor="mm"); y += 90
    big = F("DejaVuSansMono-Bold.ttf", 84)
    tv = str(spec.get("total_value", "$0"))[:9]; tw = d.textlength(tv, font=big)
    tl = str(spec.get("total_label", "TOTAL")).upper()[:10]; lf, sz = big, 84
    while d.textlength(tl, font=lf) > W - 120 - tw - 70 and sz > 40: sz -= 6; lf = F("DejaVuSansMono-Bold.ttf", sz)   # rótulo nunca encosta no valor
    d.text((60, y + (84 - sz)), tl, font=lf, fill=ink)
    d.text((W - 60, y), tv, font=big, fill=ink, anchor="ra")
    box = ((W - 60 - tw) / W, 1 - (y + 96) / H, (W - 60) / W, 1 - (y - 6) / H)
    y += 190
    rnd = random.Random(4); x = 90
    while x < W - 90:                                           # barcode
        w = rnd.choice((4, 4, 8, 12)); d.rectangle([x, y, x + w, y + 130], fill=ink); x += w + rnd.choice((4, 6, 10))
    im = im.filter(ImageFilter.GaussianBlur(0.8)); im.save(p)
    json.dump(list(box), open(j, "w"))
    return p, box
