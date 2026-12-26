"""The words: same role names in browser and server, and nothing about killing in any work-safe variant."""
import json
import os
import pathlib

from app import stories as S

ROOT = pathlib.Path(os.environ["ANVIL_APP_YAML"]).parent
src = (ROOT / "theme/assets/mc-stories.js").read_text(encoding="utf-8")
JS = json.loads(src[src.index("window.MC_STORIES = ") + len("window.MC_STORIES = "):].rstrip().rstrip(";"))
assert set(JS) == {"camp"} | set(S.SAFE), set(JS)


def texts(x):
  if isinstance(x, dict):
    return [t for k, v in x.items() if k != "side" for t in texts(v)]
  if isinstance(x, (list, tuple)):
    return [t for v in x for t in texts(v)]
  return [x] if isinstance(x, str) else []


keys = set(S.CAMP)
for name, st in S.SAFE.items():
  assert set(st) == keys, (name, set(st) ^ keys)
  assert set(JS[name]) == set(JS["camp"]), name
  for t in texts(st) + texts(JS[name]):
    assert not S.UNSAFE.search(t), (name, t)
  for phase in ("lobby", "warmup", "roles", "night", "dawn", "day", "vote", "verdict", "over"):
    for facts in ({}, {"evening": True, "more": True, "turns": True, "waiting": True}, {"evening": True, "win": st["wins"]["town"]}):
      line = S.narrate(st, phase, facts)
      assert line is None or not S.UNSAFE.search(line), (name, phase, line)
for name in JS:
  st = S.SAFE.get(name, S.CAMP)
  for r, word in st["roles"].items():
    plain = word.split(" ", 1)[1] if word.split(" ")[0] in ("a", "the") else word
    assert plain.lower() in JS[name]["roles"][r]["name"].lower(), (name, r, word, JS[name]["roles"][r]["name"])
for t in S.THEMES:
  assert S.variant({"theme": t, "safe": True}) != "camp"
assert S.variant({}) == "camp" and S.variant(None) == "camp" and S.variant({"theme": "nope"}) == "camp"
print("stories ok (%d variants, work-safe words checked)" % len(JS))
