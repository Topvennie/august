FROM python:3.15.3-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev

FROM python:3.15.3-slim
RUN groupadd --system --gid 1000 app \
  && useradd --system --uid 1000 --gid app --no-create-home app \
  && mkdir /data \
  && chown app:app /data
WORKDIR /app
COPY --from=builder /app /app
ENV PATH="/app/.venv/bin:$PATH" \
  PYTHONUNBUFFERED=1
USER app
EXPOSE 8080
CMD ["sh", "-c", "alembic upgrade head && exec august"]
