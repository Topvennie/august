import asyncio
import contextlib
import logging
import signal
import sys

import discord
from sqlalchemy.exc import OperationalError

from bot import AugustBot
from config import ConfigError, Settings, get_settings
from health import run_sync_loop
from storage import check_connection, get_engine
from web import WebServerError, start_web_server

logger = logging.getLogger(__name__)


def main() -> None:
    try:
        settings = get_settings()
    except ConfigError as error:
        discord.utils.setup_logging()
        details = "".join(f"\n- {problem}" for problem in error.problems)
        logger.error(f"Invalid configuration:{details}")

        sys.exit(1)

    discord.utils.setup_logging(level=settings.log_level, root=True)

    try:
        asyncio.run(_run(settings))
    except discord.LoginFailure:
        logger.error("Discord rejected DISCORD_TOKEN")
        sys.exit(1)
    except discord.Forbidden:
        logger.error(
            f"Could not sync commands to guild {settings.discord_guild_id}: "
            "is the bot invited to that server with the applications.commands scope?"
        )
        sys.exit(1)
    except OperationalError as error:
        logger.error(f"Could not open the database at DATABASE_URL: {error}")
        sys.exit(1)
    except WebServerError as error:
        logger.error(
            f"Could not start the web server on WEB_PORT {error.port}: {error.reason}"
        )
        sys.exit(1)


async def _run(settings: Settings) -> None:
    engine = get_engine()

    try:
        await check_connection(engine)
        logger.info("Database connection OK")
        runner = await start_web_server()
        try:
            async with AugustBot(guild_id=settings.discord_guild_id) as bot:
                tasks = [
                    # Discord bot
                    asyncio.create_task(bot.start(settings.discord_token)),
                    # Google health sync loop
                    asyncio.create_task(run_sync_loop()),
                ]

                def stop() -> None:
                    logger.info("Shutting down")
                    for task in tasks:
                        task.cancel()

                loop = asyncio.get_running_loop()
                for sig in (signal.SIGTERM, signal.SIGINT):
                    loop.add_signal_handler(sig, stop)

                with contextlib.suppress(asyncio.CancelledError):
                    await asyncio.gather(*tasks)
        finally:
            await runner.cleanup()
    finally:
        await engine.dispose()
