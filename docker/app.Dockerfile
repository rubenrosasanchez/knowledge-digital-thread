# Imagen de la aplicación: paquete dt y la interfaz Streamlit.
# Se construye desde la raíz del repositorio: docker build -f docker/app.Dockerfile .
FROM ghcr.io/astral-sh/uv:0.13.10 AS uv

FROM python:3.12.12-slim-bookworm

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    FUSEKI_URL=http://fuseki:3030 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

# Dependencias primero, para aprovechar la caché de capas.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project

# El paquete se instala en modo editable desde /app/src: dt busca las shapes, los datos y las
# sugerencias precalculadas en la raíz del repositorio (/app), que es donde se copian.
COPY src ./src
COPY .streamlit ./.streamlit
COPY shapes ./shapes
# Caso de estudio y sugerencias precalculadas, para dt suggest dentro del contenedor (E4).
COPY data ./data
RUN uv sync --locked --no-dev \
    && useradd --system --uid 10001 --home-dir /app dt

USER dt
EXPOSE 8501

HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=10 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4)"

CMD ["streamlit", "run", "/app/src/dt/ui/app.py", "--server.address=0.0.0.0", "--server.port=8501"]