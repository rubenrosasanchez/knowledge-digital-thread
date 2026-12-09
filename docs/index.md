# Digital Thread

Construcción de un Digital Thread para la Ingeniería de Sistemas basado en tecnologías de grafos: requisitos en ReqIF, un modelo lógico en SysML v2 y casos de prueba en Gherkin, unidos en un grafo RDF que se valida con SHACL y se consulta con SPARQL.

## Documentación

| Documento | Contenido |
| :--- | :--- |
| [Planteamiento](00-planteamiento.md) | Problema, hipótesis, objetivos, estado de la cuestión y validación |
| [Arquitectura](01-arquitectura.md) | Componentes, decisiones y alternativas descartadas |
| [Plan de trabajo](02-plan-de-trabajo.md) | Tareas por flujo, dependencias y sprints |
| [Requisitos](03-requisitos.md) | Requisitos funcionales y no funcionales en patrones EARS |
| [Estimación COSYSMO](04-estimacion-cosysmo.md) | Esfuerzo estimado de ingeniería de sistemas |
| [Línea base y riesgos](05-linea-base-y-riesgos.md) | Alcance, plazo y esfuerzo de referencia, seguimiento y registro de riesgos |
| [Protocolo de evaluación](06-protocolo-evaluacion.md) | Preguntas, métricas, umbrales, sesión de medición y amenazas a la validez |
| [Guion de la demo](07-guion-demo.md) | Pasos, comandos y pantallas de la demostración sobre el caso del dron |
| [Informe de evaluación](08-informe-evaluacion.md) | Resultados de M1 a M5 y decisión sobre la hipótesis |
| [ADR-001: RDF frente a property graph](adr/adr-001-rdf.md) | Decisión del modelo de datos del grafo |
| [ADR-002: Fuseki como triplestore](adr/adr-002-fuseki.md) | Elección del almacén RDF frente a GraphDB y Oxigraph |
| [ADR-003: Subconjunto de SysML v2 con Lark](adr/adr-003-sysml-lark.md) | Qué parte de SysML v2 se lee y cómo se informa de los errores |
| [ADR-004: Enlazado híbrido](adr/adr-004-enlazado-hibrido.md) | Enlaces explícitos y sugerencias de IA en un grafo separado |
| [ADR-005: Monolenguaje en Python](adr/adr-005-monolenguaje-python.md) | Todo el sistema en Python, con Streamlit y sin API REST |
| [Matriz de trazabilidad](trazabilidad/matriz.md) | Relación entre OE, requisitos, módulos, ADR, estándares y pruebas (generada) |
| [Matriz de verificación](trazabilidad/vcrm.md) | Método y estado de verificación de cada requisito (generada) |

## Generar la documentación

```bash
uv sync --group docs
uv run pytest --junitxml=junit.xml   # opcional: estado real de las pruebas en la VCRM
uv run mkdocs build                  # o mkdocs serve para verla en local
```

Las matrices también se generan por separado con `uv run python -m dt.docgen`.
