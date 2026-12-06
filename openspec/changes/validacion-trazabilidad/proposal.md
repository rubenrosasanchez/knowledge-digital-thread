# Proposal

## Why

El valor del hilo digital está en encontrar sus huecos: requisitos que ninguna parte del modelo satisface, requisitos que ninguna prueba verifica y pruebas que no verifican nada. Detectarlos con reglas declarativas y estándar (SHACL) permite revisarlas como un artefacto más y ejecutarlas igual en la aplicación y en el CI.

Issue: **C4 – Shapes SHACL de trazabilidad (#21)**. Objetivo específico: **OE4** (lógica para enlazar los módulos e identificar sus dependencias).

## What Changes

- Nuevo fichero `shapes/trazabilidad.ttl` con tres shapes: `RequirementSatisfiedShape`, `RequirementVerifiedShape` y `TestCaseLinkedShape`, con mensajes en español.
- Nueva función de validación en `src/dt/validation/` que valida un grafo `rdflib` con pySHACL y devuelve un informe legible (shape, artefacto y mensaje de cada violación).
- La validación no es bloqueante: las violaciones se devuelven en el informe, sin lanzar excepción ni modificar el grafo.

Fuera de alcance:
- Validación SHACL en el almacén (Fuseki) o que impida la carga de datos.
- Integración en la CLI (D7 #29) y en la interfaz (E6 #35), y validación del grafo cargado en Fuseki (B4 #14).
- Shapes de forma de los datos (tipos de los valores, cardinalidad de `dcterms:identifier`, etc.).
- Validación de los enlaces sugeridos por IA en `<urn:dt:graph:suggestions>`.

## Capabilities

### New Capabilities
- `validacion-trazabilidad`: detección de los huecos de trazabilidad del grafo con SHACL y generación de un informe no bloqueante.

### Modified Capabilities

## Impact

- Ficheros nuevos `shapes/trazabilidad.ttl` y `src/dt/validation/`, y tests en `tests/unit/test_validacion.py`.
- Depende de la ontología y el grafo de ejemplo (C1 #18) y del caso de estudio (C2 #19).
- Nueva dependencia: `pyshacl`.
