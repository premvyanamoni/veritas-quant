# Use a slim, 2026-ready Python image
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for LanceDB and Redis
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Use UV for lightning-fast dependency installs
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
COPY pyproject.toml uv.lock .
RUN uv pip install --system -r pyproject.toml

COPY . .

# Expose ports for FastAPI and Chainlit
EXPOSE 8000
EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]