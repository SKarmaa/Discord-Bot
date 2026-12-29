# Discord Bot — modular structure

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in your TOKEN and GEMINI_API_KEY
python main.py
```

`bot_data.json` (witty responses, welcome messages, channel IDs) and
`features.json` (toggles) are both auto-created with sensible defaults on
first run if they don't already exist, same as before.

## `.env` reference

```env
# Discord bot token (either name works — config.py checks TOKEN first, then DISCORD_TOKEN)
TOKEN=your_discord_bot_token

# AI chat (Gemini)
GEMINI_API_KEY=your_gemini_api_key

# World Cup / EPL live match data (football-data.org — free tier, same key for both)
FOOTBALL_DATA_API_KEY=your_footballdata_api_key

# ADB control for an Android-TV set-top box, e.g. a Streamz/NetTV box with
# Developer Options (stb_adb_control) — the box's IP on your wifi.
STB_ADB_HOST=192.168.x.x
STB_ADB_PORT=5555

# Fallback default channel for .ststart / the EPL auto-scheduler. Only used
# if features.json has no "stb_default_channel" (which defaults to "504").
STB_DEFAULT_CHANNEL=504
```

Required: `TOKEN`, `GEMINI_API_KEY`. Everything else is only needed if the
matching feature toggle (below) is turned on.

`adb` (Android platform-tools) and AutoHotkey both need to be installed and
reachable on whatever machine actually runs the bot — see the STB/EPL
section below for details.

## Folder layout

```
main.py                 entry point — imports every cog, then bot.run()
bot_instance.py          creates the shared `bot` object (see "Ping safety" below)
config.py                loads .env, bot_data.json, features.json
features.json            NEW — turn whole feature areas on/off
bot_data.json            unchanged format: witty_responses, welcome_messages, bot_config

core/
  permissions.py          is_admin_user()
  mention_safety.py        the @everyone/@here safety net (read this first)
  ai_client.py              Gemini API client + per-user rate limiter
  nepali_calendar.py         Bikram Sambat festival data/helpers
  state.py                    shared in-memory state (snipe cache, AFK, giveaways, confessions)
  features.py                  @require_feature("name") decorator

cogs/
  events.py                on_ready / on_member_join / on_message / AI trigger / AI-driven mod commands
  ai_commands.py             /ai, /aistatus
  moderation.py               kick/ban/unban/mute/unmute/lock/unlock/purge/slowmode/massmove
  fun_games.py                  poll, 8ball, coinflip, trivia, wyr, truth/dare, rps
  utility.py                    define, weather, calendar, userinfo, serverinfo, roleinfo,
                                 avatar, snipe, date, ping, remind, afk
  confession.py                  /confess
  giveaway.py                     /giveaway and friends
  admin_broadcast.py               /kpwrite, /kpannounce, /reload, .words, .reload-data
  pc_control.py                     AutoHotkey bridge + NetTV/STB remote control (ADB)
  worldcup.py                        World Cup 2026 auto-stream scheduler + live scores (browser/screen-share setup)
  epl.py                              Premier League auto-stream scheduler + live scores (capture-card/webcam setup)
  server_setup.py                     /setchannel, .streamserver, stream access check
  epl_stream_guard.py                 EPL stream watchdog (box/app/channel/VC/camera) + .chvote channel voting
