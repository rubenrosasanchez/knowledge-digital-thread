# Proposal

## Why

Las sugerencias de enlaces generadas por la IA se almacenan inicialmente como pendientes en el grafo `suggestions` sin alterar los enlaces validados del grafo `main`. Para que una persona pueda aprobar o descartar cada propuesta desde la aplicación web, la interfaz necesita mostrar las sugerencias con su confianza y justificación, cambiar su estado a `accepted` o `rejected` y consolidar únicamente las aceptadas en `main`.

Issue: **E7 – Aceptar o rechazar sugerencias (#36)**. Objetivo específico: **OE5** (interfaz web para navegar el grafo, consultar trazabilidad y revisar sugerencias).

## What Changes

- Nuevas funciones en `src/dt/linking/suggestions_rdf.py` (reexportadas en `dt.linking`):
  - `accept_suggestion_in_graphs`: actualiza `dt:status` a `"accepted"` en `suggestions` y añade la terna `(subject, predicate, object)` al grafo `main` (RF-16, RF-17).
  - `reject_suggestion_in_graphs`: actualiza `dt:status` a `"rejected"` en `suggestions` sin modificar `main` (RF-18).
- Nuevo módulo `src/dt/ui/suggestions_review.py` que lista las sugerencias con los títulos de sus artefactos y persiste las aceptaciones y rechazos tanto en sesión local como en Fuseki (`urn:dt:graph:main` y `urn:dt:graph:suggestions`) (RF-37, RF-38).
- Actualización de `src/dt/ui/app.py` con la pantalla **Sugerencias** y botones rápidos de **Aceptar** / **Rechazar** en el detalle de vecinos del **Explorador**.
- Nuevos tests unitarios en `tests/unit/test_ui_suggestions_review.py` verificando el cambio de estado, la copia exclusiva de sugerencias aceptadas a `main`, la actualización visual en el explorador (RF-34) y la sincronización con Fuseki.

Fuera de alcance:
- Generación de nuevas sugerencias con el Copilot SDK desde el navegador (se ejecuta vía `dt suggest` / `dt.linking.generate`, tarea E3/E4).
- Edición manual de la confianza o justificación de una sugerencia.
- Conservar las revisiones al volver a ingerir los ficheros o regenerar las sugerencias: `dt ingest` reemplaza `main` y `publish_suggestions` reemplaza `suggestions`, así que se pierden las aceptaciones y los rechazos.

## Capabilities

### New Capabilities
- `revision-sugerencias`: listado y revisión humana de enlaces sugeridos por IA en Streamlit para aceptarlos (pasando a `accepted` y copiándolos a `main`) o rechazarlos (pasando a `rejected` sin alterar `main`).

### Modified Capabilities

## Impact

- Ficheros nuevos `src/dt/ui/suggestions_review.py`, `tests/unit/test_ui_suggestions_review.py` y `openspec/changes/revision-sugerencias/`.
- Ficheros modificados `src/dt/linking/suggestions_rdf.py`, `src/dt/linking/__init__.py` y `src/dt/ui/app.py`.
- Depende de la representación RDF de sugerencias (`E3`), el explorador (`E5 #34`) y el cliente de Fuseki (`B4`).
