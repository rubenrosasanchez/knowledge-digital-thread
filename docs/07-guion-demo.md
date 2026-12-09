# Guion de la demo

Guion de la demostración del digital thread sobre el caso de estudio del dron de reparto (tarea A9 del [plan de trabajo](02-plan-de-trabajo.md)). Dura unos 3 minutos, solo con la parte funcional, y recorre la ingesta de las tres fuentes, la validación, la trazabilidad, el impacto y las sugerencias de IA. La sesión de medición con personas (M1 y M2) es aparte y sigue el [protocolo de evaluación](06-protocolo-evaluacion.md).

## Preparación

Antes de empezar, en la terminal en la que se va a lanzar `make all`, se exporta el token de Copilot para que el servicio `app` lo reciba y `dt suggest` genere las sugerencias en vivo:

```bash
export COPILOT_GITHUB_TOKEN=$(gh auth token)      # PowerShell: $env:COPILOT_GITHUB_TOKEN = (gh auth token)
make clean            # parte de un Fuseki vacío
make all              # construye y carga el caso: unos 6 min desde cero y unos 2 con las imágenes en caché
```

Vale un token `gho_`, `ghu_` o `github_pat_` con el permiso «Copilot Requests». Los clásicos `ghp_` se ignoran. Se usa el modelo predeterminado del GitHub Copilot SDK para solicitar las sugerencias de enlaces por IA, salvo que se indique otro con `DT_COPILOT_MODEL`.

Conviene ensayar el paso 5 con el token antes de la demo, porque no se ha medido cuánto tarda la llamada al modelo.

Plan B si falla algo: sin red o sin token, `dt suggest` carga la ejecución guardada `data/suggestions.ttl` y la demo sigue igual. Basta con quitar la variable del token y relanzar `make load`.

## Guion

La demo tiene cinco pasos, unos 3 minutos en total. El primero se hace en la terminal y el resto en la interfaz (`localhost:8501`), con «Almacén Fuseki» como fuente del grafo.

| Paso | Duración | Pantalla | Qué se hace | Qué se enseña |
| :--- | :--- | :--- | :--- | :--- |
| 1. Lanzar la aplicación con un comando | 30 s | Terminal | Se enseña la salida de `make all`, lanzado antes de empezar, y se relanza `make load` | `make all` construye, prueba, documenta, despliega y carga el caso de estudio. `make load` repite la ingesta, las sugerencias y la validación (unos 20 s con las sugerencias precalculadas). En la salida, `dt suggest` dice que genera las sugerencias en vivo |
| 2. Navegar la trazabilidad | 35 s | Explorador | Se selecciona REQ-001 y después PART-FlightCtrl | Los tres tipos de artefacto enlazados: REQ-001 lo satisfacen PART-Battery y PART-Motors y lo valida TC-01 (Q1), y PART-FlightCtrl se verifica con TC-05 y TC-07 (Q4) |
| 3. Detectar los huecos de trazabilidad | 35 s | Cobertura | Se recorre la matriz y la lista de huecos SHACL | La cobertura (Q6), los requisitos sin prueba (Q3) y los 5 defectos inyectados (8 violaciones) |
| 4. Analizar el impacto de un cambio | 30 s | Impacto | Se elige PART-Frame | Q5: un cambio en el chasis afecta a PART-Payload, REQ-002, REQ-003, TC-02 y TC-03 |
| 5. Revisar las sugerencias de IA | 50 s | Sugerencias y Explorador | Se acepta una sugerencia correcta (por ejemplo REQ-002 satisfiedBy PART-Motors), se rechaza una incorrecta y se vuelve al Explorador | La IA (Copilot SDK) propone en vivo los enlaces que faltan, con su confianza y su justificación, en el grafo `suggestions`, nunca en `main`, y la persona decide. Al aceptar, el enlace aparece en el Explorador. Como el modelo no es determinista, las sugerencias pueden cambiar entre ejecuciones; se comparan con las omisiones de `data/README.md` |

No se pulsa «Re-ingerir datos» durante la demo: recarga el grafo de ejemplo de los tests, no `data/con-defectos/`.

## Historial de versiones

| Versión | Fecha | Cambios |
| :--- | :--- | :--- |
| 1.0 | 2026-12-09 | Primera versión del guion, con las sugerencias de IA en vivo con credenciales de Copilot |