```

## Feature toggles (`features.json`)

Every major area can be switched off without touching code:

| Key | Default | What it gates |
|---|---|---|
| `ai_chat` | true | `/ai`, `/aistatus`, the "oh kp baa" trigger, and @mentioning the bot |
| `ai_moderation_commands` | true | natural-language kick/ban/mute via the AI trigger |
| `moderation` | true | kick/ban/mute/unmute/lock/unlock/purge/slowmode/massmove |
| `fun_games` | true | poll/8ball/coinflip/trivia/wyr/truth/dare/rps |
| `utility` | true | define/weather/calendar/userinfo/serverinfo/roleinfo/avatar/snipe/date/ping |
| `reminders` | true | `/remind` |
| `afk_system` | true | `/afk` + the AFK listener |
| `confessions` | true | `/confess` |
| `giveaways` | true | `/giveaway` and friends |
| `admin_broadcast` | true | `/kpwrite`, `/kpannounce` |
| `deploy` | **false** | `/update`, `.update` — `git pull` + self-restart (see below) |
| `pc_control` | **false** | AHK bridge / Discord join-mute-disconnect / Edge-browser commands (Windows-only, needs a local AHK script) |
| `worldcup_tracker` | **false** | World Cup auto-stream scheduler + live scores — browser/screen-share setup (needs `FOOTBALL_DATA_API_KEY`) |
| `epl_tracker` | **false** | Premier League auto-stream scheduler + live scores — capture-card/webcam setup (needs `FOOTBALL_DATA_API_KEY`) |
| `epl_target_channel_id` | 0 | channel the EPL scheduler posts to; `0`/unset uses `target_channel_id` if it's in the stream's server, otherwise that server's general channel |
| `stb_adb_control` | **false** | ADB-over-wifi control for an Android-TV STB (`.stb*` ADB commands below) |
| `epl_control_stb_power` | **false** | if true, the EPL auto-scheduler's start/end sequences also power the STB on/off (needs `stb_adb_control`) |
| `welcome_messages` | true | posting a welcome message on member join |
| `trigger_word_responses` | true | the 30%-chance witty-word replies |
| `random_reactions` | true | the 1%-chance random emoji reactions |

Plus a few tunables: `ai_trigger_phrase`, `ai_cooldown_minutes`,
`special_admin_id`, `target_channel_id`, `command_prefix`.

Edit `features.json` and either restart the bot or run `/reload` /
`.reload-data` (admin only) — both now reload `features.json` as well as
`bot_data.json`.

If a toggled-off command is used anyway, the bot replies with a short
"this feature is currently turned off" message instead of silently failing.

## Using the bot in several servers

Replies always go to the channel where the command was used. Posts that aren't
replies go to a channel in the server they came from: the one set with
`/setchannel`, else the matching id in `bot_data.json` if it belongs to that
server, else the server's general channel. Confessions need a channel with
"confession" in its name or one set with `/setchannel`. Choices are saved in
`guild_settings.json`.

| Command | Who | Does |
|---|---|---|
| `/setchannel kind [channel] [off]` | server admins | Set, show or turn off `general`, `welcome`, `confession` or `kpwrite` posts in this server |
| `.streamserver` | bot owner (`special_admin_id`) | Show which server has the stream |
| `.streamserver <voice channel id> [#text]` | bot owner | Move the stream to that voice channel's server |

**The stream lives in one server at a time**: the one that owns
`epl_stream_voice_channel_id`. Stream and PC commands are refused in every
other server, except for the bot owner. Score and schedule lookups
(`.eplscore`, `.eplscores`, `.eplstatus`) work everywhere.

To move it to another server:

1. Invite the stream account there, with View Channel, Connect and Video.
2. Run `.streamserver <voice channel id>` in the text channel that should get
   the stream posts. (Or edit `epl_stream_voice_channel_id` and
   `epl_target_channel_id` in `features.json`, then `/reload`.)
3. On the stream PC, point Discord's Alt+J keybind at the new voice channel.
   The bot only presses the key; Discord decides which channel it joins.

## What survives a restart

`bot_state.json` (plain text, written automatically) keeps AFK statuses,
reminders, AI cooldowns, the EPL scheduler's memory (including whether a
stream is running, `.epldisable` and `.eplpause`), live score messages, the box's current
channel and `.eplguard off`. Giveaways are in `giveaways.json`.

Not saved: the music queue, a channel vote in progress, the World Cup
scheduler, deleted messages (`/snipe`) and confession authors (both private).

Losing internet doesn't clear anything; only a restart does. To start fresh,
stop the bot and delete `bot_state.json`.

## NetTV / set-top-box control (`cogs/pc_control.py`)

