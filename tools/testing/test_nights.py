"""Themes, work-safe, practice robots, quiet help, twists, meeting room, picture story, evenings, seasons, passes."""
import datetime as dt
import json
import random

import anvil.http
import anvil.secrets
import anvil.server
from anvil.tables import app_tables as T
from app import game as G
from app import nights as N
from app import stories as S

random.seed(7)


def call(action, **p):
  return json.loads(anvil.server.call("mc_api", action, json.dumps(p)))


def ok(action, **p):
  r = call(action, **p)
  assert r["ok"], (action, r)
  return r["data"]


def err(action, want=None, **p):
  r = call(action, **p)
  assert not r["ok"], (action, "should fail", r)
  assert want is None or r["code"] == want, (action, r)
  anvil.server.session["mc_miss"] = None
  return r["error"]


def tok(s):
  return "night-%s-abcdefghijklmnopqrst" % s


def room(code):
  return T.rooms.get(code=code)


def expire(code):
  room(code)["phase_ends"] = G._now() - dt.timedelta(seconds=1)


def shift(code, seconds):
  """Let `seconds` go by."""
  r, d = room(code), dt.timedelta(seconds=seconds)
  r["phase_started"] = G._aware(r["phase_started"]) - d
  if r["phase_ends"]:
    r["phase_ends"] = G._aware(r["phase_ends"]) - d


def camp(tag, n, **kw):
  v = ok("create", token=tok(tag + "0"), name="Zed0", **kw)
  code = v["code"]
  pids = [v["me"]] + [ok("join", token=tok(tag + str(i)), name="Zed%d" % i, code=code)["me"] for i in range(1, n)]
  return code, pids, {pid: tok(tag + str(i)) for i, pid in enumerate(pids)}


def to(code, tokens, phase):
  for _ in range(40):
    v = ok("state", token=list(tokens.values())[0], code=code)
    if v["phase"] == phase:
      return v
    assert v["phase"] != "over", "game ended before " + phase
    expire(code)
  raise AssertionError("never reached " + phase)


# ---- a room from before this update: 4-letter code, settings without the new keys, and no settings at all
old = T.rooms.add_row(code="QKEM", created=G._now(), touched=G._now(), phase="lobby", phase_started=G._now(), phase_ends=None, day=0, version=1,
                      settings={"day_seconds": 120, "night_seconds": 40, "vote_seconds": 35, "reveal_roles": True, "prankster": False}, game=G._new_game(), host="x")
v = ok("join", token=tok("old"), name="Old", code="qkem")
assert v["variant"] == "camp" and v["settings"]["theme"] == "camp" and v["settings"]["hot_seat"] is True
old["settings"] = None
assert ok("state", token=tok("old"), code="QKEM")["variant"] == "camp"
print("old rooms ok")

# ---- codes: long, no vowels; wrong ones run out
code, pids, tokens = camp("a", 6)
assert len(code) == 6 and not set(code) & set("AEIOUY"), code
anvil.server.session["mc_miss"] = None
for _ in range(G.MISSES):
  assert call("join", token=tok("x"), name="X", code="BBBBBB")["code"] == "no_room"
assert call("join", token=tok("x"), name="X", code=code)["code"] == "slow"
anvil.server.session["mc_miss"] = None

# ---- a whole work-safe game in every theme: no unsafe word in anything any player receives
for theme in ("camp", "office", "cabin", "train"):
  c, ps, tk = camp("s" + theme, 6)
  ok("settings", token=tk[ps[0]], code=c, theme=theme, safe=True, prankster=True, hot_seat=True)
  ok("start", token=tk[ps[0]], code=c)
  for _ in range(60):
    seen = [ok("state", token=t, code=c) for t in tk.values()]
    for v in seen:
      assert "_x" not in v["settings"]
      words = json.dumps([v["events"], v["result"] and v["result"]["text"], v["narr"], v.get("awards"), v["hot"]], ensure_ascii=False)
      assert not S.UNSAFE.search(words), (theme, words)
    g = room(c)["game"]
    if seen[0]["phase"] == "over":
      break
    alive = [p for p, a in g["alive"].items() if a]
    mafia = [p for p in alive if g["roles"][p] == "mafia"]
    town = [p for p in alive if g["roles"][p] != "mafia"]
    if seen[0]["phase"] == "night":
      for m in mafia:
        ok("act", token=tk[m], code=c, target=town[0])
    if seen[0]["phase"] == "vote":
      for p in alive:
        ok("vote", token=tk[p], code=c, target=mafia[0] if p != mafia[0] else town[0])
    expire(c)
  assert seen[0]["phase"] == "over"
