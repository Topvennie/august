import logging

import discord
from discord.ext import commands

from bot.cogs import EXTENSIONS
from bot.tree import AugustTree

logger = logging.getLogger(__name__)


class AugustBot(commands.Bot):
    def __init__(self, *, guild_id: int) -> None:
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=discord.Intents.default(),
            help_command=None,
            tree_cls=AugustTree,
        )
        self.home_guild = discord.Object(id=guild_id)

    async def setup_hook(self) -> None:
        for extension in EXTENSIONS:
            await self.load_extension(extension)

        synced = await self.tree.sync(guild=self.home_guild)
        logger.info(
            f"Synced {len(synced)} application commands to guild {self.home_guild.id}"
        )

    async def on_ready(self) -> None:
        if self.user is None:
            return

        logger.info(f"Logged in as {self.user} (id {self.user.id})")