ADB control of the physical NetTV/Streamz box over wifi, plus the AHK bridge
that drives Discord itself (join VC, camera, mute, disconnect).

### ADB control (`stb_adb_control`)

One-time setup on the box: enable Developer Options (tap the build number
~7 times under Settings → Device Preferences → About) → enable USB/Network
debugging. From any machine on the same wifi, `adb connect <box-ip>:5555`
once, tick **Always allow from this computer** on the "Allow debugging?"
prompt on the TV and press OK — after that it reconnects automatically. `adb` (Android platform-tools) must
be installed and on **PATH** on the machine actually running the bot (it
shells out to the real `adb.exe`/`adb` binary) — see "Installing adb" below
if you hit `'adb' is not recognized`.

| Command | Does |
|---|---|
| `.stbconnect` | Re-run `adb connect` to the box (use after a reboot/wifi drop) |
| `.stbadbtest` | Diagnose the ADB connection |
| `.stbadbon` / `.stbadboff` | `KEYCODE_WAKEUP` / `KEYCODE_SLEEP` — real distinct commands, not a toggle |
| `.stbpower` | `KEYCODE_POWER` |
| `.stbsleep` | `KEYCODE_SLEEP` |
| `.stbtv` | `KEYCODE_TV` — switch to Live TV |
| `.stbchannel <number>` | Types the digits like the remote, e.g. `.stbchannel 49` → presses 4 then 9 |
| `.stbhome` / `.stbback` / `.stbok` | Home / Back / D-pad select |
| `.stbup` / `.stbdown` / `.stbleft` / `.stbright` | D-pad navigation |
| `.stbvolup` / `.stbvoldown` / `.stbmute` | Volume |
| `.stbplay` | Play/pause |
| `.stbraw <keycodes>` | Sends exactly what you type to `adb shell input keyevent`, e.g. `.stbraw KEYCODE_HOME KEYCODE_BACK` |
| `.stbapp <package>` | Launch an app by package name |
| `.stbapps` | List installed app package names |

**Full combined sequences** (power + channel + Discord, all in one):

| Command | Does |
|---|---|
| `.ststart [channel]` | Power on (skipped if already on) → join VC → camera on → wait for Live TV + 60 s → switch channel (default `stb_default_channel`, `504`) |
| `.stend` | Sleep the box → disconnect from VC |

Both reply once at the start ("Running full start/end sequence…") and once
at the end ("done!") rather than narrating every step — a step's failure is
still called out individually if one happens.

#### `device unauthorized`

The box is reachable but no longer trusts this PC's key. Turn the TV on, run
`.stbconnect`, and accept the popup with **Always allow from this computer**
ticked. If no popup appears, use Developer Options → "Revoke USB debugging
authorizations", turn debugging off and on, and run `.stbconnect` again. The
key belongs to the Windows account running the bot
(`%USERPROFILE%\.android\adbkey`), so a different account needs its own approval.

#### Installing `adb` (if you get `'adb' is not recognized`)

1. Download "SDK Platform-Tools for Windows" from
   https://developer.android.com/tools/releases/platform-tools (just the
   zip — no need for full Android Studio).
2. Extract to a permanent folder, e.g. `C:\platform-tools`.
3. Add that folder to your **PATH** (Win → search "Environment Variables" →
   Edit the system environment variables → Environment Variables → select
   `Path` → Edit → New → paste the folder → OK everywhere).
4. Open a **new** terminal (PATH changes don't apply to already-open ones)
   and confirm with `adb version`.
5. Restart the bot so it picks up the same PATH.

### AHK bridge (`pc_control`) — Discord-side control

Runs a tiny local HTTP server (`localhost:9876`) that `bot_desktop_bridge.ahk`
polls, so Discord's own UI (join VC, camera, mute, disconnect, plus the
World-Cup browser/Edge commands) can be driven by `.` commands. Set it to
run on Windows startup so it's always there after a reboot.

