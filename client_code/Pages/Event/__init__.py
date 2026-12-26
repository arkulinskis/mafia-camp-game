import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import EventTemplate
from ... import mc, state

MINUTES = {1: 30, 2: 45, 3: 60}


class Event(EventTemplate):
    """#event/<link>: the one invite of a team evening. Everybody picks a name and is seated in the emptiest camp;
    #event/<link>/<owner secret> can also move or delete it. The evening itself runs in Pages/Room."""

    def __init__(self, link="", owner="", **properties):
        super().__init__(**properties)
        self._link, self._owner = link, owner
        self._camp, self._timer = None, 0
        self.name_box.text = mc.saved("name")
        state.set_control_attr(self.name_box, "maxlength", 16)
        self.camp_chips.add_event_handler("x-pick", self._pick)
        self.kind = ""
        self._set_kind("")
        self._load()

    @handle("", "show")
    def form_show(self, **event_args):
        self._timer = window.setInterval(self._load, 15000)

    @handle("", "hide")
    def form_hide(self, **event_args):
        window.clearInterval(self._timer)

    def _load(self):
        e = mc.api("event_view", quiet=True, link=self._link)
        if not e and mc.api_error()[0] == "network" and getattr(self, "_e", None):
            return   # a hiccup: keep what is on the screen
        self._e = e
        self.found.visible = bool(e)
        if not e:
            self.dom_nodes["title"].textContent = "This evening is gone"
            self.when.text = mc.api_error()[1]
            return
        self.dom_nodes["title"].textContent = e["name"]
        self.when.text = "%s, on your clock. %d %s, about %d minutes." % (
            window.MCN.when(e["starts"]), e["rounds"], "round" if e["rounds"] == 1 else "rounds", MINUTES[e["rounds"]])
        variant = "camp-safe" if e["theme"] == "camp" and e["safe"] else e["theme"]
        self._title = mc.STORIES[variant]["title"]
        if getattr(window, "MCN", None) is not None:
            window.MCN.backdrop(anvil.js.get_dom_node(self.root), json.dumps({"theme": e["theme"], "sky": state.sky(), "people": 0}))
        camps = e["camps"]
        self.board.items = camps
        self.board_box.visible = len(camps) > 1
        self.camp_row.visible = len(camps) > 1
        if len(camps) > 1:
            key = state.focus_key()
            self.camp_chips.items = [{"key": "camp", "value": "any", "label": "Anywhere", "on": self._camp is None}] + [
                {"key": "camp", "value": c["camp"], "label": "%s (%d)" % (c["name"], c["people"]), "on": self._camp == c["camp"]} for c in camps]
            state.refocus(self.camp_chips, key)
        wait = e["wait"]
        self.go_button.enabled = wait == 0
        self.go_button.text = "Join the evening" if wait == 0 else "Doors open 30 minutes before the start"
        self.owner_box.visible = bool(self._owner)
        self.move_button.enabled = not any(c["phase"] for c in camps)

    def _pick(self, key, value, **event_args):
        self._camp = None if value == "any" else value
        self._load()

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
        self.kind_note.text = {"phone": "This phone needs no camera and makes no sound. Choose the same camp as your big screen.",
                               "screen": "Your browser will ask for the room's camera and microphone. People in the room join with their phones, in the same camp."
                               }.get(self.kind, "Your browser will ask for your camera and microphone. Joining without a camera works too.")

    @handle("go_button", "click")
    def go_button_click(self, **event_args):
        self.go_button.enabled = False
        if not mc.enter("event_join", self.name_box.text or "", "", None, link=self._link, camp=self._camp, kind=self.kind or None):
            self.go_button.enabled = True

    @handle("ics_button", "click")
    def ics_button_click(self, **event_args):
        e = self._e
        window.MCN.ics(e["name"], e["starts"], MINUTES[e["rounds"]], mc.link("event", self._link))

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        mc.copy("%s\n%s UTC\n%s" % (self._e["name"], self._e["starts"][:16].replace("T", " "), mc.link("event", self._link)), "Invite copied.")

    @handle("move_button", "click")
    def move_button_click(self, **event_args):
        starts = window.MCN.utc(self.dom_nodes["day"].value, self.dom_nodes["time"].value, "")
        if not starts:
            state.toast("Choose a new day and a time first.", "error")
            return
        if mc.api("event_change", owner=self._link.split(".")[0] + "." + self._owner, starts=starts):
            state.toast("Moved. The link stays the same, so tell everybody the new time.")
            self._load()

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Delete this evening? The link stops working for everybody.", buttons=[("Keep it", False), ("Delete", True)]):
            if mc.api("event_change", owner=self._link.split(".")[0] + "." + self._owner, delete=True):
                state.toast("Deleted.")
                window.location.hash = "#plan"
