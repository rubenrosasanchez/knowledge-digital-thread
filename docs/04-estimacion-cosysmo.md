# Estimación de esfuerzo con COSYSMO

Este documento estima con COSYSMO el esfuerzo de ingeniería de sistemas de `knowledge-digital-thread`. Parte de los requisitos de [03-requisitos.md](03-requisitos.md) y de la arquitectura de [01-arquitectura.md](01-arquitectura.md), y deja fijado el procedimiento para compararlo con las horas reales al cerrar el proyecto.

## Resumen

El tamaño del sistema es de 230,0 unidades equivalentes y el producto de los multiplicadores de esfuerzo es 0,819. El resultado depende de la constante de calibración A, así que se calcula con dos valores:

| Constante A | Origen | Esfuerzo (horas) | Esfuerzo (persona-mes) |
| :--- | :--- | ---: | ---: |
| 0,364 | Tema 3, para proyectos pequeños | 95 | 0,62 |
| 38,55 | Valerdi (2005) según el tema 3, proyectos grandes y regulados | 10.058 | 66,2 |

Usamos la primera como estimación de planificación. La segunda es la referencia del modelo original, y su diferencia con la primera se explica en la sección de lectura del resultado.

## Qué se estima

**Sistema de interés.** La herramienta `dt` completa: ingesta, mapeo a RDF, enlazado, almacén, validación, consultas, línea de comandos e interfaz web, junto con el repositorio entregable (construcción, pruebas, documentación y caso de estudio).

**Alcance del modelo.** COSYSMO estima el esfuerzo de ingeniería de sistemas (requisitos, arquitectura, integración y verificación), no el de programación. Por eso la comparación final con las horas reales se hará solo con las tareas de ingeniería de sistemas, como se explica más abajo.

**Unidades.** La fórmula devuelve horas. El paso a persona-mes usa 152 horas por persona-mes, el factor que emplea el tema 3 en su ejemplo.

## Modelo y parámetros

La relación central del modelo es:

**Esfuerzo = A · Tamaño^E · ∏ EM**

| Parámetro | Valor | Fuente |
| :--- | :--- | :--- |
| Tamaño | Suma ponderada de requisitos, interfaces, algoritmos y escenarios | Valerdi y Boehm (2010), tabla I |
| Pesos por dificultad | Ver tabla siguiente | Calculadora de COSYSMO de Madachy (NPS), contrastada como se indica en las limitaciones |
| E | 1,06 | Calculadora de Madachy y ejemplo del tema 3 |
| A | 0,364 y 38,55 | Tema 3, diapositivas 16 y 21 |
| EM | 14 multiplicadores | Valerdi y Boehm (2010), tablas II a IV |

Pesos de cada elemento de tamaño según su dificultad:

| Tipo | Fácil | Nominal | Difícil |
| :--- | ---: | ---: | ---: |
| Requisitos | 0,5 | 1,0 | 5,0 |
| Interfaces principales | 1,1 | 2,8 | 6,3 |
| Algoritmos únicos | 2,2 | 4,1 | 11,5 |
| Escenarios operacionales | 6,2 | 14,4 | 30,0 |

## Tamaño

### Cómo se cuenta

Se sigue la regla de Valerdi y Raj (2005): los requisitos se cuentan al nivel en que el sistema se diseña y se verifica, que es el de la matriz de verificación. Los 54 requisitos de [03-requisitos.md](03-requisitos.md) ya están a ese nivel, con método y criterio de verificación cada uno.

La dificultad de cada requisito se decide con los tres criterios que cita ese mismo trabajo: cómo está especificado, cómo se traza a su origen y cuánto se solapa con otros. Todos nuestros requisitos tienen un criterio decidable y un origen, así que la diferencia viene de la coordinación entre módulos y del solapamiento:

- **Fácil:** afecta a un solo módulo, tiene comportamiento determinista y no se solapa con otros requisitos.
- **Nominal:** coordina dos módulos o un servicio externo, o se solapa en parte con otros requisitos.
- **Difícil:** atraviesa varios módulos con mucho solapamiento, o depende de un componente no determinista.