| Command | Does |
|---|---|
| `.join` / `.disconnect` | Join/leave the voice channel (Alt+J / Alt+G) |
| `.streamstart` / `.streamstop` | Camera on/off for the capture-card setup (Alt+S) — toggles screen-share instead for the World Cup/browser setup |
| `.micmute` | Toggle Discord mute (Alt+H) — named "micmute", not "mute", to avoid colliding with moderation's `.mute` (timeout) command |
| `.refresh` / `.openlink` / `.closelink` / `.fullscreen` / `.focusedge` / `.clickplay` / `.closeedge` / `.resume` | World Cup/Edge-browser helper commands |
| `.debugwindows` / `.testinput` / `.debugdiscord` / `.debugedge` | Diagnostics |

## Auto-stream schedulers (`worldcup.py` / `epl.py`)

Both poll football-data.org (free tier, `FOOTBALL_DATA_API_KEY`, shared
between the two) and automatically run a start sequence ~5 min before
kickoff and an end sequence after the match finishes. `worldcup.py` drives
a browser (Edge + watchdgo.com) for screen-share; `epl.py` instead assumes a
USB capture card that Discord sees as a webcam, so its sequence is just
"power → channel → join → camera on" / "sleep → disconnect" (via the ADB
full sequences above when `epl_control_stb_power` + `stb_adb_control` are
both on, otherwise falls back to the plain join/camera AHK commands).

**Polling, not push** — football-data.org has no webhooks. The scheduler
loop checks every **30 seconds**, but the underlying match-list fetch is
cached: **10 minutes** between real API calls when nothing is close to
kickoff, tightening to **60 seconds** once a match is live or within 2
hours of kickoff. The separate live-score-embed loop updates every **60
seconds**. This is comfortably inside the 4.5–5.5 min pre-kickoff firing
window and the 5-min post-FINISHED delay, so nothing gets missed.

**Concurrent matches are handled correctly** — `epl.py` tracks which match
IDs are currently "holding the stream open" (`_epl_active_matches`). If a
second match's pre-window fires while the first is still live, it's added
to that set WITHOUT re-running the start sequence (join/camera-on don't
fire twice). The end sequence only runs once that set is empty — i.e. once
every match that triggered a start has also finished — so one match ending
early doesn't cut the stream while another is still live.

EPL commands: `.eplenable` / `.epldisable` / `.eplstatus` / `.epltest` /
`.eplreset` / `.eplscores` / `.eplscore [team]` / `.eplgo` (manual start) /
`.eplend` (manual end, force-clears the active-match tracking too).

`.eplpause <time>` (admins) shuts the stream down for a while: `30m`, `2h`,
`1h30m`, or a bare number for minutes. Nothing auto-starts until the time is
up; then, if a match is on, the stream starts again by itself. `.eplresume`
or `.eplgo` ends the pause early. A pause survives a restart. Live scores keep
posting. For no end time, use `.epldisable`.

### EPL stream guard + channel vote (`cogs/epl_stream_guard.py`, `epl_stream_guard`)

While the EPL stream is live, a watchdog checks every
`epl_guard_interval_seconds` (45 s) and fixes whatever is missing, in order:

1. **NetTV box awake** (`dumpsys power`) → `KEYCODE_WAKEUP`, then `KEYCODE_POWER` if still asleep
2. **Live TV in front** (`dumpsys window`) → relaunch `stb_livetv_package` (or `KEYCODE_TV` if unset)
3. **On the expected channel** — 504 (Star Sports Select HD 1) by default, or 505 (Star Sports Select HD 2) after a vote → re-type the number.
   The channel is read from NetTV's channel banner (`uiautomator dump` → `text="505"` / the channel name). Every channel change is checked on screen and retyped once if it landed wrong. Between changes the channel isn't re-checked (`stb_channel_check_key` is `""`); the bot trusts its last verified tune. To turn periodic checks on, set it to `"KEYCODE_DPAD_CENTER"` — every `stb_channel_check_interval_seconds` (5 min) the bot presses OK, reads the overlay (`36  Kantipur Max HD`) and presses Back; viewers briefly see the overlay.
