from anvil import *
from anvil.js import window

from ._anvil_designer import LobbyTemplate
from ... import mc, state

CHOICES = {
    "day_seconds": [60, 90, 120, 180, 240, 300],
    "night_seconds": [25, 40, 60],
    "vote_seconds": [25, 35, 50],
}
THEMES = ("camp", "office", "cabin", "train")
PAID = ("cabin", "train")


def _fmt(key, x):
    return (str(x) + "s" if x < 120 else "%g min" % (x / 60)) if key == "day_seconds" else str(x) + "s"


def mafia_count(n):
    return 1 if n <= 5 else (2 if n <= 9 else 3)


class Lobby(LobbyTemplate):
    """Around the campfire, before a game: who is here, the invite code and link, the kind of night, and Start. Or an
    evening that runs by itself: then everybody sees when it begins and nobody has to press anything."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._settings = None
        self._v = {}
        self._qr = ""
        self._theme_buttons = dict(zip(THEMES, (self.t_camp, self.t_office, self.t_cabin, self.t_train)))
        for panel in (self.day_chips, self.night_chips, self.vote_chips):
            panel.add_event_handler("x-pick", self._pick)

    def update(self, v):
        self._v = v
        my, w, ev = v.get("my") or {}, mc.words(v), v.get("evening")
        players = [p for p in mc.players(v) if p.get("kind") != "screen"]
        ready = len([p for p in players if not p.get("away") and not p.get("sit")])
        least = v.get("min_players", 3)
        self.dom_nodes["title"].textContent = "Around the campfire" if v.get("variant") in ("camp", "camp-safe", "cabin") else w["title"]
        self.count.text = "%d of %d %s here" % (len(players), v.get("max_players", 10), w["people"])
        code = v.get("code") or ""
        n = self.dom_nodes   # camps made before the longer codes have 4 letters
        for i, node in enumerate((n["c0"], n["c1"], n["c2"], n["c3"], n["c4"], n["c5"])):
            node.textContent = code[i] if i < len(code) else ""
            node.hidden = i >= len(code)
        state.set_attr(self.inv_code, "aria-label", "Camp code " + " ".join(code))
        is_host = v.get("host") == v.get("me")
        s = v.get("settings") or {}
        self.settings.visible = self.more_box.visible = is_host and not (ev or {}).get("event")
        self.start_box.visible = self.evening_box.visible = is_host and not ev
        self.running_box.visible = bool(ev)
        self.wait_note.visible = not is_host and not ev
        self.sit_button.visible = my.get("kind") != "screen"
        self.sit_button.text = "I'm playing after all" if my.get("sit") else "Sit out the next round"
        if s != self._settings:
            self._settings = dict(s)
            self._show_settings(s, w)
        enough = ready >= least
        self.start_button.enabled = enough
        self.start_button.text = ("🔥 Start the game (%d %s)" % (ready, w["people"]) if enough else
                                  "Waiting for %s (%d/%d)" % (w["people"], ready, least))
        n, bad = mafia_count(ready), w["roles"]["mafia"]["name"]
        self.start_note.text = "Best with 6 to 10." + ("" if not enough else " With %d of you, %s side %s." % (ready, w["bad"], "is one person" if n == 1 else "has %d people" % n))
        self.wait_note.text = ("%s starts the game when everyone is here. Meanwhile, check your tile: it glows when you talk." % mc.name_of(v, v.get("host"))
                               if my.get("kind") != "phone" else "%s starts the game when everyone is here. Keep this phone to yourself: your secret role appears on it." % mc.name_of(v, v.get("host")))
        if ev:
            self._running(v, ev, is_host, ready, least)
        self._phones(my, code)

    def _show_settings(self, s, w):
        key = state.focus_key()
        for panel, name in ((self.day_chips, "day_seconds"), (self.night_chips, "night_seconds"), (self.vote_chips, "vote_seconds")):
            panel.items = [{"key": name, "value": x, "label": _fmt(name, x), "on": x == s.get(name)} for x in CHOICES[name]]
            state.refocus(panel, key)
        for el, name, default in ((self.reveal_switch, "reveal_roles", True), (self.prank_switch, "prankster", False), (self.hot_switch, "hot_seat", True),
                                  (self.safe_switch, "safe", False), (self.twist_switch, "twists", True)):
            on = bool(s.get(name, default))
            el.classes["on"] = on
            state.set_attr(el, "aria-checked", "true" if on else "false")
        theme = s.get("theme") or "camp"
        for t, b in self._theme_buttons.items():
            b.classes["on"] = t == theme
            state.set_attr(b, "aria-pressed", "true" if t == theme else "false")
        self.safe_switch.visible = theme == "camp"   # the other nights are written without anybody getting hurt
        self.blurb.text = w["blurb"]
        roles = w["roles"]
        self.dom_nodes["prank_name"].textContent = "%s %s" % (roles["prankster"]["name"], roles["prankster"]["icon"])
        self.dom_nodes["r_know"].textContent = "%s know each other." % w["Bad"]
        for node, key in (("r_night", "rule_night"), ("r_dawn", "rule_dawn"), ("r_out", "rule_out")):
            self.dom_nodes[node].textContent = w[key]
        self.dom_nodes["r_win"].textContent = "🏁 %s win when %s are all out. %s win when they are as many as everyone else." % (w["Town"], w["bad"], w["Bad"])
        self.role_list.items = [dict(r) for r in roles.values()]

    def _running(self, v, ev, is_host, ready, least):
        self.dom_nodes["run_h"].textContent = "%d %s, running by itself" % (ev["rounds"], "round" if ev["rounds"] == 1 else "rounds")
        self.run_note.text = ("Waiting for at least %d people. It starts by itself as soon as they are here." % least if ev.get("waiting") or ready < least else
                              "It starts by itself when the clock at the top reaches zero. No one has to press anything.")
        if ev.get("camp"):
            self.run_note.text = "You are in camp %s. " % ev["camp"] + self.run_note.text
        self.now_button.visible = is_host and ready >= least
        self.cancel_button.visible = is_host and not ev.get("event")

    def _phones(self, my, code):
        if code == self._qr or getattr(window, "MCN", None) is None:
            return
        self._qr = code
        window.MCN.qr(self.dom_nodes["qr"], mc.link(code, "phone"))
        if my.get("kind") == "screen":
            state.set_attr(self.share_box, "open", "")

    def _pick(self, key, value, **event_args):
        mc.act("settings", **{key: value})

    # ---- the kind of night
    def _theme(self, theme):
        if theme in PAID and not mc.shop()["night"] and not mc.shop(fresh=True)["night"]:
            self._offer()
            return
        mc.act("settings", theme=theme)

    def _offer(self):
        from ...Dialogs.Buy import Buy
        alert(Buy(product="night"), buttons=[], role="app-dialog", title="Part of the Night pack")

    def camp_click(self, event):
        self._theme("camp")

    def office_click(self, event):
        self._theme("office")

    def cabin_click(self, event):
        self._theme("cabin")

    def train_click(self, event):
        self._theme("train")

    def _flip(self, name, default=False):
        mc.act("settings", **{name: not (self._settings or {}).get(name, default)})

    def safe_click(self, event):
        self._flip("safe")

    def twist_click(self, event):
        self._flip("twists", True)

    def reveal_click(self, event):
        self._flip("reveal_roles")

    def prank_click(self, event):
        self._flip("prankster")

    def hot_click(self, event):
        self._flip("hot_seat", True)

    # ---- the evening that runs by itself
    @handle("", "show")
    def form_show(self, **event_args):
        v = self._v
        shop: dict = mc.shop() if v and v.get("host") == v.get("me") else {"on": False}
        self.pack_note.visible = bool(shop["on"] and not shop["night"])
        self.pack_note.text = "One round is free. Two and three rounds, the winter cabin and the haunted train are in the Night pack, $%g once." % shop["products"]["night"]["price"] if self.pack_note.visible else ""

    def _evening(self, rounds):
        if rounds > 1 and not mc.shop()["night"] and not mc.shop(fresh=True)["night"]:
            self._offer()
            return
        mc.act("evening", rounds=rounds)

    @handle("round1", "click")
    def round1_click(self, **event_args):
        self._evening(1)

    @handle("round2", "click")
    def round2_click(self, **event_args):
        self._evening(2)

    @handle("round3", "click")
    def round3_click(self, **event_args):
        self._evening(3)

    @handle("now_button", "click")
    def now_button_click(self, **event_args):
        mc.act("skip")

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        mc.act("evening", on=False)

    @handle("sit_button", "click")
    def sit_button_click(self, **event_args):
        mc.act("sit", on=not (self._v.get("my") or {}).get("sit"))

    @handle("invite_button", "click")
    def invite_button_click(self, **event_args):
        mc.E.copyInvite()

    @handle("phone_button", "click")
    def phone_button_click(self, **event_args):
        mc.copy(mc.link(self._v.get("code") or "", "phone"), "Link for phones copied.")

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        mc.act("start")
