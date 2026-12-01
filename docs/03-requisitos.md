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

Los requisitos funcionales describen lo que hace el sistema. Los no funcionales fijan cómo debe ser: interoperabilidad con estándares, reproducibilidad, seguridad, despliegue y entrega continua, y decisiones documentadas. Las reglas de dominio, como el patrón de URI o la regla de que ninguna sugerencia entra en el grafo validado sin aprobación, son funcionales. No se fijan requisitos de rendimiento con valores numéricos: el enunciado los plantea como opcionales y no hay medidas sobre el caso de estudio que los respalden.

## Requisitos funcionales (RF)

| ID | Módulo | Requisito | Descripción | Método | Criterio de verificación | OE |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| RF-01 | `MOD-ING` | El MOD-ING deberá leer los requisitos de ficheros ReqIF 1.2 y crear, por cada requisito, un objeto con identificador, título y descripción. | Lectura de requisitos. | Test | Leer un fichero ReqIF 1.2 de ejemplo con N requisitos y comprobar que se crean exactamente N objetos, cada uno con identificador, título y descripción iguales a los del fichero. | OE3 |
| RF-02 | `MOD-ING` | El MOD-ING deberá convertir un modelo escrito en el subconjunto definido de SysML v2 textual en objetos de parte y de relación. | Lectura del modelo lógico. | Test | Leer un modelo de ejemplo que contenga todas las construcciones del subconjunto (package, part def, part, requirement por referencia, satisfy ... by ... y verify; ADR-003) y comprobar que se obtienen exactamente las partes y relaciones esperadas. | OE3 |
| RF-03 | `MOD-ING` | El MOD-ING deberá leer casos de prueba en Gherkin y obtener, por cada escenario, su identificador y las etiquetas de requisito que lleve. | Lectura de las pruebas. | Test | Leer un fichero .feature con escenarios etiquetados y sin etiquetar y comprobar que los identificadores y las etiquetas obtenidos coinciden con los esperados. | OE3 |
| RF-04 | `MOD-ING` | Si un fichero de entrada no puede interpretarse, el MOD-ING deberá informar del fichero, la línea y el motivo del error. | Errores de lectura informativos. | Test | Alimentar un fichero mal formado de cada formato (ReqIF, SysML v2 y Gherkin) y comprobar que cada aviso incluye el fichero, la línea y el motivo. | OE3 |
| RF-05 | `MOD-MAP` | El MOD-MAP deberá asignar a cada artefacto una URI que se mantenga igual entre ingestas. | URIs estables. | Test | Ingerir dos veces los mismos ficheros y comprobar que cada artefacto conserva exactamente su URI, con el patrón https://w3id.org/kdt/id/{tipo}/{ID}. | OE2 |
| RF-06 | `MOD-MAP` | El MOD-MAP deberá guardar, por cada artefacto, el fichero del que procede. | Trazabilidad hacia el fichero de origen. | Test | Ingerir los ficheros de ejemplo y comprobar que cada artefacto del grafo indica el fichero del que procede. | OE2 |
| RF-07 | `MOD-LNK` | El MOD-LNK deberá crear un enlace de satisfacción por cada relación satisfy del modelo SysML v2. | Enlaces explícitos requisito-parte. | Test | Ingerir un modelo con relaciones satisfy y comprobar que los enlaces creados coinciden exactamente con los esperados. | OE4 |
| RF-08 | `MOD-LNK` | El MOD-LNK deberá crear un enlace de verificación por cada etiqueta de requisito de un escenario Gherkin. | Enlaces explícitos requisito-prueba. | Test | Ingerir escenarios etiquetados y comprobar que los enlaces creados coinciden exactamente con los esperados. | OE4 |
| RF-09 | `MOD-LNK` | Si un enlace explícito hace referencia a un identificador que no existe, el MOD-LNK deberá registrar un aviso con el origen y el identificador. | Referencias rotas. | Test | Etiquetar un escenario con un requisito inexistente y comprobar que el aviso contiene el escenario y el identificador. | OE4 |
| RF-10 | `MOD-LNK` | El MOD-LNK deberá proponer, para los artefactos sin enlace explícito, enlaces entre requisitos y partes y entre requisitos y pruebas. | Sugerencias de IA. | Test | Con el doble de pruebas del proveedor de IA, comprobar que cada sugerencia indica una relación, una confianza en el intervalo [0, 1] y una justificación. | OE4 |
| RF-11 | `MOD-LNK` | Si la respuesta del modelo de lenguaje no cumple el esquema JSON definido, el MOD-LNK deberá descartarla y registrar el motivo. | Respuestas mal formadas. | Test | Alimentar al doble de pruebas una respuesta fuera de esquema y comprobar que no entra ninguna sugerencia y que se registra el motivo. | OE4 |
| RF-12 | `MOD-LNK` | Mientras una sugerencia no esté aprobada, el MOD-LNK deberá mantenerla únicamente en el grafo suggestions con el estado pending. | La IA nunca modifica el grafo validado. | Test | Generar sugerencias y comprobar que todas están en suggestions con estado pending, que ninguna está en main y que main no cambia hasta que una persona acepta alguna. | OE4 |
| RF-13 | `MOD-LNK` | Mientras no haya credenciales del servicio de IA, el MOD-LNK deberá cargar las sugerencias precalculadas incluidas en el repositorio. | Ejecución sin credenciales. | Test | Ejecutar el comando de sugerencias sin credenciales en el entorno y comprobar que se cargan las sugerencias precalculadas y que la ejecución termina con código de salida 0. | OE4 |
| RF-14 | `MOD-LNK` | Cuando una persona acepte una sugerencia, el MOD-LNK deberá copiar el enlace al grafo main. | Aceptación de sugerencias. | Test | Aceptar una sugerencia y comprobar que el enlace aparece en main. | OE4 |
| RF-15 | `MOD-LNK` | Cuando una persona acepte una sugerencia, el MOD-LNK deberá cambiar su estado a accepted. | Registro de la aceptación. | Test | Aceptar una sugerencia y comprobar que su estado pasa a accepted. | OE4 |
| RF-16 | `MOD-LNK` | Cuando una persona rechace una sugerencia, el MOD-LNK deberá cambiar su estado a rejected. | Rechazo de sugerencias. | Test | Rechazar una sugerencia y comprobar que su estado es rejected y que el grafo main no cambia. | OE4 |
| RF-17 | `MOD-STO` | El MOD-STO deberá almacenar el grafo en dos grafos con nombre, main y suggestions. | Persistencia en dos grafos. | Test | En un almacén que implemente SPARQL 1.1 y el Graph Store Protocol, cargar datos y consultar cada grafo por separado comprobando que su contenido es el esperado. | OE4 |
| RF-18 | `MOD-STO` | Cuando se cargue un grafo, el MOD-STO deberá reemplazar su contenido completo en una sola operación. | Carga atómica. | Test | Cargar dos versiones sucesivas de un grafo y comprobar que solo queda el contenido de la segunda; si la segunda carga falla a medias, comprobar que se conserva el contenido de la primera. | OE4 |
| RF-19 | `MOD-VAL` | El MOD-VAL deberá detectar los requisitos que no tienen ningún enlace de satisfacción. | Requisito sin satisfacer. | Test | Validar un grafo con requisitos sin satisfacer y comprobar que el informe señala exactamente esos requisitos. | OE4 |
| RF-20 | `MOD-VAL` | El MOD-VAL deberá detectar los requisitos que ninguna prueba verifica. | Requisito sin verificar. | Test | Validar un grafo con requisitos sin verificar y comprobar que el informe señala exactamente esos requisitos. | OE4 |
| RF-21 | `MOD-VAL` | El MOD-VAL deberá detectar las pruebas que no están asociadas a ningún requisito. | Prueba huérfana. | Test | Validar un grafo con pruebas sin etiqueta y comprobar que el informe señala exactamente esas pruebas. | OE4 |
| RF-22 | `MOD-VAL` | Cuando se ejecute la validación, el MOD-VAL deberá generar un informe de huecos sin impedir la carga de los datos. | Informe no bloqueante. | Test | Cargar un grafo con huecos y comprobar que los datos quedan cargados y que el informe se genera. | OE4 |
| RF-23 | `MOD-QRY` | El MOD-QRY deberá devolver, para un requisito dado, su cadena completa: las partes que lo satisfacen y las pruebas que lo verifican. | Consulta Q1. | Test | Consultar un requisito del caso de estudio y comprobar que el resultado coincide con la respuesta esperada de los datos de referencia. | OE4 |
| RF-24 | `MOD-QRY` | El MOD-QRY deberá devolver, para una parte dada, los requisitos que satisface. | Consulta Q2. | Test | Consultar una parte del caso de estudio y comprobar que el resultado coincide con la respuesta esperada de los datos de referencia. | OE4 |
| RF-25 | `MOD-QRY` | El MOD-QRY deberá devolver, para una parte dada, las pruebas que la verifican a través de sus requisitos. | Consulta Q4. | Test | Consultar una parte del caso de estudio y comprobar que el resultado coincide con la respuesta esperada de los datos de referencia. | OE4 |
| RF-26 | `MOD-QRY` | El MOD-QRY deberá listar los requisitos que no tienen ninguna prueba asociada. | Consulta Q3. | Test | Consultar el caso de estudio con defectos y comprobar que la lista coincide exactamente con los requisitos sin prueba de los datos de referencia. | OE4 |
| RF-27 | `MOD-QRY` | El MOD-QRY deberá calcular el porcentaje de requisitos satisfechos y el de requisitos verificados. | Consulta Q6. | Test | Consultar el caso de estudio con defectos y comprobar que los dos porcentajes coinciden con los calculados a mano a partir de los datos de referencia. | OE4 |
| RF-28 | `MOD-QRY` | Cuando se indique un artefacto modificado, el MOD-QRY deberá listar los artefactos alcanzables desde él a través de enlaces de satisfacción y verificación. | Consulta de impacto Q5. | Test | Indicar un artefacto del caso de estudio y comprobar que la lista coincide con la esperada de los datos de referencia. | OE4 |
| RF-29 | `MOD-CLI` | El MOD-CLI deberá ofrecer las órdenes ingest, suggest, validate, trace e impact. | Interfaz de línea de comandos. | Test | Ejecutar la ayuda y comprobar que lista las cinco órdenes; ejecutar cada orden sobre el caso de estudio y comprobar que termina con código de salida 0. | OE4 |
| RF-30 | `MOD-UI` | El MOD-UI deberá ofrecer tres pantallas: explorador del grafo, cobertura e impacto. | Interfaz web. | Demostracion | Abrir la aplicación y comprobar que se accede a las tres pantallas. | OE5 |
| RF-31 | `MOD-UI` | Cuando se seleccione un nodo en el explorador, el MOD-UI deberá mostrar sus detalles, sus vecinos y su cadena de trazabilidad resaltada. | Navegación del grafo. | Demostracion | Seleccionar un requisito del caso de estudio y comprobar que se muestran los tres elementos. | OE5 |
| RF-32 | `MOD-UI` | El MOD-UI deberá distinguir visualmente los enlaces sugeridos de los aceptados. | Distinción visual de las sugerencias. | Inspeccion | Cargar sugerencias pendientes y comprobar que los enlaces sugeridos se dibujan con línea discontinua y los aceptados con línea continua. | OE5 |
| RF-33 | `MOD-UI` | El MOD-UI deberá marcar en la matriz de cobertura los huecos que señala el informe de validación y mostrar el porcentaje de cobertura. | Pantalla de cobertura. | Demostracion | Abrir la pantalla de cobertura sobre el caso con defectos y comprobar que los huecos marcados y el porcentaje coinciden con los del informe de validación. | OE5 |
| RF-34 | `MOD-UI` | Cuando se seleccione un artefacto en la pantalla de impacto, el MOD-UI deberá mostrar los artefactos alcanzables desde él. | Pantalla de impacto. | Demostracion | Seleccionar un artefacto del caso de estudio y comprobar que la lista mostrada coincide con la de la consulta de impacto. | OE5 |
| RF-35 | `MOD-UI` | Cuando se pulse el botón de reingesta, el MOD-UI deberá volver a cargar los datos de origen. | Reingesta desde la interfaz. | Demostracion | Cambiar un fichero de entrada, pulsar el botón y comprobar que la interfaz refleja el cambio. | OE5 |
| RF-36 | `MOD-UI` | Cuando una persona acepte una sugerencia en la interfaz, el MOD-UI deberá solicitar al MOD-LNK su aceptación. | Aceptar desde la interfaz. | Demostracion | Aceptar una sugerencia pendiente desde la interfaz y comprobar que su estado pasa a accepted y que el enlace aparece en main. | OE5 |
| RF-37 | `MOD-UI` | Cuando una persona rechace una sugerencia en la interfaz, el MOD-UI deberá solicitar al MOD-LNK su rechazo. | Rechazar desde la interfaz. | Demostracion | Rechazar una sugerencia pendiente desde la interfaz y comprobar que su estado pasa a rejected y que main no cambia. | OE5 |
| RF-38 | `MOD-DOC` | El MOD-DOC deberá generar, desde el repositorio, una matriz de referencias cruzadas entre requisitos, ADR, componentes y pruebas. | Matriz de trazabilidad del propio proyecto. | Inspeccion | Generar la documentación y comprobar que la matriz relaciona los cuatro tipos de elemento y que cada requisito aparece con su método de verificación. | OE6 |
| RF-39 | `MOD-DAT` | El MOD-DAT deberá proporcionar un caso de estudio (dron de reparto) en ReqIF, SysML v2 y Gherkin, en una versión sin defectos y en otra con defectos de trazabilidad inyectados. | Casos de estudio. | Inspeccion | Revisar que existen los ficheros de ambas versiones en los tres formatos y que la versión sin defectos supera la validación sin huecos. | OE6 |
| RF-40 | `MOD-DAT` | El MOD-DAT deberá proporcionar los datos de referencia del caso de estudio: los enlaces correctos, las respuestas esperadas de las consultas y los defectos inyectados con las violaciones SHACL que producen. | Datos de referencia. | Inspeccion | Revisar que los datos de referencia incluyen los tres elementos para cada defecto y cada consulta del caso de estudio. | OE6 |
| RF-41 | `MOD-DAT` | El MOD-DAT deberá proporcionar los scripts que calculan las métricas de validación del planteamiento a partir de los datos de referencia. | Evaluación reproducible. | Test | Ejecutar los scripts sobre el caso de estudio y comprobar que producen cada una de las métricas definidas en el planteamiento. | OE6 |

