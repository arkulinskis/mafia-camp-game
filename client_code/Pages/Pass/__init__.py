from anvil import *
from anvil.js import window

from ._anvil_designer import PassTemplate
from ... import mc


class Pass(PassTemplate):
    """#pass/<Stripe session>: the buyer's own link. The server looks the payment up; this browser then remembers it."""

    def __init__(self, session="", **properties):
        super().__init__(**properties)
        r = mc.api("pass", quiet=True, session=session)
        self.actions.visible = bool(r)
        self._to = "#plan" if r and r["product"] == "event" else "#home"
        if not r:
            self.dom_nodes["title"].textContent = "This link opens nothing"
            self.text.text = mc.api_error()[1]
            self.note.text = "Just paid? Wait a minute and reload this page. Your receipt from Stripe has the payment on it."
            return
        mc.E.addPass(session)
        mc.shop(fresh=True)
        self.dom_nodes["title"].textContent = "%s is yours" % r["name"]
        self.text.text = ("It has been used for an evening already. A new evening needs a new purchase." if r["used"] else
                          "Plan the evening now, or come back to this page any time before." if r["product"] == "event" else
                          "Start a camp and choose any kind of night. Everybody in your camp plays along, only you needed this.")
        self.next_button.text = "Plan the evening" if self._to == "#plan" else "Start a camp"
        self.note.text = "Keep the address of this page: there are no accounts, and it opens your purchase on any other device."

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        window.location.hash = self._to

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        mc.copy(window.location.href, "Link copied. Keep it somewhere safe.")
