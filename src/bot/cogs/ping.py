import discord
from discord import app_commands
from discord.ext import commands

from bot.client import HealthScoreboardBot
from bot.embeds import info_embed


class PingCog(commands.Cog, name="Ping"):
    def __init__(self, bot: HealthScoreboardBot) -> None:
        self.bot = bot

    @app_commands.command(name="ping", description="Check that the bot is online")
    async def ping(self, interaction: discord.Interaction) -> None:
        latency_ms = round(self.bot.latency * 1000)
        embed = info_embed("🏓 Pong!", f"Latency: **{latency_ms} ms**")
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: HealthScoreboardBot) -> None:
    await bot.add_cog(PingCog(bot), guild=bot.home_guild)
