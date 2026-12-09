# Tasks

## 1. Lógica de cobertura, impacto y recarga

- [x] 1.1 Implementar en `src/dt/ui/coverage_impact.py` el cálculo del informe de cobertura (`Q6` + validación SHACL) y los registros tabulares por requisito
- [x] 1.2 Implementar el informe de impacto (`Q5`) excluyendo enlaces sugeridos pendientes y los estilos de subgrafo resaltado para `st-cytoscape`
- [x] 1.3 Implementar `reingest_data` recargando desde la fuente seleccionada y dejando `TODO(D7)` para `dt ingest`

## 2. Interfaz y pruebas

- [x] 2.1 Integrar en `src/dt/ui/app.py` las pantallas de Cobertura e Impacto y el botón lateral de recarga
- [x] 2.2 Añadir tests unitarios en `tests/unit/test_ui_coverage_impact.py` y verificar `uv run pytest` y `uv run ruff check .`