Las interfaces, los algoritmos y los escenarios se clasifican con la misma idea: la dificultad sube con el número de componentes implicados, la dependencia de servicios externos y el no determinismo. Para no contar dos veces lo mismo, los requisitos se clasifican por su especificación y verificación, y los algoritmos y las interfaces por su construcción.

### Resumen del recuento

| Tipo | Fáciles | Nominales | Difíciles | Tamaño |
| :--- | ---: | ---: | ---: | ---: |
| Requisitos | 18 | 33 | 3 | 57,0 |
| Interfaces | 5 | 4 | 1 | 23,0 |
| Algoritmos | 2 | 1 | 1 | 20,0 |
| Escenarios | 2 | 4 | 2 | 130,0 |
| **Total** | | | | **230,0** |

Los escenarios aportan 57 % del tamaño, porque cada uno pesa mucho más que los demás elementos. Por eso el número de escenarios que se cuenta es la decisión que más influye en el resultado.

### Requisitos

| ID | Dificultad | Motivo |
| :--- | :--- | :--- |
| RF-01 | Fácil | Un solo módulo, biblioteca estándar y criterio directo. |
| RF-02 | Nominal | Gramática propia de un subconjunto de SysML v2; se solapa con RF-09. |
| RF-03 | Fácil | Un solo módulo con el analizador oficial de Gherkin. |
| RF-04 | Nominal | Afecta a los tres analizadores. |
| RF-05 | Nominal | Diseño de la ontología; se solapa con RNF-01. |
| RF-06 | Nominal | Mapeo a RDF; se solapa con RF-05 y RNF-01. |
| RF-07 | Fácil | Regla simple con criterio exacto. |
| RF-08 | Nominal | Coordina ingesta, mapeo y enlazado. |
| RF-09 | Nominal | Coordina ingesta, mapeo y enlazado. |
| RF-10 | Nominal | Coordina ingesta, mapeo y enlazado. |
| RF-11 | Fácil | Una condición y un aviso. |
| RF-12 | Difícil | Depende de un modelo de lenguaje no determinista. |
| RF-13 | Nominal | Respuestas de IA fuera de esquema; se solapa con RF-12. |
| RF-14 | Nominal | Regla transversal que se solapa con RF-16 a RF-18. |
| RF-15 | Nominal | Se solapa con RNF-04. |
| RF-16 | Nominal | Coordina enlazado y almacén. |
| RF-17 | Fácil | Una transición de estado. |
| RF-18 | Fácil | Una transición de estado. |
| RF-19 | Nominal | Depende del almacén de grafos. |
| RF-20 | Nominal | Depende del almacén de grafos. |
| RF-21 | Fácil | Una regla declarativa (shape SHACL). |
| RF-22 | Fácil | Una regla declarativa (shape SHACL). |
| RF-23 | Fácil | Una regla declarativa (shape SHACL). |
| RF-24 | Nominal | Comportamiento transversal entre validación y almacén. |
| RF-25 | Nominal | Consulta que recorre la cadena completa. |
| RF-26 | Fácil | Consulta directa. |
| RF-27 | Nominal | Consulta indirecta a través de los requisitos. |
| RF-28 | Nominal | Se solapa con RF-22. |
| RF-29 | Nominal | Cálculo de porcentajes sobre dos conjuntos. |
| RF-30 | Nominal | Recorrido transitivo en ambos sentidos. |
| RF-31 | Difícil | Atraviesa todos los módulos y se solapa con muchos requisitos. |
| RF-32 | Nominal | Coordina la línea de comandos con las consultas. |
| RF-33 | Nominal | Interacción de selección sobre el grafo. |
| RF-34 | Fácil | Detalle visual con un criterio. |
| RF-35 | Nominal | Depende del informe de validación y de la consulta Q6. |
| RF-36 | Nominal | Se solapa con RF-30. |
| RF-37 | Nominal | Se solapa con RF-16 y RF-17. |
| RF-38 | Fácil | Una acción de la interfaz. |
| RF-39 | Nominal | Genera la matriz desde varios orígenes. |
| RF-40 | Nominal | Se solapa con RF-39. |
| RF-41 | Nominal | Caso de estudio en tres formatos y dos versiones. |
| RF-42 | Nominal | Datos de referencia con tres elementos. |
| RF-43 | Nominal | Depende de varios artefactos del caso de estudio. |
| RNF-01 | Nominal | Se solapa con RF-05 y RF-06. |
| RNF-02 | Nominal | Exige comparar grafos. |
| RNF-03 | Fácil | Inspección del código y del historial. |
| RNF-04 | Difícil | Despliegue completo con un único comando; cruza todos los módulos. |
| RNF-05 | Fácil | Inspección de los ficheros de versiones. |
| RNF-06 | Nominal | Exige un trabajo de CI sin red. |
| RNF-07 | Nominal | Cuatro comprobaciones en el pipeline. |
| RNF-08 | Fácil | Una métrica publicada. |
| RNF-09 | Fácil | Un trabajo de publicación. |
| RNF-10 | Fácil | Un trabajo de publicación. |
| RNF-11 | Fácil | Inspección de cinco documentos. |

