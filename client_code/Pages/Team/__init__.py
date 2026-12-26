from anvil import *
from anvil.js import window

from ._anvil_designer import TeamTemplate
from ... import mc, state


class Team(TeamTemplate):
    """#team starts a season score; #team/<link> shows one; #team/<link>/<owner secret> can also delete it."""

    def __init__(self, link="", owner="", **properties):
        super().__init__(**properties)
        self._link, self._owner = link, owner
        self.name_box.text = mc.saved("name")
        state.set_control_attr(self.name_box, "maxlength", 16)
        self.scores.add_event_handler("x-forget", self._forget)
        self._show(mc.api("team_view", quiet=True, link=link) if link else None)

    def _show(self, t):
        self.found.visible = bool(t)
        self.new_button.visible = not t
        self.owner_box.visible = bool(self._owner)
        if not t:
            self.dom_nodes["title"].textContent = "That score is gone" if self._link else "A score for your regular group"
            self.about.text = (mc.api_error()[1] if self._link else
                               "Play again next month and see who is really good at this. Nicknames only, no accounts, a secret link, and an end date you choose.")
            return
        self.dom_nodes["title"].textContent = t["name"]
        self.about.text = "%d %s so far. This page deletes itself on %s." % (t["n_games"], "game" if t["n_games"] == 1 else "games", window.MCN.day(t["ends"]))
        self.scores.items = [{"name": s["name"], "points": str(s["points"]), "text": "%d played, %d won" % (s["games"], s["wins"])} for s in t["scores"]]

    def _forget(self, nick, **event_args):
        if confirm("Take %s off the score? The points are gone for good." % nick, buttons=[("Cancel", False), ("Remove", True)]):
            t = mc.api("team_forget", link=self._link, nick=nick)
            if t:
                self._show(t)

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        from ...Dialogs.TeamNew import TeamNew
        alert(TeamNew(), buttons=[], role="app-dialog", title="Start a season score")

    @handle("play_button", "click")
    def play_button_click(self, **event_args):
        self.play_button.enabled = False
        if not mc.enter("create", self.name_box.text or "", "", None, team=self._link):
            self.play_button.enabled = True

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        mc.copy(mc.link("team", self._link), "Link copied. Send it to your group.")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Delete this season and every nickname on it? This can't be undone.", buttons=[("Cancel", False), ("Delete", True)]):
            if mc.api("team_delete", owner=self._link.split(".")[0] + "." + self._owner):
                state.toast("Deleted.")
                window.location.hash = "#team"
