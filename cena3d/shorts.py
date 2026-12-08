"""Shorts 100% 3D (motor cena3d). Etapas, cada uma num job do workflow shorts3d:
  preparar  --day D --slots 1,2,3     roteiro (Gemini) + narração (Kokoro) + plano de quadros  -> cena3d/work/D/slot-N/
  tomada    --day D --slot N --i K    renderiza a tomada K e grava o clipe já com acabamento    -> cena3d/work/D/slot-N/clips/K.mp4
  finalizar --day D --slots 1,2,3     junta clipes, legendas, trilha, confere, título/descrição -> cena3d/entrega/D/
  publicar  --day D                   envia ao YouTube (agendado) o que está em cena3d/entrega/D -> cena3d/data/shorts/D.json
"""
import sys, os, json, re, argparse, subprocess, shutil, hashlib, glob, wave
from pathlib import Path
from datetime import datetime, timezone, timedelta

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "longo"))
import catalogo as C

FPS = 24
CFG = json.loads((HERE / "shorts.json").read_text())
WORK, ENT, DATA = HERE / "work", HERE / "entrega", HERE / "data" / "shorts"


def log(*a): print("[shorts3d]", *a, flush=True)
def jload(p, d=None): return json.loads(Path(p).read_text()) if Path(p).exists() else d
def jsave(p, o): Path(p).parent.mkdir(parents=True, exist_ok=True); Path(p).write_text(json.dumps(o, indent=1, ensure_ascii=False))


# ------------------------------------------------------------------ roteiro
def prompt_sistema():
    import retencao
    return (CFG["estilo"] + "\n\nYou write ONE vertical Short of 62 to 74 seconds as a list of beats. Each beat has the narration "
            "(`say`) and the 3D shot that is on screen while it is spoken (`shot`).\n" + C.guia(CFG) + """
RULES
- 13 to 15 beats. 150 to 170 words of narration in total (amounts like $15,000 take long to say). Write every number as digits (4,200 or $4.2 million), never in words. Each beat: 8 to 14 words, one idea.
""" + CFG.get("regra_gancho", """- Beat 1 is the hook: 9 words or fewer, a concrete surprising fact or question about the character's money, and its
  shot is "objeto", "phone", "stacks" or "news" (never "quote").
- One fictional character with a first name and a job. Plain everyday words. Write amounts as digits ($1,850).""") + """
- Every number shown in a shot must be a number spoken in that beat or an earlier beat, and all the math must be right.
  Keep the math simple (sums, products, differences). Never state how long a debt takes to pay off or its total interest
  unless you simulated it month by month; an independent auditor recomputes everything and rejects wrong numbers.
  Chart heights are drawn to scale, so only compare numbers of the same unit.
- Never use the same shot type twice in a row. Use at least 5 different types. At most 3 "quote" beats.
- Vary the "objeto" object: never the same object twice.
- The last beat is the payoff: the most satisfying line, shot type "quote". No recap, no call to action, no "follow".
""" + CFG.get("regra_conteudo", "- No promises of returns, no advice to buy a specific product, no real brands or real people.") + """
""" + retencao.WRITER + """
Answer with ONLY this JSON:
{"topic":"one line","title":"working title, max 60 chars","character":"name, job","retention_devices":"where the peak is",
 "beats":[{"say":"...","emotion":"one word","shot":{...}}, ...]}""")


