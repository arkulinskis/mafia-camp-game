import re

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import HomeTemplate
from ... import mc, state


class Home(HomeTemplate):
    """The home page ("" or an invite link #BCDFGH, with /phone or /screen): one round to try at once, and the card to
    start a camp or join one. Joining runs in the engine (camera, server, video call); once in, the engine opens
    Pages/Room through mc.py."""

    def __init__(self, code="", kind="", **properties):
        super().__init__(**properties)
        self.mode = "join" if code else "create"
        self.name_box.text = mc.saved("name")
        self.code_box.text = code
        back = bool(code) and mc.saved("room") == code
        self.back_note.visible = back
        state.set_control_attr(self.name_box, "maxlength", 16)
        state.set_control_attr(self.name_box, "autocomplete", "nickname")
        state.set_control_attr(self.code_box, "maxlength", 6)
        state.set_control_attr(self.code_box, "autocomplete", "off")
        state.set_control_attr(self.code_box, "autocapitalize", "characters")
        state.set_control_attr(self.code_box, "spellcheck", "false")
        state.set_control_attr(self.code_box, "aria-label", "Camp code")
        self.kind, self._night = "", True
        self._set_mode(self.mode)
        self._set_kind(kind or (mc.saved("kind") if back else ""))
        mc.E.homeSky()
        self._prices({"on": False})

    @handle("", "show")
    def form_show(self, **event_args):
        root = anvil.js.get_dom_node(self)
        if self.kind:
            state.on_first(root, ".mcn-how", "setAttribute", "open", "")
        if self.mode == "join":
            window.setTimeout(lambda: state.on_first(root, ".join-card", "scrollIntoView"), 60)
            if not self.name_box.text:
                window.setTimeout(lambda: state.focus(self.name_box), 90)
        if getattr(window, "MCN", None) is not None:
            window.MCN.pictures(self.dom_nodes["pics"])
        window.setTimeout(self._shop, 400)

    def _shop(self):
        if anvil.js.get_dom_node(self).isConnected:
            self._prices(mc.shop())

    def _prices(self, shop):
        self.price_box.visible = bool(shop["on"])
        if not shop["on"]:
            return
        for code, node in (("night", "p_night"), ("event", "p_event")):
            p = shop["products"][code]
            self.dom_nodes[node + "_t"].textContent = p["name"]
            self.dom_nodes[node].textContent = p["description"]
        self.dom_nodes["p_event_a"].textContent = "$%g, plan it" % shop["products"]["event"]["price"]
        self._night = shop["night"]
        anvil.js.get_dom_node(self.buy_night).textContent = "You have it" if self._night else "$%g, get it" % shop["products"]["night"]["price"]

    def buy_night_click(self, event):
        if self._night:
            return
        from ...Dialogs.Buy import Buy
        alert(Buy(product="night"), buttons=[], role="app-dialog", title="Night pack")

    def scroll_to_watch(self):
        anvil.js.get_dom_node(self.watch).scrollIntoView()

    # ---- start or join
    def _set_mode(self, mode):
        self.mode = mode
        self.tab_create.classes["on"] = mode == "create"
        self.tab_join.classes["on"] = mode == "join"
        self.code_row.visible = mode == "join"
        self.go_button.text = "Start a camp" if mode == "create" else "Join camp"

    # ---- with a camera, as a phone beside the big screen, or as the big screen
    def _set_kind(self, kind):
        self.kind = kind
        for k, b in (("", self.k_call), ("phone", self.k_phone), ("screen", self.k_screen)):
            b.classes["on"] = k == kind
            state.set_attr(b, "aria-pressed", "true" if k == kind else "false")
        self._kind_note()

    def k_call_click(self, event):
        self._set_kind("")

    def k_phone_click(self, event):
        self._set_kind("phone")

    def k_screen_click(self, event):
        self._set_kind("screen")

    def _kind_note(self):
        self.kind_note.text = {"phone": "This phone needs no camera and makes no sound.",
                               "screen": "Your browser will ask for the room's camera and microphone. Everybody in the room also joins with a phone."
                               }.get(self.kind, "Your browser will ask for your camera and microphone.")

    def tab_create_click(self, event):
        self._set_mode("create")

    def tab_join_click(self, event):
        self._set_mode("join")
        state.focus(self.code_box)

    @handle("code_box", "change")
    def code_box_change(self, **event_args):
        clean = re.sub(r"[^A-Z]", "", (self.code_box.text or "").upper())[:6]
        if clean != self.code_box.text:
            self.code_box.text = clean

    @handle("name_box", "pressed_enter")
    def name_box_pressed_enter(self, **event_args):
        self.go_button_click()

    @handle("code_box", "pressed_enter")
    def code_box_pressed_enter(self, **event_args):
        self.go_button_click()

    @handle("go_button", "click")
    def go_button_click(self, **event_args):
        if not self.go_button.enabled:
            return
        code = (self.code_box.text or "").strip().upper()
        if self.mode == "join" and len(code) not in (4, 6):   # camps from before December 2026 have 4 letters
            state.toast("Camp codes have 6 letters.", "error")
            state.focus(self.code_box)
            return
        self.go_button.enabled = False
        ok = mc.enter(self.mode, self.name_box.text or "", code if self.mode == "join" else "", self._status, kind=self.kind or None)
        if not ok:  # (on success the Room page has already replaced this one)
            self.go_button.enabled = True
            self._set_mode(self.mode)

    def _status(self, step):
        self.go_button.text = "Checking your camera…" if step == "camera" else "Walking to camp…"
