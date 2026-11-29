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

Si este problema no se resuelve, (CONSECUENCIAS DE NO RESOLVER EL PROBLEMA) los cambios en requisitos, modelos o pruebas siguen propagándose sin que nadie vea qué afectan, los defectos de trazabilidad se descubren tarde, en la integración o en la certificación, y cada modificación obliga a revisar documentos a mano. Resolverlo aportaría (BENEFICIOS DE RESOLVER EL PROBLEMA) una vista conectada de los artefactos, la detección automática de requisitos sin satisfacer o sin verificar y de pruebas huérfanas, y una respuesta rápida a qué queda afectado por un cambio. Entre los (TRABAJOS EXISTENTES) enfoques revisados hay hilos digitales con grafos en fabricación, trazabilidad entre modelos MBSE, análisis de impacto en SysML, interoperabilidad con OSLC y uso de IA para enlazar o generar artefactos, pero cada uno resuelve una parte y ninguno reúne en un solo sistema reproducible los tres tipos de artefactos y la validación de sus huecos, como se detalla en el estado de la cuestión. La (SOLUCIÓN PROPUESTA) consiste en ingerir requisitos en ReqIF, un modelo lógico en SysML v2 textual y casos de prueba en Gherkin, representarlos como un grafo RDF con vocabularios OSLC, resolver los enlaces explícitos, proponer con IA los implícitos para que una persona los apruebe, validar con SHACL los huecos de trazabilidad y consultar la trazabilidad y el impacto con SPARQL desde una línea de comandos y una interfaz web. El (OBJETIVO) general es desarrollar un hilo digital que aporte una mejor perspectiva sobre las relaciones entre componentes a lo largo del ciclo de desarrollo. Los (PARÁMETROS PARA CORROBORAR LA HIPÓTESIS) serán el tiempo por pregunta de trazabilidad, la exhaustividad y la precisión de las respuestas, el porcentaje de defectos inyectados que se detectan y la precisión de los enlaces sugeridos por IA, medidos sobre un caso de estudio y descritos en el apartado de validación.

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

### Búsqueda

La búsqueda partió de una pregunta: ¿qué enfoques existen para conectar requisitos, modelos lógicos y casos de prueba en un grafo de conocimiento que permita rastrear el impacto de un cambio, y qué limitaciones tienen? Se consultaron Web of Science (Core Collection) y Scopus el 29 de noviembre de 2026, y la herramienta de código abierto se buscó en GitHub.

| ID | Tema | Base | Resultados |
| :--- | :--- | :--- | :--- |
| S1 | Hilo digital y trazabilidad | Web of Science | 52 |
| S2 | Hilo digital con grafos o semántica | Scopus | 67 |
| S3 | MBSE y grafos de conocimiento | Web of Science | 44 |
| S4 | Análisis de impacto de cambios | Scopus | 880 |
| S5 | Enlaces de trazabilidad con IA | Scopus | 74 |
| S6 | OSLC y ReqIF | Scopus | 47 |
| S7 | SHACL | Scopus | 100 |

```text
S1  TS=("digital thread" AND (traceab* OR "change impact" OR "impact analysis"))
S2  TITLE-ABS-KEY("digital thread" AND ("knowledge graph" OR ontolog* OR "semantic web" OR "linked data" OR RDF)) AND PUBYEAR > 2015
S3  TS=(("SysML v2" OR SysML OR MBSE OR "model-based systems engineering") AND ("knowledge graph" OR ontolog* OR RDF OR SPARQL OR SHACL) AND (traceab* OR "digital thread"))
S4  TITLE-ABS-KEY(("change impact analysis" OR "impact analysis") AND (MBSE OR SysML OR "knowledge graph" OR "digital thread" OR requirements)) AND PUBYEAR > 2015
S5  TITLE-ABS-KEY(("traceability link recovery" OR "trace link*" OR "requirements traceability") AND ("large language model*" OR LLM OR "generative AI" OR "language model*")) AND PUBYEAR > 2018
S6  TITLE-ABS-KEY((OSLC OR "Open Services for Lifecycle Collaboration" OR ReqIF OR "requirements interchange format") AND (traceab* OR interoperab* OR "linked data")) AND PUBYEAR > 2015
S7  TITLE-ABS-KEY(SHACL AND (traceab* OR requirement* OR "systems engineering" OR "consistency check*")) AND PUBYEAR > 2015
```

