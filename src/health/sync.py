import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects import sqlite

from config import get_settings
from health.data import daily_steps
from health.google import (
    GoogleAuthError,
    client_session,
    refresh_tokens,
)
from storage import DailyStat, User, get_session

logger = logging.getLogger(__name__)

_SYNC_INTERVAL = timedelta(minutes=15)
_BACKFILL_DAYS = 90
_YESTERDAY_UNTIL_HOUR = 6


async def sync_user(discord_id: int) -> None:
    """
    Sync the data for a single user
    """
    async with (
        get_session() as db,
        client_session() as http,
    ):
        user = await db.scalar(select(User).where(User.discord_id == discord_id))
        if user is None or user.google_refresh_token is None:
            return

        now = datetime.now(get_settings().timezone)
        today = now.date()
        start = today - timedelta(days=_BACKFILL_DAYS - 1)
        latest = await db.scalar(
            select(func.max(DailyStat.date)).where(DailyStat.user_id == user.id)
        )
        if latest is not None:
            start = max(start, min(latest, today))
        if now.hour < _YESTERDAY_UNTIL_HOUR:
            start = min(start, today - timedelta(days=1))
        end = today + timedelta(days=1)

        # Refresh tokens if needed
        access_token = user.google_access_token
        expires_at = user.google_token_expires_at
        if (
            access_token is None
            or expires_at is None
            or expires_at <= datetime.now(UTC)
        ):
            try:
                tokens = await refresh_tokens(http, user.google_refresh_token)
            except GoogleAuthError:
                user.google_access_token = None
                user.google_refresh_token = None
                user.google_token_expires_at = None
                await db.commit()
                logger.warning(
                    f"Google access for user {discord_id} is no longer valid; "
                    "tokens cleared until /link"
                )
                return

            access_token = tokens.access_token
            user.google_access_token = tokens.access_token
            user.google_token_expires_at = tokens.expires_at
            if tokens.refresh_token is not None:
                user.google_refresh_token = tokens.refresh_token
            await db.commit()

        # Get the new data
        steps = await daily_steps(http, access_token, start, end)
        if not steps:
            return

        synced_at = datetime.now(UTC)
        insert = sqlite.insert(DailyStat).values(
            [
                {
                    "user_id": user.id,
                    "date": day,
                    "steps": count,
                    "synced_at": synced_at,
                }
                for day, count in steps.items()
            ]
        )
        await db.execute(
            insert.on_conflict_do_update(
                index_elements=["user_id", "date"],
                set_={
                    "steps": insert.excluded.steps,
                    "synced_at": insert.excluded.synced_at,
                },
            )
        )
        await db.commit()


async def run_sync_loop() -> None:
    while True:
        try:
            await _sync_all()
        except Exception as error:
            logger.error("Steps sync run failed", exc_info=error)

        await asyncio.sleep(_SYNC_INTERVAL.total_seconds())


async def _sync_all() -> None:
    async with get_session() as db:
        discord_ids = list(
            await db.scalars(
                select(User.discord_id).where(User.google_refresh_token.is_not(None))
            )
        )

    ok = 0
    for discord_id in discord_ids:
        try:
            await sync_user(discord_id)
            ok += 1
        except Exception as error:
            logger.error(f"Steps sync failed for user {discord_id}", exc_info=error)

    logger.info(f"Synced steps for {ok} of {len(discord_ids)} users")