print("work-safe in all themes ok")

# ---- quiet player help: pass, more time, next, hands
ok("start", token=tokens[pids[0]], code=code)
v = to(code, tokens, "day")
hot = v["hot"]
assert hot["n"] == 1 and hot["next"] and v["narr"]["text"].startswith(next(p["name"] for p in v["players"] if p["pid"] == hot["pid"]))
other = next(p for p in pids if p != hot["pid"] and room(code)["game"]["alive"][p])
err("turn", None, token=tokens[other], code=code, do="pass")
ends = room(code)["phase_ends"]
v = ok("turn", token=tokens[hot["pid"]], code=code, do="more")
assert v["hot"]["pid"] == hot["pid"] and v["hot"]["left"] > hot["left"] + 8 and room(code)["phase_ends"] > ends
err("turn", None, token=tokens[hot["pid"]], code=code, do="more")
shift(code, 3)
v = ok("turn", token=tokens[hot["pid"]], code=code, do="pass")
assert v["hot"]["pid"] == hot["next"] and v["hot"]["n"] == 2, v["hot"]
assert "pass" not in json.dumps(v["events"]).lower()
v = ok("hand", token=tokens[other], code=code)
assert v["hands"] == [other]
assert ok("hand", token=tokens[other], code=code, up=False)["hands"] == []

# ---- twists: only the ones who are out; secret vote hides the votes until the verdict
g = room(code)["game"]
err("twist", None, token=tokens[other], code=code, twist="secret")
out = [p for p in pids if g["roles"][p] == "camper" and g["alive"][p]][0]
ok("sit", token=tokens[out], code=code)
v = ok("state", token=tokens[out], code=code)
assert v["my"]["ghost"] and not v["my"]["alive"] and "taking a break" in v["events"][-1]["text"]
v = ok("twist", token=tokens[out], code=code, twist="secret")
assert v["my"]["twists"]["secret"] == 1
to(code, tokens, "vote")
to(code, tokens, "night")
g = room(code)["game"]
for m in [p for p, r in g["roles"].items() if r == "mafia"]:
  ok("act", token=tokens[m], code=code, target=None)
v = to(code, tokens, "day")
assert v["twist"] == "secret"
v = to(code, tokens, "vote")
living = [p for p, a in room(code)["game"]["alive"].items() if a]
ok("vote", token=tokens[living[0]], code=code, target=living[1])
v = ok("state", token=tokens[living[2]], code=code)
row = next(p for p in v["players"] if p["pid"] == living[0])
assert row["vote"] is None and row["voted"] is True, row
expire(code)
v = ok("state", token=tokens[living[2]], code=code)
assert v["phase"] == "verdict" and next(p for p in v["players"] if p["pid"] == living[0])["vote"] == living[1]
print("quiet help, sitting out, twists ok")

# ---- meeting room: the laptop never gets or shows a role, phones carry no call
v = ok("create", token=tok("scr"), name="Room 4", kind="screen")
c, scr = v["code"], v["me"]
ph = {ok("join", token=tok("ph%d" % i), name="Ph%d" % i, code=c, kind="phone")["me"]: tok("ph%d" % i) for i in range(3)}
rem = {ok("join", token=tok("rm%d" % i), name="Rm%d" % i, code=c)["me"]: tok("rm%d" % i) for i in range(2)}
ok("start", token=tok("scr"), code=c)
for _ in range(12):
  v = ok("state", token=tok("scr"), code=c)
  if v["phase"] == "over":
    break
  assert v["my"]["role"] is None and not v["my"]["ghost"] and "team" not in v["my"] and "checks" not in v["my"]
  g = room(c)["game"]
  assert scr not in g["roles"]
  for p in v["players"]:
    if p["pid"] in g["roles"] and g["alive"][p["pid"]]:
      assert p["role"] is None, p
  me = next(p for p in ok("state", token=list(rem.values())[0], code=c)["players"] if p["pid"] == scr)
  assert me["alive"] and not me["playing"] and me["kind"] == "screen" and me["role"] is None
  if v["phase"] == "night":
    killer = [p for p, r in g["roles"].items() if r == "mafia" and g["alive"][p]][0]
    ok("act", token={**ph, **rem}[killer], code=c, target=[p for p in g["roles"] if g["roles"][p] != "mafia" and g["alive"][p]][0])
  expire(c)
