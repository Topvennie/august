import logging

import discord
from discord.ext import commands

from bot.cogs import EXTENSIONS
from bot.tree import HealthScoreboardTree

logger = logging.getLogger(__name__)


class HealthScoreboardBot(commands.Bot):
    def __init__(self, *, guild_id: int) -> None:
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=discord.Intents.default(),
            help_command=None,
            tree_cls=HealthScoreboardTree,
        )
        self.home_guild = discord.Object(id=guild_id)

    async def setup_hook(self) -> None:
        for extension in EXTENSIONS:
            await self.load_extension(extension)

        synced = await self.tree.sync(guild=self.home_guild)
        logger.info(
            "Synced %d application commands to guild %d",
            len(synced),
            self.home_guild.id,
        )

    async def on_ready(self) -> None:
        if self.user is None:
            return

        logger.info("Logged in as %s (id %d)", self.user, self.user.id)
