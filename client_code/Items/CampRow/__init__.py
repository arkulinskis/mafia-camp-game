from anvil import *

from ._anvil_designer import CampRowTemplate

NOW = {"": "nobody here yet", "lobby": "getting ready", "warmup": "practice vote", "over": "between rounds"}


class CampRow(CampRowTemplate):
    """One camp of a company evening. item = nights._board's row, plus mine."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.who.text = "%s%s" % (i["name"], " (you)" if i.get("mine") else "")
        self.what.text = i["last"] or "%d %s, %s" % (i["people"], "person" if i["people"] == 1 else "people", NOW.get(i["phase"], "playing"))
        self.points.text = str(i["points"])