Se incluyeron artículos de revista y de congreso, y herramientas con documentación pública, en inglés o en español, que tratan la trazabilidad entre artefactos de ingeniería o el análisis del impacto de un cambio. Se descartaron los trabajos de otros dominios sin relación con la ingeniería de sistemas. De cada búsqueda se revisaron solo los primeros resultados, y los DOI se comprobaron contra los metadatos de Crossref. La herramienta se comprobó en su repositorio oficial.

### Trabajos analizados

| Trabajo | Enfoque | Estándares | Limitación respecto a nuestro problema (\*) | Referencia |
| :--- | :--- | :--- | :--- | :--- |
| Huang et al. (2025) | Hilo digital cognitivo: una cadena de herramientas que expone la información de los modelos como servicios con OSLC y un motor de trazabilidad que establece enlaces según la semántica de los modelos. Caso de estudio de un tren de aterrizaje | MBSE, OSLC | Establece trazas entre modelos MBSE (de requisitos, de sistema y de simulación). En el resumen y la introducción no constan requisitos en ReqIF, pruebas en Gherkin, validación de huecos ni aprobación humana de los enlaces | [10.1109/isse65546.2025.11370120](https://doi.org/10.1109/isse65546.2025.11370120) |
| Hedberg et al. (2020) | Método para enlazar y trazar datos a lo largo del ciclo de vida con grafos y formar hilos digitales, con un prototipo y un caso de estudio de un ensamblaje entre diseño, fabricación y calidad | Método basado en estándares y datos enlazados (el resumen no los nombra) | Dominio de fabricación: los dominios del caso de estudio son diseño, fabricación y calidad, sin requisitos ni pruebas de software | [10.1115/1.4044921](https://doi.org/10.1115/1.4044921) |
| Rahim et al. (2026) | Transformación automática de diagramas de requisitos SysML y sus relaciones de traza a ontologías OWL, con consultas y reglas semánticas para detectar inconsistencias y analizar el impacto de un cambio. Incluye una herramienta propia | SysML, OWL | Parte de diagramas de requisitos de SysML (el resumen no menciona SysML v2). No constan ReqIF, pruebas en Gherkin ni uso de IA | [10.1007/s42979-026-04881-1](https://doi.org/10.1007/s42979-026-04881-1) |
| Kwon et al. (2020) | Canalización automática que genera grafos de conocimiento de datos de diseño (STEP) y de inspección (QIF), los integra con un mapeo basado en ontologías y aplica reglas y consultas para el aseguramiento de la calidad | STEP (ISO 10303), QIF, OntoSTEP | Trata datos de diseño e inspección de fabricación, no requisitos, modelos lógicos ni pruebas de software | [10.1016/j.aei.2020.101102](https://doi.org/10.1016/j.aei.2020.101102) |
| Nejati et al. (2016) | Identificación automática del impacto de un cambio de requisitos en el diseño, ambos modelados en SysML, con segmentación estática y una ordenación de los elementos por probabilidad de impacto mediante procesamiento de lenguaje natural. Evaluado con 16 cambios reales | SysML | Anterior a SysML v2. Entrega una lista ordenada que las personas inspeccionan. En el resumen no constan pruebas ni un grafo de conocimiento | [10.1145/2950290.2950293](https://doi.org/10.1145/2950290.2950293) |
| Schmeink et al. (2026) | Definición común del modelo de datos para estandarizar el acceso a las API OSLC y a los datos de procesos enlazados, demostrada al integrar un modelo SysML v2 con un entorno de simulación en motores de aeronave | OSLC, SysML v2 | Se centra en la integración de herramientas y en las consultas a lo largo del ciclo de vida. En el resumen no constan trazabilidad entre requisitos y pruebas, validación de huecos ni IA | [10.2514/6.2026-0191](https://doi.org/10.2514/6.2026-0191) |
| Qualis (2025) | Canalización que combina LLM con un grafo de conocimiento de tres capas para generar artefactos SysML v2 a partir de requisitos estructurados y reducir las alucinaciones | SysML v2 | Genera modelos y no enlaza ni valida. La trazabilidad figura como trabajo en curso | [10.1109/models-c68889.2025.00054](https://doi.org/10.1109/models-c68889.2025.00054) |
| Leon-Quinstedt et al. (2026), REST-at | Herramienta que genera con LLM enlaces entre requisitos y pruebas manuales de sistema. Compara cinco LLM y encuentra que los modelos abiertos alcanzan precisión y exhaustividad comparables a los propietarios, con alta sensibilidad al diseño del prompt | No constan | Enlaza solo requisitos y pruebas manuales, sin modelo lógico ni grafo con validación | [10.1145/3793654.3793746](https://doi.org/10.1145/3793654.3793746) |
| SysML v2 Pilot Implementation | Implementación de código abierto de la notación textual de SysML v2 y de su visualización, sobre Eclipse | SysML v2, KerML | Modela elementos de SysML v2, pero no los enlaza con requisitos en ReqIF ni con pruebas en un grafo. Requiere Eclipse, Java 21 y Maven | [GitHub](https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation) |

(\*) Las limitaciones se han deducido de los resúmenes (y de la introducción en el caso de Huang et al.) y de la documentación de la herramienta. Falta la lectura completa de los trabajos, sobre todo de Huang et al., Hedberg et al. y Rahim et al., para confirmarlas.

### Qué aporta este proyecto frente a lo revisado

Los trabajos revisados cubren cada uno una parte del problema: el hilo digital con grafos (Hedberg, Kwon), la trazabilidad en MBSE (Huang), el análisis de impacto en SysML (Nejati, Rahim), la interoperabilidad con OSLC y SysML v2 (Schmeink) y el uso de IA para generar modelos o enlazar requisitos y pruebas (Qualis, REST-at). El más cercano es Huang et al., que combina OSLC con el establecimiento automático de trazas entre modelos MBSE, pero según su resumen opera sobre modelos y no sobre requisitos en ReqIF y pruebas en Gherkin, y no valida huecos de trazabilidad. En esta revisión preliminar no se ha encontrado un sistema que reúna en uno solo requisitos en ReqIF, modelo en SysML v2 textual y pruebas en Gherkin sobre un grafo RDF, con validación SHACL de los huecos de trazabilidad y con enlaces sugeridos por IA que una persona acepta o rechaza antes de entrar en el grafo principal. Esa combinación, sobre un caso de estudio reproducible, es lo que propone este proyecto.
## Propuesta

Se propone una herramienta que construye un grafo de conocimiento de ingeniería a partir de tres tipos de artefactos en formatos estándar: requisitos en ReqIF, un modelo lógico en SysML v2 textual y casos de prueba en Gherkin. Los artefactos se convierten a RDF con una ontología mínima que reutiliza los vocabularios OSLC y Dublin Core.

Los enlaces explícitos, que son las relaciones `satisfy` de SysML y las etiquetas de requisito de Gherkin, se resuelven de forma determinista. Los enlaces implícitos los propone una IA generativa (GitHub Copilot SDK) y se guardan aparte, en un grafo de sugerencias, hasta que una persona los acepta o los rechaza. El grafo se almacena en Apache Jena Fuseki.

Tres reglas SHACL detectan requisitos sin satisfacer, requisitos sin verificar y pruebas huérfanas, y seis consultas SPARQL responden a preguntas de trazabilidad, cobertura e impacto de un cambio. La herramienta se usa desde una línea de comandos y desde una interfaz web con tres pantallas: explorador del grafo, cobertura e impacto.

El caso de estudio es un dron de reparto, con requisitos, partes y pruebas de referencia y defectos inyectados a propósito. Para poder ejecutar todo con un único comando y sin credenciales, el repositorio incluye sugerencias de IA precalculadas. La arquitectura completa está en [01-arquitectura.md](01-arquitectura.md).
## Validación de la propuesta

### Hipótesis operativa

La hipótesis dice que, con mejor visibilidad de las relaciones entre componentes, habrá menos errores y retrasos que en la forma actual de trabajar. Para medirla, "mejor visibilidad" es disponer de la herramienta, los "errores" son las respuestas incorrectas o incompletas a preguntas de trazabilidad y los defectos de trazabilidad que pasan sin detectar, y los "retrasos" son el tiempo que cuesta responder. La referencia de comparación es la revisión manual de los ficheros fuente.

### Caso de estudio

Un dron de reparto con unos 15 requisitos en ReqIF, unas 10 partes en SysML v2 y unos 15 casos de prueba en Gherkin. Incluye un fichero de referencia (`data/ground-truth.csv`) con los enlaces correctos y defectos inyectados a propósito: requisitos sin satisfacer, requisitos sin verificar y pruebas sin etiqueta.

### Métricas y umbrales

| Métrica | Cómo se mide | Referencia | Umbral |
| :--- | :--- | :--- | :--- |
| Tiempo por pregunta de trazabilidad | Cronometrado en 6 a 8 preguntas basadas en las consultas Q1 a Q6, respondidas por 2 o 3 personas | Revisión manual de los ficheros fuente | Reducción de al menos el 50 % en la mediana |
| Exhaustividad y precisión de las respuestas | Comparación con `data/ground-truth.csv` | Respuestas obtenidas a mano | Al menos 0,95 con la herramienta, y superior a la de la revisión manual |
| Defectos inyectados detectados | Informe SHACL frente a la lista de defectos | No aplica | El 100 % de los defectos de los tres tipos |
| Precisión de los enlaces sugeridos por IA | Sugerencias aceptadas frente a `data/ground-truth.csv` | No aplica | Precisión de al menos 0,70 y exhaustividad de al menos 0,60 |

Los umbrales los fija el equipo antes de ejecutar el experimento. La hipótesis se considera corroborada si se cumplen los dos primeros, que comparan la herramienta con la revisión manual. Los otros dos describen el comportamiento de la validación SHACL y de la IA, y no la hipótesis en sí.

### Procedimiento

1. Fijar las preguntas y la verdad conocida antes de medir.
2. Cada persona responde la mitad de las preguntas con la herramienta y la otra mitad con los ficheros, alternando el orden entre personas.
3. Cronometrar cada respuesta y compararla con la verdad conocida.
4. Ejecutar la validación SHACL sobre el caso de estudio y contrastar el informe con la lista de defectos.
5. Calcular la precisión y la exhaustividad de las sugerencias de IA aceptadas.

### Amenazas a la validez

- La muestra es pequeña (2 o 3 personas), así que los resultados son indicativos y no estadísticos.
- El caso de estudio y la verdad conocida los prepara el propio equipo, lo que puede favorecer a la herramienta.
- El efecto de aprendizaje: quien responde una pregunta con la herramienta y luego sin ella la conoce mejor. Se mitiga alternando el orden.
- La salida de un LLM no es determinista. Las sugerencias se miden sobre respuestas guardadas.
## Estándares implicados

| Estándar | Para qué se usa |
| :--- | :--- |
| ReqIF (OMG) | Formato de entrada de los requisitos |
| SysML v2, notación textual (OMG) | Formato de entrada del modelo lógico, del que salen las relaciones `satisfy` |
| Gherkin | Formato de entrada de los casos de prueba. Sus etiquetas enlazan cada escenario con un requisito |
| RDF 1.1 y OWL 2 (W3C) | Modelo de datos del grafo y ontología, escrita en Turtle |
| OSLC, dominios RM, QM y AM, y Dublin Core | Vocabularios reutilizados para requisitos, casos de prueba, partes del modelo y metadatos |
| SHACL (W3C) | Validación de los huecos de trazabilidad |
| SPARQL 1.1 y Graph Store Protocol (W3C) | Consultas sobre el grafo y carga de grafos en el almacén |

De la lista del enunciado no se usan FMI, SSP, Modelica, LOTAR ni OpenAPI, porque el proyecto no simula, no modela física y no expone una API REST. Gherkin es un estándar de hecho, no un estándar formal de un organismo.
## Declaración de uso de IA

Se utilizó IA generativa (Claude, de Anthropic) para proponer ideas de solución al problema, generar cadenas de búsqueda con las que localizar referencias para el estado de la cuestión, ayudar a definir las métricas y los umbrales con los que se corroborará la hipótesis, e identificar cuáles de los estándares del enunciado aplican al proyecto. La hipótesis y los objetivos son decisión del grupo.

## Referencias

1. Huang, J., Wang, G., Wu, S., Lu, J., Zhang, H. y Qiao, J. (2025). Cognitive Digital Thread for Intelligent Traceability Establishment in Model-Based Systems Engineering. *2025 IEEE International Symposium on Systems Engineering (ISSE)*. https://doi.org/10.1109/isse65546.2025.11370120
2. Hedberg, T.D., Bajaj, M. y Camelio, J.A. (2020). Using Graphs to Link Data Across the Product Lifecycle for Enabling Smart Manufacturing Digital Threads. *Journal of Computing and Information Science in Engineering*, 20(1), 011011. https://doi.org/10.1115/1.4044921
3. Rahim, M., Hammad, A., Heam, P.-C. y Boukala-Ioualalen, M. (2026). An Ontology-Based Approach for Requirements and Change Impact Analysis in SysML Designs. *SN Computer Science*, 7(4), 306. https://doi.org/10.1007/s42979-026-04881-1
4. Kwon, S., Monnier, L.V., Barbau, R. y Bernstein, W.Z. (2020). Enriching standards-based digital thread by fusing as-designed and as-inspected data using knowledge graphs. *Advanced Engineering Informatics*, 46, 101102. https://doi.org/10.1016/j.aei.2020.101102
5. Nejati, S., Sabetzadeh, M., Arora, C., Briand, L.C. y Mandoux, F. (2016). Automated change impact analysis between SysML models of requirements and design. *Proceedings of the 24th ACM SIGSOFT International Symposium on Foundations of Software Engineering*, 242-253. https://doi.org/10.1145/2950290.2950293
6. Schmeink, J., Reitenbach, S., Siggel, M. y Mayr, C.M. (2026). Model-Based Interoperability with OSLC and SysMLv2. *AIAA SCITECH 2026 Forum*. https://doi.org/10.2514/6.2026-0191
7. Qualis, R.A. (2025). Mitigating Hallucinations in SysML v2 Generation Using LLMs and a Tri-Layered Knowledge Graph Reasoning Framework. *2025 ACM/IEEE 28th International Conference on Model Driven Engineering Languages and Systems Companion (MODELS-C)*, 357-366. https://doi.org/10.1109/models-c68889.2025.00054
8. Leon-Quinstedt, N., Lindgren, B., Yurdakul, M. y Neto, F.G.O. (2026). REST-at: An LLM-Based Tool for Automating Traceability between Requirements and Test Cases. *Proceedings of the 7th ACM/IEEE International Conference on Automation of Software Test (AST)*. https://doi.org/10.1145/3793654.3793746
9. Systems Modeling (s. f.). *SysML v2 Pilot Implementation* [software]. GitHub. https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation (consultado el 29 de noviembre de 2026).
