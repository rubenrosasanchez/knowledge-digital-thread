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
En el ámbito de la (ÁREA) Ingeniería de Sistemas y la gestión del ciclo de vida del software, los proyectos complejos a menudo sufren una preocupante (SÍNTOMA) falta de perspectiva general durante la integración de diferentes componentes software, así como una notable dificultad a la hora de rastrear el impacto de un cambio a lo largo del ciclo de vida del desarrollo. El origen de esta situación radica en la (CAUSA) ausencia de visibilidad de las relaciones entre los elementos de las distintas etapas del proceso de desarrollo de software. Aportar una solución a este desafío resulta crucial, puesto que (IMPORTANCIA DE RESOLVER EL PROBLEMA) resolver este problema reduciría los problemas a largo plazo y el tiempo necesario para introducir cambios en etapas avanzadas del desarrollo. Con este propósito, el presente trabajo profundiza en la (TEMA) trazabilidad del proceso de integración del software y la construcción del hilo digital, partiendo de la premisa de que (HIPÓTESIS) si tenemos mejor visibilidad sobre las relaciones entre componentes, entonces tendremos menos errores y retrasos en el desarrollo del sistema respecto a cómo se hace actualmente. 

Por ello, (OBJETIVO) se pretende desarrollar un Hilo Digital que aporte una mejor perspectiva a los desarrolladores sobre las relaciones entre componentes de un sistema a lo largo del ciclo de desarrollo. Sin esa perspectiva, (CONSECUENCIAS DE NO RESOLVER EL PROBLEMA) los cambios en requisitos, modelos o pruebas siguen propagándose sin que nadie vea a qué afectan, los defectos de trazabilidad se descubren tarde, (en la integración o en la certificación), y cada modificación obliga a revisar documentos a mano. En cambio, (BENEFICIOS DE RESOLVER EL PROBLEMA) se dispondría de una vista conectada de los artefactos, de la detección automática de requisitos sin satisfacer o sin verificar y de pruebas huérfanas, y de una respuesta rápida a qué queda afectado por un cambio. En la literatura se encuentran (TRABAJOS EXISTENTES) hilos digitales con grafos en fabricación, trazabilidad entre modelos MBSE, análisis de impacto en SysML, interoperabilidad con OSLC y uso de IA para enlazar o generar artefactos, pero cada uno resuelve una parte y ninguno reúne en un solo sistema reproducible los tres tipos de artefactos y la validación de sus huecos, como se detalla en el estado de la cuestión. Para cubrir ese hueco, (SOLUCIÓN PROPUESTA) se plantea desarrollar una herramienta que ingiere requisitos en ReqIF, un modelo lógico en SysML v2 textual y casos de prueba en Gherkin, los representa como un grafo RDF con vocabularios OSLC, resuelve los enlaces explícitos, propone con IA los implícitos para que una persona los apruebe, valida con SHACL los huecos de trazabilidad y permite consultar la trazabilidad y el impacto con SPARQL desde una línea de comandos y una interfaz web. Su efecto se medirá (PARÁMETROS PARA CORROBORAR LA HIPÓTESIS) con el tiempo por pregunta de trazabilidad, la tasa de error de las respuestas, la corrección de las consultas, el porcentaje de defectos inyectados que se detectan y la precisión de los enlaces sugeridos por IA, sobre un caso de estudio descrito en el apartado de validación.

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
| Huang et al. (2025) (†) | Hilo digital cognitivo: una cadena de herramientas que expone la información de los modelos como servicios con OSLC y un motor de trazabilidad que establece enlaces según la semántica de los modelos. Caso de estudio de un tren de aterrizaje | MBSE, OSLC | Establece trazas entre modelos MBSE (de requisitos, de sistema y de simulación). En el resumen y la introducción no constan requisitos en ReqIF, pruebas en Gherkin, validación de huecos ni aprobación humana de los enlaces | [10.1109/isse65546.2025.11370120](https://doi.org/10.1109/isse65546.2025.11370120) |
| Hedberg et al. (2020) | Método para enlazar y trazar datos del ciclo de vida con un grafo y formar hilos digitales. Usa el Handle System para identificar los artefactos de forma persistente y adaptadores que conectan los sistemas existentes. El prototipo usa Neo4j y consultas Cypher. En el caso de estudio, una caja para la carga de un dron, se generan 145 nodos y 436 aristas entre requisitos (Jama), CAD, tareas (Jira) y datos de fabricación e inspección | Handle System (RFC 3650), MTConnect 1.3, QIF 2.1 y SysML (el modelo del dron) | Orientado a fabricación e inspección. Usa un grafo de propiedades (Neo4j) y no RDF, y no incluye casos de prueba de software. Los enlaces los crea una herramienta (Syndeia), y la generación automática de enlaces queda como investigación futura | [10.1115/1.4044921](https://doi.org/10.1115/1.4044921) |
| Rahim et al. (2026) | Transformación automática de diagramas de requisitos de SysML y de sus relaciones de traza (satisfy, verify, refine, derive, contain, copy) a una ontología OWL. Una herramienta en Java con Apache Jena consulta con SPARQL y aplica reglas SWRL, ejecutadas con SWI-Prolog, para detectar inconsistencias y estimar el impacto de un cambio con un grado entre 0 y 1 que combina dependencias estructurales y similitud semántica. Caso de estudio de un sistema contra incendios | SysML, OWL, SPARQL, SWRL | Parte de diagramas de SysML gráfico, no de SysML v2 textual, con las pruebas como elementos SysML. No usa ReqIF, Gherkin, SHACL ni IA generativa. La validación es un caso de estudio con escenarios de cambio, sin métricas cuantitativas. Los autores señalan la escalabilidad con modelos industriales grandes como reto | [10.1007/s42979-026-04881-1](https://doi.org/10.1007/s42979-026-04881-1) |
| Schmeink et al. (2026) (†) | Definición común del modelo de datos para estandarizar el acceso a las API OSLC y a los datos de procesos enlazados, demostrada al integrar un modelo SysML v2 con un entorno de simulación en motores de aeronave | OSLC, SysML v2 | Se centra en la integración de herramientas y en las consultas a lo largo del ciclo de vida. En el resumen no constan trazabilidad entre requisitos y pruebas, validación de huecos ni IA | [10.2514/6.2026-0191](https://doi.org/10.2514/6.2026-0191) |
| Qualis (2025) (†) | Canalización que combina LLM con un grafo de conocimiento de tres capas para generar artefactos SysML v2 a partir de requisitos estructurados y reducir las alucinaciones | SysML v2 | Genera modelos y no enlaza ni valida. La trazabilidad figura como trabajo en curso | [10.1109/models-c68889.2025.00054](https://doi.org/10.1109/models-c68889.2025.00054) |
| Leon-Quinstedt et al. (2026), REST-at | Herramienta de código abierto (Python y Streamlit) que, para cada requisito, envía a un LLM la lista completa de pruebas manuales de sistema y recibe una tabla con los enlaces y si el requisito está cubierto. Compara cinco LLM y ocho plantillas de prompt en dos conjuntos con enlaces conocidos (40 requisitos y 41 pruebas de una empresa energética, y 8 requisitos y 16 pruebas del perfil Bluetooth) con precisión y exhaustividad. Los modelos abiertos rinden de forma comparable a los propietarios, y el resultado es muy sensible al prompt y al formato de salida | Ninguno: las entradas son ficheros CSV de texto plano | Enlaza solo requisitos y pruebas manuales en texto plano, sin modelo lógico, sin grafo y sin validación declarativa. Solo se evaluó con dos conjuntos de datos, lo que limita la generalización según los autores | [10.1145/3793654.3793746](https://doi.org/10.1145/3793654.3793746) |
| SysML v2 Pilot Implementation | Implementación de código abierto de la notación textual de SysML v2 y de su visualización, sobre Eclipse | SysML v2, KerML | Modela elementos de SysML v2, pero no los enlaza con requisitos en ReqIF ni con pruebas en un grafo. Requiere Eclipse, Java 21 y Maven | [GitHub](https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation) |

(\*) Lo que se dice de Hedberg et al., Rahim et al. y Leon-Quinstedt et al. se ha contrastado con el texto de cada trabajo. Lo del resto se ha deducido de los resúmenes (y de la introducción en el caso de Huang et al.) y de la documentación de la herramienta, y debe confirmarse.

(†) No ha sido posible acceder al texto completo de Huang et al. (2025), Qualis (2025) ni Schmeink et al. (2026), ni a través de Scopus ni de Web of Science, por falta de acceso a la editorial. Se incluyen porque, por su título y su resumen, parecen guardar mucha relación con este proyecto: las trazas inteligentes entre modelos MBSE con OSLC, la generación de SysML v2 con LLM y grafos de conocimiento, y la interoperabilidad con OSLC y SysML v2. Esa relación es una suposición basada solo en el título y el resumen, que no hemos podido comprobar con el texto completo, y por eso lo que se dice de estos tres trabajos en la tabla debe tomarse con esa reserva.

### Qué aporta este proyecto frente a lo revisado

Los trabajos revisados cubren cada uno una parte del problema: el hilo digital con grafos (Hedberg), la trazabilidad en MBSE (Huang), el análisis de impacto en SysML (Rahim), la interoperabilidad con OSLC y SysML v2 (Schmeink) y el uso de IA para generar modelos o enlazar requisitos y pruebas (Qualis, REST-at). El más cercano es Huang et al., que combina OSLC con el establecimiento automático de trazas entre modelos MBSE, pero según su resumen opera sobre modelos y no sobre requisitos en ReqIF y pruebas en Gherkin, y no valida huecos de trazabilidad. De los tres trabajos contrastados con su texto, Hedberg et al. enlazan artefactos con un grafo de propiedades y dejan la generación automática de enlaces como investigación futura, Rahim et al. analizan el impacto con ontologías OWL sobre diagramas SysML de requisitos, sin ReqIF, Gherkin ni IA, y REST-at enlaza requisitos y pruebas con LLM, sin grafo ni modelo lógico. En esta revisión preliminar no se ha encontrado un sistema que reúna en uno solo requisitos en ReqIF, modelo en SysML v2 textual y pruebas en Gherkin sobre un grafo RDF, con validación SHACL de los huecos de trazabilidad y con enlaces sugeridos por IA que una persona acepta o rechaza antes de entrar en el grafo principal. Este proyecto propone esa combinación sobre un caso de estudio reproducible.

## Propuesta

Se propone una herramienta que construye un grafo de conocimiento de ingeniería a partir de tres tipos de artefactos en formatos estándar: requisitos en ReqIF, un modelo lógico en SysML v2 textual y casos de prueba en Gherkin. Los artefactos se convierten a RDF con una ontología mínima que reutiliza los vocabularios OSLC y Dublin Core.

Los enlaces explícitos, que son las relaciones `satisfy` de SysML y las etiquetas de requisito de Gherkin, se resuelven de forma determinista. Los enlaces implícitos los propone una IA generativa (GitHub Copilot SDK) y se guardan aparte, en un grafo de sugerencias, hasta que una persona los acepta o los rechaza. El grafo se almacena en Apache Jena Fuseki.

Tres reglas SHACL detectan requisitos sin satisfacer, requisitos sin verificar y pruebas huérfanas, y seis consultas SPARQL responden a preguntas de trazabilidad, cobertura e impacto de un cambio. La herramienta se usa desde una línea de comandos y desde una interfaz web con tres pantallas: explorador del grafo, cobertura e impacto.

El caso de estudio es un dron de reparto, con requisitos, partes y pruebas de referencia y defectos inyectados a propósito. Para poder ejecutar todo con un único comando y sin credenciales, el repositorio incluye sugerencias de IA precalculadas. La arquitectura completa está en [01-arquitectura.md](01-arquitectura.md).

## Validación de la propuesta

### Hipótesis operativa

La hipótesis dice que, con mejor visibilidad de las relaciones entre componentes, habrá menos errores y retrasos que en la forma actual de trabajar. Para medirla, "mejor visibilidad" es disponer de la herramienta, los "errores" son las respuestas incorrectas a preguntas de trazabilidad y los "retrasos" son el tiempo que cuesta responder. La referencia de comparación es la revisión manual de los ficheros fuente.

### Caso de estudio

Un dron de reparto con unos 15 requisitos en ReqIF, unas 10 partes en SysML v2 y unos 15 casos de prueba en Gherkin. El fichero de referencia (`data/ground-truth.csv`) recoge los enlaces correctos, incluidos al menos 8 enlaces implícitos, es decir, que no figuran de forma explícita en los artefactos. Junto a él se guardan las respuestas esperadas a las consultas Q1 a Q6, calculadas a mano y no con la herramienta, y las violaciones SHACL esperadas por cada defecto inyectado: requisitos sin satisfacer, requisitos sin verificar y pruebas sin etiqueta.

### Métricas y umbrales

| Métrica | Cómo se mide | Referencia | Umbral |
| :--- | :--- | :--- | :--- |
| Tiempo por pregunta de trazabilidad | Cronometrado en 4 preguntas basadas en las consultas Q1 a Q6, respondidas por 2 personas | Revisión manual de los ficheros fuente | Reducción de al menos el 50 % en la mediana, calculada como (manual − herramienta) / manual |
| Tasa de error de las respuestas | Proporción de respuestas que no coinciden con la esperada, anotada en la misma sesión | Revisión manual de los ficheros fuente | Igual o menor con la herramienta que a mano |
| Corrección de las consultas Q1 a Q6 | Tests funcionales que comparan cada consulta con la respuesta esperada. Precisión y exhaustividad en Q1 a Q5 y error absoluto en Q6 | No aplica | Precisión y exhaustividad de al menos 0,95 |
| Defectos inyectados detectados | Informe SHACL frente a las violaciones esperadas, y ejecución sobre una versión del caso sin defectos | No aplica | El 100 % de los defectos detectados y ningún falso positivo |
| Precisión de los enlaces sugeridos por IA | Sugerencias con confianza igual o superior a un umbral fijado antes de medir, frente a los enlaces implícitos del fichero de referencia | No aplica | Precisión de al menos 0,70. La exhaustividad se informa, sin umbral |

Los umbrales los fija el equipo antes de ejecutar la validación. La hipótesis se considera corroborada si se cumplen los dos primeros, que comparan la herramienta con la revisión manual. Los otros tres verifican componentes del sistema: la corrección de las consultas, las reglas SHACL y las sugerencias de IA.

### Procedimiento

1. Antes de medir, fijar las preguntas, las respuestas esperadas y el umbral de confianza de las sugerencias.
2. Calcular de forma automática, en las pruebas del repositorio, la corrección de las consultas, el resultado de SHACL con y sin defectos y la precisión de las sugerencias de IA.
3. Hacer una sesión corta con 2 personas y 4 preguntas, repartidas en dos mitades de dificultad parecida. Cada persona responde una mitad con la herramienta y la otra a mano, y se alterna entre personas. Se anota en una hoja la persona, la pregunta, la condición, el tiempo en segundos y si la respuesta fue correcta.
4. Calcular las medianas y la tasa de error por condición, y presentar también los valores de cada persona.

### Amenazas a la validez

- La muestra es pequeña (2 personas), así que los resultados orientan pero no permiten conclusiones estadísticas.
- El caso de estudio, la verdad conocida y los defectos los prepara el propio equipo, lo que puede favorecer a la herramienta. Por eso la detección de defectos verifica las reglas SHACL, pero no aporta evidencia sobre la hipótesis.
- El efecto de aprendizaje: quien responde una pregunta con la herramienta y luego a mano la conoce mejor. Se mitiga con dos mitades de preguntas y alternando el orden.
- Las métricas miden preguntas de trazabilidad como aproximación a los errores y retrasos del desarrollo que menciona la hipótesis.
- La salida de un LLM no es determinista. Las sugerencias se miden sobre la ejecución guardada que se incluye en el repositorio.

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

De la lista del enunciado quedan fuera FMI, SSP y Modelica, porque el proyecto no simula, OpenAPI, porque no expone una API REST, y LOTAR, porque no trata el archivado de datos MBSE. Gherkin es un estándar de hecho.

## Declaración de uso de IA

Se utilizó IA generativa (Claude, de Anthropic) para proponer ideas de solución al problema, generar cadenas de búsqueda con las que localizar referencias para el estado de la cuestión, ayudar a decidir y a valorar la viabilidad de las métricas de medición, los umbrales y el procedimiento con los que se corroborará la hipótesis, e identificar cuáles de los estándares del enunciado aplican al proyecto. La hipótesis y los objetivos son decisión del grupo.

## Referencias

1. Huang, J., Wang, G., Wu, S., Lu, J., Zhang, H. y Qiao, J. (2025). Cognitive Digital Thread for Intelligent Traceability Establishment in Model-Based Systems Engineering. *2025 IEEE International Symposium on Systems Engineering (ISSE)*. https://doi.org/10.1109/isse65546.2025.11370120
2. Hedberg, T.D., Bajaj, M. y Camelio, J.A. (2020). Using Graphs to Link Data Across the Product Lifecycle for Enabling Smart Manufacturing Digital Threads. *Journal of Computing and Information Science in Engineering*, 20(1), 011011. https://doi.org/10.1115/1.4044921
3. Rahim, M., Hammad, A., Heam, P.-C. y Boukala-Ioualalen, M. (2026). An Ontology-Based Approach for Requirements and Change Impact Analysis in SysML Designs. *SN Computer Science*, 7(4), 306. https://doi.org/10.1007/s42979-026-04881-1
4. Schmeink, J., Reitenbach, S., Siggel, M. y Mayr, C.M. (2026). Model-Based Interoperability with OSLC and SysMLv2. *AIAA SCITECH 2026 Forum*. https://doi.org/10.2514/6.2026-0191
5. Qualis, R.A. (2025). Mitigating Hallucinations in SysML v2 Generation Using LLMs and a Tri-Layered Knowledge Graph Reasoning Framework. *2025 ACM/IEEE 28th International Conference on Model Driven Engineering Languages and Systems Companion (MODELS-C)*, 357-366. https://doi.org/10.1109/models-c68889.2025.00054
6. Leon-Quinstedt, N., Lindgren, B., Yurdakul, M. y Neto, F.G.O. (2026). REST-at: An LLM-Based Tool for Automating Traceability between Requirements and Test Cases. *Proceedings of the 7th ACM/IEEE International Conference on Automation of Software Test (AST)*. https://doi.org/10.1145/3793654.3793746
7. Systems Modeling (s. f.). *SysML v2 Pilot Implementation* [software]. GitHub. https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation (consultado el 29 de noviembre de 2026).
