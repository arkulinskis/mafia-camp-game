"""Evenings that run by themselves, several camps side by side, the season score, and what is paid for.

  automatic evening   room extras `evening` = {rounds, done, waiting, event, camp, camp_name}: welcome, practice vote, rounds,
                      awards, goodbye. game._advance moves it on whenever somebody's browser asks, so there is no
                      background job and nobody is needed: the starter can leave, others carry on.
  company evening     a row in `evenings` with up to 5 camps. A call can't be bigger than 10 (every browser sends its
                      picture to every other one), so more people means more camps, with one link and one scoreboard.
  season score        a row in `teams`: nicknames and points, no accounts, a fixed end date.

Links carry a long random secret (#team/<id>.<secret>); only its hash is stored. The maker gets a second secret (the
owner link) that can change or delete. Whatever is over is deleted: evenings 14 days after they start, teams on their
end date. Until the database has these tables, everything here says so and the game itself is untouched.
"""
import datetime as dt
import hashlib
import hmac

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import ItemShop, stories
from . import game as G

CAMP_NAMES = ("Owls", "Otters", "Herons", "Badgers", "Lynxes")
PER_CAMP, IDEAL, KEEP_DAYS = 10, 8, 14
OPEN_BEFORE = dt.timedelta(minutes=30)
MONTHS = (3, 6, 12)
MAX_NICKS = 60
EVENING_TIMES = {"day_seconds": 90, "night_seconds": 25, "vote_seconds": 35}
NOT_READY = "This part isn't switched on yet. Playing works as always."


# ---------------------------------------------------------------------------------------------- links
new_key = G.new_key


def _hash(secret):
  return hashlib.sha256(str(secret).encode("utf-8")).hexdigest()


def _find(table, link, column="secret"):
  """The row for "<id>.<secret>", or an error that doesn't say which half was wrong."""
  G.missed(check=True)
  key, _, secret = str(link or "").strip()[:120].partition(".")
  row = getattr(app_tables, table).get(key=key) if key and secret else None
  if row is None or not hmac.compare_digest(row[column] or "", _hash(secret)) or G._aware(row["ends"]) < G._now():
    raise G.ApiError("This link doesn't work any more. It may have ended or been deleted.", "no_link")
  return row


def _often(name, limit):
  """At most `limit` new teams or evenings per browser session and hour."""
  try:
    now = G._now().timestamp()
    n, since = anvil.server.session.get(name) or [0, now]
    if now - since > 3600:
      n, since = 0, now
    if n >= limit:
      raise G.ApiError("That's a lot for one hour. Please try again later.", "slow")
    anvil.server.session[name] = [n + 1, since]  # type: ignore
  except AttributeError:
    return


def _needs_tables(f):
  def run(p):
    try:
      return f(p)
    except AttributeError as e:   # the new tables are not in this database yet
      if any(t in str(e) for t in ("teams", "evenings", "item_purchases", "app_settings")):
        print("[nights] table missing:", repr(e)[:200])
        raise G.ApiError(NOT_READY, "not_ready")
      raise
  run.__name__ = f.__name__
  return run


# ---------------------------------------------------------------------------------------------- paid once, no account
def sale_on():
  try:
    return ItemShop.gate_on()
  except AttributeError:
    return False


def _pass_row(p, product):
  for sid in [s.strip() for s in str(p.get("pass") or "").split(",")][:4]:
    if sid.startswith("cs_"):
      row = app_tables.item_purchases.get(session=sid)
      if row is not None and row["product"] == product and ItemShop._live(row):
        return row
  return None


def pro(room, p):
  """May this camp use the Night pack? Once unlocked by its starter it stays so for this camp, for everybody in it."""
  if not sale_on() or G.extras(room).get("pro"):
    return True
  if _pass_row(p, "night") is None:
    return False
  G.set_extras(room, pro=True)
  return True


@_needs_tables
def a_shop(p):
  """Prices, and which of the passes in this browser are good."""
  on = sale_on()
  return {"on": on, "night": not on or _pass_row(p, "night") is not None,
          "event": not on or any(r is not None and not r["ref"] for r in [_pass_row(p, "event")]),
          "products": {c: {k: ItemShop.product(c)[k] for k in ("name", "price", "description")} for c in ItemShop.products()}}


@_needs_tables
def a_buy(p):
  if p.get("product") not in ItemShop.products():
    raise G.ApiError("That isn't something we sell.")
  r = ItemShop.items_checkout(p["product"], back=str(p.get("back") or "#"))
  if not r.get("ok"):
    raise G.ApiError(r.get("error") or "We couldn't reach the payment page.")
  return {"url": r["url"]}


