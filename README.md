# August

The August batch project

## Features

- A Discord bot
- A web server
- Sync certain Google Health data

## Requirements

- Python, the version in [`.tool-versions`](./.tool-versions)
- [`uv`](https://docs.astral.sh/uv/), the package manager

## Create the Discord bot

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Go to **Bot**, click **Reset Token** and copy the token into `DISCORD_TOKEN` in your `.env`.
3. Go to **OAuth2 → URL Generator**, select the scopes `bot` and `applications.commands`, open the generated URL and invite the bot to your server.
4. In Discord, enable **Developer Mode** (User Settings → Advanced), right-click your server, choose **Copy Server ID** and paste it into `DISCORD_GUILD_ID`.

Use a separate bot (its own token and test server) for development.

## Set up Google Health

1. In [Google Cloud](https://console.cloud.google.com/), create a project and enable the [**Google Health API**](https://console.developers.google.com/apis/library/health.googleapis.com).
2. On the **OAuth consent screen**, set **User type: External** and add these scopes:
   - `https://www.googleapis.com/auth/googlehealth.activity_and_fitness.readonly`
   - `https://www.googleapis.com/auth/googlehealth.health_metrics_and_measurements.readonly`
   - `https://www.googleapis.com/auth/googlehealth.profile.readonly`

   Under **Test users**, add the Google accounts.
3. Create an **OAuth client ID** of type **Web application**, with redirect URI `PUBLIC_URL/oauth2/callback` (for local development, `http://localhost:8080/oauth2/callback`). Copy the ID and secret into `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in your `.env`.
4. While the app is in **Testing**, Google expires refresh tokens after 7 days. To prevent that set the publishing status to **In production**.

## Environment variables

Copy `.env.example` to `.env` and fill it in.

| Name | Required / default | Description |
| --- | --- | --- |
| `DISCORD_TOKEN` | required | Token of the Discord bot |
| `DISCORD_GUILD_ID` | required | ID of the Discord server the bot runs in (a positive integer) |
| `GOOGLE_CLIENT_ID` | required | OAuth client ID of the Google Cloud project (see [Set up Google Health](#set-up-google-health)) |
| `GOOGLE_CLIENT_SECRET` | required | OAuth client secret of that client |
| `PUBLIC_URL` | required | Public base URL where Google redirects to after sign-in, e.g. `https://august.example.com`. The redirect URI is `PUBLIC_URL/oauth2/callback` |
| `WEB_PORT` | `8080` | Port of the OAuth callback web server |
| `TZ` | required | IANA timezone for all day and week calculations, e.g. `Europe/Brussels` |
| `LOG_LEVEL` | `INFO` | One of `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` (case-insensitive) |
| `DATABASE_URL` | `sqlite+aiosqlite:///data/august.db` | SQLAlchemy URL of the SQLite database. `compose.yaml` sets it to `/data/august.db` |

If a variable is missing or invalid, the bot logs every problem at once and exits with code 1.

## Dev setup

1. Install the [requirements](#requirements).
2. Install the dependencies: `uv sync`
3. Create your env file: `cp .env.example .env`, then fill it in (see [Environment variables](#environment-variables)).
4. Create the database: `make migrate`
5. Start the bot: `make run` (stop it with Ctrl+C)

## Make targets

The most used targets are below. See the [`Makefile`](./Makefile) for the full list.

| Target | What it does |
| --- | --- |
| `make run` | Starts the bot with the variables from `.env` |
| `make migrate` | Applies the database migrations with the variables from `.env` |
| `make check` | Lint, type check and format check; must pass before a change is done |
| `make revision m="message"` | Generates a new Alembic migration from the models |

## Production

Every push to `main` publishes the image `ghcr.io/topvennie/august:latest`. To deploy, copy [`compose.yaml`](./compose.yaml) to the server and next to it:

1. Create your env file from [`.env.example`](./.env.example) and fill it in.
2. Create the data directory: `mkdir -p data`. It must be writable by UID 1000, the user the container runs as. It holds the database.
3. Start the bot: `docker compose up -d`. To update, run `docker compose pull && docker compose up -d`.

The container publishes `WEB_PORT` (default `8080`) for the OAuth callback (see [Set up Google Health](#set-up-google-health)).

Migrations run automatically every time the container starts. Follow the logs with `docker compose logs -f bot`.
