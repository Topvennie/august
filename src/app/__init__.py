import asyncio
import contextlib
import logging
import signal
import sys

import discord
from sqlalchemy.exc import OperationalError

from bot.client import HealthScoreboardBot
from config import ConfigError, Settings, get_settings
from storage.database import build_engine, check_connection

logger = logging.getLogger(__name__)


def main() -> None:
    try:
        settings = get_settings()
    except ConfigError as error:
        discord.utils.setup_logging()
        details = "".join(f"\n- {problem}" for problem in error.problems)
        logger.error("Invalid configuration:%s", details)

        sys.exit(1)

    discord.utils.setup_logging(level=settings.log_level, root=True)

    try:
        asyncio.run(_run(settings))
    except discord.LoginFailure:
        logger.error("Discord rejected DISCORD_TOKEN")
        sys.exit(1)
    except discord.Forbidden:
        logger.error(
            "Could not sync commands to guild %d: is the bot invited to that server "
            "with the applications.commands scope?",
            settings.discord_guild_id,
        )
        sys.exit(1)
    except OperationalError as error:
        logger.error("Could not open the database at DATABASE_URL: %s", error)
        sys.exit(1)


async def _run(settings: Settings) -> None:
    engine = build_engine(settings.database_url)

    try:
        await check_connection(engine)
        logger.info("Database connection OK")
        async with HealthScoreboardBot(guild_id=settings.discord_guild_id) as bot:
            start = asyncio.create_task(bot.start(settings.discord_token))

            def stop() -> None:
                logger.info("Shutting down")
                start.cancel()

            loop = asyncio.get_running_loop()
            for sig in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(sig, stop)

            with contextlib.suppress(asyncio.CancelledError):
                await start
    finally:
        await engine.dispose()
