"""Mafia Camp: every game rule lives here.

One callable, mc_api(action, payload_json) -> JSON string {"ok": true, "data": ...} or {"ok": false, "error", "code"}.
Nobody signs in: each browser makes a random secret `token` (kept in its local storage) and sends it with every
request, plus the camp `code`. Players also get a public `pid`, which is what other people see.

The video call itself is peer to peer (plain WebRTC in the browser). This server is the go-between: it stores each
player's call id, passes the browsers' offer/answer notes (signal / inbox), and runs the game: roles, phases, timers, votes.
Browsers poll `state` every ~2 seconds; that poll also moves the game on when a phase's time is up.

Each room keeps the whole game in one simpleObject (`game`), so a change is one row write inside a transaction.
"""
import datetime as dt
import json
import random
import string

import anvil.http
import anvil.secrets
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import stories

MAX_PLAYERS = 10
MIN_PLAYERS = 3
CODE_LETTERS = "BCDFGHJKLMNPQRSTVWXZ"  # no vowels: a code never spells a word (or a page address)
CODE_LEN = 6           # 64 million codes; camps from before 2026-12-26 have 4 letters and still work
MISSES, MISS_WINDOW = 12, 600   # wrong codes or links one browser session may try in ten minutes
AWAY_AFTER = 20        # seconds without a poll: shown as "away"
DROP_AFTER = 45        # seconds without a poll in the lobby: removed from the camp
EVENING_DAYS = 4       # ... and a round never lasts longer than this many days
AWARDS_S = 75          # an automatic evening: time for the awards before the next round
WELCOME_S = 180        # ... and for saying hello before the first
ROOM_MAX_AGE_H = 24    # rooms untouched this long are cleaned up
FIXED = {"roles": 12, "dawn": 9, "verdict": 9, "warmup": 40}
DEFAULT_SETTINGS = {"day_seconds": 120, "night_seconds": 40, "vote_seconds": 35, "reveal_roles": True, "prankster": False,
                    "hot_seat": True, "theme": "camp", "safe": False, "twists": True}
BOOL_SETTINGS = ("reveal_roles", "prankster", "hot_seat", "safe", "twists")
PAID_THEMES = ("cabin", "train")   # part of the one-time Night pack, once payments are on (nights.py)
# What the ones who are out can choose for the next day (they vote; it never touches who has which role)
TWISTS = ("quick", "long", "secret", "kind")
ALLOWED = {"day_seconds": (60, 90, 120, 180, 240, 300), "night_seconds": (25, 40, 60), "vote_seconds": (25, 35, 50)}
ROLES = ("mafia", "nurse", "ranger", "prankster", "camper")

# The hot seat: at the start of each day every living camper gets a short turn in the spotlight (2026-11-20).
HOT_TURN_MIN, HOT_TURN_MAX, HOT_SHARE = 8, 20, 0.6   # seconds per turn; the round takes at most 60% of the day
HOT_PROMPTS = [
  "Who do you suspect, and why?",
  "Who has been too quiet? Say a name.",
  "Defend yourself: why should nobody vote for you?",
  "Whose story doesn't add up?",
  "Who would you trust with your marshmallows?",
  "If you had to vote right now, who would it be?",
  "What did last night's news tell you?",
  "Who changed their mind too fast yesterday?",
]


class ApiError(Exception):
  def __init__(self, message, code="error"):
    super().__init__(message)
    self.code = code


def _now():
  return dt.datetime.now(dt.timezone.utc)


def _aware(t):
  if t is None:
    return None
  return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def _clean_name(name):
  name = " ".join(str(name or "").split())[:16]
  if not name:
    raise ApiError("Pick a camp name first.", "name")
  return name


def _clean_title(name):
  name = " ".join(str(name or "").split())[:40]
  if not name:
    raise ApiError("Give it a name first.", "name")
  return name


def _check_token(token):
  token = str(token or "")
  if not (16 <= len(token) <= 64) or not all(c.isalnum() or c in "-_" for c in token):
    raise ApiError("This browser couldn't make a player key. Reload the page and try again.", "token")
  return token


def missed(check=False):
  """Counts wrong codes and links per browser session, so nobody can sit there trying them out."""
  try:
    m = anvil.server.session.get("mc_miss") or [0, 0]
    now = _now().timestamp()
    if now - m[1] > MISS_WINDOW:
      m = [0, now]
    if check:
      if m[0] >= MISSES:
        raise ApiError("That's a lot of wrong codes. Please wait ten minutes and ask your host for the link.", "slow")
      return
    anvil.server.session["mc_miss"] = [m[0] + 1, m[1]]  # type: ignore
  except AttributeError:   # no session (a script outside a browser)
    return


def _room(code):
  code = str(code or "").strip().upper()
  room = app_tables.rooms.get(code=code) if len(code) in (4, CODE_LEN) else None
  if room is None:
    raise ApiError("There's no camp with the code %s. Check the code with your host." % (code or "…"), "no_room")
  return room


def _players(room):
  return [p for p in app_tables.players.search(room=room) if not p["left"]]


def _me(room, token):
  me = app_tables.players.get(room=room, token=token)
  if me is None or me["left"]:
    raise ApiError("You're not in this camp any more.", "not_in_room")
  return me


def _seconds_since(t, now):
  t = _aware(t)
  return 1e9 if t is None else (now - t).total_seconds()


def is_bot(p):
  return (p["token"] or "").startswith("bot:")   # _check_token never lets a browser use a ":"


def extras(room):
  """What the room remembers from round to round and the browser doesn't get to see as it is: the automatic evening,
  the team or event it belongs to, who sits out, who plays by phone or is the room's screen. (Kept inside `settings`,
  so rooms from before and a database without new tables keep working.)"""
  return dict((room["settings"] or {}).get("_x") or {})


def set_extras(room, **kw):
  x = extras(room)
  x.update(kw)
  s = dict(room["settings"] or DEFAULT_SETTINGS)
  s["_x"] = x
  room["settings"] = s


def kind_of(x, pid):
  """"call" (camera and microphone), "phone" (sits in the room, plays silently) or "screen" (the room's laptop)."""
  return (x.get("kinds") or {}).get(pid, "call")


def _away(p, now):
  if is_bot(p):
    return False
  return _seconds_since(p["last_seen"], now) > AWAY_AFTER


def _new_game():
  return {"roles": {}, "alive": {}, "mafia_total": 0, "night": {}, "nurse_last": None, "checks": {},
          "votes": {}, "ready": [], "events": [], "result": None, "winner": None, "spectators": []}


def _bump(room, **cols):
  cols["version"] = (room["version"] or 0) + 1
  cols["touched"] = _now()
  room.update(**cols)


def _set_phase(room, phase, seconds=None):
  now = _now()
  _bump(room, phase=phase, phase_started=now, phase_ends=(now + dt.timedelta(seconds=seconds)) if seconds else None)


def _phase_seconds(room, phase):
  s = room["settings"] or DEFAULT_SETTINGS
  if phase in FIXED:
    return FIXED[phase]
  return {"night": s.get("night_seconds", 40), "day": s.get("day_seconds", 120), "vote": s.get("vote_seconds", 35)}[phase]


def _event(game, day, kind, text, **extra):
  e = {"day": day, "kind": kind, "text": text}
  e.update(extra)
  game["events"] = (game.get("events") or [])[-59:] + [e]


# ------------------------------------------------------------------------------------------------ roles + rules

