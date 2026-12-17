# API de clasificación (#38, #39) y su despliegue en Render (#42, #43).
# Guías: docs/docker.md y docs/despliegue.md.
# La imagen lleva solo dependencias, código de src/ y api/ y el paquete del modelo final:
# ni el CSV, ni .env, ni MLflow (.dockerignore funciona como lista blanca).
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    TF_CPP_MIN_LOG_LEVEL=2 \
    MODEL_PACKAGE_DIR=models/2026-12-16-red-optuna-4c5e184c

WORKDIR /app

# Dependencias primero: la capa se reutiliza mientras no cambie uv.lock.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src/ src/
COPY api/ api/
COPY models/2026-12-16-red-optuna-4c5e184c/ models/2026-12-16-red-optuna-4c5e184c/

RUN useradd --create-home --uid 10001 api
USER api

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('PORT', '8000')}/health\", timeout=4)"]

# Dentro del contenedor se escucha en 0.0.0.0 para que Docker pueda reenviar el puerto;
# task docker:run solo lo publica en 127.0.0.1 del anfitrión. PORT lo fija Render (#43);
# sin él, 8000. exec deja a uvicorn como proceso principal para que reciba Ctrl+C.
CMD ["sh", "-c", "exec uvicorn api.main:create_app --factory --host 0.0.0.0 --port \"${PORT:-8000}\" --no-access-log"]
