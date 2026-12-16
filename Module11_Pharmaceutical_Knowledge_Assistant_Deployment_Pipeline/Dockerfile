# ---- Kempen Pharma SOP Assistant ---------------------------------------------------------------
# Multi-stage build: dependencies in a builder stage, slim runtime, non-root user, healthcheck.
# Build:  docker build -t sop-assistant:dev --build-arg APP_VERSION=1.0.0 --build-arg GIT_SHA=$(git rev-parse --short HEAD) .
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
ARG APP_VERSION=0.0.0-dev
ARG GIT_SHA=local
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    APP_VERSION=${APP_VERSION} GIT_SHA=${GIT_SHA} \
    SOP_DIR=/app/data/sops LLM_PROVIDER=ollama LLM_BASE_URL=http://ollama:11434/v1
LABEL org.opencontainers.image.title="sop-assistant" org.opencontainers.image.version="${APP_VERSION}" org.opencontainers.image.revision="${GIT_SHA}"
COPY --from=builder /install /usr/local
RUN useradd --create-home --uid 10001 appuser
WORKDIR /app
COPY app/ app/
COPY data/sops/ data/sops/
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
