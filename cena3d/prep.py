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
    key = hashlib.md5(json.dumps({k: spec.get(k) for k in ("header", "big_label", "big_value", "rows", "seed")}, sort_keys=True).encode()).hexdigest()[:10]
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
    d.ellipse([60, 190, 150, 280], fill=ac); d.text((105, 235), "T", font=F("Inter-ExtraBold.otf", 56), fill=(13, 16, 24), anchor="mm")
    d.text((180, 205), str(spec.get("header", "Checking"))[:18], font=F("Inter-Bold.otf", 56), fill=(240, 242, 248))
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
