# Protocolo de evaluación

Este documento define cómo se contrasta la hipótesis del proyecto: qué se pregunta, qué se mide, con qué umbrales, cómo se hace la sesión de medición y qué amenazas tiene la validez de los resultados. Es la tarea A8 del [plan de trabajo](02-plan-de-trabajo.md) y concreta el apartado «Validación de la propuesta» del [planteamiento](00-planteamiento.md), del que no cambia ni las métricas ni los umbrales de las dos primeras. Lo ejecuta A9, que también redacta el informe de evaluación. Los scripts de cálculo (RF-43) y la hoja de registro son de A13.

**Cuándo queda fijado.** Las preguntas, las respuestas esperadas y los umbrales se fijan el 6 de diciembre de 2026, antes de medir. Cualquier cambio posterior se anota en el historial de versiones de este documento, con su motivo, y no puede hacerse después de ver los resultados.

## Preguntas de evaluación

La hipótesis operativa del planteamiento dice que con mejor visibilidad de las relaciones entre componentes habrá menos errores y retrasos que revisando a mano los ficheros. Se desglosa en cinco preguntas. Las dos primeras contrastan la hipótesis, comparando la herramienta con la revisión manual. Las otras tres verifican que los componentes del sistema funcionan.

| ID | Pregunta | Qué la responde |
| :--- | :--- | :--- |
| PE1 | ¿Se responde una pregunta de trazabilidad más deprisa con la herramienta que revisando los ficheros a mano? | M1 |
| PE2 | ¿Se comete igual o menos error con la herramienta que a mano? | M2 |
| PE3 | ¿Las consultas Q1 a Q6 devuelven lo esperado sobre el caso de estudio? | M3 |
| PE4 | ¿SHACL detecta todos los defectos inyectados, sin falsos positivos? | M4 |
| PE5 | ¿Son correctas las sugerencias de IA con confianza suficiente? | M5 |

## Datos de referencia

