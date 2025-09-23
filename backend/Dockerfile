FROM python:3.13-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN pip install uv

# Copy local dependencies first
COPY backend/deps/ ./deps/

# Copy dependency files
COPY backend/pyproject.toml backend/uv.lock ./

# Install dependencies
RUN uv sync --frozen

# Copy application code
COPY backend/ .

# Expose port
EXPOSE 8000

# Development command (will be overridden in docker-compose)
CMD ["uv", "run", "uvicorn", "gde.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]