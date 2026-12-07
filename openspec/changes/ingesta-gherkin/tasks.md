# Tasks

## 1. Preparación

- [x] 1.1 Añadir la dependencia `gherkin-official` con `uv add` y verificar que `uv sync --locked` funciona

## 2. Lector de Gherkin

- [x] 2.1 Leer los escenarios a `TestCase` y verificar con tests los escenarios "Escenarios etiquetados y sin etiquetar" y "Esquema de escenario y regla"
- [x] 2.2 Convertir las etiquetas `@REQ-xxx` propias y heredadas en enlaces y verificar con tests los escenarios "Etiquetas heredadas", "Otras etiquetas" y "Procedencia"
- [x] 2.3 Leer los ficheros del caso de estudio y verificar con un test el escenario "Caso de estudio del dron" en las dos versiones
- [x] 2.4 Gestionar los errores con `GherkinParseError` y verificar con tests los escenarios "Error de sintaxis", "Escenario sin identificador", "Etiqueta de requisito mal formada", "Identificador repetido" y "Fichero que no está en UTF-8"

## 3. Integración

- [x] 3.1 Marcar con `@pytest.mark.req("RF-04")` las pruebas de errores de los tres parsers, ahora que hay uno de cada formato, y verificar que `uv run pytest -m req` las recoge
- [ ] 3.2 Verificar que `uv run pytest`, `uv run ruff check src tests`, `uv run ruff format --check src tests` y `uv run --group docs mkdocs build --strict` pasan y que el CI está en verde

## Workflow follow-up

- Archivar el cambio con `openspec archive ingesta-gherkin` tras fusionar el PR de D4 (#26).
