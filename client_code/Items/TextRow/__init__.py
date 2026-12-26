from anvil import *

from ._anvil_designer import TextRowTemplate


class TextRow(TextRowTemplate):
    """A line with a title, a sentence and something short at the end: the agenda, the time zones, robot talk."""

    def __init__(self, **properties):
        super().__init__(**properties)
