.PHONY: format lint typecheck check run migrate revision

format:
	uv run ruff check --select I --fix .
	uv run ruff format .

lint:
	uv run ruff check .

typecheck:
	uv run pyright

check: lint typecheck
	uv run ruff format --check .

run:
	uv run --env-file .env health-scoreboard

migrate:
	uv run --env-file .env alembic upgrade head

revision:
	@test -n "$(m)" || { echo 'usage: make revision m="message"'; exit 1; }
	uv run --env-file .env alembic revision --autogenerate -m "$(m)"
