from anvil import *
from anvil.js import window

from ._anvil_designer import CampRoundTemplate
from ... import state

NAMES: list = ["Ana", "Bo", "Cleo", "Dev", "Esme"]
SEES = {"light": "a flashlight, switched on", "stick": "two marshmallows on a stick", "guitar": "a guitar",
        "rod": "a fishing rod with a fish on it", "mug": "a red mug", "map": "a map"}
ROUNDS: list = [
    {"q": "Somebody ate the last marshmallows.", "liar": 2, "who": (
        ("light", "I was reading in my tent. With a flashlight, like everybody."), ("guitar", "I was practising one song. All evening. Sorry about that."),
        ("stick", "Marshmallows? I haven't touched one all night."), ("rod", "I was down at the lake. Caught one!"), ("mug", "I made cocoa and minded my own business."))},
    {"q": "Somebody let the canoe drift away.", "liar": 0, "who": (
        ("rod", "The lake? I haven't been near the water all day."), ("mug", "I was in the kitchen, making tea."), ("light", "I was looking for my other shoe. In the dark, with this."),
        ("map", "I was planning tomorrow's hike."), ("stick", "I was here the whole time. Look, still toasting."))},
    {"q": "Somebody shone a light into every tent.", "liar": 3, "who": (
        ("map", "I was working out where north is."), ("stick", "I was toasting these two. Very slowly."), ("guitar", "I was playing. Ask anybody, they all heard it."),
        ("light", "Me? I don't even own a flashlight."), ("mug", "I was asleep until somebody lit up my tent. Now I need tea."))},
]


class CampRound(CampRoundTemplate):
    """The game in half a minute: pick a camper (in the 3D clearing or with a name button), compare the excuse with what
    they are holding, accuse one, see who it was. The picture is drawn by theme/assets/mc-nd.js (MCN.round)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._n = 0
        self._stage = None
        self._buttons = (self.n0, self.n1, self.n2, self.n3, self.n4)
        self._deal()

    @handle("", "show")
    def form_show(self, **event_args):
        kit = getattr(window, "MCN", None)
        if kit is not None and self._stage is None:
            self._stage = kit.round(self.dom_nodes["stage"], self._pick)
            self._stage.deal([w[0] for w in ROUNDS[self._n]["who"]])

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._stage is not None:
            self._stage.dispose()
            self._stage = None

    def _deal(self):
        self._picked, self._over = -1, False
        r = ROUNDS[self._n]
        self.dom_nodes["question"].textContent = r["q"]
        self.dom_nodes["line"].textContent = "One of these five is lying. Tap a camper and hear the excuse."
        self.dom_nodes["sees"].textContent = "Then compare it with what they are holding."
        self.accuse_button.visible = self.again_button.visible = False
        self._mark()
        if self._stage is not None:
            self._stage.deal([w[0] for w in r["who"]])

    def _mark(self):
        for i, b in enumerate(self._buttons):
            b.classes["on"] = i == self._picked
            state.set_attr(b, "aria-pressed", "true" if i == self._picked else "false")

    def _pick(self, i):
        if self._over:
            return
        i = int(i)
        self._picked = i
        prop, says = ROUNDS[self._n]["who"][i]
        self.dom_nodes["line"].textContent = "%s: \u201c%s\u201d" % (NAMES[i], says)
        self.dom_nodes["sees"].textContent = "In their hand: %s." % SEES[prop]
        self.accuse_button.text = "Accuse %s" % NAMES[i]
        self.accuse_button.visible = True
        self._mark()
        if self._stage is not None:
            self._stage.select(i)

    @handle("accuse_button", "click")
    def accuse_button_click(self, **event_args):
        r = ROUNDS[self._n]
        liar = r["liar"]
        self._over = True
        right = self._picked == liar
        self.dom_nodes["line"].textContent = ("Caught! It was %s all along." % NAMES[liar] if right else
                                              "It wasn't %s. It was %s, and they got away with it." % (NAMES[self._picked], NAMES[liar]))
        self.dom_nodes["sees"].textContent = "Now picture this with your friends on camera, and nobody holding a clue."
        self.accuse_button.visible = False
        self.again_button.visible = True
        if self._stage is not None:
            self._stage.reveal(self._picked, liar)

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self._n = (self._n + 1) % len(ROUNDS)
        self._deal()

    def n0_click(self, event):
        self._pick(0)

    def n1_click(self, event):
        self._pick(1)

    def n2_click(self, event):
        self._pick(2)

    def n3_click(self, event):
        self._pick(3)

    def n4_click(self, event):
        self._pick(4)
