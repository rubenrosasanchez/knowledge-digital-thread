# Tasks

## 1. Lógica de aceptación y rechazo en RDF

- [x] 1.1 Implementar `accept_suggestion_in_graphs` y `reject_suggestion_in_graphs` en `src/dt/linking/suggestions_rdf.py` y reexportarlas en `dt.linking`
- [x] 1.2 Implementar `src/dt/ui/suggestions_review.py` para listar sugerencias y sincronizar aceptación/rechazo con sesión local y Fuseki

## 2. Interfaz y pruebas

- [x] 2.1 Añadir en `src/dt/ui/app.py` la pantalla de revisión de sugerencias y las acciones rápidas en el explorador
- [x] 2.2 Añadir tests unitarios en `tests/unit/test_ui_suggestions_review.py` y verificar `uv run pytest` y `uv run ruff check .`
