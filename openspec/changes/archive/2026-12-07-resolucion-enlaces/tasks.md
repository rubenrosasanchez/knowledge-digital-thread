# Tasks

## 1. Resolución de enlaces

- [x] 1.1 Implementar `resolve_explicit_links` en `src/dt/linking/explicit.py` y verificar con tests los escenarios "Enlaces de un modelo y de unas pruebas" y "Enlace declarado varias veces"
- [x] 1.2 Generar los avisos `BrokenReference` y registrarlos en el log, y verificar con tests los escenarios "Etiqueta de un requisito inexistente", "Satisfy hacia un requisito inexistente", "Faltan los dos extremos" y "Registro en el log"
- [x] 1.3 Verificar con un test el escenario "Caso de estudio" en las dos versiones

## 2. Comprobaciones adicionales

- [x] 2.1 Avisar de los requisitos y las pruebas que declara el modelo SysML y no existen (`declared_ids`), sin repetir el aviso de un enlace, y verificar con tests los escenarios de la capacidad
- [x] 2.2 Avisar de los identificadores repetidos (`DuplicateIdentifier`) y verificar con tests sus escenarios, incluido el caso de estudio sin avisos

## 3. Integración

- [x] 3.1 Exportar `resolve_explicit_links`, `ResolvedLinks`, `BrokenReference` y `DuplicateIdentifier` desde `dt.linking` y marcar los tests con `@pytest.mark.req("RF-08", "RF-09", "RF-10", "RF-11")`
- [x] 3.2 Verificar que `uv run pytest`, `uv run ruff check src tests`, `uv run ruff format --check src tests` y `uv run --group docs mkdocs build --strict` pasan y que el CI está en verde

## Workflow follow-up

- Archivar el cambio con `openspec archive resolucion-enlaces` tras fusionar el PR de D6 (#28).
