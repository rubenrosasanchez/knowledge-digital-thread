# knowledge-digital-thread

Construcción de un Digital Thread para la Ingeniería de Sistemas basado en Tecnologías de Grafos.

**Documentación publicada:** https://rubenrosasanchez.github.io/knowledge-digital-thread/

## Hipótesis

Si tenemos mejor visibilidad sobre las relaciones entre componentes entonces tendremos menos errores y retrasos en el desarrollo del sistema respecto a cómo se hace actualmente.

## Objetivo general

Desarrollar un Hilo Digital que aporte una mejor perspectiva a los desarrolladores sobre las relaciones entre componentes de un sistema a lo largo del ciclo de desarrollo para garantizar una mejor visibilidad sobre el estado del sistema.

## Despliegue con un solo comando

En una máquina con Docker (con Compose v2) y `make`, sin Python ni uv:

```bash
git clone https://github.com/rubenrosasanchez/knowledge-digital-thread.git
cd knowledge-digital-thread
make all
```

`make all` construye las imágenes, arranca Fuseki y la interfaz, comprueba el estilo con Ruff, ejecuta todas las pruebas (también las funcionales contra Fuseki), genera la documentación en `site/` y carga en el grafo `main` la versión con defectos del caso de estudio. Al terminar:

| Servicio | Dirección |
|---|---|
| Interfaz | http://localhost:8501 |
| Fuseki | http://localhost:3030 |
| Documentación | `site/index.html` |

Cada paso es también un objetivo (`make build`, `up`, `lint`, `test`, `docs` y `load`); `make help` los lista. `make load CASO=sin-defectos` carga la otra versión, `make down` detiene los servicios y `make clean` borra además los datos de Fuseki y `site/`. Con podman, el Makefile funciona igual si `docker compose` usa el socket de podman (`systemctl --user enable --now podman.socket`). El CI ejecuta `make all` en cada cambio, en el job «Despliegue con make all (RNF-04)», y comprueba que Fuseki y la interfaz responden y que el caso de estudio está cargado.

Sin `make`, la misma secuencia con Docker Compose es:

```bash
docker compose --profile tools build
docker compose up -d --wait fuseki app
docker compose run --rm fuseki-init
docker compose run --rm --no-deps tools ruff check src tests
docker compose run --rm --no-deps tools ruff format --check src tests
docker compose run --rm tools pytest --junitxml=/informes/junit.xml
docker compose run --no-deps --name dt-docs -e DT_DOCS_OFFLINE=true tools mkdocs build --strict --no-directory-urls --site-dir /tmp/site
docker cp dt-docs:/tmp/site site && docker rm dt-docs
docker compose run --rm app dt ingest data/con-defectos
docker compose run --rm app dt validate
docker compose run --rm app dt suggest
```

## Versiones e imágenes Docker

Cada etiqueta `v*` es una versión. El workflow «Release» (`.github/workflows/release.yml`) ejecuta antes el CI completo y, si pasa, publica en GHCR las imágenes del sistema con la etiqueta como versión (y como `latest`) y crea la *release* en GitHub (RNF-10):

```bash
git switch main && git pull
git tag -a v0.2.0 -m "Versión 0.2.0"
git push origin v0.2.0
```

Las imágenes publicadas se descargan sin construir nada:

```bash
docker pull ghcr.io/rubenrosasanchez/knowledge-digital-thread/app:v0.2.0
docker pull ghcr.io/rubenrosasanchez/knowledge-digital-thread/fuseki:v0.2.0
```

## Línea de comandos

