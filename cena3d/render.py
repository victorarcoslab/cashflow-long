"""cena3d render entry (resumable):
   python render.py <shot> <outdir> <a>-<b> [spec.json]
   blender -b --python render.py -- <shot> <outdir> <a>-<b> [spec.json]"""
import sys, os, importlib, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    shot, out, rng = argv[0], argv[1], argv[2]
    mod = importlib.import_module("shot_" + shot)
    spec = json.load(open(argv[3])) if len(argv) > 3 else mod.SPEC
    s, update, info = mod.build(spec)
    a, b = (int(x) for x in rng.split("-"))
    L.render_frames(out, range(a, b + 1), update, int(os.environ.get("SCALE", "100")))

if __name__ == "__main__":
    main()
