# Informe de evaluación

Resultados del experimento definido en el [protocolo de evaluación](06-protocolo-evaluacion.md) y decisión sobre la hipótesis (tarea A9 del [plan de trabajo](02-plan-de-trabajo.md)). Las métricas automáticas (M3, M4 y M5) se calcularon con los scripts de A13 sobre la versión 1.0.0. Las de la sesión con personas (M1 y M2) se calculan con la hoja de registro rellena.

## Resumen

| ID | Métrica | Umbral | Resultado | ¿Cumple? |
| :--- | :--- | :--- | :--- | :--- |
| M1 | Reducción del tiempo por pregunta | ≥ 50 % | 75% | Sí |
| M2 | Tasa de error con herramienta frente a manual | igual o menor | 0 de 4 frente a 1 de 4 | Sí |
| M3 | Corrección de Q1 a Q6 en las dos versiones | precisión y exhaustividad ≥ 0,95; Q6 sin error | 1,00 en todas; error 0 en Q6 | Sí |
| M4 | Defectos inyectados detectados por SHACL | 100 % y 0 falsos positivos | 8 de 8 (100 %), 0 falsos positivos | Sí |
| M5 | Precisión de las sugerencias de IA con confianza ≥ 0,70 | ≥ 0,70 | 8 de 13 = 0,62 | No |

**Decisión sobre la hipótesis:** corroborada, porque se cumplen M1 y M2. M3, M4 y M5 no deciden sobre ella.

## Medición automática

Comando, sin Fuseki (carga el caso en memoria):

```bash
uv run python -m dt.evaluation todo
```

### M3. Corrección de las consultas

Q1 a Q5 dan precisión y exhaustividad de 1,00 en las dos versiones del caso (`con-defectos` y `sin-defectos`), con los parámetros del protocolo: REQ-001 en Q1 y Q5, PART-Battery en Q2, PART-FlightCtrl en Q4 y PART-Frame en Q5. Q6 tiene error absoluto 0 en los tres recuentos y en los dos porcentajes. **Cumple.**

### M4. Defectos inyectados

La validación SHACL de la versión con defectos da las 8 violaciones esperadas de `violaciones-shacl-esperadas.csv` (8 de 8, 100 %). Ninguna violación inesperada, ni en esa versión ni en la versión sin defectos, y las cuatro omisiones sin violación no aparecen. **Cumple.**

### M5. Sugerencias de IA

Se mide `data/suggestions.ttl`, generado el 2026-12-08 con el GitHub Copilot SDK y su modelo predeterminado, con `uv run python -m dt.linking.generate --version con-defectos`.

| Dato | Valor |
| :--- | :--- |
| Sugerencias | 13, todas con confianza ≥ 0,70 |
| Precisión con umbral 0,70 | 8 / 13 = **0,62** |
| Precisión sin umbral | 0,62 |
| Exhaustividad | 8 / 9 = 0,89 |

| Relación | Contadas | Aciertos | Enlaces implícitos | Precisión | Exhaustividad |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `satisfiedBy` | 8 | 5 | 6 | 0,62 | 0,83 |
| `validatesRequirement` | 5 | 3 | 3 | 0,60 | 1,00 |

**No cumple.** El umbral de confianza no filtra nada: todas las sugerencias, también las falsas, tienen 0,76 o más, así que la confianza que da el modelo no separa aciertos de errores.

Revisión a mano de los falsos positivos, sin cambiar el cálculo (amenaza «enlaces correctos fuera de la verdad conocida»):

