from anvil import *

from ._anvil_designer import NewsTemplate
from ... import mc


class News(NewsTemplate):
    """Dawn (who was attacked in the night) and the verdict (who the camp sent home, with the vote count)."""

    def __init__(self, **properties):
        super().__init__(**properties)

    def update(self, v):
        r = v.get("result") or {}
        dawn = v.get("phase") == "dawn"
        self.box.classes["bad"] = bool(r.get("pid"))
        self.box.classes["good"] = not r.get("pid")
        self.dom_nodes["head"].textContent = "🌅 Morning, day %d" % v.get("day", 0) if dawn else "🚌 The verdict"
        self.text.text = r.get("text") or ("The sun comes up over the lake." if dawn else "")
        n, of = r.get("seers") or 0, r.get("bettors") or 0
        self.seers.visible = not dawn and of > 0
        w = mc.words(v)
        self.seers.text = ("%s %d of %d %s saw it coming." % (w["gi"], n, of, w["ghosts"]) if of > 1 else
                           "%s The %s saw it coming." % (w["gi"], w["ghost"]) if n else "%s The %s didn't see that coming." % (w["gi"], w["ghost"]))
        self.twists.show_for(v)
        self.tally.visible = not dawn
        if not dawn:
            self.tally.show_for(v)