err("act", None, token=tok("scr"), code=c, target=scr)
err("twist", None, token=tok("scr"), code=c, twist="quick")
print("meeting room ok")

# ---- the picture story needs everybody's yes
c, ps, tk = camp("r", 3)
ok("start", token=tk[ps[0]], code=c)
to(c, tk, "vote")
g = room(c)["game"]
m = [p for p in ps if g["roles"][p] == "mafia"][0]
for p in ps:
  if p != m:
    ok("vote", token=tk[p], code=c, target=m)
expire(c)
ok("state", token=tk[ps[0]], code=c)
expire(c)
v = ok("state", token=tk[ps[0]], code=c)
assert v["phase"] == "over" and v["winner"] == "town" and not v["reel"]["ready"]
err("reel", "consent", token=tk[ps[0]], code=c)
ok("reel_ok", token=tk[ps[0]], code=c, ok=True)
ok("reel_ok", token=tk[ps[1]], code=c, ok=True)
err("reel", "consent", token=tk[ps[0]], code=c)
v = ok("reel_ok", token=tk[ps[2]], code=c, ok=True)
r = ok("reel", token=tk[ps[0]], code=c)
assert r["moment"]["right"] and r["moment"]["at_pid"] == m and len(r["people"]) == 3
ok("reel_ok", token=tk[ps[2]], code=c, ok=False)
err("reel", "consent", token=tk[ps[1]], code=c)
v = ok("rematch", token=tk[ps[0]], code=c)
assert v["phase"] == "roles" and "reel" not in v
print("picture story ok")

# ---- practice: robots only here, nobody else gets in, whole games end by the real rules
wins = set()
for k in range(12):
  v = ok("practice", token=tok("p"), name="Newbie", role=("mafia", "nurse", "ranger", "camper")[k % 4])
  c = v["code"]
  assert v["my"]["role"] == ("mafia", "nurse", "ranger", "camper")[k % 4]
  assert sum(p["bot"] for p in v["players"]) == 4 and all("robot" in p["name"] for p in v["players"] if p["bot"])
  assert "bot:" not in json.dumps(v)
  err("join", "no_room", token=tok("stranger"), name="S", code=c)
  spent = 12
  expire(c)
  for _ in range(600):
    v = ok("state", token=tok("p"), code=c)
    if v["phase"] == "over":
      break
    assert v["coach"]
    if v["phase"] == "night" and v["my"]["alive"] and v["my"]["role"] == "mafia" and not v["my"].get("pick"):
      ok("act", token=tok("p"), code=c, target=next(p["pid"] for p in v["players"] if p["bot"] and p["alive"]))
    if v["phase"] == "day" and v["my"]["alive"] and not any(x["pid"] == v["me"] and x["day"] == v["day"] for x in v["chat"]):
      v = ok("say", token=tok("p"), code=c, target=next(p["pid"] for p in v["players"] if p["bot"] and p["alive"]))
      assert v["chat"][-1]["pid"] != v["me"]
    shift(c, 2)
    spent += 2
  assert v["phase"] == "over", (v["phase"], v["day"])
  assert not room(c)["game"]["roles"].get("bot"), 1
  wins.add(v["winner"])
  assert spent < 420, spent
assert len(wins) == 2, wins
err("say", None, token=tk[ps[0]], code=code, target="x")
print("practice ok")

# ---- an automatic evening in one camp: nobody presses anything after the start
c, ps, tk = camp("e", 5)
err("evening", "not_host", token=tk[ps[1]], code=c, rounds=2)
v = ok("evening", token=tk[ps[0]], code=c, rounds=2)
assert v["evening"] == {"rounds": 2, "round": 1, "waiting": False, "camp": "", "event": False, "last": False} and v["remaining"] > 100
trail, last = [], None
T.players.get(room=room(c), token=tk[ps[0]])["last_seen"] = G._now() - dt.timedelta(seconds=90)   # the starter's laptop dies
for _ in range(120):
  v = ok("state", token=tk[ps[1]], code=c)
  if v["phase"] != last:
    trail.append(v["phase"])
    last = v["phase"]
  assert v["narr"] and v["narr"]["text"], v["phase"]
  for p in ps[2:]:
    ok("state", token=tk[p], code=c)
  if v["phase"] == "warmup":
    assert ok("warm", token=tk[ps[1]], code=c, target=ps[2])["my"]["warm"] == ps[2]
  if v["phase"] == "over" and v["evening"]["last"]:
    break
  expire(c)
