"""cogs/confession.py — anonymous confession box."""
import discord
from discord import app_commands

from bot_instance import bot
from core.features import require_feature
from core.guild_channels import guild_channel
from core.state import confession_store

FEATURE = "confessions"


class ConfessionModal(discord.ui.Modal, title="Submit a Confession"):
    confession_text = discord.ui.TextInput(
        label="Your Confession",
        placeholder="Type your confession here... it will be anonymous.",
        style=discord.TextStyle.long,
        max_length=1000,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        channel = guild_channel(interaction.guild, "confession")
        if not channel:
            await interaction.response.send_message(
                "❌ This server has no confession channel. Ask an admin to run `/setchannel`.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title="🤫 Anonymous Confession",
            description=self.confession_text.value,
            color=discord.Color.dark_grey()
        )
        embed.set_footer(text="This confession was submitted anonymously.")
        embed.timestamp = discord.utils.utcnow()

        confession_msg = await channel.send(embed=embed)
        confession_store[confession_msg.id] = interaction.user.id

        await interaction.response.send_message(
            "✅ Your confession has been submitted anonymously!", ephemeral=True
        )


@bot.tree.command(name="confess", description="Submit an anonymous confession")
@app_commands.guild_only()
@require_feature(FEATURE)
async def confess_command(interaction: discord.Interaction):
    await interaction.response.send_modal(ConfessionModal())
