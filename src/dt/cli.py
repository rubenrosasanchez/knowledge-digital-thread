"""Línea de comandos ``dt`` (D7, arquitectura 4.7).

Órdenes:

- ``dt ingest RUTAS…``: lee los ficheros ReqIF, SysML v2 y Gherkin y reemplaza con ellos el grafo
  ``main`` de Fuseki (RF-31).
- ``dt validate [RUTAS…]``: huecos de trazabilidad (SHACL), cobertura (Q6) y requisitos sin prueba
  (Q3) del grafo ``main`` o, si se indican rutas, de esos ficheros, sin cargarlos (RF-24, RF-41).
- ``dt trace ID``: cadena de un requisito (Q1) o de una parte (Q2 y Q4).
- ``dt impact ID``: artefactos afectados por un cambio (Q5).
- ``dt suggest [RUTAS…]``: sugerencias de enlaces con el Copilot SDK o, sin credenciales, las
  precalculadas de ``data/suggestions.ttl``, publicadas en el grafo ``suggestions`` (E4, RF-15).

Con ``trace``, ``impact`` y ``validate`` se obtienen las seis consultas (RF-32).

Códigos de salida: 0 si la orden se completa, aunque haya avisos de referencias rotas o huecos de
trazabilidad (salvo ``validate --strict``); 1 si no se puede completar (fichero mal formado,
Fuseki inaccesible, artefacto inexistente…); 2 si la orden está mal escrita.

La lógica está en ``dt.core``; aquí solo se leen los argumentos y se escribe el resultado. Los
avisos y los errores van a la salida de error.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, NoReturn

import typer

from dt import core
from dt.model import ArtifactKind, InvalidIdentifierError, kind_of
from dt.store.client import MAIN_GRAPH, SUGGESTIONS_GRAPH, FusekiClient, FusekiError
from dt.store.health import DEFAULT_FUSEKI_URL

# La resolución de enlaces registra sus avisos en el log; aquí se escriben con el resto de la
# salida, así que el log no los repite por la salida de error.
logging.getLogger("dt").addHandler(logging.NullHandler())

app = typer.Typer(
    name="dt",
    help="Digital Thread: trazabilidad entre requisitos (ReqIF), modelo lógico (SysML v2) y "
    "pruebas (Gherkin) en un grafo RDF.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode="markdown",
)

# Errores esperables, que se escriben como un mensaje y terminan con el código 1.
_EXPECTED_ERRORS = (
    *core.PARSE_ERRORS,
    core.IngestError,
    core.ArtifactNotFoundError,
    core.SuggestionsUnavailableError,
    FusekiError,
    OSError,
)

KIND_NAMES = {
    ArtifactKind.REQUIREMENT: "requisito",
    ArtifactKind.PART: "parte",
    ArtifactKind.TEST_CASE: "caso de prueba",
}

FusekiOption = Annotated[
    str,
    typer.Option(
        "--fuseki",
        envvar="FUSEKI_URL",
        help="URL base de Fuseki. Por defecto, la de la variable de entorno FUSEKI_URL.",
    ),
]
GraphOption = Annotated[
    str, typer.Option("--graph", help="URI del grafo con nombre en el que se trabaja.")
]
BaseOption = Annotated[
    Path | None,
    typer.Option(
        "--base",
        exists=True,
        file_okay=False,
        help="Carpeta respecto a la que se guarda la ruta de cada fichero. Por defecto, la raíz "
        "del repositorio: la primera carpeta con pyproject.toml o .git desde el directorio actual.",
    ),
]


def _identifier(value: str) -> str:
    try:
        kind_of(value)
    except InvalidIdentifierError as error:
        raise typer.BadParameter(str(error)) from error
    return value


def _traceable(value: str) -> str:
    if kind_of(_identifier(value)) is ArtifactKind.TEST_CASE:
        raise typer.BadParameter(
            "trace admite requisitos (REQ-…) y partes (PART-…). Para ver lo que alcanza un caso "
            "de prueba, usa dt impact."
        )
    return value


@contextmanager
def open_store(url: str) -> Iterator[core.GraphStore]:
    """Abre el almacén de Fuseki. Las pruebas lo sustituyen por un ``MemoryStore``."""
    with FusekiClient(url) as client:
        yield client


@contextmanager
def _reported_errors() -> Iterator[None]:
    try:
        yield
    except _EXPECTED_ERRORS as error:
        _fail(str(error))


class _WarningsToStderr(logging.Handler):
    """Escribe los avisos del log de ``dt`` por la salida de error, como el resto de avisos."""

    def emit(self, record: logging.LogRecord) -> None:
        typer.echo(f"Aviso: {record.getMessage()}", err=True)


@contextmanager
def _logged_warnings() -> Iterator[None]:
    """Muestra los avisos que registran los módulos de ``dt`` mientras dura el bloque.

    Así se ven el token clásico ignorado, las llamadas al modelo que fallan (por ejemplo, un
    modelo no disponible) y el paso a las sugerencias precalculadas.
    """
    handler = _WarningsToStderr(logging.WARNING)
    logger = logging.getLogger("dt")
    logger.addHandler(handler)
    try:
        yield
    finally:
        logger.removeHandler(handler)


def _fail(message: str) -> NoReturn:
    typer.echo(f"Error: {message}", err=True)
    raise typer.Exit(1)


def _ids(ids: Iterable[str], empty: str) -> str:
    return ", ".join(ids) or empty


def _amount(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


def _percent(value: float | None) -> str:
    return "—" if value is None else f"{value:.1f} %"


def _show_ingestion(ingestion: core.Ingestion) -> None:
    typer.echo(f"Ficheros leídos ({len(ingestion.files)}):")
    for file in ingestion.files:
        typer.echo(f"  {file}")
    counts = [
        _amount(ingestion.count(ArtifactKind.REQUIREMENT), "requisito", "requisitos"),
        _amount(ingestion.count(ArtifactKind.PART), "parte", "partes"),
        _amount(ingestion.count(ArtifactKind.TEST_CASE), "caso de prueba", "casos de prueba"),
    ]
    typer.echo(f"Artefactos: {', '.join(counts)}.")
    by_kind: dict[str, int] = {}
    for link in ingestion.links:
        by_kind[link.kind.local_name] = by_kind.get(link.kind.local_name, 0) + 1
    detail = ", ".join(f"{count} {name}" for name, count in by_kind.items())
    typer.echo(f"Enlaces: {len(ingestion.links)}{f' ({detail})' if detail else ''}.")
    for warning in ingestion.warnings:
        typer.echo(f"Aviso: {warning}", err=True)
    if ingestion.warnings:
        typer.echo(
            f"{_amount(len(ingestion.warnings), 'referencia rota', 'referencias rotas')}: "
            "esos enlaces no entran en el grafo.",
            err=True,
        )


@app.command()
def ingest(
    paths: Annotated[
        list[Path],
        typer.Argument(
            metavar="RUTAS",
            exists=True,
            show_default=False,
            help="Ficheros .reqif, .sysml y .feature, o carpetas en las que buscarlos (por "
            "ejemplo, data/sin-defectos).",
        ),
    ],
    base: BaseOption = None,
    fuseki: FusekiOption = DEFAULT_FUSEKI_URL,
    graph: GraphOption = MAIN_GRAPH,
) -> None:
    """Lee los ficheros fuente y reemplaza con ellos el grafo main de Fuseki.

    Resuelve los enlaces explícitos (satisfy, verify y etiquetas @REQ-xxx). Un enlace a un
    identificador que no existe no entra en el grafo y se avisa. Si un fichero no se puede leer o
    hay identificadores repetidos, no se carga nada y el grafo conserva lo que tenía.
    """
    with _reported_errors(), open_store(fuseki) as store:
        ingestion = core.ingest(store, paths, base, graph)
    _show_ingestion(ingestion)
    triples = _amount(len(ingestion.graph), "tripleta", "tripletas")
    typer.echo(f"Grafo <{graph}> cargado en {fuseki} ({triples}).")


@app.command()
def validate(
    paths: Annotated[
        list[Path] | None,
        typer.Argument(
            metavar="RUTAS",
            exists=True,
            show_default=False,
            help="Ficheros o carpetas que validar sin cargarlos. Sin rutas, se valida el grafo "
            "de Fuseki.",
        ),
    ] = None,
    strict: Annotated[
        bool,
        typer.Option("--strict", help="Termina con el código 1 si hay huecos de trazabilidad."),
    ] = False,
    base: BaseOption = None,
    fuseki: FusekiOption = DEFAULT_FUSEKI_URL,
    graph: GraphOption = MAIN_GRAPH,
) -> None:
    """Busca huecos de trazabilidad con SHACL y muestra la cobertura (Q6 y Q3).

    Los huecos son requisitos sin satisfacer, requisitos sin verificar y pruebas que no validan
    ningún requisito. Son hallazgos, no errores: la orden termina bien salvo con --strict.
    """
    with _reported_errors():
        if paths:
            ingestion = core.read_sources(paths, base)
            for warning in ingestion.warnings:
                typer.echo(f"Aviso: {warning}", err=True)
            store = core.MemoryStore()
            store.put_graph(graph, ingestion.graph)
            report = core.validate(store, graph)
            origin = f"Ficheros de {', '.join(path.as_posix() for path in paths)}"
        else:
            with open_store(fuseki) as store:
                report = core.validate(store, graph)
            origin = f"Grafo <{graph}> en {fuseki}"
    if not report.artifacts:
        _fail(f"{origin}: no hay artefactos que validar. ¿Has ejecutado dt ingest?")
    _show_report(origin, report)
    if strict and not report.conforms:
        _fail(f"{_amount(len(report.violations), 'hueco', 'huecos')} de trazabilidad (--strict).")


def _show_report(origin: str, report: core.ValidationReport) -> None:
    coverage = report.coverage
    typer.echo(f"{origin}: {_amount(report.artifacts, 'artefacto', 'artefactos')}.")
    typer.echo(
        f"Cobertura (Q6): {_amount(coverage.requirements, 'requisito', 'requisitos')}; "
        f"satisfechos {coverage.satisfied} ({_percent(coverage.satisfied_percent)}) y "
        f"verificados {coverage.verified} ({_percent(coverage.verified_percent)})."
    )
    typer.echo(f"Requisitos sin prueba (Q3): {_ids(report.untested, 'ninguno')}")
    if report.conforms:
        typer.echo("Huecos de trazabilidad (SHACL): ninguno")
        return
    typer.echo(f"Huecos de trazabilidad (SHACL): {len(report.violations)}")
    shape_width = max(len(violation.shape) for violation in report.violations)
    node_width = max(len(violation.nodo) for violation in report.violations)
    for violation in report.violations:
        typer.echo(
            f"  {violation.shape:<{shape_width}}  {violation.nodo:<{node_width}}  "
            f"{violation.mensaje}"
        )


@app.command()
def trace(
    artifact_id: Annotated[
        str,
        typer.Argument(
            metavar="ID",
            callback=_traceable,
            show_default=False,
            help="Identificador de un requisito (REQ-001) o de una parte (PART-Battery).",
        ),
    ],
    fuseki: FusekiOption = DEFAULT_FUSEKI_URL,
    graph: GraphOption = MAIN_GRAPH,
) -> None:
    """Muestra la cadena de trazabilidad de un requisito o de una parte.

    De un requisito, las partes que lo satisfacen y las pruebas que lo validan (Q1). De una parte,
    los requisitos que satisface (Q2) y las pruebas que la verifican a través de ellos (Q4).
    """
    with _reported_errors(), open_store(fuseki) as store:
        chain = core.trace(store, artifact_id, graph)
    artifact = chain.artifact
    typer.echo(f"{artifact.id} · {artifact.title} ({KIND_NAMES[artifact.kind]})")
    if artifact.kind is ArtifactKind.REQUIREMENT:
        typer.echo(f"Partes que lo satisfacen (Q1): {_ids(chain.parts, 'ninguna')}")
        typer.echo(f"Pruebas que lo validan (Q1): {_ids(chain.test_cases, 'ninguna')}")
    else:
        typer.echo(f"Requisitos que satisface (Q2): {_ids(chain.requirements, 'ninguno')}")
        typer.echo(
            "Pruebas que la verifican a través de sus requisitos (Q4): "
            f"{_ids(chain.test_cases, 'ninguna')}"
        )


@app.command()
def impact(
    artifact_id: Annotated[
        str,
        typer.Argument(
            metavar="ID",
            callback=_identifier,
            show_default=False,
            help="Identificador del artefacto que cambia: REQ-001, PART-Battery o TC-07.",
        ),
    ],
    fuseki: FusekiOption = DEFAULT_FUSEKI_URL,
    graph: GraphOption = MAIN_GRAPH,
) -> None:
    """Lista los artefactos afectados por un cambio en un artefacto (Q5).

    Son los alcanzables desde él siguiendo los enlaces satisfiedBy y validatesRequirement en
    ambos sentidos.
    """
    with _reported_errors(), open_store(fuseki) as store:
        result = core.impact(store, artifact_id, graph)
    artifact = result.artifact
    typer.echo(
        f"Impacto de un cambio en {artifact.id} · {artifact.title} (Q5): "
        f"{_amount(len(result.affected), 'artefacto afectado', 'artefactos afectados')}"
    )
    for kind, label, empty in (
        (ArtifactKind.REQUIREMENT, "Requisitos", "ninguno"),
        (ArtifactKind.PART, "Partes", "ninguna"),
        (ArtifactKind.TEST_CASE, "Casos de prueba", "ninguno"),
    ):
        typer.echo(f"  {label}: {_ids(result.affected_of(kind), empty)}")


@app.command()
def suggest(
    paths: Annotated[
        list[Path] | None,
        typer.Argument(
            metavar="RUTAS",
            exists=True,
            show_default=False,
            help="Ficheros o carpetas del caso de estudio para los que pedir sugerencias. Por "
            "defecto, data/con-defectos. Sin credenciales no se leen.",
        ),
    ] = None,
    precomputed: Annotated[
        Path | None,
        typer.Option(
            "--precalculadas",
            dir_okay=False,
            show_default=False,
            help="Fichero Turtle con las sugerencias precalculadas que se cargan sin "
            "credenciales. Por defecto, data/suggestions.ttl en la raíz del repositorio.",
        ),
    ] = None,
    base: BaseOption = None,
    fuseki: FusekiOption = DEFAULT_FUSEKI_URL,
) -> None:
    """Sugiere con IA los enlaces que faltan y los publica en el grafo suggestions.

    Con un token del Copilot SDK en COPILOT_GITHUB_TOKEN, GH_TOKEN o GITHUB_TOKEN, las genera en
    vivo. Sin token, o si el SDK no está disponible, carga las sugerencias precalculadas. En los
    dos casos la primera línea dice el modo. Las sugerencias quedan pendientes de revisión: el
    grafo main no cambia.
    """
    with _reported_errors(), _logged_warnings(), open_store(fuseki) as store:
        result = core.suggest(store, paths, base, precomputed=precomputed)
    typer.echo(result.notice)
    _show_suggestions(result.suggestions)
    count = _amount(len(result.suggestions), "sugerencia pendiente", "sugerencias pendientes")
    typer.echo(
        f"Grafo <{SUGGESTIONS_GRAPH}> cargado en {fuseki} ({count}). El grafo main no cambia."
    )


def _show_suggestions(suggestions: tuple[core.Suggestion, ...]) -> None:
    by_relation: dict[str, int] = {}
    for suggestion in suggestions:
        by_relation[suggestion.relation] = by_relation.get(suggestion.relation, 0) + 1
    detail = ", ".join(f"{count} {name}" for name, count in sorted(by_relation.items()))
    typer.echo(f"Sugerencias: {len(suggestions)}{f' ({detail})' if detail else ''}.")
    if not suggestions:
        return
    source_width = max(len(suggestion.source) for suggestion in suggestions)
    relation_width = max(len(suggestion.relation) for suggestion in suggestions)
    target_width = max(len(suggestion.target) for suggestion in suggestions)
    for suggestion in suggestions:
        typer.echo(
            f"  {suggestion.source:<{source_width}}  {suggestion.relation:<{relation_width}}  "
            f"{suggestion.target:<{target_width}}  {suggestion.confidence:.2f}  "
            f"{suggestion.rationale}"
        )


if __name__ == "__main__":
    app()