assert trail[:3] == ["lobby", "warmup", "roles"] and trail.count("over") == 2 and v["remaining"] is None, trail
assert v["evening"]["round"] == 2
print("automatic evening ok:", len(trail), "phases")
c, ps, tk = camp("f", 3)   # somebody drops out before the first round: it waits, and carries on when they are back
ok("evening", token=tk[ps[0]], code=c, rounds=1)
gone = T.players.get(room=room(c), token=tk[ps[2]])
gone["last_seen"] = G._now() - dt.timedelta(seconds=30)
expire(c)
v = ok("state", token=tk[ps[0]], code=c)
assert v["phase"] == "lobby" and v["evening"]["waiting"] and "at least three" in v["narr"]["text"]
ok("state", token=tk[ps[2]], code=c)
expire(c)
assert ok("state", token=tk[ps[0]], code=c)["phase"] == "warmup"

# ---- several camps, one link, one scoreboard
soon = (G._now() + dt.timedelta(minutes=10)).isoformat()
err("event_new", None, name="X", size=60, starts=soon)
err("event_new", None, name="X", size=20, starts="yesterday")
e = ok("event_new", name="Friday night", size=20, rounds=1, theme="office", starts=soon)
v = ok("event_view", link=e["link"])
assert len(v["camps"]) == 3 and v["wait"] == 0 and v["safe"]
err("event_view", "no_link", link=e["link"][:-1] + "x")
err("event_change", "no_link", owner=e["link"], delete=True)     # the guest link can't delete
later = ok("event_new", name="Later", size=8, rounds=1, starts=(G._now() + dt.timedelta(days=3)).isoformat())
err("event_join", "early", link=later["link"], token=tok("ev0"), name="E")
assert ok("event_change", owner=later["owner"], starts=soon)["wait"] == 0
assert ok("event_change", owner=later["owner"], delete=True)["deleted"]
err("event_view", "no_link", link=later["link"])
where = {}
for i in range(20):
  v = ok("event_join", link=e["link"], token=tok("ev%d" % i), name="Guest%d" % i)
  where.setdefault(v["code"], []).append(i)
assert sorted(len(x) for x in where.values()) == [6, 7, 7], where
assert v["variant"] == "office" and v["evening"]["event"] and v["evening"]["camp"] in N.CAMP_NAMES
again = ok("event_join", link=e["link"], token=tok("ev0"), name="Guest0")
assert 0 in where[again["code"]] and len(again["players"]) in (6, 7)
moved = ok("event_join", link=e["link"], token=tok("ev0"), name="Guest0", camp=1)
assert sum(c["people"] for c in ok("event_view", link=e["link"])["camps"]) == 20
c = moved["code"]
err("settings", None, token=T.players.get(room=room(c), pid=room(c)["host"])["token"], code=c, theme="camp")
for _ in range(60):
  for i in range(20):
    call("state", token=tok("ev%d" % i), code=c)
  if room(c)["phase"] == "over":
    break
  g = room(c)["game"]
  if room(c)["phase"] == "vote":
    m = [p for p, r in g["roles"].items() if r == "mafia" and g["alive"][p]][0]
    for p in [x for x in T.players.search(room=room(c)) if g["alive"].get(x["pid"]) and x["pid"] != m]:
      ok("vote", token=p["token"], code=c, target=m)
  expire(c)
board = ok("event_board", token=tok("ev0"), code=c)
assert board["camps"][board["mine"]]["rounds"] == 1 and board["camps"][board["mine"]]["points"] >= 3, board
print("company evening ok")

# ---- season score
c, ps, tk = camp("t", 3)
err("team_new", None, name="Team", months=5)
ok("start", token=tk[ps[0]], code=c)
to(c, tk, "vote")
m = [p for p in ps if room(c)["game"]["roles"][p] == "mafia"][0]
for p in ps:
  if p != m:
    ok("vote", token=tk[p], code=c, target=m)
for _ in range(2):
  expire(c)
  v = ok("state", token=tk[ps[0]], code=c)