def gerar_roteiro(day, slot, evitar):
    import llm, longo
    angles = CFG.get("angulos", [])
    ang = angles[(int(day[-2:]) * 3 + slot) % len(angles)] if angles else ""
    user = (f"Date {day}, Short number {slot} of the day.\nStory angle for this one: {ang}\n\n"
            "Topics ALREADY USED on the channel (do not repeat any of them or anything similar):\n- " + "\n- ".join(evitar[-220:]))
    last = None; melhor = None
    for attempt in range(10 if CFG.get("auditor") else 6):
        try:
            r = llm.ask_json(prompt_sistema(), user, temperature=0.95)
            beats = [b for b in r.get("beats", []) if isinstance(b, dict) and str(b.get("say", "")).strip()]
            words = sum(len(str(b["say"]).split()) for b in beats)
            txt = " ".join(str(b["say"]) for b in beats).lower()
            bad = [w for w in list(longo.BANNED) + CFG.get("proibido", []) if w.lower() in txt]
            sim = longo.too_similar(r.get("title", ""), evitar)
            prob = (f"{len(beats)} beats" if not 11 <= len(beats) <= 16 else "") or (f"{words} words (need 150-170)" if not 140 <= words <= 182 else "") \
                or (f"banned phrase {bad}" if bad else "") or (f"too similar to '{sim}'" if sim else "")
            if prob:
                last = prob; user += f"\n\nYour previous answer was rejected: {prob}. Write a different one that follows every rule."
                log("roteiro rejeitado:", prob); continue
            prev = None; C.ERROS.clear()
            for k, b in enumerate(beats):
                b["say"] = re.sub(r"\s+", " ", str(b["say"])).strip()
                sp = C.validar(b.get("shot") or {}, b["say"])
                if k == 0 and sp["type"] == "quote":       # gancho visual: nunca só palavras
                    sp = C.validar({"type": "objeto", "object": CFG.get("gancho_objeto", "paycheck"), "title": r.get("character", "")[:22], "name": str(r.get("character", "TALE")).split(",")[0][:14],
                                    "display": (re.findall(r"\$[\d,]+", b["say"]) or [CFG.get("gancho_display", "$0")])[0],
                                    "callouts": [{"label": " ".join(b["say"].split()[:3]), "sub": " ".join(b["say"].split()[3:8])},
                                                 {"label": " ".join(b["say"].split()[-3:]), "sub": ""}]}, b["say"])
                if CFG.get("sem_dinheiro") and sp.get("fmt") == "${:,}": sp["fmt"] = "{:,}"     # canal que não fala de dinheiro: número puro
                b["shot"] = sp; prev = sp["type"]
            beats[-1]["shot"] = beats[-1]["shot"] if beats[-1]["shot"]["type"] == "quote" else C.quote_from_text(beats[-1]["say"])
            nq = sum(1 for b in beats if b["shot"]["type"] == "quote"); nt = len({b["shot"].get("kind", b["shot"]["type"]) for b in beats})
            r["beats"] = beats; r["words"] = words; r["angulo"] = ang
            err = auditar(beats)
            if err:
                last = f"math errors {err[:3]}"
                user += (f"\n\nYour previous answer was rejected by the auditor: {err[:4]}. Write a different one that the auditor cannot fault" +
                         (": either the same subject with exactly these points corrected and every doubtful detail left out, or a simpler, better documented subject. "
                          "Fewer facts, all certain, is better than many." if CFG.get("auditor") else ": numbers that are simple sums, multiplications and differences, all exactly right."))
                log("roteiro rejeitado:", last); continue
            if melhor is None or nq < melhor[0]: melhor = (nq, json.loads(json.dumps(r)))   # o melhor até aqui, se nenhum passar em tudo
            said = set(); nd = []
            for b in beats:
                said |= C.falados(b["say"]); nd += [f"{b['shot'].get('title', '')}: {v:g}" for v in C.nao_ditos(b["shot"], said)]
            if nd and nq <= 3 and nt >= 5:
                last = f"chart numbers not in the narration {nd[:5]}"
                user += (f"\n\nYour previous answer was rejected: these chart values are never said in the narration up to that beat: {nd[:6]}. A chart may only show numbers "
                         "the narration says (as digits) in that beat or earlier; never invent data points to fill a chart. Use fewer bars or another shot type.")
                log("roteiro rejeitado:", last); continue
            if nq > 3 or nt < 5:
                last = f"{nq} quote beats and {nt} shot types"
                user += (f"\n\nYour previous answer was rejected: it ended with {nq} 'quote' beats and only {nt} shot types. Invalid shots were replaced by quotes: "
                         f"{C.ERROS[:6]}. Never repeat a shot type twice in a row, follow each shot's JSON shape exactly, and use more of the non-quote shot types.")
                log("roteiro rejeitado:", last, C.ERROS[:6]); continue
            return r
        except Exception as e:
            last = f"{type(e).__name__}: {e}"; log("roteiro falhou:", last)
    if melhor and melhor[0] <= 5: return melhor[1]
    raise RuntimeError(f"sem roteiro para {day} slot {slot}: {last}")


