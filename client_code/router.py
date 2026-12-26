"""Page addresses -> page Forms (open_form). Players have no accounts:

    ""  / #home         the home page (start a camp or join one)
    #BCDFGH             a camp's invite link: the home page with "Join with a code" open and the code filled in (camps
                        made before December 2026 have 4 letters). #BCDFGH/phone and /screen: for people in one room
    #practice           three minutes alone with four robots
    #plan               plan a team evening; #event/<link> its invite, #event/<link>/<owner secret> to move or delete it
    #team               season score; #team/<link>, #team/<link>/<owner secret>
    #pass/<session>     what somebody bought, for that person
    #admin              sales (needs an admin account)
    #watch              the home page, scrolled to the video
    #legal, #legal/x    the Privacy & Terms kit opens its own page over the current one (nothing to do here)
    (the camp)          Pages/Room has no address of its own: once you're in, the address is the camp's invite link
                        (#ABCD, set by the engine) and stays while you play; reloading lands on the join form again
                        ("press Join camp: you keep your seat and your role").
"""
import re

import anvil
import anvil.js
from anvil.js import window

from . import mc

TITLE = "Mafia Camp: a video party game of Mafia for 3 to 10 friends"
PAGES = {"plan": "Plan a team game evening", "event": "Game evening", "team": "Season score", "practice": "Practise Mafia with robots",
         "pass": "Your purchase", "admin": "Admin"}
_r: dict = {"listening": False, "page": ""}


def parse(hash_text):
    h = (hash_text or "").lstrip("#").lstrip("!").lstrip("/").split("?")[0]
    parts = [window.decodeURIComponent(p) for p in h.split("/") if p]
    return (parts[0] if parts else ""), parts[1:]


def current():
    return _r["page"]


def show():
    """Open the page for the current address."""
    name, args = parse(window.location.hash)
    if name == "legal" and _r["page"]:
        return  # the Privacy & Terms page draws itself over whatever is open
    if mc.in_room():
        return  # in a camp the address is the camp's invite link: nothing to open
    # lower-case words are pages; invite links are upper case (#BCDFGH), but any case works
    known = name in PAGES or name == "home"
    code = name.upper() if not known and re.match(r"^([A-Za-z]{4}|[A-Za-z]{6})$", name or "") else ""
    window.UI_READY = False
    window.document.title = PAGES[name] + " | Mafia Camp" if name in PAGES else TITLE
    page = _page(name, args, code)
    _r["page"] = name if name in PAGES else "home"
    mc.E.homeSky()
    anvil.open_form(page)
    page.layout.refresh(_r["page"])
    window.scrollTo(0, 0)
    window.UI_READY = True  # tests and screenshots wait for this
    if name == "watch":
        page.scroll_to_watch()


def _page(name, args, code):
    a = (args + ["", ""])[:2]
    if name == "plan":
        from .Pages.Planner import Planner
        return Planner()
    if name == "practice":
        from .Pages.Practice import Practice
        return Practice()
    if name == "event" and a[0]:
        from .Pages.Event import Event
        return Event(link=a[0], owner=a[1])
    if name == "team":
        from .Pages.Team import Team
        return Team(link=a[0], owner=a[1])
    if name == "pass" and a[0]:
        from .Pages.Pass import Pass
        return Pass(session=a[0])
    if name == "admin":
        from .Pages.Admin import Admin
        return Admin()
    from .Pages.Home import Home
    return Home(code=code, kind=a[0] if code and a[0] in ("phone", "screen") else "")


def open_room():
    """Called through the engine once this browser is in a camp (create or join worked)."""
    window.UI_READY = False
    v = mc.view() or {}
    window.document.title = "Practice | Mafia Camp" if v.get("practice") else "Camp %s | %s" % (v.get("code") or "", mc.words(v)["brand"])
    from .Pages.Room import Room
    page = Room()
    _r["page"] = "room"
    anvil.open_form(page)
    page.layout.refresh("room")
    window.scrollTo(0, 0)
    window.UI_READY = True


def go_home():
    """Back to the home page (after leaving a camp: the engine has already cleared the address)."""
    show()


def _on_hash(event):
    show()


def _on_click(event):
    """In-app links (<a href="#watch">) only change the hash. Anvil puts a <base href> in the page, so the browser
    would resolve "#watch" against the bare app address and reload the whole app whenever the visitor arrived with
    a query string (?utm_source=...)."""
    if event.defaultPrevented or event.button or event.ctrlKey or event.metaKey or event.shiftKey or event.altKey:
        return
    target = event.target
    link = target.closest("a[href^='#']") if target and getattr(target, "closest", None) else None
    if not link or link.getAttribute("target"):
        return
    event.preventDefault()
    window.location.hash = link.getAttribute("href")


def start():
    if not _r["listening"]:
        window.addEventListener("hashchange", anvil.js.report_exceptions(_on_hash))
        window.document.addEventListener("click", anvil.js.report_exceptions(_on_click))
        _r["listening"] = True
    show()