### Interfaces

Se cuentan las fronteras principales del sistema, internas y externas, como pide la definición del modelo.

| Interfaz | Dificultad | Motivo |
| :--- | :--- | :--- |
| Ficheros Gherkin (.feature) | Fácil | Formato simple con analizador oficial. |
| Línea de comandos | Fácil | Cinco órdenes sobre el núcleo. |
| Interfaz `LinkSuggester` | Fácil | Contrato interno con un doble de pruebas. |
| API pública del núcleo | Fácil | Paquete compartido por la CLI y la interfaz. |
| Contrato del modelo de dominio | Fácil | Tres clases de datos. |
| Ficheros ReqIF | Nominal | Formato XML estándar con esquema amplio. |
| Ficheros SysML v2 | Nominal | Subconjunto con gramática propia. |
| Almacén de grafos (SPARQL y Graph Store Protocol) | Nominal | Servicio externo con dos protocolos. |
| Interfaz web | Nominal | Eventos de selección entre Streamlit y el componente del grafo. |
| Servicio de IA (GitHub Copilot SDK) | Difícil | Externo, no determinista, con credenciales y cuota. |

### Algoritmos

Solo se cuentan las funciones nuevas que exigen un algoritmo propio.

| Algoritmo | Dificultad | Motivo |
| :--- | :--- | :--- |
| Sugerencia de enlaces con IA (pares candidatos, lotes, validación de la respuesta y confianza) | Difícil | Combina construcción de pares, consulta al modelo y filtrado. |
| Gramática del subconjunto de SysML v2 | Nominal | Diseño propio de una gramática pequeña. |
| Recorrido de impacto (alcanzables de forma transitiva) | Fácil | Una expresión de recorrido sobre el grafo. |
| Métricas de evaluación (precisión, exhaustividad y defectos detectados) | Fácil | Cálculos directos sobre conjuntos. |

### Escenarios

Son los recorridos de extremo a extremo que las pruebas funcionales y la demostración deben validar.

| Escenario | Dificultad | Motivo |
| :--- | :--- | :--- |
| Ingerir y validar el caso de estudio sin defectos | Fácil | Recorrido corto y determinista. |
| Ingerir el caso con defectos y detectar los huecos | Nominal | Recorrido completo con informe. |
| Navegar la cadena de trazabilidad de un requisito en la interfaz | Fácil | Una interacción sobre datos ya cargados. |
| Generar sugerencias y aceptar o rechazar una | Difícil | Atraviesa IA, almacén e interfaz. |
| Analizar el impacto de un cambio y reingerir | Nominal | Requiere modificar un fichero y recargar. |
| Ejecutar sin credenciales con las sugerencias precalculadas | Nominal | Camino alternativo del enlazado. |
| Desplegar en una máquina limpia con un único comando | Difícil | Construcción, pruebas, documentación y carga en un solo recorrido. |
| Calcular las métricas de evaluación sobre el caso de estudio | Nominal | Depende de los datos de referencia. |

## Multiplicadores de esfuerzo