def auditar(beats):
    """segunda leitura só das contas (Gemini, temperatura 0): devolve a lista de erros, ou [] se está tudo certo ou se o auditor falhou"""
    if not CFG.get("auditor") and not any(re.search(r"\d", b["say"]) for b in beats): return []
    import llm
    try:
        r = llm.ask_json(CFG.get("auditor") or "You are a strict arithmetic auditor for a short educational video script. Recompute every number the narration states or implies: "
                         "sums, differences, products, percentages, yearly and multi-year totals. For any loan or card payoff with interest, simulate it month by "
                         "month (balance = balance * (1 + rate/12) - payment) and compare the months and total paid with what the script says. A claim is wrong if it "
                         "is off by more than 3 percent. Rounded figures introduced with about, nearly, over or almost are fine when the rounding is fair.",
                         "Narration, one beat per line:\n" + "\n".join(b["say"] for b in beats) +
                         "\n\nAnswer with ONLY this JSON: {\"checks\":[\"claim = your result\", ...],\"ok\":true or false,\"errors\":[\"what is wrong and the right value\", ...]}", temperature=0)
        return [] if r.get("ok") else [str(e)[:200] for e in (r.get("errors") or ["unspecified error"])]
    except Exception as e:
        log("auditor falhou:", e); return []


def retirar(day, slots):
    """tira do ar vídeos já enviados (ficam privados, sem data) e libera o slot para ser refeito"""
    import longo
    st = jload(DATA / f"{day}.json", {"day": day, "videos": []})
    for v in list(st["videos"]):
        if v["slot"] in slots:
            ok = longo.yt_privar(v["id"]); log(f"slot {v['slot']} {v['id']} privado: {ok}")
            st["videos"].remove(v); st.setdefault("retirados", []).append({**v, "privado": ok})
    jsave(DATA / f"{day}.json", st)


def narrar(rot, d):
    cfg = {"voice": CFG.get("voz", "am_michael"), "out_wav": str(d / "voz.wav"), "out_json": str(d / "voz.json"),
           "segments": [{"text": b["say"], "speed": CFG.get("velocidade", 1.0), "pause_after": 0.22} for b in rot["beats"]]}
    jsave(d / "voz_cfg.json", cfg)
    py = os.environ.get("KOKORO_PYTHON", "/opt/kokoro/bin/python")
    subprocess.run([py, str(HERE.parent / "longo" / "kokoro_tts.py"), str(d / "voz_cfg.json")], check=True)
    return jload(d / "voz.json")


def planejar(day, slot, rot, voz, d):
    segs = voz["segments"]
    with wave.open(str(d / "voz.wav")) as w: total = w.getnframes() / w.getframerate()
    starts = [0.0] + [s["start"] - 0.1 for s in segs[1:]]
    ends = starts[1:] + [total + 0.9]
    shots = []
    for k, b in enumerate(rot["beats"]):
        spec = dict(b["shot"]); spec["frames"] = max(36, round((ends[k] - starts[k]) * FPS))
        spec["seed"] = int(hashlib.md5(f"{day}-{slot}".encode()).hexdigest(), 16) % 1000 + (k if spec["type"] == "objeto" else 0)
        shots.append({"i": k, "start": round(starts[k], 3), "end": round(ends[k], 3), "spec": spec})
    plano = {"day": day, "slot": slot, "fps": FPS, "total": round(ends[-1], 3), "shots": shots}
    jsave(d / "plano.json", plano)
    return plano


def texturas(plano, d):
    """tomadas "folha" (mapa, planta, documento): a imagem da folha é desenhada aqui pelo motor `quadro` do canal (skia, CPU)"""
    fl = [s for s in plano["shots"] if s["spec"]["type"] == "folha"]
    if not fl: return plano
    rot = jload(d / "roteiro.json")
    try:
        sys.path.insert(0, str(HERE.parent / "criador-de-videos")); import quadro
    except Exception as e:
        log("quadro indisponível:", e); quadro = None
    for s in fl:
        sp = s["spec"]; rel = f"tex/{s['i']:02d}.png"; p = d / rel
        try:
            assert quadro is not None
            doc = sp["kind"] == "document"
            quadro.render_still(sp["draw"], str(p), *((1120, 840) if sp["kind"] == "blueprint" else (1600, 1200)), style=CFG.get("quadro_estilo") if not (doc and CFG.get("quadro_estilo") != "dossie") else "dossie")
            if doc:                                             # fica só a página (o fundo escuro do desenho sai)
                from PIL import Image
                im = Image.open(p).convert("RGB"); bb = im.convert("L").point(lambda v: 255 if v > 150 else 0).getbbox()
                if bb and (bb[2] - bb[0]) > 300: im.crop(bb).save(p)
            sp["tex"] = rel
        except Exception as e:
            log(f"folha {s['i']} falhou ({e}); vira frase 3D")
            s["spec"] = dict(C.quote_from_text(rot["beats"][s["i"]]["say"]), frames=sp["frames"], seed=sp.get("seed", 0))
    jsave(d / "plano.json", plano)
    return plano


