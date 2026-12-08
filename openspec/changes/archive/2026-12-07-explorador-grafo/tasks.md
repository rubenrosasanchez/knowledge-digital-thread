# Tasks

## 1. Preparación

- [x] 1.1 Añadir la dependencia `st-cytoscape` con `uv add st-cytoscape`

## 2. Lógica del explorador

- [x] 2.1 Implementar en `src/dt/ui/explorer.py` la lectura de artefactos, enlaces confirmados y enlaces sugeridos desde grafos `rdflib`
- [x] 2.2 Generar los elementos y la hoja de estilos de `st-cytoscape` con nodos coloreados por tipo (`requirement`, `part`, `test_case`) y enlaces sugeridos pendientes con línea discontinua
- [x] 2.3 Implementar el cálculo de vecinos, detalles de nodo seleccionado y resaltado de la cadena de trazabilidad

## 3. Interfaz y pruebas

- [x] 3.1 Actualizar `src/dt/ui/app.py` con la pantalla del explorador sobre el grafo de ejemplo
- [x] 3.2 Añadir tests unitarios en `tests/unit/test_ui_explorer.py` y verificar `uv run pytest`, `uv run ruff check src tests` y `uv run --group docs mkdocs build --strict`