4. **Stream account** (`epl_stream_account_id`) **in the stream VC** (`epl_stream_voice_channel_id`) → AHK `disconnect` (if in the wrong VC) + `join`
5. **Its camera on** (voice state `self_video`) → AHK `streamstart`. The camera hotkey is a toggle, so this is only sent after two reads that say video is off.

Each repair has a 60 s cooldown; after 3 failures in a row it posts one warning and retries every 5 min.
It waits 240 s after a stream start before acting, so it never fights the start sequence.

**Do once:** put the box on Live TV and run `.stbfocus save`, so the guard knows which app is Live TV.

| Command | Who | Does |
|---|---|---|
| `.chvote` / `.chvote 1` / `.chvote 2` | anyone in the stream VC, or an admin from anywhere | Vote to switch between Star Sports Select HD 1 (504) and HD 2 (505). Passes when a strict majority of the people in the VC (excluding the stream account and bots; the requester counts as ✅) react ✅. Admins outside the VC can start a vote and react too; each one who does is added to the voter count. Fails on timeout (`epl_channel_vote_seconds`, 120 s) or when a majority can no longer be reached. |
| `.chcurrent` | anyone | Which channel the stream is on |
| `.eplguard [status\|fix\|on\|off]` | admins | Show the live check results / force a repair pass now / pause the watchdog |
| `.stbfocus [save]` | admins | Show the box's foreground app / save it as the Live TV app |

Every stream start resets the channel to `stb_default_channel` (504). The start sequence is: power on (only if off) → join VC → camera on (viewers see the box boot) → wait `stb_boot_wait_seconds` (15 s, only if it was just powered on) → wait up to `stb_livetv_wait_seconds` (40 s) for Live TV to be in front, opening it if the box is on the home screen → wait `stb_livetv_settle_seconds` (60 s) → type 504.

### Capture card replug (`.capreset`, part of `pc_control`, admins only)

When the stream's audio drops out, `.capreset` (aliases `.replug`, `.fixaudio`) restarts the capture card's **audio part only** (`capture_audio_device_name`, e.g. `USB3 Digital Audio` — the USB audio interface, `MEDIA` class in `.capdevices`): `pnputil /restart-device`, falling back to Disable/Enable-PnpDevice. Sound cuts out for a few seconds; video keeps going.

`.capreset full` restarts the whole USB device instead (`capture_device_name`, e.g. `USB3 Video` → its parent USB composite device; never a hub) — a true software replug. Windows often refuses this while Discord has the camera open ("reboot needed").

Setup: `.capdevices` lists camera/audio devices → set `capture_audio_device_name` / `capture_device_name` in `features.json`. **The bot must run as Administrator.** In Discord, set the input device to the capture card explicitly (not "Default") so it reconnects after a restart.

## Feature toggles quick-reference for the STB/EPL stack

To run the full ADB-powered EPL auto-stream setup:

```json
"epl_tracker": true,
"stb_adb_control": true,
"epl_control_stb_power": true,
"epl_stream_guard": true,
"pc_control": true
```

...plus `FOOTBALL_DATA_API_KEY`, `STB_ADB_HOST`, and `adb` + the AHK script
both running on the host machine.

## Feature toggles (`features.json`) — safety & deploy

### The @everyone / @here safety net

This was the other big ask, so it's worth explaining clearly
(`core/mention_safety.py` has the same explanation in code comments).

**The structural fix — `bot_instance.py`:**

```python
bot = commands.Bot(
    ...,
    allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=True, replied_user=True),
)
```

This is a bot-wide *default*. Discord itself refuses to resolve
@everyone/@here/role pings on **any** message the bot sends, no matter what
text ends up in that message — a `.mute` reason, a `/giveaway` prize, an AI
reply, a `/remind` body, an `/afk` reason, a `.kpwrite` broadcast, anything.
It doesn't matter whether the text was sanitized or not; Discord just won't
ping. This is much stronger than the original code's approach, which only
scrubbed `@everyone`/`@here` out of **AI responses** — every other command
that echoed free user text back in a plain message (the AI-driven
`kick/ban/mute` reason, `/remind`, `/afk`, giveaway congratulations) could
previously leak a real @everyone ping if someone typed one into a "reason"
or "reminder" field. That's fixed now, everywhere, at once.