Los valores salen de la tabla IV de Valerdi y Boehm (2010). El nivel de cada uno es una valoración nuestra, con la justificación de la última columna.

| Multiplicador | Nivel | Valor | Justificación |
| :--- | :--- | ---: | :--- |
| Comprensión de los requisitos | Alto | 0,77 | Los requisitos se contrastaron con el enunciado y el planteamiento y pasaron por tres iteraciones de revisión (historial de versiones de 03-requisitos.md). |
| Comprensión de la arquitectura | Nominal | 1,00 | La arquitectura está definida, pero el enlazado con IA aún no se ha probado. |
| Nivel de los requisitos de servicio | Bajo | 0,79 | No se fijan requisitos de rendimiento ni de seguridad exigentes (nota de 03-requisitos.md). |
| Complejidad de la migración | Nominal | 1,00 | No hay un sistema previo que migrar; es el valor mínimo de la escala. |
| Riesgo tecnológico | Alto | 1,32 | El SDK de IA, la gramática propia de SysML v2 y el componente del grafo en Streamlit son nuevos para el equipo. |
| Documentación adaptada al ciclo de vida | Alto | 1,13 | El enunciado exige documentación generada, ADR y referencias cruzadas (apartado 9). |
| Número y diversidad de plataformas | Nominal | 1,00 | Una sola plataforma de ejecución, Docker Compose (arquitectura 4.9.1). |
| Niveles recursivos del diseño | Bajo | 0,87 | Dos niveles: el sistema y sus módulos (arquitectura, sección 3). |
| Cohesión del equipo | Nominal | 1,00 | Equipo de cinco personas con dedicación similar. |
| Capacidad del personal | Nominal | 1,00 | Equipo de cinco personas con dedicación similar. |
| Experiencia y continuidad del personal | Bajo | 1,22 | Primera vez con Fuseki, SHACL, OSLC y el SDK de IA. |
| Capacidad del proceso | Nominal | 1,00 | Scrum en GitHub Projects y CI, sin madurez certificada (plan de trabajo, convenciones). |
| Coordinación entre sedes | Nominal | 1,00 | Equipo repartido que coordina en remoto mediante GitHub. |
| Soporte de herramientas | Alto | 0,85 | GitHub, CI, uv, Docker y MkDocs (tareas B1 a B7 del plan). |
| **Producto** | | **0,819** | |

## Cálculo

Tamaño = 230,0 y producto de multiplicadores = 0,819.

- Con A = 0,364: 0,364 · 230,0^1,06 · 0,819 = **95,0 horas** (0,62 persona-mes).
- Con A = 38,55: 38,55 · 230,0^1,06 · 0,819 = **10.058 horas** (66,2 persona-mes).

## Sensibilidad

Se repite el cálculo cambiando una decisión de recuento cada vez:

| Variante | Tamaño | Horas con A = 0,364 | Horas con A = 38,55 |
| :--- | ---: | ---: | ---: |
| Caso base | 230,0 | 95,0 | 10.058 |
| Solo requisitos del sistema (41), sin los de entrega (MOD-BLD, MOD-DOC y MOD-DAT) | 215,5 | 88,6 | 9.387 |
| Escenarios como 5 casos de uso de alto nivel (2 fáciles, 2 nominales y 1 difícil) | 171,2 | 69,5 | 7.355 |
| Ambos cambios | 156,7 | 63,2 | 6.697 |

El exponente E se mantiene en 1,06 en todos los casos porque es el valor con el que se calibraron las dos constantes.

### Sensibilidad a la clasificación

La dificultad de cada elemento es un juicio del equipo. Para saber dónde pesa más, se desplaza un nivel todos los elementos de un tipo, hacia arriba (los fáciles pasan a nominales y los nominales a difíciles) y hacia abajo, y se mide el efecto sobre el resultado con A = 0,364:

| Tipo desplazado | Un nivel menos: tamaño | Horas | Un nivel más: tamaño | Horas |
| :--- | ---: | ---: | ---: | ---: |
| Requisitos | 201,5 | 83 (-13 %) | 371,0 | 158 (+66 %) |
| Interfaces | 219,7 | 90 (-5 %) | 252,5 | 105 (+10 %) |
| Algoritmos | 220,7 | 91 (-4 %) | 241,2 | 100 (+5 %) |
| Escenarios | 166,0 | 67 (-29 %) | 308,8 | 130 (+37 %) |

El caso base es de 230,0 y 95 horas. Hay dos puntos donde la clasificación pesa de verdad. Primero, los requisitos nominales que pasasen a difíciles: el peso sube de 1,0 a 5,0, y si los 33 nominales lo hicieran el resultado subiría un 66 %. Cada requisito que pasa de nominal a difícil añade 4,0 unidades (1,7 % del tamaño). Segundo, los escenarios: uno que pasa de nominal a difícil añade 15,6 unidades (6,8 %). Por eso conviene revisar con más cuidado los 8 escenarios, las 10 interfaces, los 4 algoritmos y los requisitos que se califican como difíciles.

## Lectura del resultado

El mismo tamaño y los mismos multiplicadores dan 95 horas con A = 0,364 y 10.058 con A = 38,55. La diferencia, de 106 veces, es en su totalidad la de las dos constantes.

La constante de 38,55 se calibró con proyectos aeroespaciales y de defensa, grandes y muy regulados. Para un sistema de este tamaño, ese modelo predice la magnitud propia de ese tipo de organizaciones. La de 0,364 es la que el tema 3 propone para proyectos pequeños de complejidad moderada, y reproduce su ejemplo del climatizador (53,3 horas).

Dado el alcance acotado de este trabajo, usamos 0,364 como estimación de planificación. Creemos que representa mejor el esfuerzo de un proyecto de una asignatura de máster, y lo contrastaremos con las horas reales: la comparación final decidirá cuál de las dos constantes se ajusta mejor.

## Registro del esfuerzo real y calibración

