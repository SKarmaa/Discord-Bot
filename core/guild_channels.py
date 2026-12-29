"""
core/guild_channels.py — picks the right channel in the right server.

Bot posts that aren't a direct reply (welcomes, confessions, announcements)
go to a channel in the server they came from, never another one:

  1. what that server's admin chose with /setchannel (guild_settings.json)
  2. the channel id in bot_data.json, but only if it belongs to that server
  3. the server's general channel (confessions only use a channel with
     "confession" in its name, so they never land in general by surprise)

The stream (box + PC + stream account) can only be in one server at a time:
the one that owns epl_stream_voice_channel_id.
"""
import json
import os

import discord

from bot_instance import bot
from config import CONFIG, FEATURES
from core.permissions import get_special_admin_id

SETTINGS_FILE = "guild_settings.json"

# kind -> bot_data.json key
KINDS = {
    "general": "general_channel_id",
    "welcome": "welcome_channel_id",
    "confession": "confession_channel_id",
    "kpwrite": "write_command_channel_id",
}


def _load() -> dict:
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


_settings: dict = {}
try:
    _settings = _load()
except (OSError, json.JSONDecodeError) as e:
    print(f"⚠️  Couldn't read {SETTINGS_FILE}: {e} — using automatic channels.")


def set_guild_channel(guild_id: int, kind: str, channel_id: int) -> None:
    """Remember a server's channel for `kind`. 0 = turned off there."""
    _settings.setdefault(str(guild_id), {})[kind] = channel_id
    tmp = SETTINGS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_settings, f, indent=2)
    os.replace(tmp, SETTINGS_FILE)


def _can_send(channel) -> bool:
    perms = channel.permissions_for(channel.guild.me)
    return perms.view_channel and perms.send_messages


def _auto_general(guild: discord.Guild):
    usable = [c for c in guild.text_channels if _can_send(c)]
    for match in (lambda n: n == "general", lambda n: "general" in n):
        for c in usable:
            if match(c.name.lower()):
                return c
    if guild.system_channel in usable:
        return guild.system_channel
    return usable[0] if usable else None


def guild_channel(guild: discord.Guild, kind: str):
    """The channel in `guild` for this kind of post, or None."""
    saved = _settings.get(str(guild.id), {}).get(kind)
    if saved == 0:
        return None
    # guild.get_channel only finds channels of this server, so an id that
    # belongs to another server is ignored here.
    for cid in (saved, CONFIG.get(KINDS[kind], 0)):
        channel = guild.get_channel(int(cid)) if cid else None
        if channel is not None:
            return channel
    if kind == "general":
        return _auto_general(guild)
    if kind == "confession":
        return next((c for c in guild.text_channels if "confession" in c.name.lower() and _can_send(c)), None)
    return guild_channel(guild, "general")


# ── which server has the stream ─────────────────────────────────────────────

def stream_guild() -> discord.Guild | None:
    vc = bot.get_channel(int(FEATURES.get("epl_stream_voice_channel_id") or 0))
    return vc.guild if vc else None


def stream_text_channel():
    """Where scheduler/score/guard posts go: epl_target_channel_id if set,
    else target_channel_id if it's in the stream's server, else that server's
    general channel."""
    chosen = bot.get_channel(int(FEATURES.get("epl_target_channel_id") or 0))
    if chosen:
        return chosen
    default = bot.get_channel(int(FEATURES.get("target_channel_id") or 0))
    guild = stream_guild()
    if guild is None or (default and default.guild == guild):
        return default
    return guild_channel(guild, "general")


def may_use_stream(user, guild) -> bool:
    """Stream/PC commands work only in the stream's server; the bot owner
    (special_admin_id) can use them anywhere."""
    if user.id == get_special_admin_id():
        return True
    home = stream_guild()
    return home is not None and guild is not None and guild.id == home.id
