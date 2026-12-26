/* Mafia Camp's words per kind of night (theme + work-safe setting), for the panels and the tiles. Plain JSON on
   purpose: tools/testing/test_stories.py reads it. The news and the narrator are in server_code/stories.py. */
window.MC_STORIES = {
 "camp": {
  "title": "Summer camp",
  "icon": "🏕️",
  "blurb": "The classic: a lake, a campfire and the Mafia.",
  "bad": "the Mafia",
  "Bad": "The Mafia",
  "bad_one": "Mafia",
  "is_bad": "is Mafia!",
  "is_ok": "is innocent.",
  "tag_bad": "Mafia!",
  "tag_ok": "Innocent",
  "people": "campers",
  "Town": "The Campers",
  "ghost": "ghost",
  "ghosts": "ghosts",
  "Ghosts": "Ghosts",
  "gi": "👻",
  "home": "goes home",
  "brand": "Mafia Camp",
  "roles": {
   "mafia": {
    "name": "The Mafia",
    "icon": "🔪",
    "side": "mafia",
    "short": "Pick a victim each night. Act innocent by day.",
    "long": "Each night you and your partners choose one camper to get rid of. At night only the Mafia can see and hear each other. By day, blend in. You win when the Mafia are as many as everyone else."
   },
   "nurse": {
    "name": "Camp Nurse",
    "icon": "🩹",
    "side": "town",
    "short": "Protect one camper each night.",
    "long": "Each night pick someone to protect, yourself included. If the Mafia attack them, they survive. Not the same person two nights in a row. You win with the Campers."
   },
   "ranger": {
    "name": "The Ranger",
    "icon": "🔦",
    "side": "town",
    "short": "Investigate one camper each night.",
    "long": "Each night shine your flashlight on someone. At dawn you learn whether they are Mafia. Share it carefully: the Mafia will come for you. You win with the Campers."
   },
   "camper": {
    "name": "Camper",
    "icon": "🏕️",
    "side": "town",
    "short": "Find the Mafia and vote them out.",
    "long": "No night job: you sleep. By day, listen, ask questions and vote. You win when every Mafia member has been sent home."
   },
   "prankster": {
    "name": "The Prankster",
    "icon": "🤡",
    "side": "alone",
    "short": "Get yourself voted out by day.",
    "long": "You win alone if the camp votes you out during the day. Be just suspicious enough. If the Mafia get you at night, you lose."
   }
  },
  "verbs": {
   "mafia": "🔪 Target",
   "nurse": "🩹 Protect",
   "ranger": "🔦 Check"
  },
  "chosen": {
   "mafia": "Your target",
   "nurse": "Protected",
   "ranger": "Checking"
  },
  "pick_title": "🔪 Pick tonight's victim",
  "last_one": "You are the last of the Mafia. Tap the camper you want gone.",
  "agree": "✓ The Mafia agree: %s.",
  "nobody": "No target yet. If nobody picks, nobody is attacked.",
  "nurse_title": "🩹 Who needs protecting?",
  "ranger_title": "🔦 Shine your flashlight",
  "ranger_sub": "Tap a tile to investigate. At dawn you will know if they are Mafia.",
  "sleep": "Your camera and mic are off to everyone until morning. Something is moving in the woods…",
  "wins": {
   "town": "🏕️ The Campers win!",
   "mafia": "🔪 The Mafia win!",
   "prankster": "🤡 The Prankster wins!"
  },
  "rule_night": "🌙 Night: cameras and mics go dark. The Mafia pick a victim, the Nurse protects someone, the Ranger investigates someone.",
  "rule_dawn": "🌅 Dawn: find out who was attacked.",
  "rule_out": "👻 Out of the game? Watch, whisper with the other ghosts, bet on who goes home next and choose a small twist for the day.",
  "phases": {}
 },
 "camp-safe": {
  "title": "Summer camp",
  "icon": "🏕️",
  "blurb": "A lake, a campfire and somebody who takes the snacks.",
  "bad": "the Snack Thieves",
  "Bad": "The Snack Thieves",
  "bad_one": "a Snack Thief",
  "is_bad": "is a Snack Thief!",
  "is_ok": "has nothing to hide.",
  "tag_bad": "Found!",
  "tag_ok": "All clear",
  "people": "campers",
  "Town": "The Campers",
  "ghost": "lookout",
  "ghosts": "lookouts",
  "Ghosts": "Lookouts",
  "gi": "🔭",
  "home": "goes home",
  "brand": "Camp night",
  "roles": {
   "mafia": {
    "name": "Snack Thief",
    "icon": "🦝",
    "side": "mafia",
    "short": "Empty one cooler each night. Look hungry by day.",
    "long": "Each night you and your partners choose whose snacks disappear. That camper goes home for a sandwich. At night only the Snack Thieves can see and hear each other. By day, blend in. You win when you are as many as everyone else."
   },
   "nurse": {
    "name": "Snack Keeper",
    "icon": "🧺",
    "side": "town",
    "short": "Lock one cooler each night.",
    "long": "Each night pick whose cooler you lock, yours included. If the Snack Thieves pick the same one, nothing is taken. Not the same person two nights in a row. You win with the Campers."
   },
   "ranger": {
    "name": "The Ranger",
    "icon": "🔦",
    "side": "town",
    "short": "Check one camper each night.",
    "long": "Each night shine your flashlight on someone. At dawn you learn whether they are a Snack Thief. Share it carefully. You win with the Campers."
   },
   "camper": {
    "name": "Camper",
    "icon": "🏕️",
    "side": "town",
    "short": "Find the Snack Thieves and vote them out.",
    "long": "No night job: you sleep. By day, listen, ask questions and vote. You win when every Snack Thief has been sent home."
   },
   "prankster": {
    "name": "The Joker",
    "icon": "🤡",
    "side": "alone",
    "short": "Get yourself voted out by day.",
    "long": "You win alone if the group votes you out during the day. Be just odd enough to notice."
   }
  },
  "verbs": {
   "mafia": "🦝 Empty",
   "nurse": "🧺 Lock",
   "ranger": "🔦 Check"
  },
  "chosen": {
   "mafia": "Your pick",
   "nurse": "Locked",
   "ranger": "Checking"
  },
  "pick_title": "🦝 Whose snacks tonight?",
  "last_one": "You are the last Snack Thief. Tap the camper whose cooler you want.",
  "agree": "✓ You all agree: %s.",
  "nobody": "Nobody picked yet. If you don't pick, nothing happens tonight.",
  "nurse_title": "🧺 Who are you looking after tonight?",
  "ranger_title": "🔦 Who do you want to check?",
  "ranger_sub": "Tap a tile. In the morning you will know if they are a Snack Thief.",
  "sleep": "Your camera and mic are off to everyone until morning. Something is rustling near the pantry…",
  "wins": {
   "town": "🏕️ The Campers win!",
   "mafia": "🦝 The Snack Thieves win!",
   "prankster": "🤡 The Joker wins!"
  },
  "rule_night": "🌙 Night: cameras and mics go dark. The Snack Thieves pick a cooler, the Snack Keeper locks one, the Ranger checks someone.",
  "rule_dawn": "🌅 Dawn: find out whose snacks are gone.",
  "rule_out": "🔭 Out of the round? You are a lookout: watch, talk with the other lookouts, bet on who goes next and choose a small twist for the day.",
  "phases": {}
 },
 "office": {
  "title": "Late at the office",
  "icon": "🏢",
  "blurb": "Twelfth floor, after hours. Somebody works for the competition.",
  "bad": "the Moles",
  "Bad": "The Moles",
  "bad_one": "a Mole",
  "is_bad": "is a Mole!",
  "is_ok": "has nothing to hide.",
  "tag_bad": "Found!",
  "tag_ok": "All clear",
  "people": "colleagues",
  "Town": "The Colleagues",
  "ghost": "lookout",
  "ghosts": "lookouts",
  "Ghosts": "Lookouts",
  "gi": "🔭",
  "home": "goes on a long lunch",
  "brand": "Camp night",
  "roles": {
   "mafia": {
    "name": "Mole",
    "icon": "🕵️",
    "side": "mafia",
    "short": "Book one colleague into an endless meeting each night.",
    "long": "Each night you and your partners choose who gets invited to a meeting that never ends. At night only the Moles can see and hear each other. By day, blend in. You win when you are as many as everyone else."
   },
   "nurse": {
    "name": "IT Support",
    "icon": "🖥️",
    "side": "town",
    "short": "Protect one calendar each night.",
    "long": "Each night pick whose calendar you lock, yours included. If the Moles pick the same one, the invitation bounces. Not the same person two nights in a row. You win with the Colleagues."
   },
   "ranger": {
    "name": "The Auditor",
    "icon": "🔎",
    "side": "town",
    "short": "Check one colleague each night.",
    "long": "Each night look into someone's files. In the morning you learn whether they are a Mole. Share it carefully. You win with the Colleagues."
   },
   "camper": {
    "name": "Colleague",
    "icon": "☕",
    "side": "town",
    "short": "Find the Moles and vote them out.",
    "long": "No night job: you go home on time. By day, listen, ask questions and vote. You win when every Mole is on a long lunch."
   },
   "prankster": {
    "name": "The Joker",
    "icon": "🎈",
    "side": "alone",
    "short": "Get yourself voted out by day.",
    "long": "You win alone if the group votes you out during the day. Be just odd enough to notice."
   }
  },
  "verbs": {
   "mafia": "🕵️ Invite",
   "nurse": "🖥️ Lock",
   "ranger": "🔎 Check"
  },
  "chosen": {
   "mafia": "Your pick",
   "nurse": "Locked",
   "ranger": "Checking"
  },
  "pick_title": "🕵️ Who gets the endless meeting?",
  "last_one": "You are the last Mole. Tap the colleague you want to invite.",
  "agree": "✓ You all agree: %s.",
  "nobody": "Nobody picked yet. If you don't pick, nothing happens tonight.",
  "nurse_title": "🖥️ Who are you looking after tonight?",
  "ranger_title": "🔎 Who do you want to check?",
  "ranger_sub": "Tap a tile. In the morning you will know if they are a Mole.",
  "sleep": "Your camera and mic are off to everyone until morning. Somebody is still using the printer…",
  "wins": {
   "town": "🏢 The Colleagues win!",
   "mafia": "🕵️ The Moles win!",
   "prankster": "🎈 The Joker wins!"
  },
  "rule_night": "🌙 After hours: cameras and mics go dark. The Moles send one endless invitation, IT Support locks a calendar, the Auditor checks someone.",
  "rule_dawn": "🌅 Morning: find out who is stuck in a meeting.",
  "rule_out": "🔭 Out of the round? You are a lookout: watch, talk with the other lookouts, bet on who goes next and choose a small twist for the day.",
  "phases": {
   "lobby": "Break room",
   "night": "After hours",
   "dawn": "Morning",
   "day": "Meeting"
  }
 },
 "cabin": {
  "title": "Winter cabin",
  "icon": "🏔️",
  "blurb": "Snow to the windows, one fire, and fox tracks at the door.",
  "bad": "the Frost Foxes",
  "Bad": "The Frost Foxes",
  "bad_one": "a Frost Fox",
  "is_bad": "is a Frost Fox!",
  "is_ok": "has nothing to hide.",
  "tag_bad": "Found!",
  "tag_ok": "All clear",
  "people": "guests",
  "Town": "The Guests",
  "ghost": "lookout",
  "ghosts": "lookouts",
  "Ghosts": "Lookouts",
  "gi": "🔭",
  "home": "takes the sleigh",
  "brand": "Camp night",
  "roles": {
   "mafia": {
    "name": "Frost Fox",
    "icon": "🦊",
    "side": "mafia",
    "short": "Snow somebody in each night. Look warm by day.",
    "long": "Each night you and your partners choose who gets snowed in. At night only the Frost Foxes can see and hear each other. By day, blend in. You win when you are as many as everyone else."
   },
   "nurse": {
    "name": "Fire Keeper",
    "icon": "🔥",
    "side": "town",
    "short": "Keep one door clear each night.",
    "long": "Each night pick whose door you keep clear, yours included. If the Frost Foxes pick the same one, the snow melts. Not the same person two nights in a row. You win with the Guests."
   },
   "ranger": {
    "name": "The Tracker",
    "icon": "🐾",
    "side": "town",
    "short": "Follow one trail each night.",
    "long": "Each night follow someone's tracks. In the morning you learn whether they are a Frost Fox. Share it carefully. You win with the Guests."
   },
   "camper": {
    "name": "Guest",
    "icon": "🧣",
    "side": "town",
    "short": "Find the Frost Foxes and vote them out.",
    "long": "No night job: you sleep by the fire. By day, listen, ask questions and vote. You win when every Frost Fox has left the cabin."
   },
   "prankster": {
    "name": "The Jester",
    "icon": "⛄",
    "side": "alone",
    "short": "Get yourself voted out by day.",
    "long": "You win alone if the group votes you out during the day. Be just odd enough to notice."
   }
  },
  "verbs": {
   "mafia": "🦊 Snow in",
   "nurse": "🔥 Keep clear",
   "ranger": "🐾 Check"
  },
  "chosen": {
   "mafia": "Your pick",
   "nurse": "Kept clear",
   "ranger": "Checking"
  },
  "pick_title": "🦊 Who gets snowed in tonight?",
  "last_one": "You are the last Frost Fox. Tap the guest you want snowed in.",
  "agree": "✓ You all agree: %s.",
  "nobody": "Nobody picked yet. If you don't pick, nothing happens tonight.",
  "nurse_title": "🔥 Who are you looking after tonight?",
  "ranger_title": "🐾 Who do you want to check?",
  "ranger_sub": "Tap a tile. In the morning you will know if they are a Frost Fox.",
  "sleep": "Your camera and mic are off to everyone until morning. Something soft is walking on the roof…",
  "wins": {
   "town": "🏔️ The Guests win!",
   "mafia": "🦊 The Frost Foxes win!",
   "prankster": "⛄ The Jester wins!"
  },
  "rule_night": "🌙 Night: cameras and mics go dark. The Frost Foxes snow somebody in, the Fire Keeper keeps one door clear, the Tracker follows someone.",
  "rule_dawn": "🌅 Dawn: find out who is snowed in.",
  "rule_out": "🔭 Out of the round? You are a lookout: watch, talk with the other lookouts, bet on who goes next and choose a small twist for the day.",
  "phases": {
   "lobby": "Fireside"
  }
 },
 "train": {
  "title": "Haunted train",
  "icon": "🚂",
  "blurb": "The midnight train has more passengers than tickets.",
  "bad": "the Phantoms",
  "Bad": "The Phantoms",
  "bad_one": "a Phantom",
  "is_bad": "is a Phantom!",
  "is_ok": "has nothing to hide.",
  "tag_bad": "Found!",
  "tag_ok": "All clear",
  "people": "passengers",
  "Town": "The Passengers",
  "ghost": "lookout",
  "ghosts": "lookouts",
  "Ghosts": "Lookouts",
  "gi": "🔭",
  "home": "gets off the train",
  "brand": "Camp night",
  "roles": {
   "mafia": {
    "name": "Phantom",
    "icon": "🎩",
    "side": "mafia",
    "short": "Open one wrong door each night. Look solid by day.",
    "long": "Each night you and your partners choose who opens the wrong door. At night only the Phantoms can see and hear each other. By day, blend in. You win when you are as many as everyone else."
   },
   "nurse": {
    "name": "The Conductor",
    "icon": "🎫",
    "side": "town",
    "short": "Lock one compartment each night.",
    "long": "Each night pick whose compartment you lock, yours included. If the Phantoms pick the same one, the door stays shut. Not the same person two nights in a row. You win with the Passengers."
   },
   "ranger": {
    "name": "The Lantern Keeper",
    "icon": "🏮",
    "side": "town",
    "short": "Light up one passenger each night.",
    "long": "Each night hold your lantern up to someone. In the morning you learn whether they are a Phantom. Share it carefully. You win with the Passengers."
   },
   "camper": {
    "name": "Passenger",
    "icon": "🧳",
    "side": "town",
    "short": "Find the Phantoms and vote them out.",
    "long": "No night job: you doze off. By day, listen, ask questions and vote. You win when every Phantom is off the train."
   },
   "prankster": {
    "name": "The Trickster",
    "icon": "🃏",
    "side": "alone",
    "short": "Get yourself voted out by day.",
    "long": "You win alone if the group votes you out during the day. Be just odd enough to notice."
   }
  },
  "verbs": {
   "mafia": "🎩 Open door",
   "nurse": "🎫 Lock",
   "ranger": "🏮 Check"
  },
  "chosen": {
   "mafia": "Your pick",
   "nurse": "Locked",
   "ranger": "Checking"
  },
  "pick_title": "🎩 Who opens the wrong door?",
  "last_one": "You are the last Phantom. Tap the passenger you want.",
  "agree": "✓ You all agree: %s.",
  "nobody": "Nobody picked yet. If you don't pick, nothing happens tonight.",
  "nurse_title": "🎫 Who are you looking after tonight?",
  "ranger_title": "🏮 Who do you want to check?",
  "ranger_sub": "Tap a tile. In the morning you will know if they are a Phantom.",
  "sleep": "Your camera and mic are off to everyone until morning. A door creaks two coaches down…",
  "wins": {
   "town": "🚂 The Passengers win!",
   "mafia": "🎩 The Phantoms win!",
   "prankster": "🃏 The Trickster wins!"
  },
  "rule_night": "🌙 Night: cameras and mics go dark. The Phantoms open a wrong door, the Conductor locks one, the Lantern Keeper lights somebody up.",
  "rule_dawn": "🌅 Dawn: find out who is missing from their seat.",
  "rule_out": "🔭 Out of the round? You are a lookout: watch, talk with the other lookouts, bet on who goes next and choose a small twist for the day.",
  "phases": {
   "lobby": "Platform",
   "night": "Tunnel"
  }
 }
};
