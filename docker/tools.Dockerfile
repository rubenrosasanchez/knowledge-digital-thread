# Imagen de herramientas: lint, pruebas y documentación sin instalar Python ni uv en la máquina.
# La usa el Makefile (make lint, make test y make docs) a través del servicio tools de Compose.
# Se construye desde la raíz del repositorio: docker build -f docker/tools.Dockerfile .
FROM ghcr.io/astral-sh/uv:0.13.10 AS uv

FROM python:3.12.12-slim-bookworm

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    FUSEKI_URL=http://fuseki:3030

WORKDIR /app

RUN useradd --system --uid 10001 --home-dir /app dt \
    && mkdir /informes \
    && chown dt:dt /app /informes

# Dependencias primero (con los grupos dev y docs), para aprovechar la caché de capas.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --all-groups --no-install-project

# El repositorio completo, salvo lo que excluye .dockerignore, y el paquete en modo editable.
COPY --chown=dt:dt . .
RUN uv sync --locked --all-groups

USER dt
