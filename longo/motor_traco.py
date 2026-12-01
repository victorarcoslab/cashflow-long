"""Motor visual "traco": ilustrações paradas com bonecos palito (pacote longo/traco, feito em outra conversa).

Aqui só há uma rede de segurança: se o plano que o Gemini devolveu para um beat tiver um campo em formato
inesperado e o desenho falhar, o beat é redesenhado pelas regras de palavras-chave (sempre funciona).
"""
from traco import motor_traco as _m
from traco.motor_traco import NAME, DRAWS_LABELS, prepare


def _safe(fn, beat, ctx, out_path):
    try:
        return fn(beat, ctx, out_path)
    except Exception as e:
        from traco.auto import beat_from_text
        i = beat.get("index", 0)
        plan = ctx.get("traco_plan")
        fixed = beat_from_text(beat.get("scene", ""), ctx["script"].get("characters"), beat.get("label"), beat.get("say", ""), i)
        if isinstance(plan, list) and 0 <= i < len(plan):
            plan[i] = fixed
        if ctx.get("log"):
            ctx["log"](f"traco: beat {i} redesenhado pelas regras ({type(e).__name__}: {e})")
        return fn(beat, ctx, out_path)


def render_still(beat, ctx, out_path):
    return _safe(_m.render_still, beat, ctx, out_path)


def render_thumb(beat, ctx, out_path):
    return _safe(_m.render_thumb, beat, ctx, out_path)