Todo se mide sobre el caso de estudio del dron de reparto, descrito en [data/README.md](https://github.com/rubenrosasanchez/knowledge-digital-thread/blob/develop/data/README.md).

| Dato | Para qué sirve |
| :--- | :--- |
| `data/con-defectos/` | Versión que se ingiere en la sesión de medición y en M3, M4 y M5. Tiene 5 defectos inyectados y 4 omisiones sin violación |
| `data/sin-defectos/` | Misma versión con todos los enlaces explícitos. Mide los falsos positivos de SHACL (M4) y la corrección de las consultas sobre un grafo completo (M3) |
| `data/ground-truth.csv` | Los 29 enlaces correctos, con los 20 explícitos y los 9 implícitos de la versión con defectos: 6 `satisfiedBy` y 3 `validatesRequirement` |
| `data/referencia/consultas-esperadas.json` | Respuesta esperada a Q1 a Q6 en cada versión, calculada a mano y no con la herramienta |
| `data/referencia/violaciones-shacl-esperadas.csv` | Las 8 violaciones que debe dar la versión con defectos |
| `data/suggestions.ttl` | Ejecución guardada de las sugerencias de IA, que genera E3. Es lo que se mide en M5 |

## Métricas y umbrales

Los umbrales de M1 a M5 son los del planteamiento. Esta tabla fija lo que el planteamiento deja abierto: la unidad sobre la que se aplica cada umbral y los criterios de acierto.

| ID | Métrica | Cómo se calcula | Umbral | Quién la calcula |
| :--- | :--- | :--- | :--- | :--- |
| M1 | Tiempo por pregunta | Mediana de los tiempos de las 4 respuestas de cada condición (2 personas × 2 preguntas). Reducción = (mediana manual − mediana con herramienta) / mediana manual | Reducción de al menos el 50 % | Sesión de medición y hoja de registro |
| M2 | Tasa de error | Respuestas incorrectas entre 4, por condición. Una respuesta es correcta solo si su conjunto de identificadores coincide exactamente con el esperado | Tasa con herramienta igual o menor que a mano | Sesión de medición y hoja de registro |
| M3 | Corrección de las consultas | Para cada consulta de Q1 a Q5 y cada versión del caso: precisión = aciertos / devueltos y exhaustividad = aciertos / esperados. Si lo esperado y lo devuelto están vacíos, ambas valen 1. Para Q6, error absoluto de cada recuento y de cada porcentaje | Precisión y exhaustividad de al menos 0,95 en cada consulta. En Q6, error 0 en los recuentos y como mucho 0,1 puntos en los porcentajes | Tests funcionales (B9) y script de evaluación (A13) |
| M4 | Defectos inyectados detectados | Se comparan las violaciones del informe SHACL con las esperadas, identificadas por la pareja (shape, nodo). Detectados = esperadas que aparecen / 8. Falsos positivos = violaciones que no estaban esperadas, incluidas las de la versión sin defectos | El 100 % detectados y 0 falsos positivos | Tests de validación (C4, B9) y script de evaluación (A13) |
| M5 | Precisión de las sugerencias de IA | Sobre `data/suggestions.ttl`, se cuentan las sugerencias con confianza igual o superior a **0,70**. Precisión = las que coinciden con un enlace implícito de `ground-truth.csv` / las contadas. Una terna que no está en la referencia es un falso positivo. La exhaustividad (aciertos / 9) se informa, sin umbral | Precisión de al menos 0,70. Si ninguna sugerencia llega a 0,70, la métrica no se cumple | Script de evaluación (A13), con el umbral de confianza como parámetro |

Además de los umbrales, el informe presenta en M5 el número de sugerencias, la precisión y la exhaustividad por tipo de relación y, como referencia, la precisión sin umbral de confianza. Estos datos no cambian la decisión.

## Sesión de medición (M1 y M2)

### Participantes y roles

- **Dos personas ajenas al equipo** (P1 y P2), con formación técnica básica, es decir, capaces de leer requisitos y escenarios de pruebas. No han participado en el diseño de las consultas ni de la interfaz.
- **Una persona facilita la sesión** y no responde. Lee cada pregunta tal como está escrita, cronometra, no da pistas y compara la respuesta con la esperada del fichero de referencia, sin interpretarla.
- No se recoge ningún dato personal. En la hoja de registro las personas aparecen como P1 y P2. Antes de empezar se les explica para qué se usan los tiempos y las respuestas.

### Preguntas

Son 4 preguntas, basadas en Q1, Q3, Q4 y Q5 y calculadas sobre la **versión con defectos**. Q2 es muy parecida a Q4 y Q6 es una operación aritmética que ya cubre M3, así que no se preguntan a las personas. Las respuestas esperadas son las de `data/referencia/consultas-esperadas.json`.

| ID | Mitad | Consulta | Enunciado | Respuesta esperada | Esfuerzo manual |
| :--- | :--- | :--- | :--- | :--- | :--- |
| PG1 | A | Q1 | ¿Qué partes satisfacen el requisito REQ-001 y qué pruebas lo validan? | PART-Battery y PART-Motors; TC-01 | Un salto |
| PG2 | A | Q5 | Si cambia la parte PART-Frame, ¿qué requisitos, partes y pruebas quedan afectados? | PART-Payload, REQ-002, REQ-003, TC-02 y TC-03 | Varios saltos |
| PG3 | B | Q3 | ¿Qué requisitos no tienen ninguna prueba que los valide? | REQ-004, REQ-008 y REQ-010 | Barrido de todos los requisitos |
| PG4 | B | Q4 | ¿Qué pruebas verifican la parte PART-FlightCtrl, a través de los requisitos que satisface? | TC-05 y TC-07 | Varios saltos |

Las dos mitades tienen dificultad parecida: cada una mezcla una pregunta de un salto o de barrido con una de varios saltos. Antes de las cuatro hay una pregunta de práctica, que no se mide: la Q2 para la parte PART-Battery (REQ-001 y REQ-006).

### Reparto y orden

Cada persona responde una mitad con la herramienta y la otra a mano. El reparto cruza personas, mitades y orden de las condiciones, para que cada condición aparezca primero una vez y cada mitad se responda en las dos condiciones.

| Persona | Primera mitad | Segunda mitad |
| :--- | :--- | :--- |
| P1 | A con la herramienta | B a mano |
| P2 | A a mano | B con la herramienta |

### Condiciones

- **Con herramienta:** el grafo de la versión con defectos ya está cargado y validado, y la herramienta arrancada. La persona usa la línea de comandos o la interfaz, como prefiera. El tiempo no incluye cargar los datos.
- **A mano:** la persona dispone de los ficheros de `data/con-defectos/` abiertos en un editor de texto con búsqueda. No usa la herramienta ni scripts.
- **Preparación:** antes de cada condición hay unos 5 minutos de explicación y la pregunta de práctica, para que ninguna condición parta con ventaja por no conocer el entorno.

### Reglas de medición

- El tiempo empieza cuando el facilitador termina de leer la pregunta y acaba cuando la persona da su respuesta.
- El tope es de 10 minutos por pregunta. Si se supera, la pregunta cuenta como error con 600 segundos.
- Se anota la respuesta completa, no solo si es correcta.
- Si un fallo ajeno a la persona interrumpe la pregunta (la herramienta no arranca, por ejemplo), se repite la pregunta y se anota la incidencia.

### Hoja de registro

Una fila por pregunta respondida. La hoja la escribe A13 y tiene estas columnas:

| Columna | Contenido |
| :--- | :--- |
| `persona` | P1 o P2 |
| `pregunta` | PG1 a PG4 |
| `condicion` | `herramienta` o `manual` |
| `tiempo_s` | Segundos, con tope de 600 |
| `acierto` | `si` o `no` |
| `respuesta` | Lo que respondió la persona |
| `observaciones` | Incidencias, si las hay |

### Material de la sesión

La sesión de cada persona dura entre 30 y 45 minutos. Este material basta para hacerla sin más preparación.

**Antes de la sesión** (la persona que facilita, una sola vez):

1. Ingerir y validar `data/con-defectos/`, dejar la herramienta arrancada y comprobar que Q1, Q3, Q4 y Q5 devuelven lo esperado para las cuatro preguntas y la de práctica. Si no coinciden, la sesión se aplaza hasta corregirlo.
2. Preparar una carpeta para la condición manual con **solo** los ficheros de `data/con-defectos/` (`requisitos.reqif`, `modelo.sysml` y `pruebas/`). No debe contener `ground-truth.csv`, `referencia/`, `sin-defectos/` ni el repositorio.
3. Tener impresa o abierta la hoja de respuestas esperadas (la tabla de preguntas de este documento) y la hoja de registro vacía.
4. Tener a mano un cronómetro.

**Guion de la sesión** (por persona):

| Minutos | Qué se hace |
| :--- | :--- |
| 0-5 | Bienvenida. Se explica para qué sirven los tiempos y las respuestas y que se evalúa la herramienta, no a la persona. Se explica el caso del dron y cómo se escriben los artefactos (la sección «Cómo se escriben los artefactos» de `data/README.md`) |
| 5-10 | Preparación de la primera condición: demostración de la herramienta o del manejo de los ficheros, según toque, y pregunta de práctica |
| 10-20 | Dos preguntas de la primera mitad, con el cronómetro |
| 20-25 | Preparación de la segunda condición y pregunta de práctica |
| 25-35 | Dos preguntas de la segunda mitad, con el cronómetro |
| 35-40 | Se anota el perfil de la persona (sin datos personales) y sus comentarios |

**Lo que se dice a la persona**, tal cual:

> Te voy a hacer cuatro preguntas sobre la trazabilidad de un proyecto de dron: qué partes satisfacen cada requisito y qué pruebas lo validan. Dos las responderás con una herramienta y dos buscando en los ficheros. Cuando tengas la respuesta, dila en voz alta. Para cada pregunta tienes como máximo 10 minutos, y no pasa nada si no llegas. No puedo darte pistas ni decirte si vas bien. Lo que se evalúa es la herramienta y el método, no tú.

**Pregunta de práctica**, sin medir: ¿qué requisitos satisface la parte PART-Battery? La respuesta esperada es REQ-001 y REQ-006. Se corrige en voz alta, para que la persona vea cómo se responde.

**Hoja de registro**, un ejemplo con las dos primeras filas de P1:

```csv
persona,pregunta,condicion,tiempo_s,acierto,respuesta,observaciones
P1,PG1,herramienta,,,,
P1,PG2,herramienta,,,,
```

El perfil de cada persona se anota aparte, en una línea: estudios, experiencia con requisitos o modelado y si ha usado antes ReqIF, SysML o Gherkin.

### Análisis

1. Calcular M1 y M2 con las 4 respuestas de cada condición.
2. Presentar también los valores de cada persona y de cada pregunta, no solo la mediana global.
3. Decir cuántas respuestas llegaron al tope de tiempo, porque limitan la reducción real de M1.

## Medición automática (M3, M4 y M5)

M3, M4 y M5 no necesitan personas. Se calculan en las pruebas del repositorio y con los scripts de evaluación (RF-43), sobre los datos de referencia, y deben dar el mismo valor que el cálculo a mano sobre un conjunto reducido.

- **M3** compara la salida de cada consulta con `consultas-esperadas.json`, en las dos versiones del caso.
- **M4** ejecuta la validación SHACL sobre las dos versiones y compara con `violaciones-shacl-esperadas.csv`. Las cuatro omisiones sin violación no cuentan como defectos y no deben aparecer.
- **M5** mide la ejecución guardada de las sugerencias. Junto a `data/suggestions.ttl` se documenta la fecha, el modelo y el comando con que se generó. Si hay credenciales y tiempo, pueden hacerse más ejecuciones para informar de la variabilidad, pero no cuentan para el umbral.

## Decisión sobre la hipótesis

- **Corroborada** si se cumplen M1 y M2.
- **No corroborada** si falla alguna de las dos. El informe lo dice y presenta los valores, sin ajustar umbrales ni preguntas.
- M3, M4 y M5 no deciden sobre la hipótesis. Si alguna falla, se informa como un defecto de la herramienta, con su causa.

En cualquier caso el resultado orienta, pero no permite una conclusión estadística: con dos personas y cuatro respuestas por condición, la muestra es muy pequeña.

## Amenazas a la validez

| Amenaza | Efecto | Qué se hace |
| :--- | :--- | :--- |
| Muestra de 2 personas | No hay conclusiones estadísticas | Presentar los valores individuales y no hablar de significación |
| El equipo prepara los datos, la verdad conocida y los defectos | Puede favorecer a la herramienta | Calcular a mano las respuestas esperadas y no con la herramienta. M4 verifica las reglas SHACL, pero no es evidencia sobre la hipótesis |
| Efecto de aprendizaje y de orden | Quien conoce el sistema por una condición responde mejor en la otra | Dos mitades de preguntas distintas y orden cruzado entre personas |
| Las preguntas aproximan los errores y retrasos del desarrollo | La hipótesis habla de desarrollo, no de preguntas de trazabilidad | Decirlo en el informe: la medida es indirecta |
| Perfil de las personas | Un conocimiento previo de ReqIF, SysML o Gherkin acorta el tiempo a mano | Anotar su perfil, sin datos personales, y la explicación previa común a las dos condiciones |
| El facilitador conoce las respuestas | Puede dar pistas sin querer | Leer la pregunta tal cual, no comentar y comparar con el fichero de referencia |
| Tope de 10 minutos | Limita la reducción de M1 si a mano nadie termina | Contar cuántas respuestas llegan al tope |
| Verdad conocida hecha a mano | Un error en ella afectaría a todas las métricas | Anotar cualquier discrepancia que aparezca durante la evaluación |
| La salida de un LLM no es determinista | Otra ejecución daría otras sugerencias | Medir la ejecución guardada y documentar cómo se generó |
| Los enlaces correctos fuera de la verdad conocida cuentan como falsos positivos en M5 | La precisión puede subestimarse | Revisar a mano los falsos positivos y comentarlos en el informe, sin cambiar el cálculo |

## Orden de ejecución

| Paso | Tarea | Qué se hace |
| :--- | :--- | :--- |
| 1 | A8 | Fijar este protocolo |
| 2 | A13 | Escribir los scripts de evaluación y la hoja de registro |
| 3 | E3, E4, E6, E7 y B9 | Dejar la herramienta y las pruebas funcionales listas |
| 4 | A9 | Ensayar la sesión, ejecutarla y calcular las métricas |
| 5 | A9 | Redactar el informe de evaluación con los resultados y la decisión sobre la hipótesis |

## Historial de versiones

| Versión | Fecha | Cambios |
| :--- | :--- | :--- |
| 1.0 | 2026-12-06 | Primera versión: preguntas de evaluación, métricas con su cálculo, sesión de medición, decisión sobre la hipótesis y amenazas a la validez |
