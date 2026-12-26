import json

from anvil import *
from anvil.js import window

from ._anvil_designer import ReelTemplate
from ... import mc, state


class Reel(ReelTemplate):
    """The picture story: played from drawn figures, saved on this device. The consent is asked from the server again
    right before a file is handed over, so a "Rather not" in the last second still counts."""

    def __init__(self, data=None, **properties):
        super().__init__(**properties)
        self._data = data
        self._kit: dict = {}
        self.rec.visible = False

    @handle("", "show")
    def form_show(self, **event_args):
        r = self._kit["reel"] = window.MCN.reel(self.dom_nodes["canvas"], json.dumps(self._data))
        self.film_button.visible = bool(r.canFilm)
        r.play(None)

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._kit:
            self._kit["reel"].stop()

    def _allowed(self):
        if mc.api("reel"):
            return True
        self.raise_event("x-close-alert", value=None)
        return False

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self._kit["reel"].play(None)

    @handle("picture_button", "click")
    def picture_button_click(self, **event_args):
        if self._allowed():
            self._kit["reel"].poster()

    @handle("film_button", "click")
    def film_button_click(self, **event_args):
        if not self._allowed():
            return
        for b in (self.film_button, self.picture_button, self.again_button):
            b.enabled = False
        self.rec.visible = True
        self.dom_nodes["rec_t"].textContent = "Making the film, about %d seconds. Only the drawing is recorded, never you." % self._kit["reel"].seconds
        self._kit["reel"].save(self._allowed, self._saved)

    def _saved(self, ok):
        self.rec.visible = False
        for b in (self.film_button, self.picture_button, self.again_button):
            b.enabled = True
        state.toast("Saved on this device." if ok else "Somebody changed their mind, so nothing was saved.")