def deal_roles(pids, prankster=False, rng=random):
  """pids -> {pid: role}. 3-5 players: 1 Mafia, 6-9: 2, 10: 3. Nurse from 4, Ranger from 5, Prankster (if on) from 7."""
  n = len(pids)
  mafia = 1 if n <= 5 else (2 if n <= 9 else 3)
  deck = ["mafia"] * mafia
  if n >= 4:
    deck.append("nurse")
  if n >= 5:
    deck.append("ranger")
  if prankster and n >= 7:
    deck.append("prankster")
  deck += ["camper"] * (n - len(deck))
  rng.shuffle(deck)
  order = list(pids)
  rng.shuffle(order)
  return dict(zip(order, deck))


def winner(game):
  """'town', 'mafia' or None, from who is still alive."""
  alive = [pid for pid, a in game["alive"].items() if a]
  mafia = sum(1 for pid in alive if game["roles"].get(pid) == "mafia")
  if mafia == 0:
    return "town"
  if mafia >= len(alive) - mafia:
    return "mafia"
  return None


def mafia_target(game, rng=random):
  """The living Mafia's choice: the most-picked target (a tie is settled at random)."""
  picks = [t for pid, t in (game["night"].get("mafia") or {}).items()
           if game["alive"].get(pid) and game["roles"].get(pid) == "mafia" and t and game["alive"].get(t)]
  if not picks:
    return None
  counts = {}
  for t in picks:
    counts[t] = counts.get(t, 0) + 1
  top = max(counts.values())
  return rng.choice(sorted(t for t, c in counts.items() if c == top))


def vote_result(game):
  """(pid or None, tally). Out only with the most votes, no tie, and more votes than 'skip'."""
  tally = {}
  for voter, target in (game.get("votes") or {}).items():
    if game["alive"].get(voter) and (target == "skip" or game["alive"].get(target)):
      tally[target] = tally.get(target, 0) + 1
  skip = tally.get("skip", 0)
  people = {t: c for t, c in tally.items() if t != "skip"}
  if not people:
    return None, tally
  top = max(people.values())
  leaders = [t for t, c in people.items() if c == top]
  if len(leaders) > 1 or top <= skip:
    return None, tally
  return leaders[0], tally


def hot_seat(order, day, day_seconds, elapsed, cuts=None, more=None, ring=None):
  """Whose turn it is in the hot seat. order = living campers in seat order (ring = the order fixed this morning).
  cuts = {pid: seconds} for turns that ended early (passed), more = {pid: extra seconds}. Returns {"pid", "left", "turn",
  "n", "of", "prompt", "next"} during the round, {"open": True} after it, or None when nobody can sit in it."""
  n = len(order)
  if n < 2:
    return None
  turn = max(HOT_TURN_MIN, min(HOT_TURN_MAX, int(day_seconds * HOT_SHARE / n)))
  start = (max(1, day) - 1) % n
  if ring:
    ring = [pid for pid in ring if pid in order]
  else:
    ring = order[start:] + order[:start]
  cuts, more, at = cuts or {}, more or {}, max(0.0, elapsed)
  for i, pid in enumerate(ring):
    length = cuts.get(pid, turn + more.get(pid, 0))
    if at < length:
      return {"pid": pid, "left": round(length - at, 1), "turn": turn, "n": i + 1, "of": len(ring), "used": round(at, 1),
              "next": ring[i + 1] if i + 1 < len(ring) else None, "more": pid not in more,
              "prompt": HOT_PROMPTS[(day * 3 + i) % len(HOT_PROMPTS)]}
    at -= length
  return {"open": True}


def superlatives(game, st: dict = stories.CAMP):
  """Up to 4 end-of-game awards, only from what happened: [{"icon", "title", "pid", "why"}]."""
  roles = game.get("roles") or {}
  alive = game.get("alive") or {}
  log = game.get("vote_log") or []
  got, at_mafia, with_crowd = {}, {}, {}
  for day in log:
    votes = day.get("votes") or {}
    out = day.get("out")
    for voter, t in votes.items():
      if t and t != "skip":
        got[t] = got.get(t, 0) + 1
        if roles.get(t) == "mafia" and roles.get(voter) != "mafia":
          at_mafia[voter] = at_mafia.get(voter, 0) + 1
        if out and t == out:
          with_crowd[voter] = with_crowd.get(voter, 0) + 1
  awards = []
  mafia = sorted((pid for pid, r in roles.items() if r == "mafia"), key=lambda pid: (got.get(pid, 0), not alive.get(pid), pid))
  if mafia and log:
    best = mafia[0]
    n = got.get(best, 0)
    if n == 0:
      awards.append({"icon": "🎭", "title": "Smoothest liar", "pid": best, "why": st["award_liar0"]})
    elif alive.get(best):
      awards.append({"icon": "🎭", "title": "Smoothest liar", "pid": best, "why": st["award_liar"]})
  if at_mafia:
    best = sorted(at_mafia, key=lambda pid: (-at_mafia[pid], pid))[0]
    k = at_mafia[best]
    awards.append({"icon": "🔍", "title": "Sharpest eye", "pid": best,
                   "why": st["award_eye"] % ("once" if k == 1 else "%d times" % k)})
  saves = game.get("saves") or {}
  for pid, k in sorted(saves.items()):
    if k:
      awards.append({"icon": "🩹", "title": "Hero of the night", "pid": pid,
                     "why": st["award_hero"] % ("a " + st["person"] if k == 1 else "%d %s" % (k, st["people"]))})
      break
  found = [pid for pid, cs in (game.get("checks") or {}).items() if any(c.get("mafia") for c in cs)]
  if found:
    awards.append({"icon": "🔦", "title": "Bloodhound", "pid": sorted(found)[0], "why": st["award_hound"]})
  innocent = [pid for pid in got if roles.get(pid) not in ("mafia", None) and got[pid] >= 2]
  if innocent:
    best = sorted(innocent, key=lambda pid: (-got[pid], pid))[0]
    awards.append({"icon": "😇", "title": "Most suspected (and innocent)", "pid": best, "why": "%d votes, all wrong." % got[best]})
  crowd = [pid for pid, k in with_crowd.items() if k >= 2]
  if crowd:
    best = sorted(crowd, key=lambda pid: (-with_crowd[pid], pid))[0]
    awards.append({"icon": "🐑", "title": "Followed the crowd", "pid": best,
                   "why": "Voted with the winning side %d times." % with_crowd[best]})
  return awards[:4]


def _present(room, now=None):
  """pids of campers who polled recently (not away)."""
  now = now or _now()
  return {p["pid"] for p in _players(room) if not _away(p, now)}


def _night_done(game, present=None):
  """Everyone with a night job has done it (and the Mafia agree). Away players (not in `present`) don't hold it up."""
  alive = [pid for pid, a in game["alive"].items() if a and (present is None or pid in present)]
  roles = game["roles"]
  night = game["night"]
  mafia = [pid for pid in alive if roles.get(pid) == "mafia"]
  picks = night.get("mafia") or {}
  if any(not picks.get(pid) for pid in mafia) or len(set(picks.get(pid) for pid in mafia)) > 1:
    return False
  if any(roles.get(pid) == "nurse" for pid in alive) and not night.get("nurse"):
    return False
  if any(roles.get(pid) == "ranger" for pid in alive) and not night.get("ranger"):
    return False
  return True


