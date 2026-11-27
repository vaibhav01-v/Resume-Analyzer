# Slim Dockerfile for Resume Screening Streamlit Frontend
FROM python:3.11-slim

# System curl for container health checks
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Security: Create non-root system user
RUN groupadd -r appgroup && useradd -r -g appgroup -d /home/appuser -m appuser

WORKDIR /app

# Copy dependency requirements
COPY requirements.txt .

# Install dependencies (only frontend and core needed)
RUN pip install --no-cache-dir -r requirements.txt

# Copy frontend source code and configs
COPY frontend/ /app/frontend/
COPY configs/ /app/configs/

# Create .streamlit directory for non-root configuration
RUN mkdir -p /home/appuser/.streamlit && chown -R appuser:appgroup /app /home/appuser

USER appuser

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH="/app" \
    API_BASE_URL="http://api:8000"

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

CMD ["python", "-m", "streamlit", "run", "frontend/app.py", "--server.port", "8501", "--server.address", "0.0.0.0", "--server.headless", "true"]