@_needs_tables
def a_pass(p):
  """The buyer's own link, again and again on any device: look the payment up, and say what it opens."""
  G.missed(check=True)
  sid = str(p.get("session") or "")[:120]
  r = ItemShop.items_confirm(sid)
  row = app_tables.item_purchases.get(session=sid) if sid.startswith("cs_") else None
  if row is None or not ItemShop._live(row):
    raise G.ApiError(r.get("error") or "This purchase was refunded or cancelled, so the link no longer opens anything.", "no_pass")
  return {"product": row["product"], "name": ItemShop.product(row["product"])["name"], "used": bool(row["ref"])}


# ---------------------------------------------------------------------------------------------- the automatic evening
def _evening(rounds, **kw):
  return dict({"rounds": rounds, "done": 0, "waiting": False}, **kw)


@G._mutation
def a_evening(p, room, me):
  """The host starts an evening that then runs by itself: welcome, practice vote, `rounds` rounds, awards, goodbye."""
  G._require_host(room, me)
  if room["phase"] != "lobby":
    raise G.ApiError("Start the evening from the campfire.")
  if not p.get("on", True):
    if (G.extras(room).get("evening") or {}).get("event"):
      raise G.ApiError("This camp is part of a bigger evening.")
    G.set_extras(room, evening=None)
    return G._set_phase(room, "lobby")
  rounds = int(p.get("rounds") or 1)
  if rounds not in (1, 2, 3):
    raise G.ApiError("One, two or three rounds.")
  if rounds > 1 and not pro(room, p):
    raise G.ApiError("Evenings of two or three rounds are part of the Night pack. One round is free.", "locked")
  s: dict = dict(room["settings"] or G.DEFAULT_SETTINGS, **EVENING_TIMES)
  s["_x"] = dict(G.extras(room), evening=_evening(rounds))
  room["settings"] = s
  G._set_phase(room, "lobby", G.WELCOME_S)


# ---------------------------------------------------------------------------------------------- several camps at once
def _start(value):
  try:
    t = G._aware(dt.datetime.fromisoformat(str(value).replace("Z", "+00:00")))
  except ValueError:
    raise G.ApiError("Choose a date and a time first.")
  now = G._now()
  if not now - dt.timedelta(hours=1) <= t <= now + dt.timedelta(days=400):
    raise G.ApiError("Choose a start in the future, at most a year ahead.")
  return t


@_needs_tables
def a_event_new(p):
  _often("mc_events", 10)
  return _event_new(p)


