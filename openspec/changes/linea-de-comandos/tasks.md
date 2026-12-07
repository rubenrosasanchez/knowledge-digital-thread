# Tasks

## 1. Núcleo

- [x] 1.1 Implementar `read_sources` e `ingest` en `src/dt/core.py`, con la procedencia relativa a la carpeta base, y verificar con tests los escenarios "Ruta absoluta o desde otra carpeta", "Fichero fuera de la carpeta base", "Identificadores repetidos" y "Referencias rotas"
- [x] 1.2 Implementar `validate`, `trace` e `impact` sobre el almacén, con el parámetro fijado por `VALUES`, y verificar con un test que dan lo mismo que `dt.queries.ejecutar` en `rdflib`
- [x] 1.3 Implementar `MemoryStore` y verificar con un test que guarda copias y consulta cada grafo o su unión

## 2. Línea de comandos

- [x] 2.1 Implementar las órdenes `ingest`, `validate`, `trace` e `impact` en `src/dt/cli.py`, declarar el ejecutable `dt` en `pyproject.toml` y verificar con tests el escenario "Ayuda de una orden"
- [x] 2.2 Verificar con tests unitarios, sobre un `MemoryStore`, los escenarios "Respuestas esperadas del caso de estudio", "Fichero mal formado", "Artefacto que no está en el grafo", "Grafo vacío" y "Fuseki no disponible", y con `uv run dt validate data/con-defectos` el escenario "Versión con defectos"
- [x] 2.3 Verificar con tests funcionales contra Fuseki los escenarios "Caso de estudio", "Nueva ingesta tras un cambio", "Misma entrada, mismo grafo", "Versión sin defectos", "Versión con defectos" y "Respuestas esperadas del caso de estudio", y marcarlos con `@pytest.mark.req` (RF-31, RF-32, RF-24, RF-41, RNF-02 y RF-04)

## 3. Integración

- [ ] 3.1 Verificar que `uv run pytest`, `uv run pytest -m functional` con Fuseki en marcha, `uv run ruff check src tests`, `uv run ruff format --check src tests` y `uv run --group docs mkdocs build --strict` pasan y que el CI está en verde

## Workflow follow-up

- Archivar el cambio con `openspec archive linea-de-comandos` tras fusionar el PR de D7 (#29).
- Usar `dt ingest` y `dt validate --strict` en `make all` (B6 #16) y en el CI (B9 #44).
