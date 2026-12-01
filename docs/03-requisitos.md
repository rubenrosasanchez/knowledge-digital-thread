# Requisitos del proyecto

Este documento recoge los requisitos de la herramienta `dt` (en adelante, el sistema). Parten de los objetivos específicos de [00-planteamiento.md](00-planteamiento.md), de la arquitectura ([01-arquitectura.md](01-arquitectura.md)) y de lo que exige el enunciado del proyecto.

La fuente de verdad es [requisitos.yml](requisitos.yml), que leerá el script de la matriz de verificación (tarea B5). Esta página repite su contenido para poder leerlo con comodidad.

## Actores y límites del sistema

**Actores.** La persona que ingiere y consulta los artefactos (ingeniero de sistemas), la persona que revisa las sugerencias de enlaces, y dos sistemas externos: el servicio de IA (GitHub Copilot SDK) y el almacén de grafos (Apache Jena Fuseki).

**Dentro del alcance.** Los módulos de la tabla siguiente.

**Fuera del alcance.** API REST, chat en lenguaje natural, edición de artefactos desde la interfaz, autenticación y multiusuario, resultados de ejecución de pruebas, versionado del grafo y razonador OWL.

## Módulos

| Módulo | Función | Ubicación prevista |
| :--- | :--- | :--- |
| `MOD-ING` | Ingesta | src/dt/ingest/ |
| `MOD-MAP` | Mapeo a RDF | src/dt/mapping/, src/dt/model.py y ontology/ |
| `MOD-LNK` | Enlazado de artefactos | src/dt/linking/ |
| `MOD-STO` | Almacén del grafo | src/dt/store/ |
| `MOD-VAL` | Validación de trazabilidad | src/dt/validation/ y shapes/ |
| `MOD-QRY` | Consultas | src/dt/queries/ |
| `MOD-CLI` | Línea de comandos | src/dt/cli.py |
| `MOD-UI` | Interfaz web | src/dt/ui/ |
| `MOD-BLD` | Construcción, pruebas y despliegue | Makefile, docker/, .github/ y pyproject.toml |
| `MOD-DOC` | Documentación | docs/ y mkdocs.yml |
| `MOD-DAT` | Caso de estudio y evaluación | data/ y scripts de evaluación |

## Cómo se leen

Los requisitos siguen los patrones EARS: ubicuo, por evento ("Cuando..."), por estado ("Mientras..."), opcional ("Donde...") y de comportamiento no deseado ("Si..."). El sujeto es siempre el módulo responsable, no el sistema en general ni la persona. Cada requisito lleva un identificador único (`RF-xx` si es funcional y `RNF-xx` si no lo es), el módulo, el objetivo específico al que se traza y el criterio con el que se verifica.

Los métodos de verificación son los del tema 4:

- **Test:** una prueba automática lo comprueba.
- **Inspeccion:** se comprueba examinando un artefacto del repositorio.
- **Analisis:** se comprueba con un cálculo o razonamiento.
- **Demostracion:** se comprueba ejecutando el sistema y observando su respuesta.

Los requisitos funcionales describen lo que hace el sistema. Los no funcionales fijan cómo debe ser: interoperabilidad con estándares, reproducibilidad, rendimiento, seguridad, despliegue y calidad del proceso. Las reglas de dominio, como un patrón de URI o la regla de que ninguna sugerencia entra sin aprobación, son funcionales.

## Requisitos funcionales (RF)