Only one place is allowed to opt back in to a real @everyone ping:
`/giveaway`'s start announcement, via:

```python
allowed_mentions=EVERYONE_PING  # discord.AllowedMentions(everyone=True, ...)
```

...and only when `features.json -> giveaway_everyone_ping` is `true` (it's
`true` by default, matching the original behavior). If you flip it off, new
giveaways just won't ping — the giveaway itself still works normally.

`admin_broadcast_everyone_ping` works the same way for `/kpwrite` — off by
default, meaning even an admin typing `@everyone` into `/kpwrite` won't
trigger a real ping unless you turn this on.

**The cosmetic layer — `neutralize_mentions()` / `sanitize_ai_response()`:**
on top of the structural fix, a handful of free-text fields (AI-driven mod
command reasons, `/remind` text, `/afk` reasons, giveaway prize text used in
plain-content congratulation messages) are also passed through
`neutralize_mentions()`, which breaks up `@everyone`/`@here` with a
zero-width space so it doesn't even *look* like a working mention, and
strips raw `<@id>`/`<@&id>` syntax. AI responses get the fuller
`sanitize_ai_response()` treatment (same as before), which also strips
non-whitelisted links and Discord invite links.

Both layers are independent on purpose — if one is ever misconfigured or a
future command forgets to call the text-scrubbing helper, the global
`allowed_mentions` default still holds the line.

### `/update` and `.update` — git pull + apply changes

Disabled by default (`features.json -> "deploy": false`). Once enabled, an
admin can run `/update` or `.update` to run `git pull --ff-only <remote>
<branch>` in `deploy_repo_path` (`--ff-only` fails loudly instead of
creating a merge commit if the branches have diverged — safer for an
unattended trigger), post the output back to the channel, and then apply
the change one of three ways, controlled by `deploy_restart_method`:

| Value | What happens | Use when |
|---|---|---|
| `"exit"` (default) | Closes the Discord connection, exits cleanly | You run under a supervisor — **NSSM**, systemd (`Restart=always`), pm2, Docker (`--restart`). NSSM restarts its managed app on exit by default. |
| `"exec"` | Re-execs the same process in place (`os.execv`) | You run it directly (`python main.py` in a terminal/tmux), with **no** supervisor. **Do not use this under NSSM** — Windows has no true `exec()`, so this spawns a brand-new process with a new PID while the old one exits; NSSM would restart the service *on top of* that, leaving two bot instances running on the same token. |
| `"reload"` | Hot-reloads changed `cogs/*.py` and most of `core/*.py` straight into the running process — **no restart at all** | You want zero-downtime updates for ordinary command/logic changes and are OK with its limits (see below). |

**`"reload"` limits** (full explanation in `core/hot_reload.py`):
- Can't reload `core/state.py` (would wipe live giveaways/AFK/snipe/reminder
  data) — it's skipped on purpose, your live state is safe.
- Can't reload `bot_instance.py`, `main.py`, or code changes to `config.py`
  itself (its *data* — `bot_data.json`/`features.json` — is still reloaded)
  — those need a real restart (`"exit"` or `"exec"`).
- Can't pick up a new `pip install` dependency — needs a fresh interpreter.
- If a reload step fails partway through, it stops immediately and tells
  you so rather than leaving a silent mixed old/new state — switch to
  `"exit"` and run `/update` again to get a clean restart.
- Resets per-user AI cooldowns (the rate limiter object is recreated).

Configurable in `features.json`:

```json
"deploy_repo_path": ".",
"deploy_git_remote": "origin",
"deploy_git_branch": "main",
"deploy_restart_method": "exit"
```