def _hurry(room, seconds=3):
  """Cut the phase short (everyone has acted): a few seconds left, so nobody learns exactly who was last."""
  ends = _now() + dt.timedelta(seconds=seconds)
  if room["phase_ends"] is None or _aware(room["phase_ends"]) > ends:
    room["phase_ends"] = ends


def _names(room):
  return {p["pid"]: p["name"] for p in app_tables.players.search(room=room)}


def best_moment(game):
  """The accusation worth remembering, from the votes alone: {"day", "by", "at", "right"} or None."""
  roles = game.get("roles") or {}
  log = game.get("vote_log") or []
  for right in (True, False):
    for d in log:
      out, votes = d.get("out"), d.get("votes") or {}
      if out and (roles.get(out) == "mafia") == right:
        by = sorted(v for v, t in votes.items() if t == out and (roles.get(v) == "mafia") != right)
        if by:
          return {"day": d.get("day"), "by": by[0], "at": out, "right": right}
  return None


def pick_twist(game, rng=random):
  """The twist most of the ones who are out asked for (a tie is settled at random), or None."""
  votes = [t for pid, t in (game.get("twist_votes") or {}).items() if t in TWISTS and not game["alive"].get(pid)]
  if not votes:
    return None
  top = max(votes.count(t) for t in votes)
  return rng.choice(sorted({t for t in votes if votes.count(t) == top}))


def candidates(room, now=None):
  """Who gets a role in the next round: here, not sitting out, and not the room's shared screen."""
  now = now or _now()
  x = extras(room)
  sit = x.get("sit") or []
  return [p for p in _players(room) if not _away(p, now) and p["pid"] not in sit and kind_of(x, p["pid"]) != "screen"]


def deal(room, rng=random, want=None):
  """A new round: fresh roles for everybody who plays. want = {pid: role} only in the practice round."""
  playing = candidates(room)
  if len(playing) < MIN_PLAYERS:
    raise ApiError("You need at least %d people to start (6 to 10 is best)." % MIN_PLAYERS, "too_few")
  settings = room["settings"] or DEFAULT_SETTINGS
  st = stories.of(settings)
  game = _new_game()
  roles = deal_roles([p["pid"] for p in playing], settings.get("prankster", False), rng)
  for pid, role in (want or {}).items():
    other = next((q for q, r in roles.items() if r == role), None)
    if other and pid in roles:
      roles[pid], roles[other] = roles[other], roles[pid]
  game["roles"] = roles
  game["alive"] = {pid: True for pid in roles}
  game["mafia_total"] = m = sum(1 for r in roles.values() if r == "mafia")
  game["spectators"] = [p["pid"] for p in _players(room) if p["pid"] not in roles]
  _event(game, 0, "start", st["start"] % len(playing) if m == 1 else st["start_many"] % (len(playing), m))
  room["game"] = game
  room["day"] = 0
  _set_phase(room, "roles", FIXED["roles"])


def _advance(room, rng=random):
  """Move to the next phase. Called inside a transaction."""
  game = room["game"] or _new_game()
  phase = room["phase"]
  day = room["day"] or 0
  names = _names(room)
  settings = room["settings"] or DEFAULT_SETTINGS
  reveal = settings.get("reveal_roles", True)
  st = stories.of(settings)
  evening = extras(room).get("evening")

  def finish(kind, text=None):
    game["winner"] = kind
    try:
      game["awards"] = superlatives(game, st)
    except Exception as e:  # an award must never stop the game from ending
      print("[awards]", repr(e)[:200])
      game["awards"] = []
    game["win_text"] = text = text or st["wins"][kind]
    _event(game, day, "over", text)
    seconds = None
    if evening:
      evening["done"] = (evening.get("done") or 0) + 1
      set_extras(room, evening=evening)
      if evening["done"] < evening.get("rounds", 1):
        seconds = AWARDS_S
    room["game"] = game
    _set_phase(room, "over", seconds)
    nights.game_over(room, game, names)

  if phase == "lobby":   # only an automatic evening has a clock here
    if len(candidates(room)) < MIN_PLAYERS:
      set_extras(room, evening=dict(evening or {}, waiting=True))
      _set_phase(room, "lobby", 60)
      return
    set_extras(room, evening=dict(evening or {}, waiting=False))
    if (evening or {}).get("done"):   # somebody was missing between two rounds: no second practice vote
      return deal(room, rng)
    room["game"] = _new_game()
    _set_phase(room, "warmup", FIXED["warmup"])
    return

  if phase == "warmup":
    votes = list((game.get("warm") or {}).values())
    if len(candidates(room)) < MIN_PLAYERS:
      _set_phase(room, "lobby", 60)
      return
    deal(room, rng)
    if votes:
      best = sorted(set(votes), key=lambda x: (-votes.count(x), x))[0]
      game = room["game"]
      _event(game, 0, "warmup", "Practice vote: %s packs the best snacks." % names.get(best, "Someone"))
      room["game"] = game
    return

  if phase == "over":   # an automatic evening goes on by itself
    if len(candidates(room)) < MIN_PLAYERS:
      room["game"] = _new_game()
      set_extras(room, evening=dict(evening or {}, waiting=True))
      _set_phase(room, "lobby", 60)
      return
    return deal(room, rng)

  if phase == "roles":
    room["day"] = 1
    game["night"] = {}
    room["game"] = game
    _set_phase(room, "night", _phase_seconds(room, "night"))
    return

  if phase == "night":
    victim = mafia_target(game, rng)
    saved = victim is not None and game["night"].get("nurse") == victim
    ranger_t = game["night"].get("ranger")
    for pid, role in game["roles"].items():
      if role == "ranger" and game["alive"].get(pid) and ranger_t:
        game["checks"].setdefault(pid, []).append({"day": day, "pid": ranger_t, "mafia": game["roles"].get(ranger_t) == "mafia"})
    game["nurse_last"] = game["night"].get("nurse")
    if victim and not saved:
      game["alive"][victim] = False
      line = rng.choice(st["outs"])
      role = game["roles"].get(victim)
      text = "%s %s." % (names.get(victim, "Someone"), line) + (" They were %s." % st["roles"].get(role, "a mystery") if reveal else "")
      game["result"] = {"kind": "dawn", "pid": victim, "role": role if reveal else None, "text": text}
    elif saved:
      game["result"] = {"kind": "dawn", "pid": None, "saved": True, "text": rng.choice(st["saves"])}
      for pid, role in game["roles"].items():
        if role == "nurse":
          saves = game.get("saves") or {}
          saves[pid] = saves.get(pid, 0) + 1
          game["saves"] = saves
    else:
      game["result"] = {"kind": "dawn", "pid": None, "text": rng.choice(st["quiet"])}
    _event(game, day, "dawn", game["result"]["text"])
    game["night"] = {}
    room["game"] = game
    _set_phase(room, "dawn", FIXED["dawn"])
    return

  if phase == "dawn":
    w = winner(game)
    if w:
      return finish(w)
    game["ready"] = []
    game["hands"] = []
    game["twist"] = pick_twist(game, rng)
    game["twist_votes"] = {}
    order = [p["pid"] for p in sorted(_players(room), key=lambda r: r["seat"] or 0)
             if game["alive"].get(p["pid"]) and not _away(p, _now())]
    start = (max(1, day) - 1) % max(1, len(order))
    game["hot"] = {"ring": order[start:] + order[:start], "cuts": {}, "more": {}}
    room["game"] = game
    seconds = _phase_seconds(room, "day")
    if game["twist"] == "quick":
      seconds = int(seconds * 0.7)
    elif game["twist"] == "long":
      seconds += 30
    _set_phase(room, "day", seconds)
    return

  if phase == "day":
    game["votes"] = {}
    room["game"] = game
    _set_phase(room, "vote", _phase_seconds(room, "vote"))
    return

  if phase == "vote":
    out, tally = vote_result(game)
    game["vote_log"] = (game.get("vote_log") or [])[-19:] + [{"day": day, "votes": dict(game.get("votes") or {}), "out": out}]
    bets = game.get("bets") or {}
    oracle = game.get("oracle") or {}
    right = 0
    for ghost, guess in bets.items():
      o = oracle.get(ghost) or {"right": 0, "tries": 0}
      o["tries"] += 1
      if guess == (out or "skip"):
        o["right"] += 1
        right += 1
      oracle[ghost] = o
    game["oracle"] = oracle
    game["bets"] = {}
    if out:
      game["alive"][out] = False
      role = game["roles"].get(out)
      text = "%s: %s %s." % (st["spoken"], names.get(out, "Someone"), rng.choice(st["exiles"]))
      if reveal or role == "prankster":
        text += " They were %s." % st["roles"].get(role, "a mystery")
      game["result"] = {"kind": "verdict", "pid": out, "role": role if (reveal or role == "prankster") else None,
                        "text": text, "tally": tally}
    else:
      why = "It's a tie" if tally and any(t != "skip" for t in tally) else st["undecided"]
      game["result"] = {"kind": "verdict", "pid": None, "text": "%s, so nobody is sent home today." % why, "tally": tally}
    if bets:
      game["result"]["seers"] = right
      game["result"]["bettors"] = len(bets)
    _event(game, day, "verdict", game["result"]["text"])
    room["game"] = game
    _set_phase(room, "verdict", FIXED["verdict"])
    return

  if phase == "verdict":
    out = (game.get("result") or {}).get("pid")
    if out and game["roles"].get(out) == "prankster":
      return finish("prankster")
    w = winner(game)
    if w:
      return finish(w)
    if evening and day >= EVENING_DAYS:   # the timetable has to hold, also when nobody dares to vote
      return finish("mafia", st["lasted"])
    room["day"] = day + 1
    game["night"] = {}
    game["votes"] = {}
    room["game"] = game
    _set_phase(room, "night", _phase_seconds(room, "night"))
    return


