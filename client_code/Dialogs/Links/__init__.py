from anvil import *
from anvil.js import window

from ._anvil_designer import LinksTemplate
from ... import mc, state


class Links(LinksTemplate):
    """The two links of a new season score or evening: one to share, one to keep."""

    def __init__(self, share="", own="", what="page", note="", **properties):
        super().__init__(**properties)
        self._share, self._own = share, own
        self.share_box.text, self.own_box.text, self.note.text = share, own, note
        for box in (self.share_box, self.own_box):
            state.set_control_attr(box, "readonly", "")
        self.open_button.text = "Done" if mc.in_room() else "Open the %s" % what

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        mc.copy(self._share, "Link copied. Send it to everybody.")

    @handle("own_button", "click")
    def own_button_click(self, **event_args):
        mc.copy(self._own, "Your own link is copied. Keep it somewhere safe.")

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=True)
        if not mc.in_room():
            window.location.hash = self._own.split("#", 1)[1]
