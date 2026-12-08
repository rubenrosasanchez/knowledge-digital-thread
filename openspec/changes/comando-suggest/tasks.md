# Tasks

## 1. Núcleo

- [x] 1.1 Implementar `core.suggest` con los tres modos y `Suggestions.notice`, y verificar con tests los escenarios "Sin credenciales", "Con credenciales" y "Copilot SDK no disponible"
- [x] 1.2 Fallar sin tocar el grafo `suggestions` si falta el fichero de precalculadas, y verificar el escenario "Sin fichero de precalculadas"

## 2. Línea de comandos

- [x] 2.1 Añadir la orden `dt suggest` con `--precalculadas`, `--base` y `--fuseki`, añadirla a `ORDENES` en `tests/unit/test_cli.py` y verificar con tests el escenario "Ayuda de una orden"
- [x] 2.2 Mostrar por la salida de error los avisos del log de `dt`, y verificar el escenario "Token clásico"
- [x] 2.3 Marcar los tests con `@pytest.mark.req` (RF-12, RF-14, RF-15, RNF-03 y RNF-06)

## 3. Documentación y Docker

- [x] 3.1 Documentar en `README.md` el uso de `dt suggest`, cómo conseguir y configurar el token y los errores típicos
- [x] 3.2 Copiar `data/` en la imagen de la aplicación y pasar `COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN` y `DT_COPILOT_MODEL` al servicio `app`
- [X] 3.3 Verificar `docker compose run --rm app dt suggest` sin token
- [ ] 3.4 Verificar que `uv run pytest`, `uv run ruff check src tests`, `uv run ruff format --check src tests` y `uv run --group docs mkdocs build --strict` pasan y que el CI está en verde

## Workflow follow-up

- Archivar el cambio con `openspec archive comando-suggest` tras fusionar el PR de E4 (#33).
- Mostrar `Suggestions.notice` en la interfaz al revisar sugerencias (E7 #36).