def preparar(day, slots):
    import longo
    evitar = longo.channel_titles() + [x for p in sorted(DATA.glob("*.json")) for x in [v.get("title", "") for v in jload(p, {}).get("videos", [])]]
    evitar += jload(HERE / "data" / "temas_antigos.json", [])
    matrix = []
    for slot in slots:
        d = WORK / day / f"slot-{slot}"; d.mkdir(parents=True, exist_ok=True)
        try: rot = jload(d / "roteiro.json") or gerar_roteiro(day, slot, evitar)
        except RuntimeError as e:                          # sem roteiro aprovado: este slot fica de fora, os outros seguem
            log(f"slot {slot} sem roteiro aprovado, fica de fora:", str(e)[:300]); shutil.rmtree(d, ignore_errors=True); continue
        jsave(d / "roteiro.json", rot); evitar.append(rot.get("title", "")); evitar.append(rot.get("topic", ""))
        voz = narrar(rot, d)
        plano = planejar(day, slot, rot, voz, d)
        if plano["total"] > 74.5 or plano["total"] < 62:   # comprida (números longos) ou curta (voz rápida): regrava para caber em ~70 s
            CFG["velocidade"] = round(max(0.8, min(1.22, CFG.get("velocidade", 1.0) * plano["total"] / (71.0 if plano["total"] > 74.5 else 67.0))), 3)
            log(f"slot {slot}: {plano['total']} s, regravando com velocidade {CFG['velocidade']}")
            voz = narrar(rot, d); plano = planejar(day, slot, rot, voz, d); CFG["velocidade"] = jload(HERE / "shorts.json")["velocidade"]
        plano = texturas(plano, d)
        log(f"slot {slot}: '{rot.get('title')}' {rot['words']} palavras, {plano['total']} s, {len(plano['shots'])} tomadas:",
            " ".join(s["spec"]["type"] for s in plano["shots"]))
        matrix += [{"slot": slot, "i": s["i"]} for s in plano["shots"]]
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write("matrix=" + json.dumps(matrix) + "\n")
    return matrix


# ------------------------------------------------------------------ render de uma tomada
def tomada(day, slot, i):
    import numpy as np, cv2, montar
    d = WORK / day / f"slot-{slot}"; plano = jload(d / "plano.json"); sh = plano["shots"][i]
    out = d / "clips" / f"{i:02d}.mp4"; out.parent.mkdir(parents=True, exist_ok=True)
    fr = Path(f"/tmp/cena3d_frames/{slot}_{i}")
    def render(spec):
        shutil.rmtree(fr, ignore_errors=True)
        jsave("/tmp/spec.json", dict(spec, tex=str(d / spec["tex"])) if spec.get("tex") else spec)
        env = dict(os.environ, SCALE=os.environ.get("SCALE", "75"), SAMPLES=os.environ.get("SAMPLES", "6"))
        r = subprocess.run([sys.executable, str(HERE / "render.py"), spec["type"], str(fr), f"1-{spec['frames']}", "/tmp/spec.json"],
                           env=env, capture_output=True, text=True)
        n = len(list(fr.glob("*.png")))
        if r.returncode or n < spec["frames"]:
            log("render falhou:", (r.stdout + r.stderr)[-1500:]); return False
        return True
    spec = sh["spec"]
    if spec["type"] == "quote":                          # frase que é só o começo da narração cortado: troca por um trecho inteiro
        say = jload(d / "roteiro.json")["beats"][i]["say"]; nz = lambda t: re.sub(r"[^A-Z0-9]", "", t.upper())
        a, b = nz(" ".join(spec.get("lines", []))), nz(say)
        if a and b.startswith(a) and len(a) < len(b):
            spec = dict(C.quote_from_text(say), frames=spec["frames"], seed=spec.get("seed", 0)); log("frase cortada refeita:", spec["lines"])
    if not render(spec):
        rot = jload(d / "roteiro.json")
        spec = dict(C.quote_from_text(rot["beats"][i]["say"]), frames=spec["frames"], seed=spec.get("seed", 0))
        log("tomada trocada por frase 3D")
        if not render(spec): raise SystemExit(f"tomada {slot}/{i} não renderizou")
    jd = fr / "jpg"; jd.mkdir()
    for k, fp in enumerate(sorted(fr.glob("*.png"))):
        f = montar.grain(montar.finish(cv2.imread(str(fp), cv2.IMREAD_COLOR)))
        cv2.imwrite(str(jd / f"{k:04d}.jpg"), (f * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 96])
    dur = sh["end"] - sh["start"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(jd / "%04d.jpg"), "-vf", f"tpad=stop_mode=clone:stop_duration=1,fps={FPS}",
                    "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", str(out)], check=True)
    files = sorted(jd.glob("*.jpg")); shutil.copy(files[int(len(files) * 0.8)], d / "clips" / f"{i:02d}.jpg")
    log(f"tomada {slot}/{i} {spec['type']} {spec['frames']} quadros ok")


