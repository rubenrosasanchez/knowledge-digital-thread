# knowledge-digital-thread
Título elegido: Construcción de un Digital Thread para la Ingeniería de Sistemas basado en Tecnologías de Grafos.
Área: Ingeniería de Sistemas.
Tema: Trazabilidad del proceso de integración del software y construcción del hilo digital.
Síntoma: Falta de perspectiva general durante la integración de diferentes componentes software y dificultad a la hora de rastrear el impacto de un cambio a lo largo del ciclo de vida del desarrollo.
Causa: Ausencia de visibilidad de las relaciones entre los elementos de las distintas etapas del proceso de desarrollo de software.
Interés: Resolver este problema reducirá los problemas a largo plazo y el tiempo necesario para introducir cambios en etapas avanzadas del desarrollo.
Hipótesis: Si tenemos mejor visibilidad sobre las relaciones entre componentes entonces tendremos menos errores y retrasos en el desarrollo del sistema respecto a cómo se hace actualmente.

## Resumen
Este proyecto propone el diseño y desarrollo de una plataforma orientada a integrar el concepto de Digital Thread en la ingeniería de sistemas. Mediante la construcción de un grafo de conocimiento, la plataforma integrará al menos tres tipos de artefactos fundamentales (requisitos, modelos lógicos y casos de prueba). El sistema permitirá la entrada de estos datos, la extracción de sus relaciones y dependencias, y proporcionará una interfaz de navegación. El objetivo final es demostrar una trazabilidad extremo a extremo funcional, facilitando el análisis del impacto y mejorando la gestión del ciclo de vida del proyecto y mostrarlo de una manera abordable para el arquitecto de la solución.

## Introducción
En el ámbito de la (ÁREA) Ingeniería de Sistemas y la gestión del ciclo de vida del software, los proyectos complejos a menudo sufren una preocupante (SÍNTOMA) falta de perspectiva general durante la integración de diferentes componentes software, así como una notable dificultad a la hora de rastrear el impacto de un cambio a lo largo del ciclo de vida del desarrollo. El origen de esta situación radica en la (CAUSA) ausencia de visibilidad de las relaciones entre los elementos de las distintas etapas del proceso de desarrollo de software. Aportar una solución a este desafío resulta crucial, puesto que (INTERÉS) resolver este problema reduciría los problemas a largo plazo y el tiempo necesario para introducir cambios en etapas avanzadas del desarrollo. Con este propósito, el presente trabajo profundiza en la (TEMA) trazabilidad del proceso de integración del software y la construcción del hilo digital, partiendo de la premisa de que (HIPÓTESIS) si tenemos mejor visibilidad sobre las relaciones entre componentes, entonces tendremos menos errores y retrasos en el desarrollo del sistema respecto a cómo se hace actualmente. 

## Objetivos
**Objetivo general:** 
Desarrollar un Hilo Digital que aporte una mejor perspectiva a los desarrolladores sobre las relaciones entre componentes de un sistema a lo largo del ciclo de desarrollo para garantizar una mejor visibilidad sobre el estado del sistema.

| ID | Objetivo Específico (OE) | Resultado en el repositorio | Criterio de aceptación | Traza a |
| :--- | :--- | :--- | :--- | :--- |
| **OE1** | Analizar las tecnologías necesarias para implementar sistemas basados en grafos. | Estado de la cuestión de este documento y ADR-001 a ADR-005 en `docs/adr/` | Al menos 6 trabajos comparados (3 artículos y 1 herramienta) con referencias comprobadas, y cinco ADR con las alternativas descartadas | Causa |
| **OE2** | Diseñar el modelo de datos (esquema) del grafo para representar requisitos, modelos lógicos, casos de prueba y sus relaciones. | `ontology/dt.ttl` y `tests/fixtures/grafo-ejemplo.ttl` | La ontología reutiliza OSLC y Dublin Core, representa los tres tipos de artefactos y sus relaciones, y el grafo de ejemplo carga con rdflib sin errores | Causa |
| **OE3** | Desarrollar conectores para las herramientas de origen elegidas. | Parsers de ReqIF, SysML v2 y Gherkin en `src/dt/ingest/` y mapeo a RDF en `src/dt/mapping/` | Cada parser lee los ficheros del caso de estudio y el mapeo genera RDF según la ontología, comprobado con tests unitarios | Hipótesis |
| **OE4** | Implementar una base de datos orientada a grafos y la lógica para enlazar los módulos, identificando sus dependencias. | Almacén, enlazado, validación y consultas en `src/dt/store/`, `src/dt/linking/`, `src/dt/validation/`, `src/dt/queries/` y `shapes/trazabilidad.ttl`, y comandos de la CLI | El grafo se carga en Fuseki, los enlaces explícitos se resuelven, las sugerencias de IA no entran en el grafo principal sin aprobación, SHACL detecta los defectos inyectados y las consultas devuelven los resultados esperados | Causa e hipótesis |
| **OE5** | Construir una interfaz de usuario interactiva para la consulta, visualización y navegación del grafo de conocimiento. | Aplicación Streamlit en `src/dt/ui/` con las pantallas de explorador, cobertura e impacto | Desde la interfaz se navega el grafo, se ve la cadena de trazabilidad de un requisito, la cobertura con sus huecos y el impacto de un cambio, y se aceptan o rechazan las sugerencias | Síntoma |
| **OE6** | Validar la plataforma mediante un caso de estudio práctico, demostrando la trazabilidad extremo a extremo ante cambios simulados. | Caso de estudio y `data/ground-truth.csv`, e informe de evaluación en `docs/` | Se miden las métricas del apartado de validación y se concluye si se corrobora la hipótesis | Hipótesis y parámetros de validación |

## Estado de la cuestión preliminar
## Propuesta
## Validación de la propuesta
## Estándares implicados
## Declaración de uso de IA

Se utilizó IA generativa (Claude, de Anthropic) para proponer ideas de solución al problema, generar cadenas de búsqueda con las que localizar referencias para el estado de la cuestión, ayudar a definir las métricas y los umbrales con los que se corroborará la hipótesis, e identificar cuáles de los estándares del enunciado aplican al proyecto. La hipótesis y los objetivos son decisión del grupo.

## Referencias
