# Proposal

## Why

Para que un ingeniero de sistemas pueda inspeccionar la trazabilidad del hilo digital sin escribir consultas SPARQL ni leer ficheros RDF, necesita una vista visual interactiva del grafo donde distinguir de un vistazo requisitos, partes y pruebas, explorar el vecindario de cualquier artefacto y diferenciar los enlaces validados de las sugerencias propuestas por la IA.

Issue: **E5 – Explorador del grafo en Streamlit (#34)**. Objetivo específico: **OE5** (interfaz web para navegar el grafo, consultar trazabilidad y revisar sugerencias).

## What Changes

- Nueva dependencia `st-cytoscape` en `pyproject.toml` para incrustar Cytoscape.js dentro de Streamlit.
- Nuevo módulo `src/dt/ui/explorer.py` que construye el modelo visual del grafo (nodos coloreados por tipo, aristas confirmadas con línea continua, aristas sugeridas pendientes con línea discontinua, cálculo de vecinos y cadena de trazabilidad resaltada, y extracción de detalles de cada nodo).
- Actualización de `src/dt/ui/app.py` con la pantalla del **Explorador**, cargando por defecto el grafo de ejemplo (`tests/fixtures/grafo-ejemplo.ttl`) con opción de mostrar sugerencias de IA o conectar con Fuseki.
- Nuevos tests unitarios en `tests/unit/test_ui_explorer.py` que verifican la estructura de nodos, estilos, selección de detalle/vecinos y distinción visual de enlaces sugeridos sin necesitar navegador ni servicios externos.

Fuera de alcance:
- Pantallas de cobertura (matriz SHACL) y de análisis de impacto, así como el botón de re-ingesta de datos (E6 #35).
- Aceptar o rechazar sugerencias desde la interfaz copiando enlaces al grafo `main` en Fuseki (E7 #36).
- Chat en lenguaje natural, edición de artefactos desde la interfaz y autenticación multiusuario.

## Capabilities

### New Capabilities
- `explorador-grafo`: visualización interactiva del grafo de trazabilidad con nodos coloreados por tipo, inspección de detalle y vecinos al seleccionar un nodo, resaltado de su cadena de trazabilidad y distinción con línea discontinua de los enlaces sugeridos.

### Modified Capabilities

## Impact

- Ficheros nuevos `src/dt/ui/explorer.py`, `tests/unit/test_ui_explorer.py` y `openspec/changes/explorador-grafo/`.
- Fichero modificado `src/dt/ui/app.py` y `pyproject.toml` / `uv.lock`.
- Depende de la ontología y el grafo de ejemplo (C1 #18).
- Nueva dependencia: `st-cytoscape`.
