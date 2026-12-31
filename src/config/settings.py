import contextlib
import functools
import logging
import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_DEFAULT_DB_URL = "sqlite+aiosqlite:///data/august.db"
_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


class ConfigError(Exception):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True, slots=True)
class Settings:
    discord_token: str
    discord_guild_id: int
    google_client_id: str
    google_client_secret: str
    public_url: str
    web_port: int
    database_url: str
    timezone: ZoneInfo
    log_level: int


@functools.cache
def get_settings() -> Settings:
    return _load_settings()


def _load_settings() -> Settings:
    env = os.environ
    problems: list[str] = []

    discord_token = env.get("DISCORD_TOKEN", "")
    if not discord_token:
        problems.append("DISCORD_TOKEN is not set")

    discord_guild_id = _parse_int(env.get("DISCORD_GUILD_ID", ""))
    if discord_guild_id is None or discord_guild_id < 0:
        problems.append("DISCORD_GUILD_ID must be a positive integer")

    google_client_id = env.get("GOOGLE_CLIENT_ID", "")
    if not google_client_id:
        problems.append("GOOGLE_CLIENT_ID is not set")

    google_client_secret = env.get("GOOGLE_CLIENT_SECRET", "")
    if not google_client_secret:
        problems.append("GOOGLE_CLIENT_SECRET is not set")

    public_url = env.get("PUBLIC_URL", "").rstrip("/")
    if not _is_http_url(public_url):
        problems.append(
            "PUBLIC_URL must be an http or https URL, e.g. https://august.example.com"
        )

    web_port = _parse_int(env.get("WEB_PORT", "8080"))
    if web_port is None or not 1 <= web_port <= 65535:
        problems.append("WEB_PORT must be a port number between 1 and 65535")

    timezone = _parse_timezone(env.get("TZ", ""))
    if timezone is None:
        problems.append("TZ must be a valid timezone, e.g. Europe/Brussels")

    log_level_name = env.get("LOG_LEVEL", "INFO").upper()
    if log_level_name not in _LOG_LEVELS:
        problems.append(f"LOG_LEVEL must be one of {', '.join(_LOG_LEVELS)}")

    database_url = env.get("DATABASE_URL", _DEFAULT_DB_URL)

    if problems:
        raise ConfigError(problems)

    # Stupid Python doesn't know this
    assert discord_guild_id is not None
    assert timezone is not None
    assert web_port is not None

    return Settings(
        discord_token=discord_token,
        discord_guild_id=discord_guild_id,
        google_client_id=google_client_id,
        google_client_secret=google_client_secret,
        public_url=public_url,
        web_port=web_port,
        database_url=database_url,
        timezone=timezone,
        log_level=logging.getLevelNamesMapping()[log_level_name],
    )


def _parse_int(value: str) -> int | None:
    number: int | None = None
    with contextlib.suppress(ValueError):
        number = int(value)

    return number


def _is_http_url(value: str) -> bool:
    for scheme in ("http://", "https://"):
        if value.startswith(scheme) and len(value) > len(scheme):
            return True

    return False


def _parse_timezone(value: str) -> ZoneInfo | None:
    tz: ZoneInfo | None = None
    with contextlib.suppress(ZoneInfoNotFoundError, ValueError):
        tz = ZoneInfo(value)

    return tz
