from anvil import *

from ._anvil_designer import TwistsTemplate
from ... import mc, state

NAMES = (("quick", "⚡ Quick day"), ("long", "🐢 Longer day"), ("secret", "🤫 Secret vote"), ("kind", "💛 Kind words first"))


class Twists(TwistsTemplate):
    """Ghost jobs: whoever is out votes on a small twist for tomorrow (shorter or longer talk, a secret vote, every turn
    starts with something nice). It never tells anybody who has which role. show_for(view) fills it."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._key = None
        self.box.visible = False
        self.chips.add_event_handler("x-pick", self._pick)

    def show_for(self, v):
        my = v.get("my") or {}
        on = bool(my.get("ghost") and my.get("role") and "twists" in my) and v.get("phase") in ("night", "dawn", "verdict")
        self.box.visible = on
        if not on:
            return
        w = mc.words(v)
        self.dom_nodes["head"].textContent = "%s Your say about tomorrow" % w["gi"]
        self.line.text = "The %s choose one small twist together. Most votes wins, and nobody learns who asked for it." % w["ghosts"]
        votes, mine = my.get("twists") or {}, my.get("twist")
        key = [mine, votes]
        if key != self._key:
            self._key = key
            focus = state.focus_key()
            self.chips.items = [{"key": "twist", "value": k, "on": k == mine, "label": name + (" · %d" % votes[k] if votes.get(k) else "")}
                                for k, name in NAMES]
            state.refocus(self.chips, focus)

    def _pick(self, key, value, **event_args):
        mc.act("twist", twist=None if (self._key or [None])[0] == value else value)
