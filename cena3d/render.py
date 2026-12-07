"""cena3d render entry: python render.py <shot> <outdir> <a>-<b>   (frames; resumable)"""
import sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L

def main():
    shot, out, rng = sys.argv[1], sys.argv[2], sys.argv[3]
    mod = importlib.import_module("shot_" + shot)
    if shot == "stacks":
        import nota; nota.make("/tmp/nota.png")
        s, update, info = mod.build(mod.SPEC, "/tmp/nota.png")
    else:
        s, update, info = mod.build(mod.SPEC)
    a, b = (int(x) for x in rng.split("-"))
    L.render_frames(out, range(a, b + 1), update, int(os.environ.get("SCALE", "100")))

if __name__ == "__main__":
    main()
