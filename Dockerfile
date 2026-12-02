# syntax=docker/dockerfile:1

FROM python:3.11-slim

# uv binary, pinned by digest so builds are reproducible
COPY --from=ghcr.io/astral-sh/uv:0.9.5@sha256:3b3d6a0b0a7b8e1a0f6c2f9e5d4c7b1a8e2f3c9d6b5a4e7f1c0d9b8a7e6f5c4d /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# uid/gid 10001: no shell, no home, nothing to log into
RUN groupadd --gid 10001 bot \
 && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin bot

# dependency layer first — only invalidates when the lock actually changes
COPY pyproject.toml uv.lock .python-version* ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-dev --frozen --no-install-project

# app layer
COPY app ./app
COPY alembic.ini ./
COPY migrations ./migrations
COPY docker-entrypoint.sh ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-dev --frozen \
 && chmod +x docker-entrypoint.sh \
 && mkdir -p /app/data \
 && chown -R 10001:10001 /app

USER 10001:10001

ENV ENVIRONMENT=production

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import sys, socket; s=socket.create_connection(('127.0.0.1', int(__import__('os').environ.get('PORT', '8000'))), 3); s.close()" || exit 1

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["python", "-m", "app"]
