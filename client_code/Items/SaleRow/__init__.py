from anvil import *

from ._anvil_designer import SaleRowTemplate


class SaleRow(SaleRowTemplate):
    """One purchase on the admin page. item = ItemShop._row."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.who.text = "%s, %s" % (i["name"], i["status"])
        self.what.text = "%s %s%s" % ((i["created"] or "")[:10], i["email"], ", used" if i["ref"] else "")
        self.points.text = "%s %.2f" % (i["currency"].upper(), i["amount"])
        self.refund.visible = i["status"] == "paid"

    def refund_click(self, event):
        self.parent.raise_event("x-sale", row=self.item)
