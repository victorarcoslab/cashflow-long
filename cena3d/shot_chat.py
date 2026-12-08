"""Shot: phone showing a text-message conversation (same scene as shot_phone; the screen comes from prep.tela in chat mode)."""
from shot_phone import build

SPEC = dict(frames=120, seed=2, title="Friday, 6:02 pm", header="Mr. Hale", banner="New message", banner_sub="Mr. Hale: we need to talk",
            messages=[dict(**{"from": "them"}, text="I need the report redone by Monday."), dict(**{"from": "me"}, text="I sent it on Tuesday. What changed?"),
                      dict(**{"from": "them"}, text="Just redo it.")])