@tables.in_transaction
def _tick(code):
  room = app_tables.rooms.get(code=code)
  if room is None:
    return
  ends = _aware(room["phase_ends"])
  if ends is not None and _now() >= ends:
    _advance(room)


# ------------------------------------------------------------------------------------------------ the view

def _view(room, me):
  """Everything this player may see. Roles only when the rules allow it."""
  now = _now()
  game = room["game"] or _new_game()
  phase = room["phase"]
  in_game = phase not in ("lobby", "warmup")
  settings = room["settings"] or DEFAULT_SETTINGS
  x = extras(room)
  screen = kind_of(x, me["pid"]) == "screen"   # the room's laptop shows what everybody may see, never a role
  roles = game.get("roles") or {}
  alive = game.get("alive") or {}
  my_pid = me["pid"]
  my_role = roles.get(my_pid) if in_game else None
  i_am_ghost = in_game and phase != "over" and not alive.get(my_pid) and not screen
  reveal = settings.get("reveal_roles", True)
  hidden_vote = phase == "vote" and game.get("twist") == "secret"
  players = []
  for p in sorted(_players(room), key=lambda r: r["seat"] or 0):
    pid = p["pid"]
    role = None
    if in_game and pid in roles:
      if phase == "over" or pid == my_pid or i_am_ghost:
        role = roles[pid]
      elif my_role == "mafia" and roles[pid] == "mafia":
        role = "mafia"
      elif not alive.get(pid) and (reveal or roles[pid] == "prankster"):
        role = roles[pid]
    players.append({
      "pid": pid, "name": p["name"], "seat": p["seat"], "peer_id": p["peer_id"] or "", "away": _away(p, now),
      "mic": "m" in (p["media"] or ""), "cam": "c" in (p["media"] or ""),
      "host": room["host"] == pid, "playing": in_game and pid in roles,
      "alive": bool(alive.get(pid)) if in_game and pid in roles else (not in_game),
      "role": role,
      "ready": pid in (game.get("ready") or []) if phase == "day" else False,
      "vote": (game.get("votes") or {}).get(pid) if phase in ("vote", "verdict") and (not hidden_vote or pid == my_pid) else None,
      "voted": pid in (game.get("votes") or {}) if phase == "vote" else pid in (game.get("warm") or {}),
      "kind": kind_of(x, pid), "bot": is_bot(p), "sit": pid in (x.get("sit") or []),
    })
    if kind_of(x, pid) == "screen":   # it stands for the whole room: on air by day, dark at night, never a ghost
      players[-1]["alive"] = True
  ends = _aware(room["phase_ends"])
  my = {"role": my_role, "alive": bool(alive.get(my_pid)) if in_game else True, "ghost": i_am_ghost,
        "spectator": in_game and my_pid not in roles and not screen, "kind": kind_of(x, my_pid), "sit": my_pid in (x.get("sit") or [])}
  if screen:
    my["alive"] = True
  night = game.get("night") or {}
  if phase == "night" and my_role and alive.get(my_pid):
    if my_role == "mafia":
      my["picks"] = {pid: t for pid, t in (night.get("mafia") or {}).items()}
      my["pick"] = (night.get("mafia") or {}).get(my_pid)
    elif my_role in ("nurse", "ranger"):
      my["pick"] = night.get(my_role)
  if my_role == "nurse":
    my["nurse_last"] = game.get("nurse_last")
  if my_role == "ranger":
    my["checks"] = (game.get("checks") or {}).get(my_pid, [])
  if my_role == "mafia" or i_am_ghost:
    my["team"] = [pid for pid, r in roles.items() if r == "mafia"]
  if phase == "day":
    my["ready"] = my_pid in (game.get("ready") or [])
  if phase == "vote":
    my["vote"] = (game.get("votes") or {}).get(my_pid)
  if i_am_ghost and my_pid in roles and phase in ("day", "vote", "verdict"):
    my["bet"] = (game.get("bets") or {}).get(my_pid)
  if i_am_ghost and settings.get("twists", True):
    my["twist"] = (game.get("twist_votes") or {}).get(my_pid)
    my["twists"] = {t: sum(1 for v in (game.get("twist_votes") or {}).values() if v == t) for t in TWISTS}
  if phase == "warmup":
    my["warm"] = (game.get("warm") or {}).get(my_pid)
  hot = None
  if phase == "day" and settings.get("hot_seat", True):
    order = [q["pid"] for q in players if q["playing"] and q["alive"] and not q["away"]]
    seat = game.get("hot") or {}
    started = _aware(room["phase_started"])
    hot = hot_seat(order, room["day"] or 1, settings.get("day_seconds", 120),
                   (now - started).total_seconds() if started else 0.0, seat.get("cuts"), seat.get("more"), seat.get("ring"))
  extra = {"variant": stories.variant(settings), "practice": bool(x.get("practice")), "team": bool(x.get("team"))}
  if phase in ("day", "vote"):
    extra["twist"] = game.get("twist")
    extra["hands"] = [pid for pid in (game.get("hands") or []) if alive.get(pid)]
  if x.get("practice"):
    extra["chat"] = (game.get("chat") or [])[-8:]
    extra["coach"] = bots.coach(phase, my_role, my["alive"], settings)
  evening = x.get("evening")
  if evening:
    done, rounds = evening.get("done") or 0, evening.get("rounds") or 1
    extra["evening"] = {"rounds": rounds, "round": min(rounds, done if phase == "over" else done + 1), "waiting": bool(evening.get("waiting")),
                        "camp": evening.get("camp_name") or "", "event": bool(evening.get("event")), "last": done >= rounds and phase == "over"}
  extra["narr"] = _narration(room, game, phase, settings, extra.get("evening"), hot, players)
  if phase == "over":
    ok = game.get("reel_ok") or {}
    asked = [q["pid"] for q in players if q["playing"] and not q["away"] and not q["bot"]]
    extra["reel"] = {"asked": len(asked), "yes": sum(1 for pid in asked if ok.get(pid)), "no": any(v is False for v in ok.values()),
                     "mine": ok.get(my_pid), "ready": bool(asked) and all(ok.get(pid) for pid in asked) and not any(v is False for v in ok.values())}
    extra["awards"] = game.get("awards") or []
    extra["oracle"] = [{"pid": pid, "right": o.get("right", 0), "tries": o.get("tries", 0)}
                       for pid, o in sorted((game.get("oracle") or {}).items(), key=lambda kv: -kv[1].get("right", 0))]
  counts = {"mafia_total": game.get("mafia_total") or 0}
  if in_game:
    counts["alive"] = sum(1 for a in alive.values() if a)
  return {
    "code": room["code"], "phase": phase, "day": room["day"] or 0, "version": room["version"] or 0,
    "remaining": max(0.0, (ends - now).total_seconds()) if ends else None,
    "settings": {k: v for k, v in dict(DEFAULT_SETTINGS, **settings).items() if k != "_x"}, "host": room["host"], "me": my_pid, "my": my,
    "players": players, "result": game.get("result") if phase in ("dawn", "day", "vote", "verdict", "over") else None,
    "events": (game.get("events") or [])[-30:], "winner": game.get("winner"), "counts": counts,
    "min_players": MIN_PLAYERS, "max_players": MAX_PLAYERS, "hot": hot, **extra,
  }


