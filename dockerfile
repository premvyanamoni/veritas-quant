# Use a slim, 2026-ready Python image
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for LanceDB and Redis
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Use UV for lightning-fast dependency installs
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install deps into a project-local .venv first (cached layer, independent of source changes)
# --no-dev excludes test-only deps (e.g. deepeval, which drags in a huge instrumentation tree)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

COPY . .
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"

# Expose ports for FastAPI and Chainlit
EXPOSE 8000
EXPOSE 8080

CMD ["uv", "run", "uvicorn", "veritas_quant.api:app", "--host", "0.0.0.0", "--port", "8000"]