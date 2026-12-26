FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV UV_NO_DEV=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# Install dependencies
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

# Copy and install application
COPY . .
RUN uv sync --locked

# Ensure the virtual environment is on PATH
ENV PATH="/app/.venv/bin:$PATH"

# Run the application
CMD ["/app/.venv/bin/osunotifs"]