def _narration(room, game, phase, settings, evening, hot, players):
  """What the narrator says now: {"id", "text"}. Only things everybody may know."""
  st = stories.of(settings)
  result = game.get("result") or {}
  started = _aware(room["phase_started"])
  key = "%s|%s|%d" % (phase, room["day"] or 0, int(started.timestamp()) if started else 0)
  if hot and hot.get("pid"):
    name = next((p["name"] for p in players if p["pid"] == hot["pid"]), "Next")
    kind = "Start with something nice. " if game.get("twist") == "kind" else ""
    return {"id": key + "|" + str(hot["n"]), "text": "%s, it's your turn if you like. %s%s" % (name, kind, hot["prompt"]), "say": "%s, your turn." % name}
  if hot and hot.get("open"):
    return {"id": key + "|open", "text": "Everyone had a turn. Now it's open talk."}
  text = stories.narrate(st, phase, {
    "day": room["day"], "evening": bool(evening), "waiting": (evening or {}).get("waiting"), "round": (evening or {}).get("round"),
    "more": bool(evening) and not evening.get("last"), "news": result.get("text"),
    "win": game.get("win_text")})
  return {"id": key, "text": text} if text else None


# ------------------------------------------------------------------------------------------------ actions

_rng = random.SystemRandom()   # codes and links must not be predictable


def new_key(n):
  """A long random name for links and robots."""
  return "".join(_rng.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(n))


def _new_code():
  for _ in range(50):
    code = "".join(_rng.choice(CODE_LETTERS) for _ in range(CODE_LEN))
    if app_tables.rooms.get(code=code) is None:
      return code
  raise ApiError("Couldn't find a free camp code. Please try again.")


def _cleanup():
  cutoff = _now() - dt.timedelta(hours=ROOM_MAX_AGE_H)
  for room in app_tables.rooms.search():
    t = _aware(room["touched"])
    if t is None or t < cutoff:
      for p in app_tables.players.search(room=room):
        p.delete()
      for n in app_tables.signals.search(room=room):
        n.delete()
      room.delete()
  nights.cleanup()


def _new_pid(room):
  taken = {p["pid"] for p in app_tables.players.search(room=room)}
  while True:
    pid = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(6))
    if pid not in taken:
      return pid


def _unique_name(room, name, skip_pid=None):
  taken = {p["name"].lower() for p in _players(room) if p["pid"] != skip_pid}
  base, n = name, 2
  while name.lower() in taken:
    name = "%s %d" % (base[:13], n)
    n += 1
  return name


def _free_seat(room):
  used = {p["seat"] for p in _players(room)}
  return next(i for i in range(1, 100) if i not in used)


def _add_player(room, token, name, now):
  old = app_tables.players.get(room=room, token=token)
  if old is not None:
    old.delete()
  return app_tables.players.add_row(room=room, token=token, pid=_new_pid(room), name=_unique_name(room, name),
                                    seat=_free_seat(room), peer_id="", media="mc", joined=now, last_seen=now, left=False)


def _drop_stale_lobby(room, now):
  if room["phase"] != "lobby":
    return False
  gone = [p for p in _players(room) if _seconds_since(p["last_seen"], now) > DROP_AFTER]
  for p in gone:
    p.delete()
  return bool(gone)


def _fix_host(room, now):
  """If the host has gone away, the longest-present camper takes over."""
  present = [p for p in _players(room) if not _away(p, now)]
  hosts = [p for p in _players(room) if p["pid"] == room["host"]]
  if hosts and not _away(hosts[0], now):
    return
  if present:
    room["host"] = sorted(present, key=lambda p: (_aware(p["joined"]), p["seat"]))[0]["pid"]


def a_create(p):
  _cleanup()  # old camps go when a new one starts (the privacy policy promises ~24 h)
  return _create(p)


@tables.in_transaction
def _create(p):
  room, me = open_room(p)
  nights.attach(room, p)
  return _view(room, me)


def open_room(p, settings=None):
  """A new camp with its first person in it. Called inside a transaction."""
  token = _check_token(p.get("token"))
  name = _clean_name(p.get("name"))
  now = _now()
  room = app_tables.rooms.add_row(code=_new_code(), created=now, touched=now, phase="lobby", phase_started=now,
                                  phase_ends=None, day=0, version=1, settings=dict(DEFAULT_SETTINGS, **(settings or {})),
                                  game=_new_game(), host="")
  me = _add_player(room, token, name, now)
  set_kind(room, me["pid"], p.get("kind"))
  room["host"] = me["pid"]
  return room, me


def set_kind(room, pid, kind):
  kinds = dict(extras(room).get("kinds") or {})
  if kind in ("phone", "screen"):
    kinds[pid] = kind
  elif pid in kinds:
    kinds.pop(pid)
  else:
    return
  set_extras(room, kinds=kinds)


def _full(room, kind):
  """10 people play; the call itself also carries at most 10 cameras (every browser sends to every other one)."""
  x = extras(room)
  kinds = [kind_of(x, p["pid"]) for p in _players(room)]
  if kind != "screen" and sum(1 for k in kinds if k != "screen") >= MAX_PLAYERS:
    return True
  return kind != "phone" and sum(1 for k in kinds if k != "phone") >= MAX_PLAYERS