| ID | Módulo | Requisito | Descripción | Método | Criterio de verificación | OE |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| RF-01 | `MOD-ING` | El MOD-ING debe leer los requisitos de ficheros ReqIF 1.2 y crear, por cada requisito, un objeto con identificador, título y descripción. | Lectura de requisitos. | Test | Leer un fichero ReqIF de ejemplo y comprobar que se crea un objeto por requisito con sus tres campos. | OE3 |
| RF-02 | `MOD-ING` | El MOD-ING debe convertir un modelo escrito en el subconjunto definido de SysML v2 textual (package, part def, part, requirement por referencia, satisfy ... by ... y verify) en objetos de parte y de relación. | Lectura del modelo lógico. | Test | Leer un modelo de ejemplo con cada construcción y comprobar las partes y las relaciones obtenidas. | OE3 |
| RF-03 | `MOD-ING` | El MOD-ING debe leer casos de prueba en Gherkin y obtener, por cada escenario, su identificador y las etiquetas de requisito que lleve. | Lectura de las pruebas. | Test | Leer un fichero .feature con escenarios etiquetados y sin etiquetar y comprobar los identificadores y las etiquetas. | OE3 |
| RF-04 | `MOD-ING` | Si un fichero de entrada no puede interpretarse, el MOD-ING debe informar del fichero, la línea y el motivo del error. | Errores de lectura informativos. | Test | Alimentar un fichero mal formado de cada formato y comprobar que el aviso incluye fichero, línea y motivo. | OE3 |
| RF-05 | `MOD-MAP` | El MOD-MAP debe asignar a cada artefacto una URI con el patrón https://w3id.org/kdt/id/{tipo}/{ID} que se mantenga igual entre ingestas. | URIs estables. | Test | Ingerir dos veces los mismos ficheros y comprobar que cada artefacto conserva su URI. | OE2 |
| RF-06 | `MOD-MAP` | El MOD-MAP debe guardar, por cada artefacto, el fichero del que procede. | Trazabilidad hacia el fichero de origen. | Test | Ingerir los ficheros de ejemplo y comprobar que cada artefacto del grafo indica su fichero de origen. | OE2 |
| RF-07 | `MOD-LNK` | El MOD-LNK debe crear un enlace de satisfacción por cada relación satisfy del modelo SysML v2. | Enlaces explícitos requisito-parte. | Test | Ingerir un modelo con relaciones satisfy y comparar los enlaces creados con los esperados. | OE4 |
| RF-08 | `MOD-LNK` | El MOD-LNK debe crear un enlace de verificación por cada etiqueta de requisito de un escenario Gherkin. | Enlaces explícitos requisito-prueba. | Test | Ingerir escenarios etiquetados y comparar los enlaces creados con los esperados. | OE4 |
| RF-09 | `MOD-LNK` | Si un enlace explícito hace referencia a un identificador que no existe, el MOD-LNK debe registrar un aviso con el origen y el identificador. | Referencias rotas. | Test | Etiquetar un escenario con un requisito inexistente y comprobar el aviso. | OE4 |
| RF-10 | `MOD-LNK` | El MOD-LNK debe proponer, para los artefactos sin enlace explícito, enlaces entre requisitos y partes y entre requisitos y pruebas, cada uno con una relación, una confianza entre 0 y 1 y una justificación. | Sugerencias de IA. | Test | Con el doble de pruebas del proveedor de IA, comprobar que cada sugerencia tiene relación, confianza en [0, 1] y justificación. | OE4 |
| RF-11 | `MOD-LNK` | Si la respuesta del modelo de lenguaje no cumple el esquema JSON definido, el MOD-LNK debe descartarla y registrar el motivo. | Respuestas mal formadas. | Test | Alimentar al doble de pruebas una respuesta fuera de esquema y comprobar que no entra y que se registra el motivo. | OE4 |
| RF-12 | `MOD-LNK` | El MOD-LNK no debe incorporar ninguna sugerencia al grafo principal sin la aprobación explícita de una persona. | La IA nunca modifica el grafo validado. | Test | Generar sugerencias y comprobar que el grafo main no cambia hasta que una persona acepta alguna. | OE4 |
| RF-13 | `MOD-LNK` | Donde no haya credenciales del servicio de IA, el MOD-LNK debe cargar las sugerencias precalculadas incluidas en el repositorio. | Ejecución sin credenciales. | Demostracion | Ejecutar el comando de sugerencias sin credenciales y comprobar que se cargan las precalculadas. | OE4 |
| RF-14 | `MOD-LNK` | Mientras una sugerencia esté pendiente de revisión, el MOD-LNK debe mantenerla únicamente en el grafo suggestions con el estado pending. | Estado de las sugerencias. | Test | Generar una sugerencia y comprobar que está solo en suggestions con estado pending. | OE4 |
| RF-15 | `MOD-LNK` | Cuando una persona acepte una sugerencia, el MOD-LNK debe copiar el enlace al grafo main. | Aceptación de sugerencias. | Test | Aceptar una sugerencia y comprobar que el enlace aparece en main. | OE5 |
| RF-16 | `MOD-LNK` | Cuando una persona acepte una sugerencia, el MOD-LNK debe cambiar su estado a accepted. | Registro de la decisión. | Test | Aceptar una sugerencia y comprobar que su estado pasa a accepted. | OE5 |
| RF-17 | `MOD-LNK` | Cuando una persona rechace una sugerencia, el MOD-LNK debe cambiar su estado a rejected sin copiarla al grafo main. | Rechazo de sugerencias. | Test | Rechazar una sugerencia y comprobar que su estado es rejected y que main no cambia. | OE5 |
| RF-18 | `MOD-STO` | El MOD-STO debe almacenar el grafo en dos grafos con nombre, main y suggestions, de un almacén que implemente SPARQL 1.1 y el Graph Store Protocol. | Persistencia en dos grafos. | Test | Cargar datos y consultar cada grafo por separado en el almacén. | OE4 |
| RF-19 | `MOD-STO` | Cuando se cargue un grafo, el MOD-STO debe reemplazar su contenido completo en una sola operación. | Carga atómica. | Test | Cargar dos versiones sucesivas de un grafo y comprobar que solo queda el contenido de la segunda. | OE4 |
| RF-20 | `MOD-VAL` | El MOD-VAL debe detectar los requisitos que no tienen ningún enlace de satisfacción. | Requisito sin satisfacer. | Test | Validar un grafo con requisitos sin satisfacer y comprobar que el informe los señala. | OE4 |
| RF-21 | `MOD-VAL` | El MOD-VAL debe detectar los requisitos que ninguna prueba verifica. | Requisito sin verificar. | Test | Validar un grafo con requisitos sin verificar y comprobar que el informe los señala. | OE4 |
| RF-22 | `MOD-VAL` | El MOD-VAL debe detectar las pruebas que no están asociadas a ningún requisito. | Prueba huérfana. | Test | Validar un grafo con pruebas sin etiqueta y comprobar que el informe las señala. | OE4 |
| RF-23 | `MOD-VAL` | Cuando se ejecute la validación, el MOD-VAL debe generar un informe de huecos sin impedir la carga de los datos. | Informe no bloqueante. | Test | Cargar un grafo con huecos y comprobar que se carga y que el informe se genera. | OE4 |
| RF-24 | `MOD-QRY` | El MOD-QRY debe devolver, para un requisito dado, su cadena completa: las partes que lo satisfacen y las pruebas que lo verifican. | Consulta Q1. | Test | Consultar un requisito del caso de estudio y comparar con la respuesta esperada. | OE4 |
| RF-25 | `MOD-QRY` | El MOD-QRY debe devolver, para una parte dada, los requisitos que satisface. | Consulta Q2. | Test | Consultar una parte del caso de estudio y comparar con la respuesta esperada. | OE4 |
| RF-26 | `MOD-QRY` | El MOD-QRY debe devolver, para una parte dada, las pruebas que la verifican a través de sus requisitos. | Consulta Q4. | Test | Consultar una parte del caso de estudio y comparar con la respuesta esperada. | OE4 |
| RF-27 | `MOD-QRY` | El MOD-QRY debe listar los requisitos que no tienen ninguna prueba asociada. | Consulta Q3. | Test | Consultar el caso de estudio con defectos y comparar con la lista esperada. | OE4 |
| RF-28 | `MOD-QRY` | El MOD-QRY debe calcular el porcentaje de requisitos satisfechos y el de requisitos verificados. | Consulta Q6. | Test | Consultar el caso de estudio y comparar los porcentajes con los esperados. | OE4 |
| RF-29 | `MOD-QRY` | Cuando se indique un artefacto modificado, el MOD-QRY debe listar los artefactos alcanzables desde él a través de enlaces de satisfacción y verificación. | Consulta de impacto Q5. | Test | Indicar un artefacto del caso de estudio y comparar la lista con la esperada. | OE4 |
| RF-30 | `MOD-CLI` | El MOD-CLI debe ofrecer las órdenes ingest, suggest, validate, trace e impact. | Interfaz de línea de comandos. | Test | Ejecutar la ayuda y cada orden sobre el caso de estudio y comprobar que terminan correctamente. | OE4 |
| RF-31 | `MOD-UI` | El MOD-UI debe ofrecer tres pantallas: explorador del grafo, cobertura e impacto. | Interfaz web. | Demostracion | Abrir la aplicación y comprobar que se accede a las tres pantallas. | OE5 |
| RF-32 | `MOD-UI` | Cuando se seleccione un nodo en el explorador, el MOD-UI debe mostrar sus detalles, sus vecinos y su cadena de trazabilidad resaltada. | Navegación del grafo. | Demostracion | Seleccionar un requisito y comprobar los tres elementos en pantalla. | OE5 |
| RF-33 | `MOD-UI` | El MOD-UI debe mostrar los enlaces sugeridos con línea discontinua, para distinguirlos de los aceptados. | Distinción visual de las sugerencias. | Inspeccion | Cargar sugerencias pendientes y comprobar el estilo de línea de los enlaces. | OE5 |
| RF-34 | `MOD-UI` | El MOD-UI debe marcar en la matriz de cobertura los huecos que señala el informe de validación y mostrar el porcentaje de cobertura. | Pantalla de cobertura. | Demostracion | Abrir la pantalla de cobertura sobre el caso con defectos y comprobar los huecos y el porcentaje. | OE5 |
| RF-35 | `MOD-UI` | Cuando se pulse el botón de reingesta, el MOD-UI debe volver a cargar los datos de origen. | Reingesta desde la interfaz. | Demostracion | Cambiar un fichero de entrada, pulsar el botón y comprobar que la interfaz refleja el cambio. | OE5 |

