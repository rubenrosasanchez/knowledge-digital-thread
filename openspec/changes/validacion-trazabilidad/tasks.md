# Tasks

## 1. Preparación

- [x] 1.1 Añadir la dependencia `pyshacl` con `uv add` y verificar que `uv sync --locked` funciona

## 2. Shapes

- [x] 2.1 Escribir `RequirementSatisfiedShape` en `shapes/trazabilidad.ttl` y verificar con un test el escenario "Grafo de ejemplo con un requisito sin satisfacer"
- [x] 2.2 Escribir `RequirementVerifiedShape` con un camino inverso y verificar con un test el escenario "Grafo de ejemplo con un requisito sin verificar"
- [x] 2.3 Escribir `TestCaseLinkedShape` y verificar con un test el escenario "Grafo de ejemplo con una prueba huérfana"

## 3. Informe

- [x] 3.1 Implementar la función de validación en `src/dt/validation/` y verificar con tests los escenarios "Grafo con huecos" y "Grafo sin huecos"
- [x] 3.2 Construir en un test el grafo de cada versión del caso de estudio a partir de `data/ground-truth.csv` y verificar los escenarios "Caso de estudio con defectos" y "Caso de estudio sin defectos"

## 4. Integración

- [ ] 4.1 Verificar que `uv run pytest`, `uv run ruff check src tests` y `uv run --group docs mkdocs build --strict` pasan y que el CI está en verde

## Workflow follow-up

- Archivar el cambio con `openspec archive validacion-trazabilidad` tras fusionar el PR de C4 (#21).
- Marcar con `@pytest.mark.req` la prueba del caso de estudio cuando la ingesta (D5 #27) genere el grafo.
