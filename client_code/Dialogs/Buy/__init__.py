from anvil import *
from anvil.js import window

from ._anvil_designer import BuyTemplate
from ... import mc, state


class Buy(BuyTemplate):
    """One product, its price and the way to Stripe. From inside a camp the payment page opens in a new tab, so nobody
    drops out of the call; the bought link works here as soon as it was opened once in this browser."""

    def __init__(self, product="night", back="#home", **properties):
        super().__init__(**properties)
        self._product, self._back = product, back
        p = mc.shop()["products"][product]
        self.what.text = "%s: %s" % (p["name"], p["description"])
        self.price.text = "$%g once" % p["price"]
        self.pay_link.visible = False

    @handle("go_button", "click")
    def go_button_click(self, **event_args):
        self.go_button.enabled = False
        r = mc.api("buy", product=self._product, back=self._back)
        self.go_button.enabled = True
        if not r:
            return
        if mc.in_room():
            state.set_attr(self.pay_link, "href", r["url"])
            self.pay_link.visible, self.go_button.visible = True, False
        else:
            window.location.href = r["url"]

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
