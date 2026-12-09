# Línea base y registro de riesgos

Este documento fija la línea base del proyecto (alcance, plazo y esfuerzo) y recoge el registro de riesgos con su mitigación. Es la tarea A3 del [plan de trabajo](02-plan-de-trabajo.md) y sigue el planteamiento del tema 2 (el triángulo de hierro: alcance, plazo y recursos se equilibran entre sí) y la definición de riesgo del tema 4 (un evento con una probabilidad de ocurrencia y una criticidad en su consecuencia).

**Inicio y entrega.** El proyecto arranca el **5 de noviembre de 2026**, cuando se descarga el enunciado, y se entrega y defiende el **10 de diciembre de 2026 a las 17:00**. Entre el 5 y el 25 de noviembre el equipo preparó el proyecto: estudió el enunciado y el temario para identificar los estándares que había que utilizar y cómo aplicarlos, eligió las tecnologías, definió la arquitectura y, con ella, el sistema completo, y buscó información sobre el estado del arte (recogido en la tarea A10). La ejecución de las tareas no pudo empezar en serio antes del 26 de noviembre por problemas de calendario personales de los miembros del equipo, que además tenían los trabajos del resto de asignaturas del cuatrimestre. Por eso la ejecución se concentra en las dos últimas de las cinco semanas disponibles, y los dos sprints se planifican sobre ese plazo reducido.

**Cuándo se formaliza.** La línea base se formaliza el **6 de diciembre**, con el proyecto en marcha. A3 no dependía de ninguna tarea y el plan de trabajo (versión 1.3) preveía hacerla en paralelo a los requisitos, así que se redactó después de empezar. Se construye sobre lo ya fijado: el plan, la [arquitectura](01-arquitectura.md), los [requisitos](03-requisitos.md) y la [estimación COSYSMO](04-estimacion-cosysmo.md). El avance a esa fecha va aparte, en el apartado de seguimiento.

## Resumen