def a_join(p):
  missed(check=True)
  return _join(p)


@tables.in_transaction
def _join(p):
  room = _room(p.get("code"))
  return _view(room, enter_room(room, p))


def enter_room(room, p):
  """Sit down in a camp (or come back to your seat). Called inside a transaction."""
  token = _check_token(p.get("token"))
  name = _clean_name(p.get("name"))
  if extras(room).get("practice"):
    raise ApiError("That is somebody's practice round. Ask them for the code of the real one.", "no_room")
  now = _now()
  _drop_stale_lobby(room, now)
  me = app_tables.players.get(room=room, token=token)
  if me is not None and not me["left"]:
    me.update(name=_unique_name(room, name, me["pid"]), last_seen=now)  # coming back (reload): same seat, same role
    if me["pid"] not in ((room["game"] or {}).get("roles") or {}):   # a player keeps their kind until the round is over
      set_kind(room, me["pid"], p.get("kind"))
  else:
    if _full(room, p.get("kind")):
      raise ApiError("This camp is full (%d people). Ask the host to start a second camp." % MAX_PLAYERS, "full")
    me = _add_player(room, token, name, now)
    set_kind(room, me["pid"], p.get("kind"))
    if room["phase"] not in ("lobby", "warmup"):
      game = room["game"]
      game["spectators"] = (game.get("spectators") or []) + [me["pid"]]
      room["game"] = game
  _fix_host(room, now)
  _bump(room)
  return me


def a_state(p):
  """The poll: heartbeat + call id, moves the game on when its time is up, returns the view + handshake notes."""
  v = _state(p)
  try:
    v["signals"] = _inbox(p)
  except AttributeError:  # the signals table isn't there yet (schema not accepted): the game still runs
    v["signals"] = []
  return v


def _state(p):
  token = _check_token(p.get("token"))
  room = _room(p.get("code"))
  me = _me(room, token)
  now = _now()
  peer_id = str(p.get("peer_id") or "")[:80]
  media = "".join(c for c in "mc" if c in str(p.get("media", "mc")))  # m = mic on, c = camera on
  if peer_id != (me["peer_id"] or "") or media != (me["media"] or "") or _seconds_since(me["last_seen"], now) > 5:
    me.update(peer_id=peer_id, media=media, last_seen=now)
  ends = _aware(room["phase_ends"])
  code = room["code"]
  if extras(room).get("practice") and (ends is None or now < ends):
    bots.play(code)
    room = app_tables.rooms.get(code=code)
    return _view(room, me)
  if ends is not None and now >= ends:
    _tick(code)
  elif room["phase"] == "lobby" and random.random() < 0.15:
    _housekeep(code)
  elif random.random() < 0.1:
    _host_check(code)
  else:
    return _view(room, me)
  room = app_tables.rooms.get(code=code)  # re-read after the transaction changed it
  return _view(room, me)


@tables.in_transaction
def _housekeep(code):
  room = app_tables.rooms.get(code=code)
  if room is not None:
    old = _now() - dt.timedelta(seconds=SIGNAL_MAX_AGE_S)
    for n in app_tables.signals.search(room=room):
      if _aware(n["created"]) is None or _aware(n["created"]) < old:
        n.delete()
  if room is not None and _drop_stale_lobby(room, _now()):
    _fix_host(room, _now())
    _bump(room)


@tables.in_transaction
def _host_check(code):
  room = app_tables.rooms.get(code=code)
  if room is not None:
    before = room["host"]
    _fix_host(room, _now())
    if room["host"] != before:
      _bump(room)


def _mutation(f):
  """Host/player actions: look up room + me, run inside a transaction, return the fresh view."""
  @tables.in_transaction
  def run(p):
    token = _check_token(p.get("token"))
    room = _room(p.get("code"))
    me = _me(room, token)
    if f(p, room, me) == "left":
      return {"left": True}
    return _view(room, me)
  run.__name__ = f.__name__
  return run


def _require_host(room, me):
  if room["host"] != me["pid"]:
    raise ApiError("Only the host can do that.", "not_host")


@_mutation
def a_leave(p, room, me):
  pid = me["pid"]   # the row may be gone in a moment
  if room["phase"] == "lobby" or me["pid"] not in (room["game"] or {}).get("roles", {}):
    me.delete()
  else:
    game = room["game"]
    if game["alive"].get(me["pid"]):
      game["alive"][me["pid"]] = False
      _event(game, room["day"] or 0, "left", "%s packed their bags and left camp." % me["name"])
      room["game"] = game
    me["left"] = True
  remaining = _players(room)
  if remaining:
    _fix_host(room, _now())
    if room["host"] == pid:
      room["host"] = remaining[0]["pid"]
  _bump(room)
  return "left"


@_mutation
def a_settings(p, room, me):
  _require_host(room, me)
  if room["phase"] != "lobby":
    raise ApiError("Settings can only change before the game starts.")
  if (extras(room).get("evening") or {}).get("event"):
    raise ApiError("The organiser chose the settings for this evening.")
  s = dict(room["settings"] or DEFAULT_SETTINGS)
  for k, allowed in ALLOWED.items():
    if k in p:
      v = int(p[k])
      if v not in allowed:
        raise ApiError("That time isn't one of the choices.")
      s[k] = v
  for k in BOOL_SETTINGS:
    if k in p:
      s[k] = bool(p[k])
  if "theme" in p:
    if p["theme"] not in stories.THEMES:
      raise ApiError("That kind of night isn't one of the choices.")
    if p["theme"] in PAID_THEMES and not nights.pro(room, p):
      raise ApiError("This night is part of the Night pack.", "locked")
    s = dict(s, theme=p["theme"], _x=extras(room))
  room["settings"] = s
  _bump(room)


@_mutation
def a_start(p, room, me):
  _require_host(room, me)
  if room["phase"] != "lobby":
    raise ApiError("The game has already started.")
  _drop_stale_lobby(room, _now())
  deal(room)


@_mutation
def a_rematch(p, room, me):
  """The same people, new roles, without going back to the campfire first."""
  _require_host(room, me)
  if room["phase"] != "over":
    raise ApiError("Finish this game first.")
  deal(room)


@_mutation
def a_sit(p, room, me):
  """Sit out, or come back in. Nobody has to say why, and nobody is asked."""
  x = extras(room)
  on, pid = bool(p.get("on", True)), me["pid"]
  set_extras(room, sit=[s for s in (x.get("sit") or []) if s != pid] + ([pid] if on else []))
  game = room["game"] or _new_game()
  if on and room["phase"] not in ("lobby", "warmup", "over") and game["alive"].get(pid):
    game["alive"][pid] = False
    game["votes"] = {k: v for k, v in (game.get("votes") or {}).items() if k != pid and v != pid}
    _event(game, room["day"] or 0, "left", "%s is taking a break and watches the rest of this round." % me["name"])
    room["game"] = game
  _bump(room)


@_mutation
def a_act(p, room, me):
  """Night jobs: the Mafia pick a target, the Nurse protects, the Ranger investigates."""
  do_act(room, me["pid"], p.get("target") or None)


