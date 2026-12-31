import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import aiohttp
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from health.google import (
    SCOPES,
    AccountNotLinkedError,
    Tokens,
    authorization_url,
    client_session,
    exchange_code,
    get_google_id,
    revoke_token,
)
from storage import DailyStat, User, get_session

logger = logging.getLogger(__name__)

_LINK_TTL = timedelta(minutes=10)


class LinkError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


@dataclass(frozen=True, slots=True)
class _PendingLink:
    discord_id: int
    created_at: datetime


@dataclass(frozen=True, slots=True)
class _PendingSwitch:
    discord_id: int
    google_id: str
    tokens: Tokens
    created_at: datetime


_pending_links: dict[str, _PendingLink] = {}
_pending_switches: dict[str, _PendingSwitch] = {}


def start_link(discord_id: int) -> str:
    """
    Create a temporarily url that starts the Google linking process
    Discord buttons limit URLs to 512 chars and the Google URL is longer
    So a redirect is needed
    """
    _drop_expired()

    state = secrets.token_urlsafe(32)
    _pending_links[state] = _PendingLink(discord_id, datetime.now(UTC))
    query = urlencode({"state": state})
    return f"{get_settings().public_url}/oauth2/start?{query}"


def link_redirect_url(state: str) -> str:
    """
    Get the Google link from a temporarily url
    """
    pending = _pending_links.get(state)
    if pending is None or _is_expired(pending.created_at):
        raise LinkError("This link has expired. Run /link in Discord to get a new one.")

    return authorization_url(state)


async def complete_link(state: str, code: str) -> str | None:
    """
    Complete the linking process after the callback from Google
    If a string is returned than the user was already connected to
    a different Google account and the user needs to enter the
    switch flow
    """
    pending = _pending_links.pop(state, None)
    if pending is None or _is_expired(pending.created_at):
        raise LinkError("This link has expired. Run /link in Discord to get a new one.")

    async with client_session() as http:
        tokens = await exchange_code(http, code)
        if not frozenset(SCOPES) <= tokens.scopes:
            raise LinkError(
                "August needs every permission it asks for. "
                "Run /link in Discord again and allow all permissions."
            )

        try:
            google_id = await get_google_id(http, tokens.access_token)
        except AccountNotLinkedError:
            raise LinkError(
                "This Google account has no Google Health profile yet. "
                "Sign in to the Google Health app with this account, "
                "then run /link in Discord again."
            ) from None

    async with get_session() as db:
        user = await _user_by_discord_id(db, pending.discord_id)
        if user is not None and user.google_id != google_id:
            _drop_expired()
            token = secrets.token_urlsafe(32)
            _pending_switches[token] = _PendingSwitch(
                pending.discord_id, google_id, tokens, datetime.now(UTC)
            )
            return token

        if user is None:
            google_user = await _user_by_google_id(db, google_id)
            if google_user:
                # The google account is used by a different discord account
                # Silently switch it to the new account
                google_user.discord_id = pending.discord_id
                user = google_user
            else:
                # It's a new discord and google account
                # 99% of the cases
                user = User(
                    discord_id=pending.discord_id,
                    google_id=google_id,
                    created_at=datetime.now(UTC),
                )
                db.add(user)

        _set_tokens(user, tokens)
        await db.commit()


async def confirm_switch(token: str) -> None:
    """
    Called after the user confirms switching account
    It deletes the old accounts data before switching
    """
    pending = _pending_switches.pop(token, None)
    if pending is None or _is_expired(pending.created_at):
        raise LinkError("This confirmation has expired. Run /link in Discord again.")

    async with get_session() as db:
        user = await _user_by_discord_id(db, pending.discord_id)
        if user is None:
            raise LinkError(
                "This confirmation has expired. Run /link in Discord again."
            )

        await db.execute(delete(DailyStat).where(DailyStat.user_id == user.id))

        google_user = await _user_by_google_id(db, pending.google_id)
        if google_user is None:
            # New google account
            user.google_id = pending.google_id
        else:
            # Google account was already used by a different discord id
            # Silently switch the discord id
            # and delete the previous user from existence
            await db.delete(user)
            await db.flush()
            google_user.discord_id = pending.discord_id
            user = google_user

        _set_tokens(user, pending.tokens)
        await db.commit()


async def unlink_user(discord_id: int) -> bool:
    """
    Call to delete the user's data and connection details
    """
    async with get_session() as db:
        user = await _user_by_discord_id(db, discord_id)
        if user is None:
            return False

        if user.google_refresh_token is not None:
            try:
                async with client_session() as http:
                    await revoke_token(http, user.google_refresh_token)
            except (aiohttp.ClientError, TimeoutError) as error:
                logger.warning(
                    f"Could not revoke Google token for user {user.id}",
                    exc_info=error,
                )

        await db.delete(user)
        await db.commit()

    return True


async def _user_by_discord_id(db: AsyncSession, discord_id: int) -> User | None:
    return await db.scalar(select(User).where(User.discord_id == discord_id))


async def _user_by_google_id(db: AsyncSession, google_id: str) -> User | None:
    return await db.scalar(select(User).where(User.google_id == google_id))


def _set_tokens(user: User, tokens: Tokens) -> None:
    user.google_access_token = tokens.access_token
    user.google_refresh_token = tokens.refresh_token
    user.google_token_expires_at = tokens.expires_at


def _is_expired(created_at: datetime) -> bool:
    return datetime.now(UTC) - created_at > _LINK_TTL


def _drop_expired() -> None:
    """
    Remove all expired pending links and switches
    Is called sporadically
    It only serves for memory cleanup
    """
    for state, link in list(_pending_links.items()):
        if _is_expired(link.created_at):
            del _pending_links[state]
    for token, switch in list(_pending_switches.items()):
        if _is_expired(switch.created_at):
            del _pending_switches[token]
