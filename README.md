# knowledge-digital-thread

Construcción de un Digital Thread para la Ingeniería de Sistemas basado en Tecnologías de Grafos.

## Hipótesis

Si tenemos mejor visibilidad sobre las relaciones entre componentes entonces tendremos menos errores y retrasos en el desarrollo del sistema respecto a cómo se hace actualmente.

## Objetivo general

Desarrollar un Hilo Digital que aporte una mejor perspectiva a los desarrolladores sobre las relaciones entre componentes de un sistema a lo largo del ciclo de desarrollo para garantizar una mejor visibilidad sobre el estado del sistema.

## Línea de comandos

Con [uv](https://docs.astral.sh/uv/) y Fuseki en marcha (`docker compose up -d fuseki fuseki-init`), desde la raíz del repositorio:

```bash
uv sync
uv run dt ingest data/con-defectos    # lee ReqIF, SysML v2 y Gherkin y reemplaza el grafo main
uv run dt validate                    # huecos de trazabilidad (SHACL), cobertura (Q6) y Q3
uv run dt trace REQ-001               # cadena de un requisito (Q1) o de una parte (Q2 y Q4)
uv run dt impact PART-Battery         # artefactos afectados por un cambio (Q5)
```

`uv run dt validate data/sin-defectos` valida unos ficheros sin Fuseki. La URL de Fuseki se toma de `FUSEKI_URL` (por defecto `http://localhost:3030`) o de `--fuseki`, y `uv run dt ORDEN --help` explica cada orden.

## Pruebas

```bash
uv run pytest -m "not functional"     # unitarias, sin servicios externos
docker compose up -d --build --wait fuseki && docker compose run --rm fuseki-init
uv run pytest -m functional           # recorrido completo contra un Fuseki real (unos 3 minutos)
```

Las pruebas funcionales se saltan si Fuseki no responde, salvo que exista la variable `DT_REQUIRE_FUSEKI`, con la que fallan. El CI la define y las ejecuta en el job «Tests funcionales (Fuseki)», que arranca Fuseki con Docker Compose. Cada prueba usa grafos con nombre propio y los borra al terminar, así que no tocan `main` ni `suggestions`.

## Configuración de la IA

Las sugerencias de enlaces usan el GitHub Copilot SDK y se configuran solo con variables de entorno. Nada de esto se guarda en el repositorio.

| Variable | Obligatoria | Qué es |
|---|---|---|
| `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` o `GITHUB_TOKEN` | No | Token de GitHub con acceso a Copilot. Se usa la primera que tenga un token válido. Valen `gho_`, `ghu_` y `github_pat_` con el permiso "Copilot Requests"; los clásicos `ghp_` se ignoran. |
| `DT_COPILOT_MODEL` | No | Modelo que se pide al SDK. Sin ella se usa el modelo por defecto del SDK. |

Sin token se cargan las sugerencias precalculadas de `data/suggestions.ttl`. Para regenerarlas con tu sesión de `gh`:

```bash
GH_TOKEN=$(gh auth token) uv run python -m dt.linking.generate
```

En PowerShell: `$env:GH_TOKEN = (gh auth token); uv run python -m dt.linking.generate`. Al arrancar, el log indica de qué variable sale el token y qué modelo se usa, sin mostrar el token.

## Documentación

- [Planteamiento del problema](docs/00-planteamiento.md)
- [Arquitectura y alcance](docs/01-arquitectura.md)
- [Plan de trabajo](docs/02-plan-de-trabajo.md)

La documentación se publicará como página web con MkDocs. El enlace a la página se añadirá aquí cuando esté disponible.
