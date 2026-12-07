"""Invented banknote texture (no real currency): PIL drawing."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
def make(path, value="20", W=1400, H=600):
    paper = (226, 219, 196); ink = (24, 86, 84); ink2 = (150, 110, 40)
    im = Image.new("RGB", (W, H), paper); d = ImageDraw.Draw(im)
    # fine background line pattern
    for i in range(-H, W, 9):
        d.line([(i, 0), (i + H, H)], fill=(205, 204, 180), width=1)
    for y in range(0, H, 7):
        pts = [(x, y + 5 * math.sin(x / 38.0 + y / 50.0)) for x in range(0, W + 8, 8)]
        d.line(pts, fill=(196, 206, 186), width=1)
    # border
    d.rectangle([22, 22, W - 22, H - 22], outline=ink, width=10)
    d.rectangle([44, 44, W - 44, H - 44], outline=ink, width=2)
    # guilloche rosette centre
    cx, cy = W * 0.5, H * 0.5
    for k in range(48):
        a = k * math.pi / 24
        pts = []
        for t in range(0, 361, 4):
            th = math.radians(t)
            r = 150 + 55 * math.sin(6 * th + a)
            pts.append((cx + r * math.cos(th) * 1.25, cy + r * math.sin(th)))
        d.line(pts, fill=ink if k % 2 else (60, 125, 118), width=1)
    d.ellipse([cx - 92, cy - 92, cx + 92, cy + 92], fill=paper, outline=ink, width=5)
    # abstract mark: rising arrow bars inside circle
    for i, hh in enumerate((30, 55, 85)):
        x0 = cx - 50 + i * 36
        d.rectangle([x0, cy + 45 - hh, x0 + 24, cy + 45], fill=ink)
    f_big = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", 170)
    f_sm = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 30)
    for (x, y, anchor) in ((90, 60, "la"), (W - 90, H - 60, "rd")):
        d.text((x, y), value, font=f_big, fill=ink, anchor=anchor)
    d.text((W - 90, 78), "TALE NOTE", font=f_sm, fill=ink, anchor="ra")
    d.text((90, H - 78), "TWENTY UNITS", font=f_sm, fill=ink, anchor="ld")
    # gold strip
    d.rectangle([W * 0.73, 44, W * 0.73 + 26, H - 44], fill=ink2)
    for y in range(60, H - 60, 28):
        d.ellipse([W * 0.73 + 6, y, W * 0.73 + 20, y + 14], fill=(205, 170, 90))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(path)
if __name__ == "__main__":
    import sys; make(sys.argv[1])
