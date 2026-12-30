import discord

BRAND_COLOUR = discord.Colour.teal()
ERROR_COLOUR = discord.Colour.red()


def info_embed(title: str, description: str | None = None) -> discord.Embed:
    return discord.Embed(title=title, description=description, colour=BRAND_COLOUR)


def error_embed(description: str) -> discord.Embed:
    return discord.Embed(
        title="Something went wrong", description=description, colour=ERROR_COLOUR
    )
