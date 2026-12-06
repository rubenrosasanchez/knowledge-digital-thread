# Plan de trabajo

Este documento reparte el desarrollo de `knowledge-digital-thread` en tareas que se pueden asignar por separado. Parte del alcance descrito en [01-arquitectura.md](01-arquitectura.md) y no lo modifica.

Cada tarea se registra como una issue de GitHub con una etiqueta de tipo (`feature`, `bug`, `docs`, `ci`, `chore`), una de flujo (A a E) y una de objetivo específico (OE1 a OE6). Las tareas sin dependencias se pueden empezar desde el primer momento. Las demás indican qué tarea necesitan.

Versión actual: 1.4. Los cambios de cada versión están en el [historial](#historial-de-versiones) del final. La prioridad y el sprint de cada tarea se gestionan en el tablero del proyecto y no se repiten aquí.

## Orden de arranque

Antes de empezar el desarrollo se escriben los requisitos del proyecto (A4) y se estima el esfuerzo con COSYSMO a partir de ellos (A5), de modo que la estimación queda fechada antes de construir. Por eso C1, C2 y D1, de las que depende casi todo lo demás, esperan a A5.

Mientras tanto se puede avanzar en lo que no depende de los requisitos: la línea base y los riesgos (A3), inicializar OpenSpec (A6), el entorno (B1 y B3) y la prueba del Copilot SDK (E1).

## Contratos compartidos

Varios flujos trabajan contra las mismas definiciones, así que conviene fijarlas antes de repartir el resto. Son pocas y pequeñas:

1. Convención de identificadores (`REQ-001`, `PART-Battery`, `TC-07`) y patrón de URIs `https://w3id.org/kdt/id/{tipo}/{ID}`.
2. Modelo de dominio en `src/dt/model.py`: `Requirement`, `Part` y `TestCase`.
3. Borrador de la ontología en `ontology/dt.ttl`, con los términos OSLC y `dt:` que se van a usar.
4. Grafo de ejemplo en `tests/fixtures/grafo-ejemplo.ttl`, pequeño y con huecos de trazabilidad a propósito.
5. Interfaz `LinkSuggester` y firma del cliente de almacén.
6. Esqueleto del repositorio, con las ramas `develop` y `feature/<issue>-<descripcion>`.

El modelo de dominio (D1) y el grafo de ejemplo (C1) son los que más tareas desbloquean. Una vez fusionados en `develop`, cada flujo puede avanzar con el grafo de ejemplo sin esperar a que los demás terminen.

## Flujo A: proceso, documentación y evaluación

| ID | Tarea | Depende de | OE |
|---|---|---|---|
| A1 | Configurar GitHub: Project con sprints, etiquetas, milestones por objetivo específico, rama `develop` y protección de `main` | Ninguna | OE1 |
| A2 | Subir la documentación de arquitectura al repositorio y crear las issues de todos los flujos | A1 | OE1 |
| A3 | Línea base de alcance, plazo y esfuerzo, y registro de riesgos | Ninguna | OE6 |
| A4 | Requisitos del propio proyecto en patrones EARS, trazados a los objetivos específicos | Ninguna | OE2 |
| A5 | Estimación de esfuerzo con COSYSMO a partir de los requisitos de A4, comprobando los pesos en la fuente original, y registro del esfuerzo real para compararlo al final | A4 | OE6 |
| A6 | Inicializar OpenSpec en el repositorio | Ninguna | OE1 |
| A7 | ADR-001, 002, 004 y 005 en formato MADR (el ADR-003 lo escribe quien haga D3) | Ninguna | OE1, OE2 |
| A8 | Diseño del experimento de evaluación y de sus métricas | A4, C1, C2 | OE6 |
| A9 | Guion de la demo, ejecución del experimento e informe de evaluación | E4, E6, E7, B9, A13 | OE6 |
| A10 | Completar `00-planteamiento.md` según la Actividad 0, incluido el estado de la cuestión | Ninguna | OE1 |
| A11 | README del repositorio. El enlace a la página publicada lo añade B7 | Ninguna | OE1 |
| A12 | Etiqueta `v0.1-planteamiento` | A10, A11 | OE1 |
| A13 | Scripts de evaluación: corrección de las consultas, defectos detectados y precisión y exhaustividad de las sugerencias de IA, y hoja de registro de la medición | C2, C4, C5, E3 | OE6 |

## Flujo B: plataforma, calidad y almacén

| ID | Tarea | Depende de | OE |
|---|---|---|---|
| B1 | `pyproject.toml` con uv, Ruff y pytest | Ninguna | OE4 |
| B2 | Workflow de CI: Ruff, tests con cobertura y radon | B1 | OE4 |
| B3 | Dockerfile de Fuseki con versión fijada, `config.ttl` (TDB2) y `docker-compose.yml` | Ninguna | OE4 |
| B4 | Cliente de Fuseki: carga por Graph Store Protocol y consultas SPARQL | B3, C1 | OE4 |
| B5 | MkDocs y script que genera la matriz de trazabilidad y la VCRM | B1, A4 | OE6 |
| B6 | `Makefile` con el objetivo `make all` | B2, B3, B5, D7, B8, B9 | OE4 |
| B7 | Workflows de publicación de la documentación y de las imágenes en GHCR, y enlace de la página en el README | B5, B6 | OE4 |
| B8 | Imagen de la app y servicio `app` en `docker-compose.yml` | B1, B3 | OE4 |
| B9 | Tests funcionales contra Fuseki en el CI | B2, B3, B4, C2, C4, C5, D7 | OE4, OE6 |

## Flujo C: semántica y datos

| ID | Tarea | Depende de | OE |
|---|---|---|---|
| C1 | `ontology/dt.ttl` y `tests/fixtures/grafo-ejemplo.ttl` | A5 | OE2 |
| C2 | Caso de estudio del dron en ReqIF, SysML v2 y Gherkin (unos 10 requisitos, 8 partes y 10 pruebas), con `data/ground-truth.csv` | A5 | OE6 |
| C3 | Documentar los defectos inyectados en el caso de estudio | C2 | OE6 |
| C4 | `shapes/trazabilidad.ttl` con las tres shapes y sus tests | C1 | OE4 |
| C5 | Consultas Q1 a Q6 en ficheros `.rq`, con tests sobre el grafo de ejemplo | C1 | OE4 |

## Flujo D: ingesta

| ID | Tarea | Depende de | OE |
|---|---|---|---|
| D1 | `model.py` con las dataclasses y la convención de identificadores | A5 | OE2 |
| D2 | Parser de ReqIF con tests unitarios | D1 | OE3 |
| D3 | Gramática Lark para el subconjunto de SysML v2, con tests y ADR-003 | D1 | OE3 |
| D4 | Parser de Gherkin con tests unitarios | D1 | OE3 |
| D5 | Mapeo de los objetos de dominio a RDF | D1, C1 | OE3 |
| D6 | Resolución de enlaces explícitos, con avisos para los identificadores que no existen | D5, D3, D4 | OE4 |
| D7 | CLI con Typer: `ingest`, `validate`, `trace` e `impact` | D6, B4, C4, C5, D2 | OE4 |

Hasta que C2 publique el caso de estudio, los parsers se prueban con ficheros de muestra propios en `tests/fixtures`.

## Flujo E: IA e interfaz

| ID | Tarea | Depende de | OE |
|---|---|---|---|
| E1 | Prueba de concepto del Copilot SDK con las cuentas del equipo | Ninguna | OE4 |
| E2 | Interfaz `LinkSuggester`, doble de pruebas con respuestas grabadas y esquema JSON de la respuesta | D1 | OE4 |
| E3 | Sugerencias de enlaces con el Copilot SDK y generación de `data/suggestions.ttl` | E1, E2, C2, B4, D6 | OE4 |
| E4 | Comando `dt suggest` | E3, D7 | OE4 |
| E5 | Pantalla del explorador en Streamlit con `st-cytoscape`, sobre el grafo de ejemplo | C1 | OE5 |
| E6 | Pantallas de cobertura y de impacto, con un botón para volver a ingerir los datos | E5, C4, C5 | OE5 |
| E7 | Aceptar o rechazar sugerencias y copiar las aceptadas al grafo `main` | E3, E5, B4 | OE5 |

Si el Copilot SDK no funciona con las credenciales disponibles, el sistema carga `data/suggestions.ttl` y las tareas E3 y E4 se adaptan a ese caso.

## Puntos de integración

| Hito | Qué debe funcionar |
|---|---|
| I1 | Recorrido completo con enlaces explícitos: ficheros fuente, RDF, carga en Fuseki, validación SHACL, consultas y CLI, con el CI en verde |
| I2 | Interfaz sobre el grafo real, sugerencias de IA aprobables desde la interfaz y tests funcionales contra Fuseki |
| Cierre | `make all` en una máquina limpia, con documentación generada y evaluación ejecutada |

## Convenciones

- Cada tarea tiene su issue y su rama `feature/<issue>-<descripcion>` creada desde `develop`.
- A `main` solo se llega por pull request con el CI en verde. No se fusiona código sin tests.
- Cada funcionalidad grande (parsers, enlazado con IA, validación e interfaz) empieza con una propuesta en `openspec/`, escrita por quien la implementa. La propuesta figura como criterio de aceptación de D2 (parsers), E3 (enlazado con IA), C4 (validación) y E5 (interfaz).
- Los tests unitarios no llaman al LLM ni a Fuseki. Usan `rdflib` en memoria y el doble de `LinkSuggester`.
- Los flujos son dueños de sus carpetas para reducir conflictos al fusionar: A en `docs/` y `openspec/`, B en `docker/`, `.github/`, `Makefile` y `src/dt/store/`, C en `ontology/`, `shapes/`, `data/`, `src/dt/validation/` y `src/dt/queries/`, D en `src/dt/ingest/`, `src/dt/mapping/` y `src/dt/cli.py`, E en `src/dt/linking/` y `src/dt/ui/`.
- No hay un reparto cerrado de tareas. Cada persona coge del tablero la tarjeta de mayor prioridad que esté en Ready, se la asigna al empezarla y la pasa a In progress. Como mucho tiene dos en marcha a la vez, y anota el tamaño (Size) al cogerla.
- Al cerrar cada tarea se anota el esfuerzo real, para compararlo con la estimación de A5.

## Historial de versiones

| Versión | Fecha | Cambios |
|---|---|---|
| 1.0 | 2026-11-26 | Primera versión: contratos compartidos y tareas de los cinco flujos |
| 1.1 | 2026-11-29 | Se elimina el registro de uso de IA de las convenciones y se añaden las tareas A10 a A12 (planteamiento, README y etiqueta) |
| 1.2 | 2026-12-01 | Se corrigen las dependencias de A8, A11, B5, B6, D6, D7, E3 y E7, se añaden B8, B9 y A13, A7 pasa a cuatro ADR, A9 incluye el informe de evaluación y E6 el botón de re-ingesta, se recoge la propuesta de OpenSpec como criterio de D2, E3, C4 y E5, y el caso de estudio se reduce a unos 10 requisitos, 8 partes y 10 pruebas (también en la arquitectura, que pasa a la versión 0.3) |
| 1.3 | 2026-12-01 | Los requisitos (A4) y la estimación (A5) pasan a ir antes del desarrollo: A5 depende de A4, y C1, C2 y D1 dependen de A5. Se añade la sección de orden de arranque y se sustituye el reparto cerrado por la toma de tareas por cola. La planificación de la arquitectura pasa de cuatro sprints semanales a los dos sprints reales |
| 1.4 | 2026-12-06 | A13 pasa a incluir los scripts de la corrección de las consultas y de los defectos detectados, además de las sugerencias de IA, y depende también de C4 y C5 (RF-43 y [protocolo de evaluación](06-protocolo-evaluacion.md)) |
