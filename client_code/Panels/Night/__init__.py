from anvil import *

from ._anvil_designer import NightTemplate
from ... import mc, state


class Night(NightTemplate):
    """Night: the Mafia pick a victim, the Nurse protects, the Ranger checks (all by tapping tiles); everyone else
    sleeps. Ghosts watch the Mafia."""

    def __init__(self, **properties):
        super().__init__(**properties)
        state.heading(self.title, 2)
        state.heading(self.sleep_title, 2)
        state.live(self.note)

    def update(self, v):
        my = v.get("my") or {}
        role = my.get("role")
        day = v.get("day", 0)
        w = mc.words(v)
        name = lambda pid: mc.name_of(v, pid)  # noqa: E731
        self.twists.show_for(v)
        screen = my.get("kind") == "screen"
        sleeping = screen or my.get("alive") and not my.get("ghost") and role not in ("mafia", "nurse", "ranger")
        self.sleep.visible = bool(sleeping)
        self.job.visible = not sleeping
        self.note.visible = True
        self.notebook.show_for(v)
        ok = False
        if sleeping:
            r = w["roles"].get(role or "")
            if screen:
                self.sleep_title.text = "Night %d: eyes on your phones" % day
                self.sleep_sub.text = "This screen is dark and silent until morning. If you have a job tonight, your phone tells you."
                return
            self.sleep_title.text = "Night %d: you are asleep" % day
            self.sleep_sub.text = ((r["icon"] + " ") if r else "") + \
                (w["sleep"] if my.get("kind") != "phone" and not v.get("practice") else "Nothing to do for you tonight. Keep a sleepy face.")
            return
        if not my.get("alive") or my.get("ghost"):
            self.title.text = "Night %d" % day
            self.sub.text = ("Everybody else is asleep. You can watch %s (%s) choose."
                             % (w["bad"], ", ".join(name(p) for p in (my.get("team") or []))))
            self.note.visible = False
        elif role == "mafia":
            team = my.get("team") or []
            partners = [p for p in team if p != v.get("me") and mc.by_pid(v, p).get("alive")]
            picks = my.get("picks") or {}
            agree = [picks.get(p) for p in team if mc.by_pid(v, p).get("alive")]
            same = bool(agree) and all(x and x == agree[0] for x in agree)
            self.title.text = w["pick_title"]
            self.sub.text = ("Only your partners (%s) can see and hear you now. Agree on one name and tap their tile."
                             % ", ".join(name(p) for p in partners) if partners else
                             w["last_one"])
            if my.get("kind") == "phone" and partners:
                self.sub.text = "Your partners: %s. You sit in the room, so agree by tapping: you see each other's picks." % ", ".join(name(p) for p in partners)
            if my.get("pick"):
                ok = same
                self.note.text = (w["agree"] % name(agree[0]) if same else
                                  "You picked %s. %s" % (name(my["pick"]), "If you disagree, the most-picked name (or a coin flip) wins." if partners else ""))
            else:
                self.note.text = w["nobody"]
        elif role == "nurse":
            self.title.text = w["nurse_title"]
            self.sub.text = "Tap a tile. That person is safe tonight. You can pick yourself." + \
                (" Not %s again tonight." % name(my["nurse_last"]) if my.get("nurse_last") else "")
            ok = bool(my.get("pick"))
            self.note.text = "✓ You are watching over %s." % name(my["pick"]) if ok else "Nobody protected yet."
        else:
            self.title.text = w["ranger_title"]
            self.sub.text = w["ranger_sub"]
            ok = bool(my.get("pick"))
            self.note.text = "✓ Checking %s." % name(my["pick"]) if ok else "Nobody checked yet."
        self.note.role = ["note", "ok"] if ok else ["note"]