Con [uv](https://docs.astral.sh/uv/) y Fuseki en marcha (`docker compose up -d fuseki fuseki-init`), desde la raíz del repositorio:

```bash
uv sync
uv run dt ingest data/con-defectos    # lee ReqIF, SysML v2 y Gherkin y reemplaza el grafo main
uv run dt validate                    # huecos de trazabilidad (SHACL), cobertura (Q6) y Q3
uv run dt trace REQ-001               # cadena de un requisito (Q1) o de una parte (Q2 y Q4)
uv run dt impact PART-Battery         # artefactos afectados por un cambio (Q5)
uv run dt suggest                     # sugerencias de enlaces con IA en el grafo suggestions
```

`uv run dt validate data/sin-defectos` valida unos ficheros sin Fuseki. La URL de Fuseki se toma de `FUSEKI_URL` (por defecto `http://localhost:3030`) o de `--fuseki`, y `uv run dt ORDEN --help` explica cada orden.

## Pruebas

```bash
uv run pytest -m "not functional"     # unitarias, sin servicios externos
docker compose up -d --build --wait fuseki && docker compose run --rm fuseki-init
uv run pytest -m functional           # recorrido completo contra un Fuseki real (unos 3 minutos)
```

Las pruebas funcionales se saltan si Fuseki no responde, salvo que `DT_REQUIRE_FUSEKI` valga `1`, con lo que fallan. El CI la define y las ejecuta en el job «Tests funcionales (Fuseki)», que arranca Fuseki con Docker Compose. Cada prueba usa grafos con nombre propio y los borra al terminar, así que no tocan `main` ni `suggestions`.

## Evaluación

Los scripts de `dt.evaluation` calculan las métricas de [`docs/06-protocolo-evaluacion.md`](docs/06-protocolo-evaluacion.md) y comparan la herramienta con las respuestas de referencia de `data/`. No necesitan Fuseki: cargan el caso en memoria (con `--fuseki URL` usan uno real, en grafos propios que borran).

```bash
uv run python -m dt.evaluation m3                  # corrección de Q1 a Q6 en las dos versiones
uv run python -m dt.evaluation m4                  # defectos inyectados detectados y falsos positivos
uv run python -m dt.evaluation m5 --umbral 0.70    # precisión de data/suggestions.ttl con ese umbral
uv run python -m dt.evaluation todo                # M3, M4 y M5
uv run python -m dt.evaluation hoja -o sesion.csv  # hoja de registro vacía de la sesión de medición
uv run python -m dt.evaluation sesion sesion.csv   # M1 y M2 de la hoja rellena
```

Cada orden sale con 0 si la métrica se cumple y con 1 si no, y `--json` da el resultado para otros programas. La hoja de registro (`data/referencia/hoja-registro.csv`) tiene una fila por persona y pregunta con el reparto del protocolo; se rellenan `tiempo_s`, `acierto` (`si` o `no`), `respuesta` y `observaciones`, y un tiempo de más de 600 s cuenta como error.

## Configuración de la IA

Las sugerencias de enlaces usan el GitHub Copilot SDK y se configuran solo con variables de entorno. Nada de esto se guarda en el repositorio.

| Variable | Obligatoria | Qué es |
|---|---|---|
| `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` o `GITHUB_TOKEN` | No | Token de GitHub con acceso a Copilot. Se usa la primera que tenga un token válido. Valen `gho_`, `ghu_` y `github_pat_` con el permiso "Copilot Requests"; los clásicos `ghp_` se ignoran. |
| `DT_COPILOT_MODEL` | No | Modelo que se pide al SDK. Sin ella se usa el modelo por defecto del SDK. |

`uv run dt suggest` publica las sugerencias en el grafo `suggestions`, nunca en `main`, y la primera línea de la salida dice el modo. Con token las genera en vivo. Sin token carga `data/suggestions.ttl` y lo indica: «Sugerencias precalculadas, sin credenciales».

### Conseguir y configurar el token

El token se lee de una variable de entorno, no de la sesión de `gh`, que dentro de Docker no existe. Se puede obtener de dos formas:

- Con GitHub CLI, si tu cuenta tiene Copilot: `gh auth token` da un token `gho_`.
- Con un token de acceso personal *fine-grained* (`github_pat_`) con el permiso "Copilot Requests".

En PowerShell: `$env:COPILOT_GITHUB_TOKEN = (gh auth token); uv run dt suggest`. Con Docker Compose, el servicio `app` recibe estas variables del entorno de quien lo arranca.

### Errores típicos

| Síntoma | Causa | Solución |
|---|---|---|
| `Aviso: El token de … es clásico (ghp_) y el Copilot SDK no lo admite; se ignora.` y se usan las precalculadas | Token clásico | Usa `gh auth token` o un token *fine-grained* con "Copilot Requests". |
| `Aviso: Llamada al Copilot SDK fallida: …` y «el Copilot SDK no está disponible» | El modelo de `DT_COPILOT_MODEL` no existe o tu plan de Copilot no lo incluye | Quita `DT_COPILOT_MODEL` para usar el predeterminado o elige un modelo disponible en tu plan. |

### Regenerar las sugerencias precalculadas

```bash
GH_TOKEN=$(gh auth token) uv run python -m dt.linking.generate
```

En PowerShell: `$env:GH_TOKEN = (gh auth token); uv run python -m dt.linking.generate`. Al arrancar, el log indica de qué variable sale el token y qué modelo se usa, sin mostrar el token.

## Documentación

- [Planteamiento del problema](docs/00-planteamiento.md)
- [Arquitectura y alcance](docs/01-arquitectura.md)
- [Plan de trabajo](docs/02-plan-de-trabajo.md)

La documentación completa, con la matriz de trazabilidad y la VCRM generadas, está publicada en **https://rubenrosasanchez.github.io/knowledge-digital-thread/**. El workflow «Documentación» (`.github/workflows/docs.yml`) la vuelve a generar y publicar en GitHub Pages en cada push a `main` (RNF-09). Antes ejecuta todas las pruebas, también las funcionales, para que la VCRM muestre el estado real de cada requisito. El pie de cada página indica el commit del que sale.