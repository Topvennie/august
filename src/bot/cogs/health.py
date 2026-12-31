import logging
from typing import Any

import discord
from discord import app_commands
from discord.ext import commands
from sqlalchemy import select

from bot.client import AugustBot
from bot.embeds import error_embed, info_embed, notice_embed
from health import start_link, unlink_user
from storage import User, get_session

logger = logging.getLogger(__name__)


class HealthCog(commands.Cog, name="Health"):
    def __init__(self, bot: AugustBot) -> None:
        self.bot = bot

    @app_commands.command(name="link", description="Link your Google Health account")
    async def link(self, interaction: discord.Interaction[AugustBot]) -> None:
        user = await self._get_user(interaction.user.id)
        url = start_link(interaction.user.id)

        description = "Sign in with Google\n\nThe link works for **10 minutes**."
        if user is not None:
            description += (
                "\n\nYou're already linked. Linking again refreshes the connection. "
                "If you pick a different Google account, you'll be asked to confirm "
                "before your stats are replaced."
            )

        # TODO: Maybe use a text view instead of description etc?
        # TODO: Show linked when linked
        view = discord.ui.View(timeout=None)
        view.add_item(
            discord.ui.Button(
                style=discord.ButtonStyle.link,
                label="Connect Google Health",
                url=url,
            )
        )
        await interaction.response.send_message(
            embed=info_embed("Link Google Health", description),
            view=view,
            ephemeral=True,
        )

    @app_commands.command(
        name="unlink",
        description="Unlink your Google Health account and delete your data",
    )
    async def unlink(self, interaction: discord.Interaction[AugustBot]) -> None:
        if await self._get_user(interaction.user.id) is None:
            await interaction.response.send_message(
                embed=notice_embed(
                    "No account linked",
                    "You haven't linked a Google Health account. "
                    "Use /link to link one.",
                ),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            embed=info_embed(
                "Unlink Google Health?",
                "This removes August's access to your Google Health data and "
                "deletes all your stored stats. This can't be undone.",
            ),
            view=_UnlinkView(interaction),
            ephemeral=True,
        )

    async def _get_user(self, id: int) -> User | None:
        async with get_session() as db:
            return await db.scalar(select(User).where(User.discord_id == id))


class _UnlinkView(discord.ui.View):
    def __init__(self, interaction: discord.Interaction[AugustBot]) -> None:
        super().__init__(timeout=60)
        self.interaction = interaction

    @discord.ui.button(label="Unlink", style=discord.ButtonStyle.danger)
    async def unlink(
        self,
        interaction: discord.Interaction[AugustBot],
        _button: discord.ui.Button[_UnlinkView],
    ) -> None:
        await interaction.response.defer()

        removed = await unlink_user(interaction.user.id)
        if removed:
            embed = info_embed(
                "Google Health unlinked",
                "Your account is unlinked and your data is deleted.",
            )
        else:
            embed = notice_embed("No account linked", "There was nothing to unlink.")

        await interaction.edit_original_response(embed=embed, view=None)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(
        self,
        interaction: discord.Interaction[AugustBot],
        _button: discord.ui.Button[_UnlinkView],
    ) -> None:
        await interaction.response.edit_message(embed=_cancelled_embed(), view=None)
        self.stop()

    async def on_timeout(self) -> None:
        await self.interaction.edit_original_response(
            embed=_cancelled_embed(), view=None
        )

    async def on_error(
        self,
        interaction: discord.Interaction[discord.Client],
        error: Exception,
        item: discord.ui.Item[Any],
        /,
    ) -> None:
        logger.error("Error in /unlink", exc_info=error)

        embed = error_embed(
            "The command couldn't be completed. Please try again later."
        )
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)


def _cancelled_embed() -> discord.Embed:
    return info_embed("Unlink cancelled", "Your account is still linked.")


async def setup(bot: AugustBot) -> None:
    await bot.add_cog(HealthCog(bot), guild=bot.home_guild)