@tables.in_transaction
def _event_new(p):
  size, rounds = int(p.get("size") or 0), int(p.get("rounds") or 2)
  if not 3 <= size <= 50 or rounds not in (1, 2, 3):
    raise G.ApiError("An evening is for 3 to 50 people and one to three rounds.")
  theme = p.get("theme") if p.get("theme") in stories.THEMES else "office"
  camps = 1 if size <= PER_CAMP else -(-size // IDEAL)
  camps = min(len(CAMP_NAMES), camps)
  bought = None
  if sale_on() and (camps > 1 or rounds > 1 or theme in G.PAID_THEMES):
    bought = _pass_row(p, "event")
    if bought is None or bought["ref"]:
      if camps > 1 or _pass_row(p, "night") is None:
        raise G.ApiError("This evening needs the Company evening (paid once). One camp with one round is free.", "locked")
      bought = None   # one camp of up to ten: the Night pack is enough
  starts, now = _start(p.get("starts")), G._now()
  key, secret, owner = new_key(10), new_key(24), new_key(24)
  data = {"camps": camps, "size": size, "rounds": rounds, "theme": theme, "safe": bool(p.get("safe", True)), "rooms": {}, "board": {}}
  app_tables.evenings.add_row(key=key, secret=_hash(secret), owner=_hash(owner), name=G._clean_title(p.get("name") or "Game evening"),
                              data=data, starts=starts, ends=starts + dt.timedelta(days=KEEP_DAYS), created=now)
  if bought is not None:
    bought["ref"] = key
  return {"link": key + "." + secret, "owner": key + "." + owner}


def _crew(data, i):
  """(room, people) of camp i, or (None, 0) while nobody has opened it."""
  code = (data.get("rooms") or {}).get(str(i))
  room = app_tables.rooms.get(code=code) if code else None
  return room, (len([q for q in G._players(room) if G.kind_of(G.extras(room), q["pid"]) != "screen"]) if room is not None else 0)


def _board(row):
  data, out = row["data"], []
  for i in range(data["camps"]):
    room, people = _crew(data, i)
    b = (data.get("board") or {}).get(str(i)) or {}
    out.append({"camp": i, "name": CAMP_NAMES[i], "people": people, "points": b.get("points", 0), "rounds": b.get("rounds", 0),
                "last": b.get("last", ""), "phase": room["phase"] if room is not None else ""})
  return out


def _public(row):
  d = row["data"]
  return {"name": row["name"], "starts": G._aware(row["starts"]).isoformat(), "ends": G._aware(row["ends"]).isoformat(), "rounds": d["rounds"],
          "theme": d["theme"], "safe": d["safe"], "size": d["size"], "camps": _board(row),
          "wait": max(0, int((G._aware(row["starts"]) - OPEN_BEFORE - G._now()).total_seconds()))}


@_needs_tables
def a_event_view(p):
  return _public(_find("evenings", p.get("link")))


@_needs_tables
def a_event_join(p):
  _find("evenings", p.get("link"))   # wrong links are counted outside the transaction
  return _event_join(p)


@tables.in_transaction
def _event_join(p):
  row = _find("evenings", p.get("link"))
  d, now = dict(row["data"]), G._now()
  if now < G._aware(row["starts"]) - OPEN_BEFORE:
    raise G.ApiError("The doors open 30 minutes before the start. See you then!", "early")
  crews = [(i,) + _crew(d, i) for i in range(d["camps"])]
  token = G._check_token(p.get("token"))
  for i, room, _n in crews:   # coming back: the same camp
    old = app_tables.players.get(room=room, token=token) if room is not None else None
    if old is not None and not old["left"] and (p.get("camp") is None or int(p["camp"]) == i):
      return G._view(room, G.enter_room(room, p))
    if old is not None and p.get("camp") is not None and room["phase"] == "lobby":
      old.delete()
  if p.get("camp") is not None:
    crews = [c for c in crews if c[0] == int(p["camp"])]
  free = [c for c in crews if c[2] < PER_CAMP]
  if not free:
    raise G.ApiError("Every camp is full (%d people each). Ask the organiser for another evening." % PER_CAMP, "full")
  i, room, _n = sorted(free, key=lambda c: (c[2], c[0]))[0]
  if room is None:
    ev = _evening(d["rounds"], event=row["key"], camp=i, camp_name=CAMP_NAMES[i])
    room, me = G.open_room(p, dict(EVENING_TIMES, theme=d["theme"], safe=d["safe"]))
    G.set_extras(room, evening=ev, pro=True)
    wait = max((G._aware(row["starts"]) - now).total_seconds(), 0) + G.WELCOME_S
    G._set_phase(room, "lobby", int(wait))
    d["rooms"] = dict(d.get("rooms") or {}, **{str(i): room["code"]})
    row["data"] = d
  else:
    me = G.enter_room(room, p)
  return G._view(room, me)


@_needs_tables
def a_event_board(p):
  """The scoreboard for somebody who sits in one of the camps (no link needed)."""
  room = G._room(p.get("code"))
  G._me(room, G._check_token(p.get("token")))
  ev = G.extras(room).get("evening") or {}
  row = app_tables.evenings.get(key=ev["event"]) if ev.get("event") else None
  return {"camps": _board(row) if row is not None else [], "mine": ev.get("camp")}


@_needs_tables
def a_event_change(p):
  """The organiser's own link: another start, or delete it all."""
  _find("evenings", p.get("owner"), "owner")
  return _event_change(p)


@tables.in_transaction
def _event_change(p):
  row = _find("evenings", p.get("owner"), "owner")
  begun = any((row["data"].get("rooms") or {}).values())
  if p.get("delete"):
    if not begun:   # never used: the purchase can be used for another evening
      for q in app_tables.item_purchases.search(ref=row["key"]):
        q["ref"] = None
    row.delete()
    return {"deleted": True}
  if begun:
    raise G.ApiError("People are already inside, so the start can't move any more.")
  starts = _start(p.get("starts"))
  row.update(starts=starts, ends=starts + dt.timedelta(days=KEEP_DAYS))
  return _public(row)


# ---------------------------------------------------------------------------------------------- the season score
def score(data, game, names, when):
  """Adds one finished game: 1 point for playing, 3 for being on the winning side, 1 for lasting to the end, 1 for each
  right bet. Pure: data in, new data out."""
  data = {"scores": dict(data.get("scores") or {}), "games": list(data.get("games") or [])}
  win, roles = game.get("winner"), game.get("roles") or {}
  for pid, role in roles.items():
    nick = names.get(pid)
    if not nick:
      continue
    won = (win == "mafia" and role == "mafia") or (win == "prankster" and role == "prankster") or \
          (win == "town" and role not in ("mafia", "prankster"))
    bets = ((game.get("oracle") or {}).get(pid) or {}).get("right", 0)
    k = nick.lower()
    if k not in data["scores"] and len(data["scores"]) >= MAX_NICKS:
      continue
    s = dict(data["scores"].get(k) or {"name": nick, "games": 0, "wins": 0, "points": 0})
    s["games"] += 1
    s["wins"] += 1 if won else 0
    s["points"] += 1 + (3 if won else 0) + (1 if game["alive"].get(pid) else 0) + bets
    data["scores"][k] = s
  data["games"] = data["games"][-49:] + [{"when": when, "winner": win, "n": len(roles)}]
  return data


def _team_public(row):
  d = row["data"] or {}
  table = sorted((d.get("scores") or {}).values(), key=lambda s: (-s["points"], -s["wins"], s["name"].lower()))
  return {"name": row["name"], "ends": G._aware(row["ends"]).isoformat(), "scores": table, "games": (d.get("games") or [])[-12:],
          "n_games": len(d.get("games") or [])}


@_needs_tables
def a_team_new(p):
  _often("mc_teams", 10)
  return _team_new(p)


@tables.in_transaction
def _team_new(p):
  """{name, months}. With code (the host, after a game): this camp plays for the team from now on, last game included."""
  months = int(p.get("months") or 6)
  if months not in MONTHS:
    raise G.ApiError("A season is 3, 6 or 12 months.")
  room = None
  if p.get("code"):
    room = G._room(p["code"])
    G._require_host(room, G._me(room, G._check_token(p.get("token"))))
  now, key, secret, owner = G._now(), new_key(10), new_key(24), new_key(24)
  row = app_tables.teams.add_row(key=key, secret=_hash(secret), owner=_hash(owner), name=G._clean_title(p.get("name")), data={"scores": {}, "games": []},
                                 created=now, ends=now + dt.timedelta(days=int(months * 30.5)))
  if room is not None:
    G.set_extras(room, team=key)
    if room["phase"] == "over" and not G.extras(room).get("practice"):
      row["data"] = score(row["data"], room["game"], G._names(room), now.date().isoformat())
    G._bump(room)
  return {"link": key + "." + secret, "owner": key + "." + owner}


@_needs_tables
def a_team_view(p):
  return _team_public(_find("teams", p.get("link")))


@_needs_tables
def a_team_forget(p):
  """Anybody with the team link can take a nickname off the list: privacy beats the score."""
  _find("teams", p.get("link"))
  return _team_forget(p)


@tables.in_transaction
def _team_forget(p):
  row = _find("teams", p.get("link"))
  d = dict(row["data"] or {})
  d["scores"] = {k: v for k, v in (d.get("scores") or {}).items() if k != str(p.get("nick") or "").lower()}
  row["data"] = d
  return _team_public(row)


@_needs_tables
def a_team_delete(p):
  _find("teams", p.get("owner"), "owner").delete()
  return {"deleted": True}


# ---------------------------------------------------------------------------------------------- called by game.py
def attach(room, p):
  """A camp started from a team page plays for that team."""
  if p.get("team"):
    G.set_extras(room, team=_find("teams", p["team"])["key"])


def game_over(room, game, names):
  """The end of a round: the season score and the scoreboard. A missing row (deleted, ended) is fine, a bug is logged;
  neither may stop the game from ending."""
  x = G.extras(room)
  if x.get("practice"):
    return
  try:
    if x.get("team"):
      row = app_tables.teams.get(key=x["team"])
      if row is not None:
        row["data"] = score(row["data"] or {}, game, names, G._now().date().isoformat())
    ev = x.get("evening") or {}
    if ev.get("event"):
      row = app_tables.evenings.get(key=ev["event"])
      if row is not None:
        d = dict(row["data"])
        board = dict(d.get("board") or {})
        b = dict(board.get(str(ev["camp"])) or {"points": 0, "rounds": 0})
        caught = sum(1 for pid, r in game["roles"].items() if r == "mafia" and not game["alive"].get(pid))
        b.update(points=b["points"] + caught + (2 if game["winner"] == "town" else 0), rounds=b["rounds"] + 1,
                 last=stories.of(room["settings"])["wins"][game["winner"]])
        board[str(ev["camp"])] = b
        d["board"] = board
        row["data"] = d
  except (AttributeError, KeyError) as e:
    print("[nights] score not saved:", repr(e)[:200])


def cleanup():
  """Ended seasons and old evenings go when a new camp starts, like old camps do."""
  now = G._now()
  for name in ("teams", "evenings"):
    try:
      for row in getattr(app_tables, name).search():
        if G._aware(row["ends"]) < now:
          row.delete()
    except AttributeError:
      return


ACTIONS = {"shop": a_shop, "buy": a_buy, "pass": a_pass, "evening": a_evening, "event_new": a_event_new, "event_view": a_event_view,
           "event_join": a_event_join, "event_board": a_event_board, "event_change": a_event_change, "team_new": a_team_new,
           "team_view": a_team_view, "team_forget": a_team_forget, "team_delete": a_team_delete}
