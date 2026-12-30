# Health Scoreboard

A discord bot to compete with your friends using the google health stats

## Create the Discord bot

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Go to **Bot**, click **Reset Token** and copy the token into `DISCORD_TOKEN` in your `.env`.
3. Go to **OAuth2 → URL Generator**, select the scopes `bot` and `applications.commands`, open the generated URL and invite the bot to your server.
4. In Discord, enable **Developer Mode** (User Settings → Advanced), right-click your server, choose **Copy Server ID** and paste it into `DISCORD_GUILD_ID`.

Use a separate bot (its own token and test server) for development.

## Dev setup

1. Install the Python version from [the tool versions file](./.tool-versions) and the [`uv`](https://docs.astral.sh/uv/) package manager.
2. Install the dependencies: `uv sync`
3. Create your env file: `cp .env.example .env`, then fill it in (see [Environment variables](#environment-variables)).
4. Create the database: `make migrate`
5. Start the bot: `make run` (stop it with Ctrl+C)

## Commands

| Command | What it does |
|---|---|
| `/ping` | Checks that the bot is online and shows its latency (only you see the reply) |

## Make targets

| Target | What it does |
|---|---|
| `make format` | Sorts imports and formats the code with ruff (writes files) |
| `make lint` | Lints the code with ruff |
| `make typecheck` | Type-checks the code with pyright (strict) |
| `make check` | Format check, lint and type check; must pass before a change is done |
| `make run` | Starts the bot with the variables from `.env` |
| `make migrate` | Applies the database migrations (`alembic upgrade head`) with the variables from `.env` |
| `make revision m="message"` | Generates a new Alembic migration from the models |

## Environment variables

| Name | Required / default | Description |
|---|---|---|
| `DISCORD_TOKEN` | required | Token of the Discord bot |
| `DISCORD_GUILD_ID` | required | ID of the Discord server the bot runs in (a positive integer) |
| `TZ` | required | IANA timezone for all day and week calculations, e.g. `Europe/Brussels` |
| `LOG_LEVEL` | `INFO` | One of `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` (case-insensitive) |
| `DATABASE_URL` | `sqlite+aiosqlite:///data/health-scoreboard.db` | SQLAlchemy URL of the SQLite database. `compose.yaml` sets it to `/data/health-scoreboard.db` |

If a variable is missing or invalid, the bot logs every problem at once and exits with code 1.

## Docker

1. Create your env file: `cp .env.example .env`, then fill it in.
2. Create the data directory: `mkdir -p data`. It must be writable by UID 1000, the user the container runs as.
3. Build and start the bot: `docker compose up -d --build`

Migrations run automatically every time the container starts. Follow the logs with `docker compose logs -f bot`.