## Requisitos no funcionales (RNF)

| ID | Módulo | Requisito | Descripción | Método | Criterio de verificación | OE |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| RNF-01 | `MOD-MAP` | El MOD-MAP deberá representar los artefactos como un grafo RDF que reutilice los vocabularios OSLC (RM, QM y AM) y Dublin Core. | Interoperabilidad: estándares del modelo de datos. | Test | Ingerir el caso de estudio y comprobar que todo término del grafo pertenece a los espacios de nombres de OSLC RM, QM y AM, Dublin Core o al prefijo dt: de la ontología propia. | OE2 |
| RNF-02 | `MOD-MAP` | El MOD-MAP deberá generar grafos isomorfos a partir de los mismos ficheros de entrada. | Reproducibilidad. | Test | Ingerir dos veces los mismos ficheros y comprobar que los dos grafos son isomorfos. | OE3 |
| RNF-03 | `MOD-LNK` | El MOD-LNK deberá obtener las credenciales del servicio de IA fuera del repositorio. | Seguridad de las credenciales. | Inspeccion | Revisar el código y el historial de Git y comprobar que no contienen credenciales; comprobar que se leen del entorno de ejecución. | OE4 |
| RNF-04 | `MOD-BLD` | El MOD-BLD deberá construir, probar, desplegar y ejecutar el sistema con un único comando. | Despliegue reproducible. | Demostracion | En una máquina con solo Docker y make instalados, clonar el repositorio y ejecutar make all; comprobar que los tests pasan y que el sistema queda en marcha sin otra intervención. | OE4 |
| RNF-05 | `MOD-BLD` | El MOD-BLD deberá fijar las versiones de las dependencias de Python y la de Fuseki. | Construcción reproducible. | Inspeccion | Revisar que uv.lock fija todas las dependencias de Python y que la imagen de Fuseki indica una versión concreta y no latest. | OE4 |
| RNF-06 | `MOD-BLD` | El MOD-BLD deberá ejecutar los tests unitarios con dobles del modelo de lenguaje y del almacén. | Aislamiento de las pruebas. | Test | Ejecutar los tests unitarios sin conexión de red y sin Fuseki en marcha y comprobar que todos pasan. | OE4 |
| RNF-07 | `MOD-BLD` | Cuando se proponga un cambio hacia develop, el MOD-BLD deberá ejecutar las comprobaciones automáticas de calidad. | Integración continua. | Demostracion | Abrir una pull request hacia develop y comprobar que el pipeline ejecuta el linter, los tests unitarios con cobertura, los tests funcionales y la validación SHACL del caso de estudio. | OE4 |
| RNF-08 | `MOD-BLD` | Cuando se proponga un cambio hacia develop, el MOD-BLD deberá publicar la cobertura de los tests y la complejidad del código. | Métricas de calidad. | Demostracion | Abrir una pull request hacia develop y comprobar que el pipeline publica un valor de cobertura y otro de complejidad. | OE4 |
| RNF-09 | `MOD-BLD` | Cuando se incorporen cambios a main, el MOD-BLD deberá publicar la documentación generada. | Entrega continua de la documentación. | Demostracion | Hacer push a main y comprobar que la documentación queda publicada en GitHub Pages con el contenido de ese commit. | OE4 |
| RNF-10 | `MOD-BLD` | Cuando se cree una etiqueta de versión, el MOD-BLD deberá publicar las imágenes Docker del sistema. | Entrega continua de las imágenes. | Demostracion | Crear una etiqueta v* y comprobar que las imágenes quedan publicadas en GHCR con esa versión. | OE4 |
| RNF-11 | `MOD-DOC` | El MOD-DOC deberá registrar como ADR, con sus alternativas descartadas, las decisiones de arquitectura ADR-001 a ADR-005. | Decisiones justificadas. | Inspeccion | Revisar que existen los cinco ADR (RDF frente a property graph, Fuseki, subconjunto de SysML v2 con Lark, enlazado híbrido y arquitectura monolenguaje) y que cada uno tiene contexto, decisión y alternativas. | OE1 |

## Resumen

Hay 52 requisitos: 41 funcionales y 11 no funcionales.

| Objetivo específico | Funcionales | No funcionales |
| :--- | :--- | :--- |
| OE1 | 0 | 1 |
| OE2 | 2 | 1 |
| OE3 | 4 | 1 |
| OE4 | 23 | 8 |
| OE5 | 8 | 0 |
| OE6 | 4 | 0 |

| Método de verificación | Funcionales | No funcionales |
| :--- | :--- | :--- |
| Test | 30 | 3 |
| Inspeccion | 4 | 3 |
| Analisis | 0 | 0 |
| Demostracion | 7 | 5 |

## Historial de versiones

| Versión | Cambios |
| :--- | :--- |
| 0.1 | Borrador inicial: 50 requisitos (35 funcionales y 15 no funcionales). |
| 0.2 | Revisión por pares. Se unifican requisitos que cubrían la misma obligación, se pasa al criterio de verificación el detalle de diseño, se añaden las acciones de la interfaz y la entrega continua, se pasan a funcionales los entregables de datos y documentación, y se eliminan los requisitos de rendimiento sin base de medida. Total: 52 requisitos (41 funcionales y 11 no funcionales). |
