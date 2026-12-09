# Proposal

## Why

Para evaluar la completitud de la trazabilidad y el alcance de un cambio de ingeniería sin ejecutar consultas SPARQL ni validaciones SHACL desde consola, la interfaz web necesita mostrar una matriz de cobertura con los huecos detectados, permitir marcar un artefacto como modificado para visualizar su subgrafo impactado y recargar el grafo activo desde la fuente seleccionada.

Issue: **E6 – Cobertura SHACL/SPARQL, impacto y re-ingesta en Streamlit (#35)**. Objetivo específico: **OE5** (interfaz web para navegar el grafo, consultar trazabilidad y revisar sugerencias).

## What Changes

- Nuevo módulo `src/dt/ui/coverage_impact.py` que calcula:
  - El informe de cobertura (`Q6`) y validación SHACL (`dt.validation.validar`), generando la matriz `Requisito × (Partes, Casos de prueba, Hueco SHACL)`.
  - El análisis de impacto (`Q5`) sobre enlaces confirmados (`not edge.suggested`), construyendo los elementos y estilos de Cytoscape para resaltar origen, artefactos afectados y aristas implicadas.
  - La recarga del grafo desde la fuente activa (`reingest_data`), dejando preparado el punto de integración `TODO(D7)` para `dt ingest`.
- Actualización de `src/dt/ui/app.py` con navegación entre las pantallas **Explorador**, **Cobertura** e **Impacto**, además del botón lateral **Re-ingerir datos**.
- Nuevos tests unitarios en `tests/unit/test_ui_coverage_impact.py` que validan la matriz de cobertura, los huecos SHACL, el filtrado de sugerencias en impacto y la recarga sin sobrescritura.

Fuera de alcance:
- Pipeline completo de ingesta desde ficheros ReqIF, SysML y Gherkin (`dt ingest`, tarea D7).
- Aceptar o rechazar sugerencias desde la interfaz copiando enlaces al grafo `main` en Fuseki (E7 #36).

## Capabilities

### New Capabilities
- `cobertura-impacto`: pantalla de cobertura con indicadores Q6, huecos SHACL y matriz por requisito; pantalla de impacto Q5 con resaltado del subgrafo alcanzado sobre enlaces confirmados; y acción de recarga del grafo desde la fuente seleccionada.

### Modified Capabilities

## Impact

- Ficheros nuevos `src/dt/ui/coverage_impact.py`, `tests/unit/test_ui_coverage_impact.py` y `openspec/changes/cobertura-impacto/`.
- Fichero modificado `src/dt/ui/app.py`.
- Depende de las consultas SPARQL (`Q5`, `Q6`), validación SHACL (`dt.validation`) y el explorador base (`E5 #34`).
