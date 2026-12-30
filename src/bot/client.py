import logging

import discord
from discord.ext import commands

logger = logging.getLogger(__name__)


class HealthScoreboardBot(commands.Bot):
    def __init__(self, *, guild_id: int) -> None:
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=discord.Intents.default(),
            help_command=None,
        )
        self._guild = discord.Object(id=guild_id)

    async def setup_hook(self) -> None:
        synced = await self.tree.sync(guild=self._guild)
        logger.info(
            "Synced %d application commands to guild %d", len(synced), self._guild.id
        )

    async def on_ready(self) -> None:
        if self.user is None:
            return

        logger.info("Logged in as %s (id %d)", self.user, self.user.id)