Permission is the same as other admin commands (`is_admin_user()` — the
special admin ID or server Administrator). Since this command can make the
bot run whatever code is on that branch, tighten that check in
`cogs/deploy.py` if you want it restricted to only the special admin ID.

**Before enabling it:** make sure `bot_data.json`, `features.json`,
`giveaways.json`, and `.env` are NOT committed to the git repo (see the
included `.gitignore`) — otherwise `git pull` can conflict with, or
overwrite, your live runtime data.

## Music (`cogs/music.py`)

Plays YouTube / YouTube Music audio in voice channels. No Google account is
needed, and there are no ads: yt-dlp fetches the audio stream directly, and
ads only exist inside YouTube's own player.

**Commands** (also available as `/music <command>`):

| Command | What it does |
| --- | --- |
| `.play <song or link>` / `.p` | Join your voice channel and play or queue a song, YouTube/YouTube Music link, or playlist link (up to `music_max_playlist_import` tracks) |
| `.skip` / `.next` | Skip the current track |
| `.pause` / `.unpause` | Pause / resume (`.resume` is the PC-control DGO command) |
| `.stop` / `.leave` / `.dc` | Clear the queue and leave voice |
| `.queue` / `.q` | Show the queue |
| `.np` / `.nowplaying` | Show the current track |
| `.loop [off\|track\|queue]` | Set loop mode (no argument cycles through them) |
| `.shuffle` | Shuffle the queue |
| `.remove <n>` | Remove track number `n` from the queue |
| `.volume [0-150]` / `.vol` | Show or set the volume |
| `.ytupdate` | Admins: update yt-dlp to the latest nightly, then restart the bot |

You must be in the bot's voice channel to control playback; admins can do it
from anywhere (`.play` from outside queues into the channel the bot is in). The bot leaves on
its own after `music_idle_timeout_minutes` with nothing queued, or
`music_alone_timeout_seconds` after everyone else leaves.

**One-time setup on the machine that runs the bot (Windows):**

```powershell
pip install -U -r requirements.txt
pip install -U --pre "yt-dlp[default]"   # nightly yt-dlp (stable can't play music videos)
winget install Gyan.FFmpeg
winget install DenoLand.Deno               # yt-dlp needs Deno for YouTube's JS challenges
```

Restart the terminal (or the NSSM service) afterwards so FFmpeg and Deno are on
PATH. If FFmpeg still isn't found, put its full path in `music_ffmpeg_path`
(for example `C:/ffmpeg/bin/ffmpeg.exe`).

`discord.py[voice]>=2.7.1` is required. Discord has required the DAVE voice
encryption protocol for every voice connection since March 2026; older
discord.py versions can't join voice channels at all.

**When playback breaks** (YouTube changes something every few weeks), run
`.ytupdate` and restart the bot. If YouTube starts saying "Sign in to confirm
you're not a bot", export cookies from a **throwaway** Google account to a
`cookies.txt` file and set `music_cookies_file` to its path. Never use your
main account, and never commit the cookies file (it's in `.gitignore`).

## Notes / things worth knowing

- **`pc_control`, `worldcup_tracker`, `epl_tracker`, and
  `stb_adb_control` all default to `false`.** They're Windows-only / require
  locally-running AutoHotkey + (for STB control)
  `adb` on PATH, plus an external API key for the match trackers. The bot
  runs fine on Linux/Mac with these off — previously the whole bot would
  crash on non-Windows hosts because of an unconditional `ctypes.windll`
  reference at import time. This is now guarded and only actually breaks
  (with a clear error, not a crash) if you enable `pc_control` on a
  non-Windows host.
- **`_run_ps()`** (used by `.debugwindows`, `.testinput`, `.debugdiscord`,
  `.debugedge`) was referenced in your original file but never defined
  anywhere in it — it would have raised `NameError` if those specific
  commands were ever invoked. A straightforward PowerShell-runner was added
  in `cogs/pc_control.py` so they work; swap it out if you had a different
  implementation elsewhere.
- Command *names* and *behavior* for the original non-STB/EPL commands are
  unchanged — verified against the original command list, no more, no less.
