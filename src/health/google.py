from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import aiohttp

from config import get_settings

SCOPES = (
    "https://www.googleapis.com/auth/googlehealth.activity_and_fitness.readonly",
    "https://www.googleapis.com/auth/googlehealth.health_metrics_and_measurements.readonly",
    "https://www.googleapis.com/auth/googlehealth.profile.readonly",
)

API_URL = "https://health.googleapis.com/v4"
_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_URL = "https://oauth2.googleapis.com/token"
_REVOKE_URL = "https://oauth2.googleapis.com/revoke"


@dataclass(frozen=True, slots=True)
class Tokens:
    access_token: str
    refresh_token: str | None
    expires_at: datetime
    scopes: frozenset[str]


class GoogleAuthError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class AccountNotLinkedError(Exception):
    pass


def client_session() -> aiohttp.ClientSession:
    """
    HTTP client session with defaults
    """
    return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))


def authorization_url(state: str) -> str:
    """
    The authorization url for Google
    """

    settings = get_settings()
    query = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": _redirect_uri(),
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
    )

    return f"{_AUTH_URL}?{query}"


async def exchange_code(session: aiohttp.ClientSession, code: str) -> Tokens:
    """
    Make call for exchange tokens
    """
    return await _token_request(
        session,
        {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": _redirect_uri(),
        },
    )


async def refresh_tokens(session: aiohttp.ClientSession, refresh_token: str) -> Tokens:
    """
    Make call for refresh tokens
    """
    return await _token_request(
        session, {"grant_type": "refresh_token", "refresh_token": refresh_token}
    )


async def get_google_id(session: aiohttp.ClientSession, access_token: str) -> str:
    """
    Get google info
    """
    async with session.get(
        f"{API_URL}/users/me/identity", headers=header(access_token)
    ) as response:
        if 400 <= response.status < 500:
            body = await response.text()
            if "ACCOUNT_NOT_LINKED" in body:
                raise AccountNotLinkedError

        response.raise_for_status()
        data: dict[str, Any] = await response.json()

    return data["healthUserId"]


async def revoke_token(session: aiohttp.ClientSession, token: str) -> None:
    """
    Make call to revoke tokens
    """
    async with session.post(_REVOKE_URL, data={"token": token}) as response:
        response.raise_for_status()


def header(access_token: str) -> dict[str, str]:
    """
    Default headers
    """
    return {"Authorization": f"Bearer {access_token}"}


async def _token_request(
    session: aiohttp.ClientSession, form: dict[str, str]
) -> Tokens:
    settings = get_settings()
    form = {
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        **form,
    }

    async with session.post(_TOKEN_URL, data=form) as response:
        if response.status == 400 and response.content_type == "application/json":
            error: dict[str, Any] = await response.json()
            if error.get("error") == "invalid_grant":
                raise GoogleAuthError(error.get("error_description", "invalid_grant"))

        response.raise_for_status()
        data: dict[str, Any] = await response.json()

    return Tokens(
        access_token=data["access_token"],
        refresh_token=data.get("refresh_token"),
        expires_at=datetime.now(UTC) + timedelta(seconds=data["expires_in"]),
        scopes=frozenset(data.get("scope", "").split()),
    )


def _redirect_uri() -> str:
    return f"{get_settings().public_url}/oauth2/callback"