def do_act(room, pid, target):
  if room["phase"] != "night":
    raise ApiError("You can only do that at night.")
  game = room["game"]
  role = game["roles"].get(pid)
  if not game["alive"].get(pid) or role not in ("mafia", "nurse", "ranger"):
    raise ApiError("You have no job tonight. Sleep tight!")
  if target is not None and not game["alive"].get(target):
    raise ApiError("Pick someone who is still in the game.")
  if role == "mafia":
    if target and game["roles"].get(target) == "mafia":
      raise ApiError("That's one of your own!")
    game["night"].setdefault("mafia", {})[pid] = target
  elif role == "nurse":
    if target and target == game.get("nurse_last"):
      raise ApiError("You protected them last night. Pick someone else tonight.")
    game["night"]["nurse"] = target
  elif role == "ranger":
    if target == pid:
      raise ApiError("You already know you're innocent.")
    game["night"]["ranger"] = target
  room["game"] = game
  if _night_done(game, _present(room)):
    _hurry(room)
  _bump(room)


@_mutation
def a_ready(p, room, me):
  if room["phase"] != "day":
    raise ApiError("Voting isn't open yet.")
  game = room["game"]
  pid = me["pid"]
  if not game["alive"].get(pid):
    raise ApiError("You are out of this round, so you can only watch and bet.")
  ready = [x for x in (game.get("ready") or []) if x != pid]
  if p.get("ready", True):
    ready.append(pid)
  game["ready"] = ready
  room["game"] = game
  here = _present(room) | {pid}
  alive = sum(1 for x, a in game["alive"].items() if a and x in here)  # away campers don't block an early vote
  if len([x for x in ready if x in here]) * 2 > alive:
    _advance(room)
  else:
    _bump(room)


@_mutation
def a_vote(p, room, me):
  do_vote(room, me["pid"], p.get("target"))


def do_vote(room, pid, target):
  if room["phase"] != "vote":
    raise ApiError("It isn't time to vote.")
  game = room["game"]
  if not game["alive"].get(pid):
    raise ApiError("You are out of this round, so you can only watch and bet.")
  if target != "skip" and target is not None:
    if target == pid:
      raise ApiError("You can't vote for yourself.")
    if not game["alive"].get(target):
      raise ApiError("Pick someone who is still in the game.")
  votes = game.get("votes") or {}
  if target is None:
    votes.pop(pid, None)
  else:
    votes[pid] = target
  game["votes"] = votes
  room["game"] = game
  here = _present(room) | {pid}
  alive = [x for x, a in game["alive"].items() if a and x in here]  # away campers don't hold up the bell
  if all(x in votes for x in alive):
    _hurry(room)
  _bump(room)


@_mutation
def a_bet(p, room, me):
  """Ghost bets: a camper who is out guesses who the living will send home today ('skip' = nobody)."""
  if room["phase"] not in ("day", "vote"):
    raise ApiError("Bets are open during the day and the vote.")
  game = room["game"]
  pid = me["pid"]
  if pid not in (game.get("roles") or {}) or game["alive"].get(pid):
    raise ApiError("Bets are for the ones who are out. You're still in!")
  target = p.get("target")
  if target not in (None, "skip") and not game["alive"].get(target):
    raise ApiError("Pick someone who is still in the game.")
  bets = game.get("bets") or {}
  if target is None:
    bets.pop(pid, None)
  else:
    bets[pid] = target
  game["bets"] = bets
  room["game"] = game
  _bump(room)


def _hot_now(room):
  """The hot seat this second, for the two buttons of the person in it."""
  game, settings = room["game"], room["settings"] or DEFAULT_SETTINGS
  if room["phase"] != "day" or not settings.get("hot_seat", True):
    return None
  now, seat = _now(), game.get("hot") or {}
  order = [q["pid"] for q in sorted(_players(room), key=lambda r: r["seat"] or 0) if game["alive"].get(q["pid"]) and not _away(q, now)]
  return hot_seat(order, room["day"] or 1, settings.get("day_seconds", 120), (now - _aware(room["phase_started"])).total_seconds(),
                  seat.get("cuts"), seat.get("more"), seat.get("ring") or order)


@_mutation
def a_turn(p, room, me):
  """The person in the hot seat passes (no reason, no trace in the story) or takes ten seconds more, once."""
  hot = _hot_now(room)
  if not hot or hot.get("pid") != me["pid"]:
    raise ApiError("It's somebody else's turn now.")
  game = room["game"]
  seat: dict = dict(game.get("hot") or {"ring": None})
  if p.get("do") == "more":
    if not hot["more"]:
      raise ApiError("You already took a little more time.")
    seat["more"] = dict(seat.get("more") or {}, **{me["pid"]: 10})
    room["phase_ends"] = _aware(room["phase_ends"]) + dt.timedelta(seconds=10)   # nobody else loses time for it
  else:
    seat["cuts"] = dict(seat.get("cuts") or {}, **{me["pid"]: max(0.1, hot["used"])})
  game["hot"] = seat
  room["game"] = game
  _bump(room)


@_mutation
def a_hand(p, room, me):
  """Raise a hand in open talk, so nobody has to shout over the others."""
  game, pid = room["game"], me["pid"]
  if room["phase"] != "day" or not game["alive"].get(pid):
    raise ApiError("Hands are for the day talk.")
  game["hands"] = [h for h in (game.get("hands") or []) if h != pid] + ([pid] if p.get("up", True) else [])
  room["game"] = game
  _bump(room)


@_mutation
def a_twist(p, room, me):
  """The ones who are out vote on a small twist for the next day."""
  game, pid, choice = room["game"], me["pid"], p.get("twist")
  if room["phase"] in ("lobby", "warmup", "over") or game["alive"].get(pid) or kind_of(extras(room), pid) == "screen":
    raise ApiError("Twists are for the ones who are out.")
  if not (room["settings"] or {}).get("twists", True):
    raise ApiError("The host switched twists off for this game.")
  if choice is not None and choice not in TWISTS:
    raise ApiError("That twist isn't one of the choices.")
  votes = {k: v for k, v in (game.get("twist_votes") or {}).items() if k != pid}
  if choice:
    votes[pid] = choice
  game["twist_votes"] = votes
  room["game"] = game
  _bump(room)


@_mutation
def a_warm(p, room, me):
  """The practice vote at the start of an automatic evening. Counts for nothing."""
  if room["phase"] != "warmup":
    raise ApiError("The practice vote is over.")
  game, target = room["game"], p.get("target")
  if target is not None and target not in {q["pid"] for q in _players(room)}:
    raise ApiError("That person isn't here any more.")
  votes = {k: v for k, v in (game.get("warm") or {}).items() if k != me["pid"]}
  if target:
    votes[me["pid"]] = target
  game["warm"] = votes
  room["game"] = game
  if all(q["pid"] in votes for q in candidates(room)):
    _hurry(room)
  _bump(room)


@_mutation
def a_reel_ok(p, room, me):
  """May the picture story of this game be saved with my name in it? Everybody still here has to say yes."""
  game = room["game"]
  if room["phase"] != "over" or me["pid"] not in (game.get("roles") or {}):
    raise ApiError("That question comes after a game you played in.")
  ok = dict(game.get("reel_ok") or {})
  if p.get("ok") is None:
    ok.pop(me["pid"], None)
  else:
    ok[me["pid"]] = bool(p["ok"])
  game["reel_ok"] = ok
  room["game"] = game
  _bump(room)