| Dimensión | Línea base |
| :--- | :--- |
| Alcance | MVP descrito en la arquitectura: seis objetivos específicos (OE1 a OE6), 41 tareas y los 54 requisitos de [03-requisitos.md](03-requisitos.md). Los extras de la sección 10 de la arquitectura quedan fuera |
| Plazo | Del 5 de noviembre al 10 de diciembre de 2026 a las 17:00. Estudio y diseño hasta el 25 de noviembre y ejecución del 26 de noviembre al 10 de diciembre, en dos sprints |
| Esfuerzo | 63,5 h en total: 28,5 h de ingeniería de sistemas y 35 h de desarrollo. Al cierre, 72,75 h reales (véase el [cierre del proyecto](#cierre-del-proyecto)) |
| Riesgo principal | La capacidad restante apenas cubre el trabajo pendiente (riesgo R1) |

## Alcance

### Qué entra

El alcance es el del MVP de la arquitectura: una herramienta en Python que ingiere requisitos (ReqIF), un modelo lógico (SysML v2) y pruebas (Gherkin), los mapea a RDF según una ontología propia que reutiliza OSLC y Dublin Core, los guarda en Fuseki, resuelve los enlaces explícitos, propone enlaces implícitos con una única funcionalidad de IA, valida la trazabilidad con SHACL, la consulta con SPARQL y la muestra en una interfaz Streamlit. Se acompaña de un caso de estudio con defectos inyectados y de un experimento de evaluación.

Cada objetivo específico agrupa sus tareas en el tablero:

| Objetivo | Resultado | Tareas |
| :--- | :--- | :--- |
| OE1 | Estado de la cuestión y ADR | 7: A1, A2, A6, A7, A10, A11, A12 |
| OE2 | Ontología, grafo de ejemplo y modelo de dominio | 3: A4, C1, D1 |
| OE3 | Parsers de ReqIF, SysML v2 y Gherkin, y mapeo a RDF | 4: D2, D3, D4, D5 |
| OE4 | Almacén, enlazado, validación, consultas y CLI | 16: B1, B2, B3, B4, B6, B7, B8, B9, C4, C5, D6, D7, E1, E2, E3, E4 |
| OE5 | Interfaz con explorador, cobertura e impacto | 3: E5, E6, E7 |
| OE6 | Caso de estudio y evaluación | 8: A3, A5, A8, A9, A13, B5, C2, C3 |

### Qué no entra

Quedan fuera los extras descartados en la sección 10 de la arquitectura: chat en lenguaje natural a SPARQL, resultados de ejecución como evidencia de verificación, usar la herramienta sobre el propio proyecto, SonarCloud, explicación del impacto con IA, API REST u OSLC, versionado del grafo y filtrado con embeddings. Tampoco se implementa más de una funcionalidad de IA.

### Control de cambios

Un cambio de alcance se propone en una issue y, si se acepta, se refleja en este documento. Los extras de la sección 10 solo se abordan con el MVP terminado.

Si en la congelación (ver el plazo) no está todo, el orden de recorte es el siguiente, porque ninguno de los tres sostiene la hipótesis del proyecto:

1. B7, la publicación de la documentación y de las imágenes.
2. E7, aceptar o rechazar sugerencias desde la interfaz. Se conservaría la aceptación por línea de comandos.
3. E6, la pantalla de impacto.

## Plazo

La arquitectura (apartados 1 y 2.3) habla del 9 de diciembre como fecha de entrega. La fecha vigente es la de esta línea base: el 10 de diciembre a las 17:00, que coincide con el final del sprint 2.

| Hito | Fecha | Criterio |
| :--- | :--- | :--- |
| Inicio del proyecto | 5 nov | Se descarga el enunciado |
| Estudio y diseño | 5 a 25 nov | Enunciado y temario estudiados, estándares y tecnologías elegidos, arquitectura definida y búsqueda del estado del arte |
| Inicio de la ejecución | 26 nov | Sprint 1 abierto |
| Fin del sprint 1 | 4 dic | Requisitos del proyecto, estimación COSYSMO y cimientos del entorno hechos. Las tareas sin terminar siguen en el sprint 1 |
| Línea base | 6 dic | Este documento |
| Parsers y mapeo | 8 dic | D2, D3, D4 y D5 fusionados |
| Núcleo integrado | 9 dic | D6, D7 y E3 fusionados y tests funcionales en el CI (B9) |
| Congelación | 10 dic, 12:00 | Interfaz, `make all` y guion de la demo cerrados. Solo se corrigen errores |
| Entrega y defensa | 10 dic, 17:00 | Repositorio, documentación y demo |

**Camino crítico.** La cadena más larga de tareas dependientes es D3, D6, E3, E4 y A9: unas 10,5 h de trabajo secuencial sin contar esperas de revisión. Cualquier espera en esa cadena retrasa la entrega, así que D3 y D6 son las tareas con más prioridad. D6 necesita D3, D4 y D5, y E3 necesita además E1, E2 y D6.

## Esfuerzo

La línea base de esfuerzo es de **63,5 h**: 28,5 h de ingeniería de sistemas y 35 h de desarrollo. Se compone de las horas registradas en las tareas cerradas y de la estimación de las que quedan, y el criterio para cada tipo es el de la [estimación COSYSMO](04-estimacion-cosysmo.md). Las horas de las tareas cerradas son estimaciones hechas al cerrarlas y se anotan como estimadas a posteriori. El 7 de diciembre se revisaron a la baja tres de ellas (A4, de 6 h a 3 h; A5, de 5 h a 3 h; y A10, de 10 h a 4 h), por lo que la línea base pasó de 74,5 h a 63,5 h.

La estimación COSYSMO da 95 h de ingeniería de sistemas. Las 28,5 h de la línea base son el 30 % de esa cifra. La comparación final y la calibración local se hacen, como se indica en la estimación, con las horas reales de ingeniería de sistemas al cerrar el proyecto.

## Seguimiento a 6 de diciembre

### Avance

Hay 19 de las 41 tareas cerradas, con **29,25 h** registradas: 17 h de ingeniería de sistemas y 12,25 h de desarrollo.

| Objetivo | Tareas hechas | Pendientes |
| :--- | :---: | :--- |
| OE1 | 5 de 7 | A1, A7 |
| OE2 | 3 de 3 | |
| OE3 | 0 de 4 | D2, D3, D4, D5 |
| OE4 | 7 de 16 | B6, B7, B9, D6, D7, E1, E2, E3, E4 |
| OE5 | 0 de 3 | E5, E6, E7 |
| OE6 | 4 de 8 | A3, A8, A9, A13 |

### Trabajo pendiente

Las 22 tareas abiertas se estiman a partir de las horas de tareas parecidas ya cerradas: una tarea de código con pruebas suele llevar entre 0,5 y 2 h.

| Tarea | Horas | Tipo |
| :--- | ---: | :--- |
| A1 Configurar GitHub (falta la protección de `main`) | 0,5 | ingeniería de sistemas |
| A3 Línea base y riesgos | 2 | ingeniería de sistemas |
| A7 ADR-001, 002, 004 y 005 | 3 | ingeniería de sistemas |
| A8 Diseño del experimento de evaluación | 1,5 | ingeniería de sistemas |
| A9 Guion de la demo y ejecución del experimento | 3 | ingeniería de sistemas |
| A13 Scripts de evaluación | 1,5 | ingeniería de sistemas |
| B6 `make all` | 0,5 | desarrollo |
| B7 Publicación de la documentación y de las imágenes | 1 | desarrollo |
| B9 Tests funcionales en el CI | 1,5 | desarrollo |
| D2 Parser de ReqIF | 1,5 | desarrollo |
| D3 Gramática Lark de SysML v2 | 2,5 | desarrollo |
| D4 Parser de Gherkin | 1 | desarrollo |
| D5 Mapeo a RDF | 1,5 | desarrollo |
| D6 Resolución de enlaces explícitos | 1,5 | desarrollo |
| D7 CLI con Typer | 1,5 | desarrollo |
| E1 Prueba de concepto del Copilot SDK (queda la revisión) | 0,25 | desarrollo |
| E2 Interfaz `LinkSuggester` y doble de pruebas | 1 | desarrollo |
| E3 Sugerencias con el Copilot SDK | 2,5 | desarrollo |
| E4 Comando `dt suggest` | 1 | desarrollo |
| E5 Explorador del grafo | 2 | desarrollo |
| E6 Pantallas de cobertura e impacto | 2 | desarrollo |
| E7 Aceptar o rechazar sugerencias | 1,5 | desarrollo |
| **Total** | **34,25** | 11,5 de ingeniería de sistemas y 22,75 de desarrollo |

A esas 34,25 h se suma una reserva del 25 % para revisiones, integración y correcciones, lo que da **unas 43 h**.

### Capacidad

Cada persona trabaja unas 40 h semanales y tiene unas 10 h de clase. De las 168 h de la semana, el trabajo y las clases ocupan 50 y el sueño unas 56. Quedan unas 62 h para comer, desplazarse, las demás asignaturas y el ocio, y se supone que unas **10 h semanales** por persona van a este proyecto.

La ventana restante va del 6 de diciembre al 10 a las 17:00, unos 4,7 días, o sea 0,67 semanas. En la última semana se trabaja más de lo habitual, y eso se recoge con tres escenarios:

| Escenario | Ritmo respecto al habitual | Horas por persona en la ventana | Equipo de 5 personas |
| :--- | :---: | ---: | ---: |
| Prudente | 1,0 | 7 | 35 |
| Base | 1,5 | 10 | 50 |
| Optimista | 2,0 | 13 | 65 |

Si solo tres personas trabajan en las tareas pendientes, el escenario base baja a 30 h.

### Comparación con el trabajo pendiente

| Escenario | Capacidad | Necesidad | Margen |
| :--- | ---: | ---: | ---: |
| Prudente | 35 h | 43 h | 8 h por debajo |
| Base | 50 h | 43 h | 7 h por encima |
| Optimista | 65 h | 43 h | 22 h por encima |
| Base con tres personas | 30 h | 43 h | 13 h por debajo |

Solo el escenario base con todo el equipo y el optimista cubren el trabajo pendiente, y el margen del base es del 14 %. Por eso el riesgo de plazo es el de mayor exposición.

## Registro de riesgos

### Escala

La exposición de cada riesgo es el producto de su probabilidad y su impacto.

| Valor | Probabilidad | Impacto |
| :---: | :--- | :--- |
| 1 | Baja: menos del 20 % | Bajo: no afecta a la entrega |
| 2 | Media: entre el 20 % y el 50 % | Medio: retrasa un entregable secundario o añade un retraso recuperable |
| 3 | Alta: más del 50 % | Alto: compromete un objetivo específico o la entrega |

Exposición de 1 a 2: baja. De 3 a 4: media. De 6 a 9: alta.

### Riesgos

| ID | Riesgo | Prob. | Impacto | Exposición | Mitigación | Estado |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| R1 | La capacidad restante no cubre el trabajo pendiente: 43 h necesarias frente a unas 50 h en el escenario base, con la ejecución concentrada en dos de las cinco semanas | 3 | 3 | 9 | Ordenar el trabajo por el camino crítico (D3, D6, E3, E4 y A9). Congelar el alcance. Aplicar el orden de recorte (B7, E7, E6) si en la congelación no está todo. Revisar la necesidad cada día | Cerrado |
| R2 | Las revisiones se acumulan y los PR esperan: hay un PR con cambios solicitados sin respuesta desde el 4 de diciembre | 3 | 2 | 6 | Cuatro revisores asignados por PR y basta una aprobación. Revisar a diario. Los PR pequeños se aprueban el mismo día, y las correcciones menores las hace quien revisa | Cerrado |
| R3 | El Copilot SDK falla, cambia de API o no todo el equipo tiene acceso | 2 | 3 | 6 | Interfaz `LinkSuggester` que aísla el proveedor, sugerencias precalculadas con el mismo formato como alternativa y comprobación del acceso con la cuenta de estudiante. La prueba de concepto (E1) está en revisión | Cerrado |
| R4 | Parte del equipo contribuye poco a las tareas pendientes | 2 | 3 | 6 | Asignar hoy las tareas listas. Revisar el reparto en cada cierre de día. Planificar con tres personas activas como escenario de referencia | Cerrado |
| R5 | Los módulos funcionan por separado y fallan al integrarse (parsers, mapeo, almacén, CLI e interfaz) | 2 | 3 | 6 | El grafo de ejemplo y el caso de estudio ya están en `develop`. Integrar a diario en `develop` y tests funcionales contra Fuseki en el CI (B9) | Cerrado |
| R6 | La demostración falla en directo (credenciales de la IA, Fuseki o Streamlit) | 2 | 3 | 6 | Guion de la demo (A9) y ensayo antes de la congelación. Sugerencias precalculadas como alternativa. Capturas de respaldo | En mitigación |
| R7 | La gramática de SysML v2 (D3) crece más de lo previsto, y el subconjunto del caso de estudio no se ha probado con un analizador real | 2 | 2 | 4 | Subconjunto cerrado y documentado en un ADR. El caso de estudio está escrito con ese subconjunto y D3 lo toma como referencia | Cerrado |
| R8 | La respuesta del modelo de lenguaje no es determinista o viene mal formada | 2 | 2 | 4 | JSON validado con esquema y pruebas con respuestas grabadas. Las sugerencias no entran en el grafo principal sin aprobación | Cerrado |
| R9 | Docker o Fuseki dan problemas en alguna máquina o en el CI | 2 | 2 | 4 | Versiones fijadas en Compose. Las pruebas funcionales se saltan si Fuseki no responde. Tests funcionales en el CI en B9 | Cerrado |
| R10 | La estimación COSYSMO queda lejos del esfuerzo real: la ingeniería de sistemas de la línea base es el 30 % de las 95 h estimadas | 3 | 1 | 3 | La planificación usa las estimaciones por tarea, no la de COSYSMO. La diferencia se explica en la estimación y se calibra con las horas reales | Cerrado |
| R11 | Cambios sin revisar llegan a `main`, que todavía no está protegida (A1) | 1 | 2 | 2 | El trabajo pasa siempre por `develop` y por PR. `main` y `develop` están protegidas y exigen un PR revisado (A1) | Cerrado |
| R12 | Las limitaciones visuales de Streamlit empeoran la demostración | 2 | 1 | 2 | Componente `st-cytoscape` para el grafo. Priorizar la claridad de la demo sobre el diseño | Cerrado |

Este registro actualiza y amplía la sección 8 de la arquitectura.

### Seguimiento de los riesgos

El registro se revisa al cerrar cada sprint y, hasta la entrega, cada día. En cada revisión se reevalúan probabilidad e impacto, se actualiza el estado y se añaden los riesgos nuevos. Un riesgo que se materializa se cierra con una nota de qué ocurrió y qué se hizo.

## Cierre del proyecto

A 9 de diciembre, a falta de la defensa, las 41 tareas del tablero están cerradas y la versión 1.0.0 está publicada.

### Esfuerzo real

| Tipo | Línea base | Real | Diferencia |
| :--- | ---: | ---: | ---: |
| Ingeniería de sistemas | 28,5 h | 33,5 h | +5 h |
| Desarrollo | 35 h | 39,25 h | +4,25 h |
| **Total** | **63,5 h** | **72,75 h** | **+9,25 h (+15 %)** |

El esfuerzo real supera la línea base en un 15 %, por debajo de la reserva del 25 % que se añadió al trabajo pendiente. La línea base se compuso en parte de estimaciones, y las horas reales, como las de las tareas cerradas desde el principio, se anotaron a posteriori. Respecto a COSYSMO, la ingeniería de sistemas real es el 35 % de las 95 h estimadas. La calibración local y su interpretación, incluido el papel de los asistentes de IA, están en la [estimación COSYSMO](04-estimacion-cosysmo.md#registro-del-esfuerzo-real-y-calibración).

### Desenlace de los riesgos

- **R1, R2, R4 y R5.** No se materializaron: las 41 tareas están cerradas, los PR se han revisado y fusionado, y los tests funcionales contra Fuseki corren en el CI.
- **R3 y R8.** El Copilot SDK funcionó: las sugerencias de la evaluación se generaron en vivo y, sin credenciales, se cargan las precalculadas con el mismo formato.
- **R6.** Sigue en mitigación hasta la defensa. Para no depender de la red ni de las credenciales, la demostración se presenta con vídeos grabados del sistema real.
- **R10.** Se materializó: la ingeniería de sistemas real fue el 35 % de lo estimado con COSYSMO. No afectó al plazo, porque la planificación usó estimaciones por tarea.
- **R7, R9, R11 y R12.** Cerrados: la gramática de SysML v2 cubre el subconjunto del caso de estudio, Docker y Fuseki funcionan en el CI, las ramas `main` y `develop` están protegidas, y Streamlit con `st-cytoscape` basta para la demostración.
