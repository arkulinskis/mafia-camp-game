from anvil import *

from anvil.js import window

from ._anvil_designer import OverTemplate
from ... import mc, state

APP_URL = "https://mafiacamp.arvifun.com"


class Over(OverTemplate):
    """Game over: who won, everyone's role, confetti for the winners, the camp superlatives (awards from what
    happened), the Ghost Oracle (how the ghosts' bets went), "Copy the camp story" to paste in the group chat;
    the host starts another round."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._key = None
        self._akey = None
        self._story = ""
        self._v = {}
        self._board_key = None
        self.board_box.visible = False

    def update(self, v):
        self._v = v
        my = v.get("my") or {}
        w = mc.words(v)
        win = v.get("winner")
        role = my.get("role")
        if not role:
            mine = False
        elif win == "prankster":
            mine = role == "prankster"
        elif win == "mafia":
            mine = role == "mafia"
        else:
            mine = w["roles"][role]["side"] == "town"
        for side in ("town", "mafia", "prankster"):
            self.box.classes[side] = win == side
        headline = w["wins"].get(win or "", "Game over")
        self.dom_nodes["headline"].textContent = headline
        self.you.visible = bool(role)
        self.you.text = "That includes you. Well played! 🎉" if mine else "Not your side this time."
        playing = [p for p in mc.players(v) if p.get("playing")]
        items = [{"name": p["name"], "role": mc.role_label(p.get("role"), v), "alive": bool(p.get("alive")),
                  "color": mc.color(p)} for p in playing]
        if items != self._key:
            self._key = items
            self.reveal.items = items
        awards = [dict(a, name=mc.name_of(v, a.get("pid"))) for a in (v.get("awards") or [])]
        if awards != self._akey:
            self._akey = awards
            self.awards.items = awards
        self.awards_box.visible = bool(awards)
        oracle = v.get("oracle") or []
        self.oracle_box.visible = bool(oracle)
        self.dom_nodes["oracle_h"].textContent = "%s The best guessers among the %s" % (w["gi"], w["ghosts"])
        self.oracle.text = " · ".join("%s %d/%d" % (mc.name_of(v, o["pid"]), o.get("right", 0), o.get("tries", 0))
                                      for o in oracle)
        self._story = self._make_story(v, headline, items, awards)
        is_host = v.get("host") == v.get("me")
        ev = v.get("evening") or {}
        going = bool(ev) and not ev.get("last")
        self.rematch_button.visible = self.again_button.visible = is_host and not ev and not v.get("practice")
        self.wait_note.visible = bool(ev) or not is_host
        self.wait_note.text = ("Round %d of %d is over. The next one starts by itself." % (ev.get("round", 1), ev.get("rounds", 1)) if going else
                               "That was the last round. Stay and talk as long as you like, then press Leave. Good night!" if ev else
                               "%s can start another round." % mc.name_of(v, v.get("host")))
        self.practice_box.visible = bool(v.get("practice"))
        self.sit_button.visible = not v.get("practice") and my.get("kind") != "screen" and (going or not ev)
        self.sit_button.text = "Play again next round" if my.get("sit") else "Sit out the next round"
        self._reel(v)
        self.team_box.visible = not v.get("practice") and (is_host and not ev or bool(v.get("team")))
        self.team_note.text = ("This game was added to your season score." if v.get("team") else
                               "Playing again some time? Keep a score for this group, with nicknames and no accounts.")
        self.team_button.visible = not v.get("team")
        if ev.get("event") and self._board_key != (v.get("day"), ev.get("round")):
            self._board_key = (v.get("day"), ev.get("round"))
            self._board()
        if mine:
            mc.E.confetti()

    def _make_story(self, v, headline, items, awards):
        lines = ["%s: %s" % (mc.words(v)["title"], headline), ""]
        for e in v.get("events") or []:
            if e.get("kind") in ("dawn", "verdict"):
                lines.append("Day %s: %s" % (e.get("day"), e.get("text")))
        lines.append("")
        lines.append("Who was who: " + ", ".join("%s (%s%s)" % (i["name"], i["role"], "" if i["alive"] else ", out")
                                                  for i in items))
        for a in awards:
            lines.append("%s %s: %s. %s" % (a.get("icon"), a.get("title"), a.get("name"), a.get("why")))
        lines.append("")
        lines.append("Play a round yourselves: " + APP_URL)
        return "\n".join(lines)

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        try:
            window.navigator.clipboard.writeText(self._story)
            state.toast("Camp story copied. Paste it in your group chat!")
        except Exception:
            alert(TextArea(text=self._story, height="260px"), title="The camp story", large=False, buttons=[("Done", True)],
                  role="app-dialog")

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        mc.act("again")

    @handle("rematch_button", "click")
    def rematch_button_click(self, **event_args):
        mc.act("rematch")

    @handle("sit_button", "click")
    def sit_button_click(self, **event_args):
        mc.act("sit", on=not (self._v.get("my") or {}).get("sit"))

    # ---- the picture story: drawn figures and nicknames, never video; only when everybody here said yes
    def _reel(self, v):
        r, my = v.get("reel") or {}, v.get("my") or {}
        alone = bool(v.get("practice"))
        self.reel_box.visible = bool(r) and not alone
        if not r or alone:
            return
        mine = r.get("mine")
        can_ask = bool(my.get("role"))
        self.reel_yes.visible = self.reel_no.visible = can_ask
        self.reel_yes.role = ["btn", "on"] if mine else ["btn"]
        self.reel_no.role = ["btn", "on"] if mine is False else ["btn"]
        state.set_control_attr(self.reel_yes, "aria-pressed", "true" if mine else "false")
        state.set_control_attr(self.reel_no, "aria-pressed", "true" if mine is False else "false")
        self.reel_open.visible = bool(r.get("ready"))
        self.reel_note.text = ("Somebody said no, so this story stays here. Nobody is told who." if r.get("no") else
                               "Everybody said yes." if r.get("ready") else
                               "%d of %d said yes. It opens only when everybody has." % (r.get("yes", 0), r.get("asked", 0)))

    @handle("reel_yes", "click")
    def reel_yes_click(self, **event_args):
        mc.act("reel_ok", ok=True)

    @handle("reel_no", "click")
    def reel_no_click(self, **event_args):
        mc.act("reel_ok", ok=False)

    @handle("reel_open", "click")
    def reel_open_click(self, **event_args):
        data = mc.api("reel")
        if data:
            from ...Dialogs.Reel import Reel
            alert(Reel(data=data), buttons=[], role="app-dialog", title="Your picture story", large=True)

    # ---- season score, scoreboard, practice
    @handle("team_button", "click")
    def team_button_click(self, **event_args):
        from ...Dialogs.TeamNew import TeamNew
        alert(TeamNew(), buttons=[], role="app-dialog", title="Keep a season score")

    def _board(self):
        b = mc.api("event_board", quiet=True)
        self.board_box.visible = bool(b and b["camps"])
        if b:
            self.board.items = [dict(c, mine=c["camp"] == b["mine"]) for c in b["camps"]]

    @handle("practice_again", "click")
    def practice_again_click(self, **event_args):
        mc.E.leaveQuiet("#practice")

    @handle("practice_real", "click")
    def practice_real_click(self, **event_args):
        mc.E.leaveQuiet("#home")
