"""The words the server says, per kind of night: the news, the verdicts, the awards and the narrator.

A room's variant comes from two settings: theme (camp, office, cabin, train) and safe (the work-safe setting).
  camp        the classic game, exactly as it was
  camp-safe   the same camp, but the Mafia are snack thieves
  office / cabin / train   their own story; these are work-safe by themselves, with or without the switch
Role names and panel texts for the browser: theme/assets/mc-stories.js. tools/testing/test_stories.py checks that both
files use the same names and that no work-safe variant has a word from UNSAFE in it.
"""
import re

THEMES = ("camp", "office", "cabin", "train")
UNSAFE = re.compile(r"\b(mafia|kill|murder|dead|death|die[sd]?|dying|victim|blood|corpse|body|knife|stab|shoot|shot|gun|weapon|"
                    r"attack|hunt|ghost|drown|poison|hang(ed|ing)|strangl|suspect(ed)? dead|crime|assassin)|\U0001F52A|\U0001F47B|\U0001F480", re.I)

CAMP = {
  "place": "Camp Moonlake", "people": "campers", "person": "camper",
  "roles": {"mafia": "the Mafia", "nurse": "the Camp Nurse", "ranger": "the Ranger", "prankster": "the Prankster", "camper": "a Camper"},
  "start": "%d campers arrived at Camp Moonlake. One of them is secretly the Mafia.",
  "start_many": "%d campers arrived at Camp Moonlake. %d of them are secretly the Mafia.",
  "lasted": "Time is up, and somebody was never found out. The Mafia win this one!",
  "wins": {"town": "The Campers caught every last Mafia member. Camp is saved!",
           "mafia": "The Mafia outnumber the Campers. Camp Moonlake is theirs now.",
           "prankster": "The Prankster got themselves voted out. That was the plan all along!"},
  "outs": ["was found floating face-down in the canoe dock", "never came back from the midnight snack run",
           "was discovered tangled in the volleyball net", "vanished from the archery range without a trace",
           "was found in the arts-and-crafts cabin, glued to a lanyard",
           "went to check a noise behind the boathouse and didn't return",
           "was found under a pile of very suspicious s'mores", "got lost on the night hike. Permanently"],
  "saves": ["The Camp Nurse was up all night with a first-aid kit. Somebody owes them a s'more.",
            "Someone was attacked last night, but the Camp Nurse patched them up just in time.",
            "A scream at 3 a.m.... then the Camp Nurse's flashlight. Everyone survived!"],
  "quiet": ["A quiet night. Only the crickets were plotting.",
            "Nobody was attacked last night. The Mafia must have overslept."],
  "exiles": ["is sent home on the early bus", "is banished to the far side of the lake",
             "is put in a canoe and gently pushed away", "has to go home and explain this to their parents"],
  "spoken": "The camp has spoken", "undecided": "The camp couldn't decide", "at": "at camp",
  "award_liar0": "Mafia, and never got a single vote.", "award_liar": "Mafia, and still at camp at the end.",
  "award_eye": "Voted for the Mafia %s.", "award_hero": "Saved %s from the Mafia.",
  "award_hound": "The Ranger's flashlight found the Mafia.",
  "night_line": "Night falls. Cameras and microphones are off. If you have a job tonight, your screen tells you what to do.",
}

