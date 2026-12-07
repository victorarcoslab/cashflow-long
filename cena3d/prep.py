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
