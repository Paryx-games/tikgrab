FROM python:3.13-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_NO_CACHE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY main.py ./
COPY tikgrab.png ./

LABEL org.opencontainers.image.title="TikGrab" \
      org.opencontainers.image.description="A self-hosted TikTok video downloader" \
      org.opencontainers.image.source="https://github.com/Paryx-games/tikgrab" \
      org.opencontainers.image.url="https://github.com/Paryx-games/tikgrab" \
      org.opencontainers.image.licenses="MIT"

USER 10001:10001

EXPOSE 8000

ENTRYPOINT ["/opt/venv/bin/uvicorn"]
CMD ["main:app", "--host", "0.0.0.0", "--port", "8000"]