assert v["phase"] == "over"
err("team_new", "not_host", name="Team", months=6, code=c, token=tk[ps[1]])
t = ok("team_new", name="Monday crew", months=3, code=c, token=tk[ps[0]])
v = ok("team_view", link=t["link"])
assert [s["points"] for s in v["scores"]] == [5, 5, 1] and v["n_games"] == 1, v
assert t["link"].split(".")[1] not in str(dict(T.teams.search()[0]))
c2 = ok("create", token=tok("tt"), name="Zed0", team=t["link"])
assert c2["team"] and t["link"].split(".")[0] not in json.dumps(c2)
err("create", "no_link", token=tok("tt"), name="Zed0", team="nope.nope")
assert len(ok("team_forget", link=t["link"], nick="zed1")["scores"]) == 2
err("team_delete", "no_link", owner=t["link"])
T.teams.search()[0]["ends"] = G._now() - dt.timedelta(days=1)
err("team_view", "no_link", link=t["link"])
N.cleanup()
assert len(list(T.teams.search())) == 0
print("season score ok")

# ---- paid once, no account (Stripe is a stand-in: no request leaves this test)
assert ok("shop")["on"] is False and ok("shop")["night"] and ok("shop")["event"]
host = ok("create", token=tok("pay"), name="Payer")
ok("settings", token=tok("pay"), code=host["code"], theme="train")      # nothing is for sale: everything is open
ok("settings", token=tok("pay"), code=host["code"], theme="camp")
anvil.secrets.SECRETS["stripe_secret_key"] = "sk_test_fake"
state = {"n": 0}


def session(url, method, data):
  if method == "POST":
    state["form"] = data
    return {"url": "https://checkout.stripe.com/c/pay/x"}
  sid = url.split("/sessions/")[1].split("?")[0]
  if "unpaid" in sid:
    return {"id": sid, "status": "open", "payment_status": "unpaid", "metadata": {"item": "night"}}
  return {"id": sid, "status": "complete", "payment_status": "paid", "amount_total": 900, "currency": "usd", "metadata": {"item": "event" if "event" in sid else "night"},
          "payment_intent": {"id": "pi_" + sid, "status": "succeeded"}, "customer_details": {"email": "buyer@example.com"}}


anvil.http.REPLIES["https://api.stripe.com/v1/checkout/sessions"] = session
c = host["code"]
err("settings", "locked", token=tok("pay"), code=c, theme="train")
ok("settings", token=tok("pay"), code=c, theme="office", safe=True)       # work-safe and the office are never locked
err("evening", "locked", token=tok("pay"), code=c, rounds=2)
ok("evening", token=tok("pay"), code=c, rounds=1)
ok("evening", token=tok("pay"), code=c, on=False)
assert ok("buy", product="event", back="#plan")["url"].startswith("https://checkout")
assert "invoice_creation" in state["form"] and "%23pass" in state["form"]
err("pass", "no_pass", session="cs_test_unpaid000000")
err("pass", "no_pass", session="nonsense")
assert ok("pass", session="cs_test_night1234567")["product"] == "night"
assert ok("pass", session="cs_test_night1234567")["product"] == "night"   # again and again
assert len(list(T.item_purchases.search())) == 1
ok("settings", token=tok("pay"), code=c, theme="train", **{"pass": "cs_test_night1234567"})
ok("evening", token=tok("pay"), code=c, rounds=3)                          # this camp stays unlocked
err("event_new", "locked", name="Big", size=20, rounds=2, starts=soon, **{"pass": "cs_test_night1234567"})
ok("event_new", name="Small", size=8, rounds=2, starts=soon, **{"pass": "cs_test_night1234567"})
ok("pass", session="cs_test_event1234567")
assert ok("shop", **{"pass": "cs_test_event1234567"})["event"]
big = ok("event_new", name="Big", size=40, rounds=3, theme="cabin", starts=soon, **{"pass": "cs_test_event1234567"})
assert not ok("shop", **{"pass": "cs_test_event1234567"})["event"]
err("event_new", "locked", name="Second", size=40, starts=soon, **{"pass": "cs_test_event1234567"})   # one purchase, one evening
ok("event_change", owner=big["owner"], delete=True)                       # never opened: the purchase is free again
ok("event_new", name="Second", size=40, starts=soon, **{"pass": "cs_test_event1234567"})
T.item_purchases.get(session="cs_test_night1234567")["status"] = "refunded"
err("pass", "no_pass", session="cs_test_night1234567")
ok("event_new", name="Free", size=8, rounds=1, starts=soon)
del anvil.secrets.SECRETS["stripe_secret_key"]
print("one-time passes ok")