SAFE = {
  "camp-safe": {
    "place": "Camp Moonlake", "people": "campers", "person": "camper",
    "roles": {"mafia": "a Snack Thief", "nurse": "the Snack Keeper", "ranger": "the Ranger", "prankster": "the Joker", "camper": "a Camper"},
    "start": "%d campers arrived at Camp Moonlake. One of them is secretly a Snack Thief.",
    "start_many": "%d campers arrived at Camp Moonlake. %d of them are secretly Snack Thieves.",
    "lasted": "Time is up, and somebody was never found out. The Snack Thieves win this one!",
    "wins": {"town": "The Campers found every Snack Thief. The cookies are safe!",
             "mafia": "The Snack Thieves are the majority now. The cookie jar is theirs.",
             "prankster": "The Joker wanted to be voted out all along. Well played!"},
    "outs": ["found an empty cooler and went home for a sandwich", "lost all their marshmallows overnight and left in a huff",
             "woke up to a missing lunchbox and called a taxi", "followed a trail of crumbs all the way back to town",
             "had their trail mix taken, even the raisins, and went home", "can't start the day without breakfast and took the early bus"],
    "saves": ["Someone reached for a cooler last night, but the Snack Keeper had locked it. Everyone keeps their lunch!",
              "Footsteps at the pantry, then the Snack Keeper's lantern. Nothing is missing!"],
    "quiet": ["A quiet night. Every cookie is still there.", "Nothing was taken last night. The Snack Thieves must have overslept."],
    "exiles": ["takes the early bus home, waving", "gets a window seat on the bus and a packed lunch", "is sent home with a friendship bracelet"],
    "spoken": "The camp has spoken", "undecided": "The camp couldn't decide", "at": "at camp",
    "award_liar0": "A Snack Thief, and never got a single vote.", "award_liar": "A Snack Thief, and still at camp at the end.",
    "award_eye": "Voted for a Snack Thief %s.", "award_hero": "Saved the lunch of %s.", "award_hound": "The Ranger's flashlight found a Snack Thief.",
    "night_line": "Night falls. Cameras and microphones are off. If you have a job tonight, your screen tells you what to do.",
  },
  "office": {
    "place": "the office on the twelfth floor", "people": "colleagues", "person": "colleague",
    "roles": {"mafia": "a Mole", "nurse": "IT Support", "ranger": "the Auditor", "prankster": "the Joker", "camper": "a Colleague"},
    "start": "%d colleagues badge in on the twelfth floor. One of them is secretly a Mole from the competition.",
    "start_many": "%d colleagues badge in on the twelfth floor. %d of them are secretly Moles from the competition.",
    "lasted": "Time is up, and somebody was never found out. The Moles win this one!",
    "wins": {"town": "The Colleagues found every Mole. The secret cookie recipe is safe!",
             "mafia": "The Moles are the majority now. The coffee machine works for them.",
             "prankster": "The Joker wanted to be voted out all along. Early weekend!"},
    "outs": ["was invited to a meeting that never ends", "is stuck in the lift with the hold music",
             "got a new password rule and hasn't come back since", "was moved to a project nobody can explain",
             "went to refill the printer and is still there", "was added to four hundred e-mail threads overnight"],
    "saves": ["Someone tried to book a colleague into an endless meeting. IT Support declined it in time!",
              "A strange login at 3 a.m., then IT Support changed the password. Everyone is still here!"],
    "quiet": ["A quiet night. Only the printer was humming.", "Nothing happened after hours. The Moles must have gone home on time."],
    "exiles": ["is sent on a very long lunch break", "gets the rest of the week off", "is transferred to the beach office"],
    "spoken": "The meeting has decided", "undecided": "The meeting ended without a decision", "at": "in the office",
    "award_liar0": "A Mole, and never got a single vote.", "award_liar": "A Mole, and still in the office at the end.",
    "award_eye": "Voted for a Mole %s.", "award_hero": "Cancelled the endless meeting of %s.", "award_hound": "The Auditor found a Mole in the books.",
    "night_line": "The lights go out on the twelfth floor. Cameras and microphones are off. If you have a job tonight, your screen tells you what to do.",
  },
  "cabin": {
    "place": "the winter cabin", "people": "guests", "person": "guest",
    "roles": {"mafia": "a Frost Fox", "nurse": "the Fire Keeper", "ranger": "the Tracker", "prankster": "the Jester", "camper": "a Guest"},
    "start": "%d guests stamp the snow off their boots. One of them is secretly a Frost Fox.",
    "start_many": "%d guests stamp the snow off their boots. %d of them are secretly Frost Foxes.",
    "lasted": "Time is up, and somebody was never found out. The Frost Foxes win this one!",
    "wins": {"town": "The Guests found every Frost Fox. Hot chocolate for all!",
             "mafia": "The Frost Foxes are the majority now. They have the blankets and the good chairs.",
             "prankster": "The Jester wanted to be voted out all along. The snowmen applaud!"},
    "outs": ["is snowed in at the sauna until spring", "went out for firewood and joined a sledding team",
             "found their boots full of snow and moved to the hotel", "followed fox tracks to the village bakery and stayed there",
             "lost both mittens overnight and went home to knit new ones"],
    "saves": ["Snow was piling up against a door last night, but the Fire Keeper kept it clear. Everyone is at breakfast!",
              "Paw prints on the porch, then the Fire Keeper's lamp. All boots are dry!"],
    "quiet": ["A quiet night. Only the snow was busy.", "No new tracks this morning. The Frost Foxes must have stayed in bed."],
    "exiles": ["gets the first sleigh to the village", "is sent to the hotel with the heated pool", "leaves on skis, with a thermos of soup"],
    "spoken": "The cabin has decided", "undecided": "The cabin couldn't decide", "at": "in the cabin",
    "award_liar0": "A Frost Fox, and never got a single vote.", "award_liar": "A Frost Fox, and still in the cabin at the end.",
    "award_eye": "Voted for a Frost Fox %s.", "award_hero": "Kept the door clear for %s.", "award_hound": "The Tracker read the prints and found a Frost Fox.",
    "night_line": "The fire burns low and the snow keeps falling. Cameras and microphones are off. If you have a job tonight, your screen tells you what to do.",
  },
  "train": {
    "place": "the midnight train", "people": "passengers", "person": "passenger",
    "roles": {"mafia": "a Phantom", "nurse": "the Conductor", "ranger": "the Lantern Keeper", "prankster": "the Trickster", "camper": "a Passenger"},
    "start": "%d passengers board the midnight train. One of them is secretly a Phantom without a ticket.",
    "start_many": "%d passengers board the midnight train. %d of them are secretly Phantoms without a ticket.",
    "lasted": "Time is up, and somebody was never found out. The Phantoms win this one!",
    "wins": {"town": "The Passengers found every Phantom. Next stop: breakfast!",
             "mafia": "The Phantoms are the majority now. The train goes wherever they like.",
             "prankster": "The Trickster wanted to be voted out all along. The whistle blows for them!"},
    "outs": ["got off at a station that isn't on any map", "opened the wrong door and is now in yesterday's train",
             "followed the smell of toast to a dining car that doesn't exist", "is waiting on platform thirteen and a bit",
             "swapped seats with a coat and hasn't been seen since"],
    "saves": ["A door creaked in the night, but the Conductor had already locked it. Everyone is in their seat!",
              "A cold draught in coach four, then the Conductor's whistle. Nobody missed their stop!"],
    "quiet": ["A quiet night. Only the wheels were talking.", "All seats are taken this morning. The Phantoms must have missed the train."],
    "exiles": ["gets off at the next station, with a voucher", "is moved to the luggage car, which has a sofa", "changes to the slow train home"],
    "spoken": "The coach has decided", "undecided": "The coach couldn't decide", "at": "on the train",
    "award_liar0": "A Phantom, and never got a single vote.", "award_liar": "A Phantom, and still on the train at the end.",
    "award_eye": "Voted for a Phantom %s.", "award_hero": "Kept the right door locked for %s.", "award_hound": "The Lantern Keeper's light found a Phantom.",
    "night_line": "The lamps flicker and the train enters a tunnel. Cameras and microphones are off. If you have a job tonight, your screen tells you what to do.",
  },
}