# ------------------------------------------------------------------ finalização
def trilha(total, seed, out):
    import numpy as np, gen_music
    tr = gen_music.track(seed, 100)
    full = tr[: int(total * gen_music.SR)].copy()
    fade = 2 * gen_music.SR; full[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(gen_music.SR)
        w.writeframes((np.clip(full, -1, 1) * 32767).astype("<i2").tobytes())


def seo(rot):
    import llm
    txt = " ".join(b["say"] for b in rot["beats"])
    try:
        r = llm.ask_json(CFG["estilo"] + "\nYou write YouTube Shorts metadata. Never clickbait that the video does not deliver; no hype words.",
                         f"Narration of the Short:\n{txt}\n\nAnswer with ONLY this JSON: {{\"title\":\"max 62 chars, {CFG.get('regra_titulo', 'curiosity + the key number')}, no hashtags, no emoji\","
                         "\"description\":\"2 short sentences about the story\",\"tags\":[\"8 to 12 lowercase tags\"]}", temperature=0.7)
        title = re.sub(r"\s+", " ", str(r["title"])).strip()[:66]; desc = str(r.get("description", "")); tags = [str(t)[:28] for t in r.get("tags", [])][:12]
    except Exception as e:
        log("seo falhou:", e); title, desc, tags = rot.get("title", "A short story")[:66], rot.get("topic", ""), CFG.get("tags_reserva", ["money", "personal finance"])
    return {"title": title, "description": f"{desc}\n\n{CFG['aviso']}\n\n{CFG.get('hashtags', '#shorts #money #personalfinance')}", "tags": tags}


def conferir(mp4, plano, rot, d):
    """portão mecânico: duração, clipes, tela preta, frases proibidas, números na tela ditos na narração"""
    import numpy as np, cv2, longo
    prob = []
    dur = float(subprocess.check_output(["ffprobe", "-v", "0", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)]).strip())
    if not 55 <= dur <= 82: prob.append(f"duração {dur:.1f} s fora de 55-82")
    for s in plano["shots"]:
        j = d / "clips" / f"{s['i']:02d}.jpg"
        if not j.exists(): prob.append(f"tomada {s['i']} sem clipe"); continue
        m = cv2.imread(str(j)).mean()
        if m < 9: prob.append(f"tomada {s['i']} escura demais ({m:.0f})")
    said = set()
    for b in rot["beats"]: said |= C.falados(b["say"])
    fora = sorted({n for s in plano["shots"] if s["spec"]["type"] in ("stacks", "bars") for n in C.numeros({k: v for k, v in s["spec"].items() if k == "items"}) if n not in said})
    aviso = [f"números na tela que a narração não diz: {fora}"] if fora else []
    txt = " ".join(b["say"] for b in rot["beats"]).lower()
    prob += [f"frase proibida: {w}" for w in longo.BANNED if w.lower() in txt]
    return {"ok": not prob, "duracao": round(dur, 2), "problemas": prob, "avisos": aviso}


