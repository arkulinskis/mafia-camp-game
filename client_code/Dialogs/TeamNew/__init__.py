from anvil import *

from ._anvil_designer import TeamNewTemplate
from ... import mc, state


class TeamNew(TeamNewTemplate):
    """Start a season score, from the end of a game (that game counts) or from the page #team."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._months = 6
        self.months.add_event_handler("x-pick", self._pick)
        state.set_control_attr(self.name_box, "maxlength", 40)
        self._draw()

    def _draw(self):
        self.months.items = [{"key": "months", "value": m, "label": "%d months" % m, "on": m == self._months} for m in (3, 6, 12)]

    def _pick(self, key, value, **event_args):
        self._months = value
        self._draw()
        state.refocus(self.months, "months-%d" % value)

    @handle("make_button", "click")
    def make_button_click(self, **event_args):
        r = mc.api("team_new", name=self.name_box.text or "Our camp", months=self._months)
        if not r:
            return
        self.raise_event("x-close-alert", value=r)
        from ..Links import Links
        share = mc.link("team", r["link"])
        alert(Links(share=share, own=share + "/" + r["owner"].split(".")[1], what="score page",
                    note="Everybody with the first link sees the score and can take a nickname off it."),
              buttons=[], role="app-dialog", title="Two links to keep")
