"""Original, generic newspaper front page texture (PIL). Returns bbox (u0,v0,u1,v1) of the circled words."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import glob, math, random
import numpy as np

def _f(name, size):
    hits = glob.glob("/usr/share/fonts/**/" + name, recursive=True) or glob.glob("/usr/share/fonts/**/DejaVuSerif-Bold.ttf", recursive=True)
    return ImageFont.truetype(hits[0], size)

FILL = ("The account was opened on an ordinary Monday with a deposit small enough to forget. Nothing about it looked "
        "like a plan. The same amount left every month, on the same day, and was never moved. For years the balance "
        "barely seemed to change, and friends who asked were told there was nothing to see. The turn came slowly. "
        "Growth began to arrive on top of earlier growth, and each year added more than the year before it. "
        "By the third decade the monthly deposit was the smallest part of the total. The lesson, the saver said, "
        "was patience more than money. Starting mattered more than the amount, and leaving it alone mattered most. ")

def make(path, masthead="THE MERIDIAN LEDGER", dateline="MONDAY EDITION", price="PRICE 50 CENTS",
         headline=("THE $60 HABIT", "THAT GREW TO", "$73,000"), circle="$73,000",
         sub="Small monthly deposits, left alone for thirty years, did the heavy lifting", W=1600, H=2200):
    rnd = random.Random(3)
    paper = (206, 201, 188); ink = (30, 29, 28)
    im = Image.new("RGB", (W, H), paper); d = ImageDraw.Draw(im)
    M = 70
    fm = _f("LiberationSerif-Bold.ttf", 118)
    d.text((W / 2, 90), masthead, font=fm, fill=ink, anchor="mt")
    d.line([(M, 250), (W - M, 250)], fill=ink, width=7); d.line([(M, 264), (W - M, 264)], fill=ink, width=2)
    fs = _f("LiberationSerif-Regular.ttf", 34)
    d.text((M, 280), dateline, font=fs, fill=ink); d.text((W - M, 280), price, font=fs, fill=ink, anchor="ra")
    d.text((W / 2, 280), "LATE CITY FINAL", font=fs, fill=ink, anchor="ma")
    d.line([(M, 332), (W - M, 332)], fill=ink, width=2)
    # headline, fitted to width
    y = 372; box = None
    for line in headline:
        size = 230
        while True:
            fh = _f("LiberationSerif-Bold.ttf", size)
            w = d.textlength(line, font=fh)
            if w <= W - 2 * M or size < 60: break
            size -= 6
        size = min(size, 215)
        fh = _f("LiberationSerif-Bold.ttf", size); w = d.textlength(line, font=fh)
        d.text((W / 2, y), line, font=fh, fill=ink, anchor="mt")
        if circle in line:
            pre = d.textlength(line[:line.index(circle)], font=fh); cw = d.textlength(circle, font=fh)
            x0 = W / 2 - w / 2 + pre
            box = (x0, y, x0 + cw, y + size * 0.82)
        y += int(size * 0.98)
    y += 30
    fsub = _f("LiberationSerif-Italic.ttf", 52)
    d.text((W / 2, y), sub, font=fsub, fill=ink, anchor="mt") if d.textlength(sub, font=fsub) < W - 2 * M else \
        d.text((W / 2, y), sub, font=_f("LiberationSerif-Italic.ttf", 42), fill=ink, anchor="mt")
    y += 95
    d.line([(M, y), (W - M, y)], fill=ink, width=2); y += 30
    # halftone photo: a jar of coins (abstract)
    pw, ph = 760, 560; px = M
    g = Image.new("L", (pw, ph), 70); gd = ImageDraw.Draw(g)
    for i in range(ph):
        gd.line([(0, i), (pw, i)], fill=int(50 + 80 * i / ph))
    gd.rounded_rectangle([250, 110, 510, 500], 40, fill=205, outline=240, width=8)
    gd.rectangle([280, 70, 480, 118], fill=120)
    for k in range(60):
        cx = rnd.randint(275, 485); cy = rnd.randint(300, 480)
        gd.ellipse([cx - 26, cy - 9, cx + 26, cy + 9], fill=rnd.randint(110, 170), outline=60)
    gd.rectangle([0, 500, pw, ph], fill=90)
    g = g.filter(ImageFilter.GaussianBlur(3))
    a = np.asarray(g).astype(np.float32) / 255.0
    yy, xx = np.mgrid[0:ph, 0:pw]
    cell = 7.0; ang = math.radians(45)
    u = (xx * math.cos(ang) + yy * math.sin(ang)) / cell; v = (-xx * math.sin(ang) + yy * math.cos(ang)) / cell
    dist = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2)
    dots = dist < (1 - a) * 0.72
    ht = np.where(dots[..., None], np.array(ink), np.array(paper)).astype(np.uint8)
    im.paste(Image.fromarray(ht), (px, y)); d.rectangle([px, y, px + pw, y + ph], outline=ink, width=2)
    fc = _f("LiberationSerif-Italic.ttf", 26)
    d.text((px, y + ph + 10), "A jar kept on a kitchen shelf, where the habit began.", font=fc, fill=ink)
    # body columns
    fb = _f("LiberationSerif-Regular.ttf", 25)
    def column(x0, y0, wcol, y1):
        words = (FILL * 6).split(); line = ""; yy_ = y0; i = rnd.randint(0, 40)
        while yy_ < y1:
            wd = words[i % len(words)]; i += 1
            if d.textlength(line + " " + wd, font=fb) > wcol:
                d.text((x0, yy_), line, font=fb, fill=(48, 47, 45)); yy_ += 31; line = wd
            else: line = (line + " " + wd).strip()
    colw = (W - 2 * M - 2 * 36) / 3
    column(px + pw + 36, y, W - M - (px + pw + 36), y + ph + 10)
    y2 = y + ph + 70
    d.line([(M, y2 - 14), (W - M, y2 - 14)], fill=ink, width=1)
    for c in range(3):
        x0 = M + c * (colw + 36); column(x0, y2, colw, H - 80)
        if c: d.line([(x0 - 18, y2), (x0 - 18, H - 80)], fill=(90, 88, 84), width=1)
    # newsprint: soften ink, add fibre noise, slight unevenness
    im = im.filter(ImageFilter.GaussianBlur(0.9))
    arr = np.asarray(im).astype(np.float32)
    nrng = np.random.default_rng(5)
    noise = nrng.normal(0, 5.0, (H, W, 1)); blot = np.asarray(Image.fromarray((nrng.random((H // 40, W // 40)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32)[..., None]
    arr = np.clip(arr + noise + (blot - 128) * 0.06, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(path)
    x0, y0, x1, y1 = box
    return (x0 / W, 1 - y1 / H, x1 / W, 1 - y0 / H)

if __name__ == "__main__":
    import sys; print(make(sys.argv[1]))