def a_reel(p):
  """What the picture story shows. Only once everybody still here has agreed; people who left stay nameless."""
  room = _room(p.get("code"))
  v = _view(room, _me(room, _check_token(p.get("token"))))
  if room["phase"] != "over" or not v["reel"]["ready"]:
    raise ApiError("Not everybody has said yes, so nothing can be saved.", "consent")
  game, st = room["game"], stories.of(room["settings"])
  ok = game.get("reel_ok") or {}
  names = {q["pid"]: (q["name"] if ok.get(q["pid"]) or q["bot"] else "Someone") for q in v["players"]}
  m = best_moment(game)
  if m:
    m = dict(m, by=names.get(m["by"], "Someone"), at=names.get(m["at"], "Someone"), at_pid=m["at"], role=st["roles"].get(game["roles"].get(m["at"]), ""))
  return {"variant": v["variant"], "winner": game.get("winner"), "win": game.get("win_text") or "", "moment": m,
          "people": [{"pid": pid, "name": names.get(pid, "Someone"), "role": role, "alive": bool(game["alive"].get(pid))}
                     for pid, role in game["roles"].items()],
          "awards": [{"icon": a["icon"], "title": a["title"], "name": names.get(a["pid"], "Someone"), "why": a["why"]} for a in game.get("awards") or []][:2]}


@_mutation
def a_skip(p, room, me):
  _require_host(room, me)
  if room["phase"] in ("lobby", "over") and not (extras(room).get("evening") and room["phase_ends"]):
    raise ApiError("There's nothing to skip.")
  _advance(room)


@_mutation
def a_again(p, room, me):
  _require_host(room, me)
  if room["phase"] != "over":
    raise ApiError("Finish this game first (or everyone can leave).")
  now = _now()
  for x in _players(room):
    if _seconds_since(x["last_seen"], now) > DROP_AFTER:
      x.delete()
  room["game"] = _new_game()
  room["day"] = 0
  set_extras(room, evening=None)
  _set_phase(room, "lobby")


@_mutation
def a_kick(p, room, me):
  _require_host(room, me)
  target = app_tables.players.get(room=room, pid=str(p.get("pid") or ""))
  if target is None or target["left"] or target["pid"] == me["pid"]:
    raise ApiError("That camper isn't here.")
  game = room["game"]
  if room["phase"] == "lobby" or target["pid"] not in game.get("roles", {}):
    target.delete()
  else:
    if game["alive"].get(target["pid"]):
      game["alive"][target["pid"]] = False
      _event(game, room["day"] or 0, "left", "%s was sent home by the host." % target["name"])
      room["game"] = game
    target["left"] = True
  _bump(room)


# ---------------------------------------------------------------- the call handshake (WebRTC signalling)
# Browsers swap one 'offer' and one 'answer' note per connection through the signals table (no PeerJS). A note holds
# the browser's session description: codecs, the encryption fingerprint and its network addresses. Delivered once
# (deleted on read); undelivered notes go after SIGNAL_MAX_AGE_S.
SIGNAL_MAX_AGE_S = 120
SIGNAL_KINDS = ("offer", "answer")


def a_signal(p):
  token = _check_token(p.get("token"))
  room = _room(p.get("code"))
  me = _me(room, token)
  to = str(p.get("to") or "")
  kind = str(p.get("kind") or "")
  sdp = p.get("sdp")
  if kind not in SIGNAL_KINDS or not isinstance(sdp, str) or not 20 < len(sdp) <= 20000:
    raise ApiError("That call set-up message didn't make sense.", "bad_input")
  target = app_tables.players.get(room=room, pid=to)
  if target is None or target["left"] or to == me["pid"]:
    raise ApiError("That camper isn't here any more.", "no_player")
  app_tables.signals.add_row(room=room, to=to, sender=me["pid"], kind=kind, sdp=sdp,
                             call=str(p.get("call") or "")[:40], target=str(p.get("target") or "")[:40], created=_now())
  return {"sent": True}


def _inbox(p):
  token = _check_token(p.get("token"))
  room = _room(p.get("code"))
  me = _me(room, token)
  out = []
  for n in app_tables.signals.search(room=room, to=me["pid"]):
    out.append({"id": n.get_id(), "from": n["sender"], "kind": n["kind"], "sdp": n["sdp"], "call": n["call"],
                "target": n["target"]})
    try:
      n.delete()
    except Exception:
      pass  # another request delivered it at the same moment; the browser ignores repeats
  return out


def a_inbox(p):
  return {"signals": _inbox(p)}


# ---------------------------------------------------------------- video relays (Cloudflare TURN)
# Phones on mobile data or strict Wi-Fi can't reach other players directly; a TURN relay passes their video along.
# The app secrets cf_turn_key_id + cf_turn_api_token (Cloudflare dashboard > Realtime > TURN) buy 24 h logins.
STUN_ONLY = [{"urls": ["stun:stun.cloudflare.com:3478", "stun:stun.l.google.com:19302"]}]


def a_ice(p):
  try:
    key_id = anvil.secrets.get_secret("cf_turn_key_id")
    token = anvil.secrets.get_secret("cf_turn_api_token")
  except Exception:
    print("[ice] Cloudflare TURN secrets are not set: direct connections only")
    return {"iceServers": STUN_ONLY, "relay": False}
  try:
    r = anvil.http.request(
      "https://rtc.live.cloudflare.com/v1/turn/keys/%s/credentials/generate-ice-servers" % key_id.strip(),
      method="POST", json=True, data={"ttl": 86400}, timeout=8,
      headers={"Authorization": "Bearer " + token.strip()})
    servers = (r.get("iceServers") if isinstance(r, dict) else None) or []  # json=True gives a dict
    if isinstance(servers, dict):
      servers = [servers]
    # Browsers balk at port 53 (DNS) relay addresses; leave those out.
    for s in servers:
      urls = s.get("urls")
      if isinstance(urls, list):
        s["urls"] = [u for u in urls if ":53?" not in u and not u.endswith(":53")]
    servers = [s for s in servers if s.get("urls")]
    return {"iceServers": servers or STUN_ONLY, "relay": bool(servers)}
  except Exception as e:
    print("[ice] Cloudflare TURN request failed:", repr(e)[:300])
    return {"iceServers": STUN_ONLY, "relay": False}


from . import nights  # noqa: E402  (these two use this module, so they come last)
from . import bots  # noqa: E402

ACTIONS = {"create": a_create, "join": a_join, "state": a_state, "leave": a_leave, "settings": a_settings,
           "start": a_start, "act": a_act, "ready": a_ready, "vote": a_vote, "skip": a_skip, "again": a_again,
           "kick": a_kick, "bet": a_bet, "ice": a_ice, "signal": a_signal, "inbox": a_inbox, "rematch": a_rematch,
           "sit": a_sit, "turn": a_turn, "hand": a_hand, "twist": a_twist, "warm": a_warm, "reel_ok": a_reel_ok, "reel": a_reel}


@anvil.server.callable
def mc_api(action, payload_json="{}"):
  try:
    payload = json.loads(payload_json or "{}")
    # (looked up at call time: whichever of the three modules Anvil loads first, the other two are complete by now)
    run = ACTIONS.get(action) or bots.ACTIONS.get(action) or nights.ACTIONS.get(action)
    if not isinstance(payload, dict) or run is None:
      raise ApiError("Unknown request.")
    return json.dumps({"ok": True, "data": run(payload)})
  except ApiError as e:
    if e.code in ("no_room", "no_link", "no_pass"):
      missed()
    return json.dumps({"ok": False, "error": str(e), "code": e.code})
  except (ValueError, TypeError):
    return json.dumps({"ok": False, "error": "That request didn't make sense. Please try again.", "code": "bad_input"})