def finalizar(day, slots):
    import montar
    from PIL import Image
    res = []
    for slot in slots:
        d = WORK / day / f"slot-{slot}"; plano = jload(d / "plano.json"); rot = jload(d / "roteiro.json"); voz = jload(d / "voz.json")
        if not plano: log(f"slot {slot}: sem plano"); continue
        clips = [d / "clips" / f"{s['i']:02d}.mp4" for s in plano["shots"]]
        falta = [c.name for c in clips if not c.exists()]
        if falta: log(f"slot {slot}: faltam clipes {falta}"); res.append({"slot": slot, "ok": False, "problemas": [f"faltam clipes {falta}"]}); continue
        lst = d / "list.txt"; lst.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
        ass = d / "cap.ass"; montar.write_ass(montar.words_from_alignment(voz["alignment"]), [s["start"] for s in plano["shots"][1:]], str(ass))
        mus = d / "trilha.wav"; trilha(plano["total"], int(hashlib.md5(f"{day}{slot}".encode()).hexdigest(), 16) % 500, mus)
        out = ENT / day / f"slot-{slot}.mp4"; out.parent.mkdir(parents=True, exist_ok=True)
        tot = plano["total"]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(d / "voz.wav"), "-i", str(mus),
                        "-filter_complex", f"[0:v]scale=1080:1920,subtitles={ass}:fontsdir=/usr/share/fonts[v];[1:a]apad=whole_dur={tot:.3f}[n];[2:a]volume=0.07[b];"
                        f"[n][b]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                        "-map", "[v]", "-map", "[a]", "-t", f"{tot:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
        qa = conferir(out, plano, rot, d)
        meta = {"slot": slot, "day": day, **seo(rot), "topic": rot.get("topic"), "roteiro_title": rot.get("title"), "qa": qa,
                "tomadas": [s["spec"]["type"] for s in plano["shots"]], "narracao": [b["say"] for b in rot["beats"]]}
        jsave(ENT / day / f"slot-{slot}.json", meta)
        ims = [Image.open(d / "clips" / f"{s['i']:02d}.jpg").resize((270, 480)) for s in plano["shots"]]
        cols = 8; sheet = Image.new("RGB", (270 * cols, 480 * ((len(ims) + cols - 1) // cols)))
        for k, im in enumerate(ims): sheet.paste(im, (270 * (k % cols), 480 * (k // cols)))
        sheet.save(ENT / day / f"slot-{slot}-folha.jpg", quality=80)
        log(f"slot {slot}: {out.name} {qa}")
        res.append({"slot": slot, **qa})
    jsave(ENT / day / "resumo.json", res)
    return res


def publicar(day):
    import longo
    DATA.mkdir(parents=True, exist_ok=True)
    st = jload(DATA / f"{day}.json", {"day": day, "videos": []})
    feitos = {v["slot"] for v in st["videos"]}
    horas = CFG["horarios_utc"]
    for mp4 in sorted((ENT / day).glob("slot-*.mp4")):
        meta = jload(mp4.with_suffix(".json")); slot = meta["slot"]
        if slot in feitos: continue
        if not meta["qa"]["ok"]: log(f"slot {slot} reprovado na conferência, não enviado: {meta['qa']['problemas']}"); continue
        hh, mm = (int(x) for x in horas[(slot - 1) % len(horas)].split(":"))
        when = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc, hour=hh, minute=mm)
        if when < datetime.now(timezone.utc) + timedelta(minutes=20): when = None      # atrasado: sai público? não: fica privado para revisão
        if os.environ.get("SHORTS_DRY") == "1":
            log(f"DRY: enviaria slot {slot} '{meta['title']}' para {when}"); continue
        vid = longo.yt_upload(mp4, meta["title"], meta["description"], meta["tags"], when)
        rec = {"slot": slot, "id": vid, "title": meta["title"], "topic": meta.get("topic"), "publish_at": when.isoformat() if when else None, "estilo": "cena3d"}
        st["videos"].append(rec); jsave(DATA / f"{day}.json", st)
        log(f"slot {slot} enviado: https://youtu.be/{vid} estreia {when}")
        try:                                   # TikTok pelo Zernio (só se o repo tiver o segredo ZERNIO_API_KEY)
            import zernio
            if zernio.pronto() and when:
                cap = f"{meta['title']} {CFG.get('tiktok_tags', '#money #personalfinance #moneytok #fyp')}"
                r = zernio.schedule(mp4, cap, when + timedelta(minutes=35))
                rec["tiktok"] = {"zernio_id": r["id"], "publish_at": (when + timedelta(minutes=35)).isoformat()}
                jsave(DATA / f"{day}.json", st); log(f"slot {slot} agendado no TikTok (Zernio)")
            else: log("TikTok: sem ZERNIO_API_KEY neste repo, pulado")
        except Exception as e:
            log("TikTok falhou:", str(e)[:300])
    return st


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--day"); ap.add_argument("--slots", default="1,2,3")
    ap.add_argument("--slot", type=int); ap.add_argument("--i", type=int)
    a = ap.parse_args(); slots = [int(x) for x in a.slots.split(",") if x]
    if a.cmd == "preparar": preparar(a.day, slots)
    elif a.cmd == "tomada": tomada(a.day, a.slot, a.i)
    elif a.cmd == "finalizar": finalizar(a.day, slots)
    elif a.cmd == "publicar": publicar(a.day)
    elif a.cmd == "retirar": retirar(a.day, slots)