## Requisitos no funcionales (RNF)

| ID | Módulo | Requisito | Descripción | Método | Criterio de verificación | OE |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| RNF-01 | `MOD-MAP` | El MOD-MAP debe representar los artefactos como un grafo RDF que reutilice los vocabularios OSLC (RM, QM y AM) y Dublin Core. | Interoperabilidad: estándares del modelo de datos. | Inspeccion | Revisar la ontología y el grafo de ejemplo y comprobar que usan los términos OSLC y Dublin Core previstos. | OE2 |
| RNF-02 | `MOD-ING` | El MOD-ING y el MOD-MAP deben generar el mismo grafo a partir de los mismos ficheros de entrada. | Reproducibilidad. | Test | Ingerir dos veces los mismos ficheros y comparar los dos grafos. | OE3 |
| RNF-03 | `MOD-ING` | El MOD-ING debe procesar el caso de estudio completo en menos de 60 s. | Rendimiento de la ingesta. | Test | Ingerir el caso de estudio y medir el tiempo total. *Valor provisional: se confirma al medirlo sobre el caso de estudio.* | OE3 |
| RNF-04 | `MOD-QRY` | El MOD-QRY debe responder cada consulta Q1 a Q6 sobre el caso de estudio en menos de 5 s. | Rendimiento de las consultas. | Test | Ejecutar cada consulta sobre el caso de estudio cargado y medir su tiempo. *Valor provisional: se confirma al medirlo sobre el caso de estudio.* | OE4 |
| RNF-05 | `MOD-UI` | El MOD-UI debe mostrar cada pantalla sobre el caso de estudio en menos de 5 s desde que se selecciona. | Rendimiento de la interfaz. | Demostracion | Cambiar entre pantallas con el caso de estudio cargado y cronometrar cada carga. *Valor provisional: se confirma al medirlo sobre el caso de estudio.* | OE5 |
| RNF-06 | `MOD-LNK` | El MOD-LNK debe leer las credenciales del servicio de IA de variables de entorno y no guardarlas en el repositorio. | Seguridad de las credenciales. | Inspeccion | Revisar el código y el historial de Git en busca de credenciales. | OE4 |
| RNF-07 | `MOD-BLD` | El MOD-BLD debe permitir construir, probar, desplegar y ejecutar el sistema en una máquina limpia con un único comando (make all), sin intervención manual. | Despliegue reproducible. | Demostracion | Clonar el repositorio en una máquina limpia, ejecutar make all y comprobar que el sistema queda en marcha. | OE4 |
| RNF-08 | `MOD-BLD` | El MOD-BLD debe fijar las versiones de las dependencias de Python en un fichero de bloqueo y la versión de Fuseki en su imagen. | Construcción reproducible. | Inspeccion | Revisar uv.lock y el Dockerfile de Fuseki. | OE4 |
| RNF-09 | `MOD-BLD` | Los tests unitarios del MOD-BLD no deben invocar al modelo de lenguaje ni al almacén de grafos. | Aislamiento de las pruebas. | Inspeccion | Revisar que los tests unitarios usan rdflib en memoria y el doble de pruebas del proveedor de IA. | OE4 |
| RNF-10 | `MOD-BLD` | Cuando se abra una pull request o se haga push a develop, el MOD-BLD debe ejecutar el linter, los tests unitarios con cobertura, los tests funcionales y la validación SHACL del caso de estudio, y publicar la cobertura y la complejidad. | Integración continua y métricas de calidad. | Demostracion | Abrir una pull request y comprobar que el pipeline ejecuta esos pasos y publica las dos métricas. | OE4 |
| RNF-11 | `MOD-DOC` | El MOD-DOC debe generar la documentación desde el repositorio e incluir una matriz de referencias cruzadas entre requisitos, ADR, componentes y pruebas. | Documentación generada y trazable. | Inspeccion | Generar la documentación y comprobar que la matriz relaciona los cuatro tipos de elemento. | OE6 |
| RNF-12 | `MOD-DOC` | El MOD-DOC debe registrar cada decisión de arquitectura relevante como un ADR con las alternativas descartadas. | Decisiones justificadas. | Inspeccion | Revisar que cada ADR tiene contexto, decisión y alternativas. | OE1 |
| RNF-13 | `MOD-DOC` | El MOD-DOC debe incluir un estado de la cuestión con al menos seis trabajos y la lista de estándares implicados. | Análisis del estado de la cuestión. | Inspeccion | Revisar el planteamiento y contar los trabajos y los estándares. | OE1 |
| RNF-14 | `MOD-DAT` | El MOD-DAT debe incluir un caso de estudio reproducible (dron de reparto) con ficheros ReqIF, SysML v2 y Gherkin, un fichero de enlaces de referencia y los defectos inyectados documentados. | Caso de estudio. | Inspeccion | Revisar que existen los ficheros y que el fichero de referencia y la lista de defectos los describen. | OE6 |
| RNF-15 | `MOD-DAT` | El MOD-DAT debe incluir los scripts que calculan las métricas de validación del planteamiento a partir del fichero de enlaces de referencia. | Evaluación reproducible. | Test | Ejecutar los scripts sobre el caso de estudio y comprobar que producen las métricas. | OE6 |

## Resumen

Hay 50 requisitos: 35 funcionales y 15 no funcionales.

| Objetivo específico | Funcionales | No funcionales |
| :--- | :--- | :--- |
| OE1 | 0 | 2 |
| OE2 | 2 | 1 |
| OE3 | 4 | 2 |
| OE4 | 21 | 6 |
| OE5 | 8 | 1 |
| OE6 | 0 | 3 |

| Método de verificación | Funcionales | No funcionales |
| :--- | :--- | :--- |
| Test | 29 | 4 |
| Inspeccion | 1 | 8 |
| Analisis | 0 | 0 |
| Demostracion | 5 | 3 |

Los valores numéricos de los requisitos de rendimiento (RNF-03, RNF-04 y RNF-05) son provisionales. Se fijan al medirlos sobre el caso de estudio, para no imponer cifras sin base técnica.
