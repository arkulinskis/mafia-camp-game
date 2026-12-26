from anvil import *

from ._anvil_designer import WarmupTemplate
from ... import mc


class Warmup(WarmupTemplate):
    """The practice vote at the start of an automatic evening (40 s): everybody learns to tap a tile."""

    def __init__(self, **properties):
        super().__init__(**properties)

    def update(self, v):
        people = [p for p in mc.players(v) if p.get("kind") != "screen"]
        self.count.text = "%d of %d tapped a tile. %s" % (len([p for p in people if p.get("voted")]), len(people),
                                                         "You did too." if (v.get("my") or {}).get("warm") else "You can change your mind.")
