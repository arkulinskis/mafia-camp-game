"""The practice round: one person and four robot players, about three minutes, no camera, no other people.

The robots are ordinary rows in `players` whose token starts with "bot:" (a browser can never send such a token). They
use the same functions as people do (game.do_act, game.do_vote), so every rule holds for them too, and they only ever
look at what their own role may know. They exist only in practice rooms, always carry "bot": True and are shown as
robots; nobody can join a practice room, and no robot ever sits in a real game.
"""
import random

import anvil.tables as tables
from anvil.tables import app_tables

from . import game as G
from . import stories

NAMES = ("Pip", "Juno", "Moss", "Tilda")
TIMES = {"day_seconds": 50, "night_seconds": 20, "vote_seconds": 25}
LINES: dict = {
  "idle": ["I slept like a log. A log with excellent hearing, mind you.", "I have nothing to hide. Except my snacks.",
           "I'm just here for the marshmallows.", "Honestly? I have no idea yet. Who does?"],
  "accuse": ["%s has been very calm about all this. Too calm.", "I keep looking at %s. Something is off.",
             "If I had to vote now, it would be %s.", "%s answered before anybody asked. Just saying."],
  "defend": ["Me? I was asleep. Ask my pillow.", "That's fair, but you have the wrong one.", "I'd vote for me too, if I were you. But no.",
             "You're pointing at me so nobody looks at you. Interesting."],
  "found": "I used my job last night. I checked %s, and they are %s. Vote with me!",
  "clear": "I checked %s last night. They are fine, so look elsewhere.",
}


@tables.in_transaction
def a_practice(p):
  """{role: "" or a role}: a private room with four robots, dealt at once."""
  theme = p.get("theme") if p.get("theme") in stories.THEMES and p.get("theme") not in G.PAID_THEMES else "camp"
  want = p.get("role") if p.get("role") in ("mafia", "nurse", "ranger", "camper") else None
  room, me = G.open_room(dict(p, kind="phone"), dict(TIMES, theme=theme, safe=bool(p.get("safe")), twists=True, _x={"practice": True}))
  G.set_extras(room, practice=True, kinds={})
  now = G._now()
  for name in NAMES:
    G._add_player(room, "bot:" + G.new_key(16), name + " (robot)", now)
  G.deal(room, want={me["pid"]: want} if want else None)
  return G._view(room, me)


def _say(game, day, pid, text):
  game["chat"] = (game.get("chat") or [])[-19:] + [{"day": day, "pid": pid, "text": text}]


def _doubt(game, bot, pid, by):
  d = game.setdefault("doubt", {}).setdefault(bot, {})
  d[pid] = d.get(pid, 0) + by


def _top(game, bot, rng):
  """Who this robot would vote for: never itself, never somebody it knows is on its side."""
  roles, alive = game["roles"], game["alive"]
  ok = [q for q, a in alive.items() if a and q != bot and not (roles.get(bot) == "mafia" and roles.get(q) == "mafia")]
  known = [c["pid"] for c in (game.get("checks") or {}).get(bot, []) if not c["mafia"]]
  ok = [q for q in ok if q not in known] or ok
  doubt = (game.get("doubt") or {}).get(bot, {})
  best = max(doubt.get(q, 0) for q in ok)
  return rng.choice(sorted(q for q in ok if doubt.get(q, 0) == best))


