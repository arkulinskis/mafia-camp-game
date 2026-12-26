from anvil import *

from ._anvil_designer import RoleLineTemplate


class RoleLine(RoleLineTemplate):
    """One role in the rules. item = a role of mc-stories.js."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["icon"].textContent = self.item["icon"]
