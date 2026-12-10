# Tasks

## 1. Suggester del Copilot SDK

- [x] 1.1 Leer el token y el modelo del entorno (`settings_from_env`) y verificar con tests los escenarios "Token clásico" y "Configuración visible sin exponer el token"
- [x] 1.2 Implementar `CopilotLinkSuggester` con lotes por requisito y el prompt del contrato de E2, y verificar con respuestas grabadas los escenarios "Sugerencias de los dos tipos" y "Par ya enlazado"
- [x] 1.3 Descartar y registrar las respuestas mal formadas, y verificar los escenarios "Un lote fuera de esquema" y "Respuesta que no es JSON"

## 2. Grafo suggestions y respaldo

- [x] 2.1 Convertir las sugerencias a `dt:SuggestedLink` pendientes y publicarlas en el grafo `suggestions`, y verificar el escenario "Caso de estudio"
- [x] 2.2 Cargar `data/suggestions.ttl` sin credenciales o sin SDK, y verificar los escenarios "Sin token" y "SDK no disponible"
- [x] 2.3 Documentar la configuración de la IA (variables, tipos de token y modelo) en `README.md`

## 3. Sugerencias precalculadas

- [x] 3.1 Ejecutar `uv run python -m dt.linking.generate` con un token válido y subir `data/suggestions.ttl`
- [x] 3.2 Documentar en `data/README.md` la fecha, el modelo y el comando, y añadir un test que compruebe que `data/suggestions.ttl` solo tiene `dt:SuggestedLink` pendientes sobre pares candidatos
- [x] 3.3 Verificar que `uv run pytest`, `uv run ruff check src tests`, `uv run ruff format --check src tests` y `uv run --group docs mkdocs build --strict` pasan y que el CI está en verde

## Workflow follow-up

- Archivar el cambio con `openspec archive sugerencias-ia` tras fusionar el PR de E3 (#32).