@tables.in_transaction
def play(code, rng=random):
  """One look around by every robot. Called from the player's own poll, so nothing runs when nobody is there."""
  room = app_tables.rooms.get(code=code)
  if room is None or room["phase"] not in ("night", "day", "vote"):
    return
  now, day = G._now(), room["day"] or 1
  since = (now - G._aware(room["phase_started"])).total_seconds()
  rows = {p["pid"]: p for p in G._players(room)}
  bots = [pid for pid, p in sorted(rows.items()) if G.is_bot(p) and room["game"]["alive"].get(pid)]
  roles = room["game"]["roles"]
  human = next((pid for pid, p in rows.items() if not G.is_bot(p)), None)
  before = G.json.dumps(room["game"], sort_keys=True)

  if room["phase"] == "night":
    for i, bot in enumerate(bots):
      job, game = roles.get(bot), room["game"]
      if job not in ("mafia", "nurse", "ranger") or since < 3 + 2 * i:
        continue
      done = (game["night"].get("mafia") or {}).get(bot) if job == "mafia" else game["night"].get(job)
      if done:
        continue
      living = [q for q, a in game["alive"].items() if a]
      if job == "mafia":   # the first night leaves the person alone: a practice round that ends at once teaches nothing
        pool = [q for q in living if roles[q] != "mafia" and not (day == 1 and q == human)]
      elif job == "nurse":
        pool = [q for q in living if q != game.get("nurse_last")]
      else:
        seen = [c["pid"] for c in (game.get("checks") or {}).get(bot, [])]
        pool = [q for q in living if q != bot and q not in seen] or [q for q in living if q != bot]
      G.do_act(room, bot, rng.choice(sorted(pool)))
    game = room["game"]
    if G._night_done(game, set(rows)):
      G._hurry(room)

  elif room["phase"] == "day":
    game, words = room["game"], stories.of(room["settings"])
    spoken = game.get("spoken") or []
    hot = G._hot_now(room) or {}
    bot = hot.get("pid")
    if bot in bots and hot.get("used", 0) >= 1.5 and "%d%s" % (day, bot) not in spoken:
      checks = (game.get("checks") or {}).get(bot, [])
      found = [c for c in checks if c["mafia"] and game["alive"].get(c["pid"])]
      name = lambda q: rows[q]["name"] if q in rows else "somebody"  # noqa: E731
      if found:
        _say(game, day, bot, LINES["found"] % (name(found[-1]["pid"]), words["roles"]["mafia"]))
        for other in bots:
          _doubt(game, other, found[-1]["pid"], 5)
      elif checks and not checks[-1]["mafia"] and game["alive"].get(checks[-1]["pid"]) and rng.random() < 0.5:
        _say(game, day, bot, LINES["clear"] % name(checks[-1]["pid"]))
      elif rng.random() < 0.65:
        target = _top(game, bot, rng)
        _say(game, day, bot, rng.choice(LINES["accuse"]) % name(target))
        _doubt(game, bot, target, 1)
        for other in bots:
          if other not in (bot, target):
            _doubt(game, other, target, 1 if rng.random() < 0.5 else 0)
      else:
        _say(game, day, bot, rng.choice(LINES["idle"]))
      game["spoken"] = spoken + ["%d%s" % (day, bot)]
    if hot.get("open"):
      game["ready"] = sorted(set(game.get("ready") or []) | set(bots))
      living = sum(1 for a in game["alive"].values() if a)
      room["game"] = game
      if len(game["ready"]) * 2 > living and since > 12:
        G._advance(room)
        return
    room["game"] = game

  else:
    for i, bot in enumerate(bots):
      if since >= 3 + 1.5 * i and bot not in (room["game"].get("votes") or {}):
        G.do_vote(room, bot, _top(room["game"], bot, rng))

  if G.json.dumps(room["game"], sort_keys=True) != before:
    G._bump(room)


@G._mutation
def a_say(p, room, me):
  """Practice only: point at a robot, or stand up for one. The robots listen (and may point back)."""
  game, target, day = room["game"], p.get("target"), room["day"] or 1
  if not G.extras(room).get("practice"):
    raise G.ApiError("In a real game you just talk.")
  if room["phase"] != "day" or not game["alive"].get(me["pid"]):
    raise G.ApiError("You can talk during the day, while you are in the game.")
  rows = {q["pid"]: q for q in G._players(room)}
  if target not in rows or target == me["pid"] or not game["alive"].get(target):
    raise G.ApiError("Pick somebody who is still in the game.")
  kind = "trust" if p.get("kind") == "trust" else "accuse"
  _say(game, day, me["pid"], ("I trust %s." if kind == "trust" else "I think it's %s!") % rows[target]["name"])
  for bot in [q for q, r in rows.items() if G.is_bot(r) and q != target]:
    _doubt(game, bot, target, 2 if kind == "accuse" else -2)
  if kind == "accuse":
    _doubt(game, target, me["pid"], 1)
    _say(game, day, target, random.choice(LINES["defend"]))
  room["game"] = game
  G._bump(room)


def coach(phase, role, alive, settings):
  """One sentence of help, for the practice round and for anybody who opens "What do I do now?"."""
  if not alive:
    return "You are out, and that is part of the game. Watch what the others do, place a bet on who goes next, and pick a small twist for tomorrow."
  if phase == "roles":
    return "This is your secret. Read it twice, then keep a straight face."
  if phase == "night":
    return {"mafia": "Tap somebody on a tile. Think ahead: who would be hard to fool tomorrow?",
            "nurse": "Tap somebody to protect. You may pick yourself, but not the same person twice in a row.",
            "ranger": "Tap somebody to check. In the morning only you will see the answer."}.get(role or "", "Nothing to do at night without a job. In a real game your camera and microphone are off now.")
  if phase == "dawn":
    return "Read the news. Who benefits from it? Who is not surprised?"
  if phase == "day":
    if role == "mafia":
      return "You know the answer, so act as if you don't. Point at somebody early, but not too loudly."
    if role == "ranger":
      return "If you found somebody, say so when it helps most. Once you do, everybody knows your job."
    return "Listen for stories that change. Point at somebody, then see who jumps in to defend them."
  if phase == "vote":
    return "Tap one person, or skip. A tie sends nobody away, and you can change your mind until time is up."
  if phase == "verdict":
    return "Remember who voted for whom. That is the best evidence in the whole game."
  return "That's the whole game. Now start a real one: three friends are enough, six to ten are best."


ACTIONS = {"practice": a_practice, "say": a_say}
