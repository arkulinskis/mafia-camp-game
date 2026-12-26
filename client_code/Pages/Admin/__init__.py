from anvil import *
import anvil.server
import anvil.users

from ._anvil_designer import AdminTemplate
from ... import state


class Admin(AdminTemplate):
    """#admin: what was sold, refunds, and the switch that turns the offers off. The server checks the admin rights
    (ItemShop._require_admin); this page only shows what it returns."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._off = False
        self.rows.add_event_handler("x-sale", self._sale)
        self._load(anvil.users.get_user())

    def _load(self, user):
        self.in_box.visible, self.out_box.visible = False, True
        if user is None:
            return
        try:
            d = anvil.server.call("admin_items")
        except Exception as e:
            if type(e).__name__ != "PermissionDenied":
                raise
            state.toast("This account isn't an admin.", "error")
            return
        self.in_box.visible, self.out_box.visible = True, False
        self._off = bool(d["settings"].get("off"))
        self.status.text = ("No Stripe key yet, so everything is free and nothing is offered. Add the App Secret stripe_secret_key to start selling." if not d["key_set"] else
                            "%s Offers are %s. Webhook secret: %s (address: %s)" % ("Stripe TEST key." if d["test_mode"] else "Stripe live key.", "on" if d["gate"] else "off",
                                                                                  "set" if d["webhook_set"] else "not set", d["webhook_url"]))
        self.sale_switch.classes["on"] = not self._off
        state.set_attr(self.sale_switch, "aria-checked", "false" if self._off else "true")
        self.rows.items = d["rows"]
        self.empty.visible = not d["rows"]

    def sale_click(self, event):
        if state.call("admin_items_settings", {"off": not self._off}):
            self._load(anvil.users.get_user())

    def _sale(self, row, **event_args):
        if confirm("Refund $%g to %s? Their link stops working." % (row["amount"], row["email"] or "this buyer"), buttons=[("Cancel", False), ("Refund", True)]):
            if state.call("admin_items_action", row["id"], "refund"):
                self._load(anvil.users.get_user())

    @handle("in_button", "click")
    def in_button_click(self, **event_args):
        self._load(anvil.users.login_with_form(allow_cancel=True))

    @handle("bye_button", "click")
    def bye_button_click(self, **event_args):
        anvil.users.logout()
        self._load(None)
