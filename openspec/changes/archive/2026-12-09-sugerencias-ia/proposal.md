# Proposal

## Why

La resolución de enlaces explícitos (D6) solo conserva los enlaces que declaran los artefactos. En la versión con defectos del caso de estudio faltan 9 enlaces correctos que no figuran en ningún fichero, y esos huecos son los que el hilo digital debe ayudar a cerrar. El ADR-004 decide cubrirlos con un enlazado híbrido: la IA propone los enlaces que faltan, pero solo en un grafo aparte y pendientes de revisión, de modo que el grafo validado no cambia sin aprobación humana. Esta capacidad es la fase B del enlazado (arquitectura 4.4).

Issue: **E3 – Sugerencias de enlaces con el Copilot SDK (#32)**. Objetivo específico: **OE4** (enlazado de artefactos y validación). Requisitos del proyecto: **RF-12**, **RF-13**, **RF-14**, **RF-15** y **RNF-03**, con las pruebas aisladas del servicio de IA que exige **RNF-06**.

## What Changes

- Nuevo módulo `src/dt/linking/copilot.py` con `CopilotLinkSuggester`, una implementación de `LinkSuggester` (E2) que usa el GitHub Copilot SDK. Agrupa los pares candidatos de `build_candidate_pairs` por requisito, envía un prompt por lote, cada uno en una sesión nueva y sin herramientas, y valida cada respuesta con `parse_suggestions_response` contra `SUGGESTION_RESPONSE_SCHEMA`.
- El prompt pide el contrato de E2: `{"suggestions": [{source, relation, target, confidence, rationale}]}` con `relation` igual a `satisfiedBy` o `validatesRequirement`, y solo pares de la lista de candidatos. Si el modelo envuelve el JSON en un bloque de código, se quita antes de validar.
- La configuración se lee del entorno (`settings_from_env`): el token de `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` o `GITHUB_TOKEN`, y el modelo, opcional, de `DT_COPILOT_MODEL`. Un token clásico `ghp_` se ignora con un aviso, porque el SDK no lo admite. El log indica de qué variable sale el token y qué modelo se usa, pero el token nunca se escribe en el log, en la representación de la configuración ni en el repositorio. La configuración se documenta en el `README.md`.
- Nuevo módulo `src/dt/linking/suggestions_rdf.py`: convierte cada sugerencia en un `dt:SuggestedLink` con `rdf:subject`, `rdf:predicate`, `rdf:object`, `dt:confidence`, `dt:rationale` y `dt:status "pending"`; carga las sugerencias precalculadas; publica el grafo en `<urn:dt:graph:suggestions>`, y ofrece `generate_suggestions`, que usa el Copilot SDK si hay credenciales y, si no, o si el SDK no está disponible, carga `data/suggestions.ttl`.
- Nuevo script `python -m dt.linking.generate`, que lee el caso de estudio con `dt.core.read_sources` (D7), que ya resuelve los enlaces explícitos, pide las sugerencias al modelo y escribe `data/suggestions.ttl` con la fecha, el modelo y el comando en la cabecera. Sin token termina con error y no toca el fichero.
- Nueva dependencia `github-copilot-sdk`, fijada en `uv.lock`. Se importa dentro de la llamada al servicio, así que las pruebas unitarias no la usan.

Fuera de alcance:
- El comando `dt suggest` de la CLI (E4 #33), que llamará a `generate_suggestions` y `publish_suggestions`.
- Aceptar o rechazar sugerencias en la interfaz y copiar las aceptadas al grafo `main` (E7 #36, RF-16).
- Medir la precisión y la exhaustividad de las sugerencias frente a `data/ground-truth.csv` (A13).
- Conservar el estado de las sugerencias ya revisadas al volver a generarlas: publicar reemplaza el grafo `suggestions` entero.

## Capabilities

### New Capabilities
- `enlazado-sugerido`: propuesta con IA de enlaces para los artefactos sin enlace explícito, guardados como pendientes en el grafo `suggestions`, con respaldo precalculado cuando no hay credenciales.

### Modified Capabilities

## Impact

- Código nuevo en `src/dt/linking/copilot.py`, `src/dt/linking/suggestions_rdf.py` y `src/dt/linking/generate.py`, y exportaciones en `src/dt/linking/__init__.py`; tests en `tests/unit/test_sugerencias_copilot.py`, que no llaman al servicio de IA ni a Fuseki.
- Fichero nuevo `data/suggestions.ttl`, generado con el modelo, y su procedencia en `data/README.md`.
- Depende de la PoC del SDK (E1 #30), de la interfaz y el esquema de `LinkSuggester` (E2 #31), de la ontología (C2), del cliente de Fuseki (B4), de la resolución de enlaces explícitos (D6 #28) y de la lectura de fuentes de la CLI (D7 #29).
- Añade la dependencia `github-copilot-sdk`.