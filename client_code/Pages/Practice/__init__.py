from anvil import *

from ._anvil_designer import PracticeTemplate
from ... import mc, state

WORDS = (("camp", "Summer camp"), ("safe", "Summer camp, work-safe"), ("office", "Late at the office"))


class Practice(PracticeTemplate):
    """#practice: one person, four labelled robots, the real rules on the server (server_code/bots.py)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._role, self._words = "", "camp"
        self.name_box.text = mc.saved("name") or "You"
        state.set_control_attr(self.name_box, "maxlength", 16)
        for p in (self.role_chips, self.word_chips):
            p.add_event_handler("x-pick", self._pick)
        self._draw()

    def _draw(self):
        roles = mc.STORIES[{"camp": "camp", "safe": "camp-safe", "office": "office"}[self._words]]["roles"]
        names = [("", "Surprise me")] + [(r, roles[r]["icon"] + " " + roles[r]["name"]) for r in ("mafia", "nurse", "ranger", "camper")]
        self.role_chips.items = [{"key": "role", "value": k, "label": n, "on": k == self._role} for k, n in names]
        self.word_chips.items = [{"key": "words", "value": k, "label": n, "on": k == self._words} for k, n in WORDS]

    def _pick(self, key, value, **event_args):
        if key == "role":
            self._role = value
        else:
            self._words = value
        self._draw()
        state.refocus(self.role_chips if key == "role" else self.word_chips, "%s-%s" % (key, value))

    @handle("go_button", "click")
    def go_button_click(self, **event_args):
        self.go_button.enabled = False
        if not mc.enter("practice", self.name_box.text or "You", "", None, role=self._role or None,
                        theme="office" if self._words == "office" else "camp", safe=self._words == "safe"):
            self.go_button.enabled = True
