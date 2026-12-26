# Mafia Camp

A video party game for 3 to 10 friends, built on [Anvil](https://anvil.works). Everyone joins one small-tile video call straight from the browser, gets a secret role, and plays Mafia (Werewolf) at Camp Moonlake: the Mafia strike at night, the camp argues it out on camera by day and votes someone onto the bus home.

## Features

- **No accounts.** Start a camp, share its 6-letter code or invite link (`…/#BCDFGH`), type a name, play. A reload keeps your seat and your role.
- **10-way video + voice, peer to peer.** Every browser connects directly to every other one with WebRTC. Anvil is the go-between: it passes each pair's one-time handshake notes (no outside signalling service). When a direct route is blocked (phones on mobile data, strict Wi-Fi), Cloudflare TURN relays the encrypted stream. Video is 320×240 at 15 fps, capped around 150–180 kbps per connection, so a full camp needs about 1.5 Mbps upload per person. Tested locally with 10 browsers: all 90 connections up in 4 seconds.
- **The call follows the game.** Each browser decides what it sends to whom (`RTCRtpSender.replaceTrack`):
  - lobby, role reveal, game over: everyone sees and hears everyone;
  - night: Campers go dark; the Mafia see and hear only each other (and the ghosts can watch them);
  - day: everyone alive is on camera;
  - ghosts (players who are out, and late joiners) talk only with other ghosts.
- **Roles:** the Mafia (1 for 3–5 players, 2 for 6–9, 3 for 10), Camp Nurse (protects one camper a night, not the same twice in a row), Ranger (investigates one camper a night), Campers, and an optional Prankster (7+, wins by getting voted out).
- **Phases:** roles → night → dawn (the news) → day (talk; "Ready to vote" with a majority skips ahead) → vote (open votes, live tallies on the tiles, ties and "skip" send nobody home) → verdict → … until the Campers or the Mafia win.
- **Hot seat (on by default):** each day starts with every living camper getting a short turn (8-20 s, seat order, the start rotates by day) to answer a prompt, their tile glowing; then open talk. Host switch in the lobby.
- **Ghost bets:** campers who are out tap a tile (or "nobody") to bet who the living send home; the verdict says how many ghosts saw it coming, and the Ghost Oracle shows their scores at game over.
- **Camp superlatives:** up to 4 awards at game over from what happened (Smoothest liar, Sharpest eye, Hero of the night, Bloodhound, Most suspected, Followed the crowd) plus "Copy the camp story" for the group chat.
- **Away-proof timing:** campers who are away (no poll for 20 s) don't hold up an early night end, the ready majority or the vote bell.
- **Host controls:** talk/night/vote times, reveal roles on death, Prankster on/off, skip ahead, send a player home, play again. If the host disappears, the longest-present player takes over.
- **Look:** the sky follows the game (dusk campfire, starry night, dawn, daylight), speaking glow on tiles, sleeping/ghost covers, phase chimes, confetti for the winners, a tent-under-the-moon icon and matching loading spinner. Phone first; desktop puts the panel beside the grid.
- **Kinds of night:** summer camp, late at the office, winter cabin, haunted train: same rules, own words, role names and 3D place (`server_code/stories.py`, generated copy for the browser in `theme/assets/mc-stories.js`). Work-safe words for the summer camp; the other three are always work-safe (`stories.UNSAFE` is the word list the tests check against).
- **An evening that runs by itself** (`server_code/nights.py`): welcome, practice vote, 1 to 3 rounds, awards, goodbye. No background job: `game._advance` moves on whenever anybody's browser asks. Company evening (`#plan`, `#event/<link>`): up to 5 camps of up to 10 side by side, one link, one scoreboard. A call can't be bigger than 10.
- **Practice** (`#practice`, `server_code/bots.py`): four labelled robots that follow the real rules, about three minutes, no camera.
- **Kind to quiet people:** pass a turn, ten seconds more, who is next, raise a hand, sit out without a reason. Nothing measures who talks.
- **Jobs for whoever is out:** bets, and a vote on a small twist for tomorrow (quick day, longer day, secret vote, kind words first).
- **One room, many phones:** `#CODE/screen` is the room's camera, microphone and speaker; `#CODE/phone` shows a secret role and votes, without any call, so there is no echo.
- **Season score** (`#team/<link>`): nicknames and points, no accounts, a secret link, an end date. **Rematch** keeps the people and deals new roles.
- **Picture story:** a drawn 20-second film of the game, saved on the device, only after everybody present agreed. Nothing of the call is ever recorded.
- **Sold once** (`server_code/items_config.py`, needs the App Secret `stripe_secret_key`; without it everything is free): Night pack and Company evening. The buyer keeps the link `#pass/<session>`.
- Privacy & Terms from the shared Arkvital legal kit (camera/mic, peer-to-peer video, Cloudflare relay, 24-hour camp clean-up).

## How it's built

Native Anvil Forms (Python + HTML templates) around one JavaScript engine for the call:

```
client_code/startup.py   connects the engine to the server (mc.setup), Privacy & Terms, then the page for the address
client_code/router.py    "" / #home = Pages/Home; #ABCD (an invite link) = Home with the code filled in; #watch
client_code/mc.py        the engine seen from Python: the server bridge (game.mc_api), the callbacks it uses
                         (toast, confirm, view, entered, left, dock, copy), the roles
client_code/Layouts/Shell  the sky, the home page's header and footer (hidden in a camp)
client_code/Pages/       Home (a round to try, start / join a camp), Room (the bar, the side panel, the story, the dock), Practice,
                         Planner, Event, Team, Pass, Admin
client_code/Panels/      the side panel per phase: Lobby, Warmup, Roles, Night, News (dawn + verdict), Day, Vote, Over
client_code/Components/  VideoGrid (the engine's tiles), Notebook (the Ranger's findings), Tally (the vote count)
client_code/Items/       StoryEvent, Chip (a setting), CheckRow, TallyRow, RevealRow; Dialogs/Invite
server_code/game.py      every game rule: one callable mc_api(action, payload_json)
theme/assets/mc-engine.js  the engine: camera + mic, the WebRTC mesh, handshake and night routing, the 2 s poll, the phase
                         clock, the video tiles (pick / vote / remove), sounds, music, confetti
theme/assets/app.css     the design (sky themes per phase), the design kit, Anvil components' look
theme/assets/mc-nd.js    everything drawn: the 3D round on the home page, one still picture per phase behind a camp (never a
                         3D loop during a call), the picture story, QR code, calendar file, time zones
tools/                   check.py (validator, JS, assets, server tests), ui_test.py (the real app in the Anvil App
                         Server: a whole game with two test campers, phone width, accessibility, design)
```

Tables: `rooms` (code, host, phase + timer, settings, the whole game as one simpleObject) and `players` (room, secret token, public pid, name, seat, call id, mic/cam state, last seen), and `signals` (one-time call set-up notes between two players, deleted when read or after 2 minutes). `evenings` (company evenings, deleted 14 days after the start), `teams` (season scores, deleted on their end date), `item_purchases` and `app_settings` (what was sold). Links carry a random secret; only its hash is stored. Camps untouched for 24 hours are deleted when a new camp starts.

## Opening it in Anvil

Anvil editor → Create app → **Clone from GitHub** → this repo's URL. After pulling a version with new tables, accept the **Schema Mismatch** alert with "The schema of the source code is correct".

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [Arkvital music library (ArkMusic)](https://arkvital-media.addanapp.workers.dev) | Outside web service | Background music: the user's licensed Audiio tracks, streamed from our own Cloudflare R2 bucket by a small shared player. |
| [Cloudflare Realtime TURN](https://developers.cloudflare.com/realtime/turn/) | Outside web service | A relay for live video and sound: when two devices can't reach each other directly (a phone on mobile data), it passes the encrypted stream along. |
| [YouTube embeds](https://developers.google.com/youtube/player_parameters) | Outside web service | Plays a YouTube video inside the page (the privacy-friendlier youtube-nocookie address). |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | Lilita One, Outfit |

**Built into the browser:** Canvas 2D, Web Audio API, Camera, microphone and screen, WebRTC, Web Share, localStorage, Clipboard.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Email, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz).

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->