| Sugerencia | Confianza | Valoración |
| :--- | :--- | :--- |
| REQ-006 satisfiedBy PART-FlightCtrl | 0,82 | Discutible. El controlador podría vigilar la carga, pero en el modelo REQ-006 lo satisfacen PART-Battery y PART-Radio (esta última, la omisión que sí sugiere) |
| REQ-007 satisfiedBy PART-GPS | 0,82 | Discutible. El GPS da la posición, pero en el modelo REQ-007 lo satisfacen PART-FlightCtrl y PART-Motors |
| REQ-008 satisfiedBy PART-Motors | 0,76 | Incorrecta. REQ-008 ya lo satisfacen PART-Proximity y PART-FlightCtrl, y la justificación dice que ninguna parte candidata detecta obstáculos |
| TC-03 validatesRequirement REQ-002 | 0,98 | Incorrecta. TC-03 («Peso con la carga máxima») valida REQ-003; comparte `carga.feature` con TC-02, que es el que valida REQ-002 |
| TC-09 validatesRequirement REQ-007 | 0,88 | Incorrecta. TC-09 prueba la precisión de la posición (REQ-009), no el viento |

Falta una sugerencia: REQ-003 satisfiedBy PART-Battery. Aun contando como aciertos los dos casos discutibles, la precisión sería 10 / 13 = 0,77; el resultado oficial sigue siendo 0,62.

**Causa y consecuencia.** El modelo propone enlaces plausibles por el dominio (qué parte podría intervenir) en lugar de los que el modelo del sistema justifica, y su confianza está mal calibrada. No afecta a la integridad del grafo, porque las sugerencias van al grafo `suggestions` y una persona las acepta o rechaza (E7), pero sin revisión no deben usarse. Mejoras posibles: dar al modelo las relaciones `satisfy` existentes como contexto, pedir solo un candidato por requisito y calibrar la confianza con la verdad conocida.

## Sesión de medición (M1 y M2)

Se rellenó una copia de `data/referencia/hoja-registro.csv`, guardada como `data/referencia/sesion-medicion.csv`, siguiendo el protocolo. M1 y M2 se calculan con:

```bash
uv run python -m dt.evaluation sesion data/referencia/sesion-medicion.csv
```

### Participantes

| Persona | Perfil (sin datos personales) |
| :--- | :--- |
| P1 | Estudiante de ingeniería informática, sin experiencia previa en ReqIF, SysML v2 ni Gherkin |
| P2 | Estudiante de ingeniería informática, sin experiencia previa en ReqIF, SysML v2 ni Gherkin |

### Resultados por respuesta

| Persona | Pregunta | Condición | Tiempo (s) | Acierto |
| :--- | :--- | :--- | :--- | :--- |
| P1 | PG1 | herramienta | 45 | Sí |
| P1 | PG2 | herramienta | 70 | Sí |
| P1 | PG3 | manual | 300 | No |
| P1 | PG4 | manual | 360 | Sí |
| P2 | PG1 | manual | 135 | Sí |
| P2 | PG2 | manual | 270 | Sí |
| P2 | PG3 | herramienta | 90 | Sí |
| P2 | PG4 | herramienta | 70 | Sí |

### M1 y M2

| Condición | Mediana (s) | Errores de 4 | Respuestas en el tope |
| :--- | :--- | :--- | :--- |
| Herramienta | 70 | 0 | 0 |
| Manual | 285 | 1 | 0 |

Reducción de la mediana: 75 %. El error a mano es P1 en PG3, al contar TC-04 como prueba por su título aunque no lleva etiqueta.

## Limitaciones

- Con dos personas y cuatro respuestas por condición el resultado orienta, pero no permite conclusiones estadísticas.
- Las preguntas de trazabilidad aproximan los errores y retrasos del desarrollo de los que habla la hipótesis: la medida es indirecta.
- El equipo preparó el caso, los defectos y la verdad conocida. M4 verifica las reglas SHACL, pero no es evidencia sobre la hipótesis.
- M5 mide una sola ejecución de un LLM, que no es determinista.

## Historial de versiones

| Versión | Fecha | Cambios |
| :--- | :--- | :--- |
| 1.0 | 2026-12-09 | Resultados de M1, M2, M3, M4 y M5 |
