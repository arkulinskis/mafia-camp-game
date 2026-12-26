from anvil import *

from ._anvil_designer import ScoreRowTemplate
from ... import state


class ScoreRow(ScoreRowTemplate):
    """A nickname on the season score. item = {name, text, points}. Remove goes to Pages/Team as x-forget."""

    def __init__(self, **properties):
        super().__init__(**properties)
        state.set_attr(self.forget, "aria-label", "Remove %s from the score" % self.item["name"])

    def forget_click(self, event):
        self.parent.raise_event("x-forget", nick=self.item["name"])
