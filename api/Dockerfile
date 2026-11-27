# Multi-stage/slim Dockerfile for Resume Screening FastAPI Backend
FROM python:3.11-slim

# System dependencies for compiling/parsing documents if needed
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Security: Create non-root system user
RUN groupadd -r appgroup && useradd -r -g appgroup -d /home/appuser -m appuser

WORKDIR /app

# Copy dependency requirements
COPY requirements.txt .

# Install dependencies and download spaCy model at build time
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m spacy download en_core_web_sm

# Copy project source code and configuration
COPY src/ /app/src/
COPY api/ /app/api/
COPY configs/ /app/configs/
COPY pyproject.toml /app/

# Install local package in editable mode
RUN pip install --no-cache-dir -e .

# Create data directory and assign permissions to non-root user
RUN mkdir -p /app/data && chown -R appuser:appgroup /app

USER appuser

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH="/app/src:/app" \
    PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
