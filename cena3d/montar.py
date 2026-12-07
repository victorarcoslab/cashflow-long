"""Monta a amostra: acabamento dos quadros (brilho suave, vinheta), ajuste de duração pela narração,
legendas palavra a palavra e áudio.   python montar.py <frames_root> <voz_dir> <shot1,shot2,...> <out.mp4>"""
import sys, os, json, glob, subprocess, shutil
import numpy as np, cv2

W, H, FPS = 1080, 1920, 30

def finish(img):
    """filmic finish: soft bloom on bright parts, gentle vignette, very light grain"""
    if img.shape[1] != W or img.shape[0] != H:
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
        blur = cv2.GaussianBlur(img, (0, 0), 1.0); img = cv2.addWeighted(img, 1.35, blur, -0.35, 0)   # light sharpen after upscale
    f = img.astype(np.float32) / 255.0
    lum = f.max(axis=2, keepdims=True)
    bright = f * np.clip((lum - 0.72) / 0.28, 0, 1)
    small = cv2.resize(bright, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    glow = cv2.GaussianBlur(small, (0, 0), 9) * 0.6 + cv2.GaussianBlur(small, (0, 0), 28) * 0.5
    glow = cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR)
    f = 1 - (1 - f) * (1 - np.clip(glow * 0.55, 0, 1))                                              # screen blend
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.78)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
    f *= (1 - 0.34 * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None]
    return f

_rng = np.random.default_rng(1)
def grain(f):
    g = _rng.normal(0, 0.006, (H // 2, W // 2, 1)).astype(np.float32)
    return np.clip(f + cv2.resize(g, (W, H))[..., None], 0, 1)

def words_from_alignment(al):
    ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, s0 = [], "", None
    for c, a, b in zip(ch, st, en):
        if c.isspace():
            if cur: words.append((cur, s0, last)); cur = ""
        else:
            if not cur: s0 = a
            cur += c; last = b
    if cur: words.append((cur, s0, last))
    return words

def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def write_ass(words, cuts, path, font="Inter"):
    """2-3 words at a time, never across a shot cut, the word being spoken in the accent colour"""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,{font},74,&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,-1,0,0,0,100,100,0,0,1,5,3,2,80,80,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    groups, g = [], []
    for w in words:
        cut_between = g and any(g[-1][2] <= c <= w[1] + 0.05 for c in cuts)
        if g and (len(g) >= 3 or sum(len(x[0]) for x in g) + len(w[0]) > 16 or cut_between or g[-1][0][-1] in ".?!"):
            groups.append(g); g = []
        g.append(w)
    if g: groups.append(g)
    lines = []
    for gi, g in enumerate(groups):
        gend = min(g[-1][2] + 0.25, groups[gi + 1][0][1]) if gi + 1 < len(groups) else g[-1][2] + 0.35
        for wi, w in enumerate(g):
            a = w[1]; b = g[wi + 1][1] if wi + 1 < len(g) else gend
            txt = " ".join(("{\\c&H4AC8FF&}" + x[0].upper() + "{\\c&HFFFFFF&}") if k == wi else x[0].upper() for k, x in enumerate(g))
            lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},C,,0,0,0,,{txt}")
    open(path, "w").write(head + "\n".join(lines) + "\n")

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-2000:]); raise SystemExit(1)

def main():
    root, voz, shots, out = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4]
    tmp = out + ".tmp"; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    vj = json.load(open(os.path.join(voz, "voz.json"))); segs = vj["segments"]
    wav = os.path.join(voz, "voz.wav")
    total = float(subprocess.check_output(["ffprobe", "-v", "0", "-show_entries", "format=duration", "-of", "csv=p=0", wav]).strip())
    starts = [0.0] + [s["start"] - 0.12 for s in segs[1:len(shots)]]
    ends = starts[1:] + [total + 0.6]
    parts = []
    for i, shot in enumerate(shots):
        files = sorted(glob.glob(os.path.join(root, shot, "*.png")))
        assert files, f"sem quadros para {shot}"
        d = os.path.join(tmp, shot); os.makedirs(d)
        for k, fp in enumerate(files):
            f = grain(finish(cv2.imread(fp, cv2.IMREAD_COLOR)))
            cv2.imwrite(os.path.join(d, f"{k:04d}.jpg"), (f * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97])
        src = len(files) / FPS; tgt = ends[i] - starts[i]; fac = tgt / src
        vf = f"setpts={fac:.5f}*PTS," + ("minterpolate=fps=30:mi_mode=blend" if fac > 1.02 else "fps=30")
        p = os.path.join(tmp, f"{i}.mp4"); parts.append(p)
        run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(d, "%04d.jpg"), "-vf", vf,
             "-t", f"{tgt:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", p])
        print(f"{shot}: {len(files)} quadros, {src:.2f}s -> {tgt:.2f}s (x{fac:.2f})", flush=True)
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    ass = os.path.join(tmp, "cap.ass"); write_ass(words_from_alignment(vj["alignment"]), starts[1:], ass)
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
         "-filter_complex", f"[0:v]subtitles={ass}[v];[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,apad=whole_dur={ends[-1]:.3f}[a]",
         "-map", "[v]", "-map", "[a]", "-t", f"{ends[-1]:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    shutil.rmtree(tmp, ignore_errors=True)
    print("ok", out, os.path.getsize(out) // 1024, "KB")

if __name__ == "__main__":
    main()
