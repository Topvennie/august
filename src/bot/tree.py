import logging

import discord
from discord import app_commands

from bot.embeds import error_embed

logger = logging.getLogger(__name__)


class HealthScoreboardTree(app_commands.CommandTree[discord.Client]):
    async def on_error(
        self,
        interaction: discord.Interaction[discord.Client],
        error: app_commands.AppCommandError,
        /,
    ) -> None:
        command = interaction.command.qualified_name if interaction.command else "?"
        logger.error("Error in /%s", command, exc_info=error)

        embed = error_embed(
            "The command couldn't be completed. Please try again later."
        )
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)
