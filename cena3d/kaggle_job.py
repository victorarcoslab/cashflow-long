"""Manda um trabalho de render para o Kaggle (GPU grátis) e traz o resultado.
   python kaggle_job.py <jobs.json> <destino>
   jobs.json: {"jobs": [{"shot": "stacks", "frames": "100-109", "spec": {...opcional}}], "samples": 64}
   Precisa de KAGGLE_API_TOKEN no ambiente (segredo do repo) e do pacote kaggle >= 1.8."""
import sys, os, io, json, tarfile, base64, subprocess, time, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
USER = os.environ.get("KAGGLE_USER", "victorfioretti")
SLUG = os.environ.get("KAGGLE_KERNEL", "cena3d-render")

RUN = r'''
import os, sys, json, base64, tarfile, io, subprocess, time
W = "/kaggle/working"; SRC = "/tmp/cena3d"; os.makedirs(SRC, exist_ok=True)
tarfile.open(fileobj=io.BytesIO(base64.b64decode(PAYLOAD))).extractall(SRC)
cfg = json.load(open(SRC + "/_jobs.json"))
def sh(c, **k): print("+", c, flush=True); return subprocess.run(c, shell=True, **k)
sh("nvidia-smi -L")
sh("pip install -q uv")
sh("uv venv -q --python 3.13 /tmp/v && uv pip install -q --python /tmp/v/bin/python bpy==5.3.0 numpy pillow")
sh("apt-get install -y -q fonts-inter fonts-liberation libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libsm6 libxkbcommon0 >/dev/null 2>&1")
env = dict(os.environ, CENA3D_GPU="1", SAMPLES=str(cfg.get("samples", 64)), SCALE=str(cfg.get("scale", 100)))
report = []
for i, j in enumerate(cfg["jobs"]):
    out = f"{W}/out/{j.get('name', j['shot'])}"; os.makedirs(out, exist_ok=True)
    cmd = f"/tmp/v/bin/python {SRC}/render.py {j['shot']} {out} {j['frames']}"
    if j.get("spec"):
        json.dump(j["spec"], open(f"/tmp/spec{i}.json", "w")); cmd += f" /tmp/spec{i}.json"
    t0 = time.time(); r = sh(cmd + " 2>&1 | grep -vE '^\\s*$|Fra:|Saved|Time:' | tail -40", env=env)
    n = len(os.listdir(out)); dt = time.time() - t0
    report.append(dict(job=j, frames=n, seconds=round(dt, 1), per_frame=round(dt / max(n, 1), 2)))
    print(report[-1], flush=True)
json.dump(report, open(W + "/report.json", "w"), indent=1)
'''

def build(jobs_path, kdir):
    shutil.rmtree(kdir, ignore_errors=True); os.makedirs(kdir)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for f in sorted(os.listdir(HERE)):
            if f.endswith(".py"): t.add(os.path.join(HERE, f), arcname=f)
        t.add(jobs_path, arcname="_jobs.json")
    open(os.path.join(kdir, "run.py"), "w").write("PAYLOAD = '" + base64.b64encode(buf.getvalue()).decode() + "'\n" + RUN)
    json.dump({"id": f"{USER}/{SLUG}", "title": SLUG, "code_file": "run.py", "language": "python", "kernel_type": "script",
               "is_private": True, "enable_gpu": True, "enable_internet": True,
               "dataset_sources": [], "competition_sources": [], "kernel_sources": []},
              open(os.path.join(kdir, "kernel-metadata.json"), "w"))

def k(*a, check=True):
    r = subprocess.run(["kaggle", *a], capture_output=True, text=True)
    print("kaggle", " ".join(a), "->", (r.stdout + r.stderr).strip()[-600:], flush=True)
    if check and r.returncode: raise SystemExit(1)
    return r.stdout + r.stderr

def main():
    jobs_path, dest = sys.argv[1], sys.argv[2]
    kdir = "/tmp/kaggle_kernel"; build(jobs_path, kdir)
    k("kernels", "push", "-p", kdir)
    t0 = time.time(); st = ""
    while time.time() - t0 < float(os.environ.get("KAGGLE_WAIT", "3000")):
        time.sleep(30)
        st = k("kernels", "status", f"{USER}/{SLUG}", check=False).lower()
        if "complete" in st or "error" in st or "cancel" in st: break
    os.makedirs(dest, exist_ok=True)
    k("kernels", "output", f"{USER}/{SLUG}", "-p", dest, check=False)
    print(open(os.path.join(dest, "report.json")).read() if os.path.exists(os.path.join(dest, "report.json")) else "sem report.json")
    if "complete" not in st: raise SystemExit("kaggle não completou: " + st[-200:])

if __name__ == "__main__":
    main()
