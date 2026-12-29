"""
cogs/server_setup.py — per-server setup:
  /setchannel     (server admins) where this server's welcomes, confessions
                  and announcements go
  .streamserver   (bot owner) which server has the stream
plus the check that keeps stream/PC commands inside the stream's server.
"""
import discord
from discord import app_commands
from discord.ext import commands

from bot_instance import bot
from core.guild_channels import (
    KINDS, guild_channel, may_use_stream, set_guild_channel, stream_guild, stream_text_channel,
)
from core.permissions import get_special_admin_id, is_admin_user

STREAM_MODULES = {"cogs.pc_control", "cogs.epl", "cogs.epl_stream_guard", "cogs.worldcup"}
# Read-only match info: fine to answer in any server.
PUBLIC_COMMANDS = {"eplscore", "eplscores", "eplstatus", "wcscore", "wcscores", "wcstatus"}


async def _stream_access_check(ctx: commands.Context) -> bool:
    module = getattr(ctx.command.callback, "__module__", "")
    if module not in STREAM_MODULES or ctx.command.name in PUBLIC_COMMANDS:
        return True
    if may_use_stream(ctx.author, ctx.guild):
        return True
    await ctx.reply("❌ Stream and PC commands aren't available in this server.")
    return False


# Replace rather than stack the check if this module is hot-reloaded.
if getattr(bot, "_kp_stream_check", None):
    bot.remove_check(bot._kp_stream_check)
bot._kp_stream_check = _stream_access_check
bot.add_check(_stream_access_check)


@bot.tree.command(name="setchannel", description="Choose where the bot posts in this server (Admins only)")
@app_commands.describe(
    kind="Type of post",
    channel="Channel to use. Leave empty to see the current one",
    off="Turn this type of post off in this server",
)
@app_commands.choices(kind=[app_commands.Choice(name=k, value=k) for k in KINDS])
@app_commands.guild_only()
async def setchannel_command(interaction: discord.Interaction, kind: str,
                             channel: discord.TextChannel | None = None, off: bool = False):
    if not is_admin_user(interaction.user):
        await interaction.response.send_message("❌ You need Administrator permission to use this command.", ephemeral=True)
        return
    if off:
        set_guild_channel(interaction.guild.id, kind, 0)
        text = f"🔕 **{kind}** posts are off in this server."
    elif channel:
        perms = channel.permissions_for(interaction.guild.me)
        if not (perms.view_channel and perms.send_messages):
            await interaction.response.send_message(f"❌ I can't send messages in {channel.mention}.", ephemeral=True)
            return
        set_guild_channel(interaction.guild.id, kind, channel.id)
        text = f"✅ **{kind}** posts in this server now go to {channel.mention}."
    else:
        current = guild_channel(interaction.guild, kind)
        text = f"📍 **{kind}** posts go to {current.mention if current else 'nowhere (off or not set up)'}."
    await interaction.response.send_message(text, ephemeral=True)


@bot.command(name="streamserver")
async def streamserver_cmd(ctx: commands.Context, voice: discord.VoiceChannel | None = None,
                           text: discord.TextChannel | None = None):
    """Show or change which server has the stream. (Bot owner only)
    `.streamserver`                       — show the current one
    `.streamserver <voice channel id>`    — move it there; posts go to the channel you run this in
    `.streamserver <voice id> #text`      — same, with posts in #text"""
    if ctx.author.id != get_special_admin_id():
        await ctx.reply("❌ Only the bot owner can use this command.")
        return
    if voice is None:
        if len(ctx.message.content.split()) > 1:
            await ctx.reply("❌ I can't find that voice channel. Use its ID, and make sure I'm in that server.")
            return
        home, posts = stream_guild(), stream_text_channel()
        await ctx.reply(f"📺 Stream server: **{home.name if home else 'not found (check epl_stream_voice_channel_id)'}**\n"
                        f"Posts go to: {posts.mention if posts else 'nowhere'}")
        return

    from cogs.epl_stream_guard import _account_id, _is_streaming, _save_feature
    if _is_streaming():
        await ctx.reply("❌ A stream is running. End it with `.eplend` first.")
        return
    text = text or ctx.channel
    if getattr(text, "guild", None) != voice.guild:
        await ctx.reply("❌ The text channel must be in the same server as the voice channel. "
                        "Run this in that server, or add one of its text channels.")
        return
    _save_feature("epl_stream_voice_channel_id", voice.id)
    _save_feature("epl_target_channel_id", text.id)

    lines = [f"✅ Stream moved to **{voice.guild.name}**: {voice.mention}, posts in {text.mention}."]
    account = voice.guild.get_member(_account_id())
    if account is None:
        lines.append(f"⚠️ The stream account (<@{_account_id()}>) isn't in that server yet. Invite it.")
    else:
        perms = voice.permissions_for(account)
        if not (perms.view_channel and perms.connect and perms.stream):
            lines.append("⚠️ The stream account needs **View Channel**, **Connect** and **Video** in that voice channel.")
    lines.append("⚠️ On the stream PC, point Discord's Alt+J keybind at the new voice channel. "
                 "The bot only presses the key, so it can't do this part.")
    await ctx.reply("\n".join(lines))
