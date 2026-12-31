import discord

BRAND_COLOUR = discord.Colour.from_str("#F8F7F2")
ERROR_COLOUR = discord.Colour.from_str("#C95F45")
NOTICE_COLOUR = discord.Colour.from_str("#E0A23B")


def info_embed(title: str, description: str | None = None) -> discord.Embed:
    return discord.Embed(title=title, description=description, colour=BRAND_COLOUR)


def notice_embed(title: str, description: str | None = None) -> discord.Embed:
    return discord.Embed(title=title, description=description, colour=NOTICE_COLOUR)


def error_embed(description: str) -> discord.Embed:
    return discord.Embed(
        title="Something went wrong", description=description, colour=ERROR_COLOUR
    )
