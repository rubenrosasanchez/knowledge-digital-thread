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

## Documentación

- [Planteamiento del problema](docs/00-planteamiento.md)
- [Arquitectura y alcance](docs/01-arquitectura.md)
- [Plan de trabajo](docs/02-plan-de-trabajo.md)

La documentación se publicará como página web con MkDocs. El enlace a la página se añadirá aquí cuando esté disponible.
