import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import PlannerTemplate
from ... import mc, state

MINUTES = {1: 30, 2: 45, 3: 60}   # what to block in a calendar: the evening itself plus a little air
ROUND = 15
SAFE = ("office", "camp-safe", "cabin", "train")


class Planner(PlannerTemplate):
    """#plan: a page for whoever organises a team evening. The start in every time zone, the agenda, a message for the
    boss, a purchase request to print, and one button that creates the evening (server_code/nights.py, event_new)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._rounds, self._theme, self._zones = 2, "office", []
        self._boss = None
        kit = window.MCN
        self.dom_nodes["size"].value = "10"
        self.dom_nodes["day"].value, self.dom_nodes["time"].value = kit.soon(), "16:00"
        self.dom_nodes["zone"].innerHTML = kit.zoneOptions()
        for p in (self.round_chips, self.theme_chips):
            p.add_event_handler("x-pick", self._pick)
        state.set_control_attr(self.name_box, "maxlength", 40)
        self._shop: dict = {"on": False, "night": True, "event": True, "products": {}}
        self._draw()

    @handle("", "show")
    def form_show(self, **event_args):
        window.MCN.backdrop(anvil.js.get_dom_node(self.root), json.dumps({"theme": "office", "sky": state.sky(), "people": 6}))
        window.setTimeout(self._ask, 300)

    def _ask(self):
        self._shop = mc.shop(fresh=True)
        self._draw()

    # ---- what is chosen
    def _size(self):
        try:
            return int(self.dom_nodes["size"].value or 0)
        except ValueError:
            return 0

    def _camps(self):
        n = self._size()
        return 1 if n <= 10 else min(5, -(-n // 8))

    def _starts(self):
        return str(window.MCN.utc(self.dom_nodes["day"].value, self.dom_nodes["time"].value, "") or "")

    def _needs(self):
        """What has to be bought for this plan: "event", "night" or None (free, or already bought)."""
        if not self._shop["on"] or self._shop["event"]:
            return None
        if self._camps() > 1:
            return "event"
        if self._rounds > 1 or self._theme in ("cabin", "train"):
            return None if self._shop["night"] else "night"
        return None

    def _pick(self, key, value, **event_args):
        if key == "rounds":
            self._rounds = value
        else:
            self._theme = value
        self._draw()
        state.refocus(self.round_chips if key == "rounds" else self.theme_chips, "%s-%s" % (key, value))

    def changed(self, event):
        self._draw()

    def zone_change(self, event):
        z = self.dom_nodes["zone"].value
        self.dom_nodes["zone"].value = ""
        if z and z not in self._zones and len(self._zones) < 12:
            self._zones.append(z)
        self._draw()

    def zone_clear_click(self, event):
        self._zones = []
        self._draw()

    # ---- everything that follows from it
    def _draw(self):
        kit, n, camps, starts = window.MCN, self._size(), self._camps(), self._starts()
        ok = 3 <= n <= 50 and bool(starts)
        self.round_chips.items = [{"key": "rounds", "value": r, "on": r == self._rounds, "label": "%d %s, %d min" % (r, "round" if r == 1 else "rounds", {1: 20, 2: 40, 3: 55}[r])} for r in (1, 2, 3)]
        self.theme_chips.items = [{"key": "theme", "value": t, "on": t == self._theme, "label": mc.STORIES[t]["icon"] + " " + mc.STORIES[t]["title"]} for t in SAFE]
        self.dom_nodes["blurb"].textContent = mc.STORIES[self._theme]["blurb"] + " All four use work-safe words: nobody gets hurt."
        rows = json.loads(kit.zoneRows(starts, json.dumps(self._zones))) if starts else []
        self.zones.items = rows
        self.zone_clear.visible = bool(self._zones)
        self.agenda.items = self._agenda(starts)
        need = self._needs()
        price = self._shop["products"][need]["price"] if need else 0
        self.dom_nodes["sum_h"].textContent = ("%d people, %d %s" % (n, camps, "camp" if camps == 1 else "camps side by side") if 3 <= n <= 50 else "For 3 to 50 people")
        self.dom_nodes["sum_t"].textContent = ("" if not ok else "%s on your clock. " % kit.when(starts)) + (
            "%s, $%g, paid once." % (self._shop["products"][need]["name"], price) if need else "Already paid for." if self._shop["on"] and (self._shop["event"] and camps > 1) else "Free.")
        self.make_button.text = "Buy it and come back here" if need else "Create the evening"
        self.make_button.enabled = ok
        self.request_box.visible = bool(need)
        self._text(ok, n, camps, starts, need, price)

    def _agenda(self, starts):
        steps, at = [("Doors open", "People drop in, check the camera, take a seat.", -10), ("Welcome", "The narrator explains the evening in a minute.", 0),
                     ("Practice vote", "Who brings the best snacks? Everybody learns to tap.", 3)], 5
        for r in range(self._rounds):
            steps.append(("Round %d" % (r + 1), "Secret roles, nights and days, one vote a day.", at))
            at += ROUND
        steps.append(("Awards and goodbye", "Small medals, the scoreboard, and stay for a chat.", at))
        return [{"title": t, "text": x, "end": window.MCN.clock(starts, m) if starts else ""} for t, x, m in steps]

    def _text(self, ok, n, camps, starts, need, price):
        box = self.dom_nodes["boss"]
        if self._boss is not None and box.value != self._boss:
            return   # already edited by hand: leave it alone
        self._boss = ("Hi,\n\nI'd like to run a game evening for the team: %s, %s, about %d minutes, in the browser.\n\n"
                      "It is a party game with secret roles. It runs by itself, so nobody has to prepare or host, and the words are work-safe. "
                      "People can pass a turn or sit out a round without giving a reason. There are no accounts, nothing is recorded, and the camps are deleted after 24 hours.\n\n"
                      "%s\n\nIs that all right with you?") % (
            "%d people" % n if n else "the whole team", window.MCN.when(starts) if ok else "(day and time)", MINUTES[self._rounds],
            "It costs $%g once for everybody together, not per person. Stripe sends an invoice and takes our purchase order number." % price if need else "It costs nothing.")
        box.value = self._boss

    # ---- buttons
    @handle("make_button", "click")
    def make_button_click(self, **event_args):
        need = self._needs()
        if need:
            from ...Dialogs.Buy import Buy
            alert(Buy(product=need, back="#plan"), buttons=[], role="app-dialog", title=self._shop["products"][need]["name"])
            return
        self.make_button.enabled = False
        r = mc.api("event_new", name=self.name_box.text or "Team game evening", size=self._size(), rounds=self._rounds,
                   theme="camp" if self._theme == "camp-safe" else self._theme, safe=True, starts=self._starts())
        self.make_button.enabled = True
        if not r:
            return
        from ...Dialogs.Links import Links
        share = mc.link("event", r["link"])
        alert(Links(share=share, own=share + "/" + r["owner"].split(".")[1], what="page of your evening",
                    note="Put the first link in the calendar invite. The page shows everybody the start on their own clock."),
              buttons=[], role="app-dialog", title="Your evening is ready")

    @handle("ics_button", "click")
    def ics_button_click(self, **event_args):
        if not self._starts():
            state.toast("Choose a day and a time first.", "error")
            return
        window.MCN.ics(self.name_box.text or "Team game evening", self._starts(), MINUTES[self._rounds], "")

    @handle("boss_button", "click")
    def boss_button_click(self, **event_args):
        mc.copy(self.dom_nodes["boss"].value, "Message copied.")

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        need = self._needs()
        if not need:
            return
        p, val = self._shop["products"][need], lambda k: self.dom_nodes[k].value or "-"
        window.MCN.sheet(self.dom_nodes["sheet"], "Purchase request", json.dumps([
            ["Company", val("po_company")], ["Billing address", val("po_address")], ["Purchase order or cost centre", val("po_number")], ["Requested by", val("po_by")],
            ["What", "Mafia Camp, %s" % p["name"]], ["Includes", p["description"]], ["Price", "$%g USD, one payment, no subscription. Tax, if any, is added on the payment page." % p["price"]],
            ["For", "%s, %d people, %s" % (self.name_box.text or "Team game evening", self._size(), window.MCN.when(self._starts()) if self._starts() else "date open")],
            ["Seller", "Arkvital, support@addanapp.com"], ["How to pay", window.location.origin + window.location.pathname + "#plan (card, through Stripe; the invoice comes from Stripe)"]]))