**Registro.** Al cerrar cada tarea se rellenan en su tarjeta del [tablero del proyecto](https://github.com/users/rubenrosasanchez/projects/4) los campos numéricos `Horas ingeniería de sistemas` y `Horas desarrollo`, con el decimal en punto (por ejemplo, `1.5`). Cada tarea usa el campo que le corresponde. Las tareas cerradas antes de crear los campos llevaban la línea `Horas reales (estimadas a posteriori): <n> (ingeniería de sistemas | desarrollo)` en un comentario de su issue; esos comentarios se han retirado, y vale el valor del campo. La vista de tabla del tablero suma cada campo, y esa suma es la que se usa en la calibración.

**Qué cuenta como ingeniería de sistemas.** Los requisitos, la arquitectura y los ADR, la ontología y el grafo de ejemplo, el caso de estudio y sus datos de referencia, las shapes y las consultas, y la verificación y validación (matriz de verificación, métricas y evaluación). El desarrollo (analizadores, mapeo, enlazado, línea de comandos, interfaz, CI y Docker) se registra aparte.

**Calibración local.** Con un solo proyecto, la calibración es orientativa:

**A_local = horas reales de ingeniería de sistemas / (Tamaño^E · ∏ EM)**

Se compara A_local con las dos constantes de partida.

**Resultado a 10 de diciembre.** Con las 41 tareas cerradas, el tablero suma 33,5 h de ingeniería de sistemas y 39,25 h de desarrollo, 72,75 h en total. Solo las primeras entran en la comparación, porque COSYSMO no estima la programación. El denominador es el de la estimación: 230,0^1,06 · 0,819 = 261,05.

A_local = 33,5 / 261,05 = **0,128**

| Constante | Valor | Horas que predice | Horas reales | Real sobre predicho |
| :--- | ---: | ---: | ---: | ---: |
| Planificación | 0,364 | 95 | 33,5 | 35 % |
| Calibrada con proyectos grandes | 38,55 | 10.058 | 33,5 | 0,3 % |
| Local | 0,128 | 33,5 | 33,5 | 100 % |

La constante grande queda descartada: el esfuerzo real es unas 300 veces menor. La de planificación es la que más se acerca, pero también sobrestima: predice unas 2,8 veces las horas reales.

**Por qué el esfuerzo real es un tercio del estimado.** Es la lectura del equipo, no una medición, porque no se ha hecho ningún experimento que aísle cada causa:

- **Asistentes de IA generativa.** Las tareas de ingeniería de sistemas son sobre todo trabajo de redacción y de estructuración: requisitos en EARS, ADR, ontología, shapes, consultas, caso de estudio, guion de la demo e informe de evaluación. Con asistentes de IA, un borrador completo se obtiene en minutos y el trabajo humano se reduce a decidir, revisar y corregir. COSYSMO se calibró con proyectos en los que producir cada artefacto era íntegramente trabajo humano, y ese factor no aparece entre sus multiplicadores. Es la causa que el equipo considera más importante.
- **Alcance de MVP.** Un único caso de estudio, un único dominio y un subconjunto cerrado de SysML v2, frente a los sistemas completos con los que se calibró el modelo.
- **Reutilización.** Bibliotecas como rdflib, pySHACL, Lark y Typer, y el servidor Fuseki, ya hacen buena parte del trabajo. El modelo completo contempla la reutilización y esta estimación no la aplica (véanse las limitaciones).
- **Horas estimadas a posteriori.** Las de las tareas cerradas se anotaron al cerrarlas, no con un cronómetro, y pueden quedarse cortas.

La conclusión es orientativa: con un único proyecto, A_local = 0,128 sirve para contrastar las dos constantes y no para generalizar. Que una constante sea mucho mayor que la otra es lo que ya anticipaba la estimación, y el valor local indica que, para un proyecto de este tamaño hecho con asistentes de IA, ambas se quedan altas.

## Limitaciones

- **Pesos de los elementos de tamaño.** No se han leído en la tesis de Valerdi (2005). Proceden de la calculadora de Madachy, que devuelve el tamaño ponderado de un elemento aislado, y se contrastaron con la tabla IV de los multiplicadores y con A y E del tema 3.
- **Reutilización.** El modelo completo la contempla con cinco categorías. Aquí no se aplica porque la calculadora no la implementa y no se han verificado sus pesos. Es relevante porque el sistema reutiliza bibliotecas.
- **Constante 0,364.** El tema 3 la presenta como calibrada para proyectos pequeños, sin citar la fuente, a partir de un único caso. Además etiqueta el resultado en persona-meses cuando la fórmula devuelve horas; el cálculo del propio ejemplo lo aclara.
- **Clasificación de dificultad.** Es un juicio del equipo. Para limitar el sesgo, los criterios están fijados arriba y los cambios de recuento más discutibles se recogen en la sensibilidad.
- **Una sola calibración local.** Con un único proyecto, A_local sirve para contrastar, no para generalizar.

## Referencias

- Valerdi, R. y Boehm, B. (2010). COSYSMO: A Systems Engineering Cost Model. *Génie logiciel*, 92. Disponible en [MIT DSpace](https://dspace.mit.edu/handle/1721.1/83521).
- Valerdi, R. y Raj, A. (2005). Sea Level Requirements as Systems Engineering Size Metrics. INCOSE. Disponible en [MIT DSpace](https://dspace.mit.edu/handle/1721.1/84160).
- Wang, G., Turnidge, J., Shernoff, A. y Valerdi, R. (2009). Towards a Holistic, Total Engineering Cost Model. INCOSE. Disponible en [MIT DSpace](https://dspace.mit.edu/handle/1721.1/84095).
- Valerdi, R., Rieff, J., Roedler, G., Wheaton, M. y Wang, G. (2007). Lessons Learned From Industrial Validation of COSYSMO. INCOSE. Disponible en [MIT DSpace](https://dspace.mit.edu/handle/1721.1/84448).
- Valerdi, R. (2005). The Constructive Systems Engineering Cost Model (COSYSMO). Tesis doctoral, University of Southern California. Citada de forma indirecta.
- Madachy, R. Calculadora de COSYSMO. Naval Postgraduate School. [softwarecost.org](https://softwarecost.org/tools/COSYSMO/).
- Tema 3, Estimación (diapositivas 16 y 21).