def variant(settings):
  s = settings or {}
  theme = s.get("theme") if s.get("theme") in THEMES else "camp"
  if theme == "camp":
    return "camp-safe" if s.get("safe") else "camp"
  return theme


def of(settings):
  return SAFE.get(variant(settings), CAMP)


# what each of the narrator's lines is about never depends on a secret: only on the phase, the news and the timetable
def narrate(st, phase, v):
  """One line for the narrator (screen + the device's own voice), or None. v = plain facts from game._view."""
  day, people = v.get("day") or 1, st["people"]
  if phase == "lobby":
    if v.get("evening"):
      if v.get("waiting"):
        return "We need at least three %s to begin. The invite link still works, so give the others a nudge." % people
      return ("Welcome to %s. I'm your narrator, and nobody has to host tonight. Say hello, check your sound, and "
              "tell the others what you had for lunch. We begin when the clock runs out." % st["place"])
    return None
  if phase == "warmup":
    return "A practice vote, just to learn the buttons. Who here packs the best snacks? Tap their picture. It doesn't count for anything."
  if phase == "roles":
    return "Round %d. Look at your secret role now, and keep it to yourself." % (v.get("round") or 1)
  if phase == "night":
    return st["night_line"]
  if phase in ("dawn", "verdict"):
    return (("Good morning. " if phase == "dawn" else "") + (v.get("news") or "")).strip()
  if phase == "day":
    return ("Day %d. Everyone gets a short turn first. You can always pass." if v.get("turns") else "Day %d. Time to talk it over.") % day
  if phase == "vote":
    return "Time to vote. Tap a picture, or skip if you are not sure."
  if phase == "over":
    line = v.get("win") or "That was the round."
    if v.get("evening"):
      line += (" Have a look at the awards. The next round starts by itself." if v.get("more") else
               " That was the last round. Thank you all for playing, and good night.")
    return line
  return None
