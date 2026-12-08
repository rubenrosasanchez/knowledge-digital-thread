"""Núcleo de la herramienta: ingerir, validar, trazar y calcular el impacto (arquitectura 4.7).

Son las operaciones que usa la línea de comandos (``dt.cli``) y que puede usar la interfaz, sin
API intermedia (ADR-005). Cada una junta las piezas de los demás módulos:

- ``read_sources``: busca los ficheros ``.reqif``, ``.sysml`` y ``.feature``, los lee con los
  parsers, resuelve los enlaces explícitos (D6) y construye el grafo RDF (D5). La procedencia de
  cada artefacto es la ruta del fichero relativa a la carpeta base (por defecto, la raíz del
  repositorio) en formato POSIX, así que el grafo no depende de la máquina ni de la carpeta desde
  la que se ejecute.
- ``ingest``: lo anterior y, además, reemplaza con el resultado un grafo con nombre del almacén
  (``urn:dt:graph:main`` por defecto).
- ``validate``: valida con SHACL el grafo del almacén y añade la cobertura (Q6) y los requisitos
  sin prueba (Q3).
- ``trace``: la cadena de un requisito (Q1) o, para una parte, sus requisitos (Q2) y sus pruebas
  (Q4).
- ``impact``: los artefactos alcanzables desde uno dado (Q5).
- ``suggest``: pide al Copilot SDK los enlaces que faltan o, sin credenciales, carga las
  sugerencias precalculadas, y las publica en el grafo ``urn:dt:graph:suggestions`` (E4). El
  grafo ``main`` no cambia.

Las consultas son las de ``dt.queries`` y se ejecutan en el almacén por SPARQL. El almacén es
cualquier objeto con la interfaz de ``GraphStore``: ``dt.store.client.FusekiClient`` o
``MemoryStore``, que guarda los grafos en memoria y sirve para validar unos ficheros sin Fuseki.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol

from rdflib import RDF, Graph, Literal
from rdflib.namespace import DCTERMS

from dt.ingest.gherkin_parser import GherkinParseError, parse_gherkin
from dt.ingest.reqif_parser import ReqifParseError, parse_reqif
from dt.ingest.sysml_parser import SysmlParseError, parse_sysml
from dt.linking import (
    BrokenReference,
    CopilotLinkSuggester,
    generate_suggestions,
    load_precomputed,
    publish_suggestions,
    resolve_explicit_links,
    settings_from_env,
)
from dt.mapping import DT, to_graph
from dt.model import Artifact, ArtifactKind, Link, id_from_uri, kind_of
from dt.queries import cargar
from dt.store.client import MAIN_GRAPH
from dt.validation import Violacion, validar

PARSE_ERRORS = (ReqifParseError, SysmlParseError, GherkinParseError)
"""Errores de lectura de los tres parsers. Todos indican el fichero, la línea y el motivo."""

# Ficheros que marcan la raíz de un repositorio, para la carpeta base por defecto.
_ROOT_MARKERS = ("pyproject.toml", ".git")

# Busca el título de un artefacto por su identificador (?id), para comprobar que existe.
_LOOKUP = """
PREFIX dcterms: <http://purl.org/dc/terms/>
SELECT ?titulo WHERE { ?artefacto dcterms:identifier ?id ; dcterms:title ?titulo . }
ORDER BY ?titulo
"""


class IngestError(Exception):
    """Los ficheros indicados no sirven para construir el grafo: no existen, no se reconocen,
    quedan fuera de la carpeta base o repiten identificadores."""


class ArtifactNotFoundError(LookupError):
    """El artefacto pedido no está en el grafo."""


class SuggestionsUnavailableError(Exception):
    """No hay sugerencias que publicar: falta el fichero de sugerencias precalculadas."""


class GraphStore(Protocol):
    """Lo que el núcleo necesita de un almacén de grafos con nombre."""

    def put_graph(self, graph_uri: str, data: Graph | str) -> None: ...

    def get_graph(self, graph_uri: str) -> Graph: ...

    def query(self, sparql: str, default_graph: str | None = None) -> list[dict[str, str]]: ...


class MemoryStore:
    """Almacén en memoria con la interfaz de ``FusekiClient``: grafos de ``rdflib`` y SPARQL.

    Las consultas devuelven, como ``FusekiClient.query``, una fila por solución con el valor de
    cada variable como texto. Sin ``default_graph`` se consulta la unión de todos los grafos.
    """

    def __init__(self) -> None:
        self._graphs: dict[str, Graph] = {}

    def put_graph(self, graph_uri: str, data: Graph | str) -> None:
        source = data if isinstance(data, Graph) else Graph().parse(data=data, format="turtle")
        self._graphs[graph_uri] = _copy(source)

    def get_graph(self, graph_uri: str) -> Graph:
        return _copy(self._graphs.get(graph_uri, Graph()))

    def query(self, sparql: str, default_graph: str | None = None) -> list[dict[str, str]]:
        if default_graph is None:
            graph = Graph()
            for named in self._graphs.values():
                graph += named
        else:
            graph = self._graphs.get(default_graph, Graph())
        return [
            {str(variable): str(value) for variable, value in row.asdict().items()}
            for row in graph.query(sparql)
        ]


def _copy(graph: Graph) -> Graph:
    copy = Graph()
    for prefix, namespace in graph.namespaces():
        copy.bind(prefix, namespace, override=True)
    copy += graph
    return copy


# --- Ingesta --------------------------------------------------------------------------


@dataclass(frozen=True)
class Ingestion:
    """Resultado de leer unos ficheros: lo leído, los enlaces resueltos, los avisos y el grafo."""

    files: tuple[str, ...]
    artifacts: tuple[Artifact, ...]
    links: tuple[Link, ...]
    warnings: tuple[BrokenReference, ...]
    graph: Graph

    def count(self, kind: ArtifactKind) -> int:
        """Número de artefactos de un tipo."""
        return sum(1 for artifact in self.artifacts if artifact.KIND is kind)


@dataclass(frozen=True)
class _Parsed:
    """Lo que aporta un fichero: artefactos, enlaces e identificadores que declara SysML."""

    artifacts: tuple[Artifact, ...] = ()
    links: tuple[Link, ...] = ()
    declared_ids: tuple[str, ...] = ()


def _reqif(text: str, file: str) -> _Parsed:
    return _Parsed(artifacts=parse_reqif(text, file))


def _sysml(text: str, file: str) -> _Parsed:
    model = parse_sysml(text, file)
    return _Parsed(model.parts, model.links, (*model.requirement_ids, *model.test_case_ids))


def _gherkin(text: str, file: str) -> _Parsed:
    feature = parse_gherkin(text, file)
    return _Parsed(feature.test_cases, feature.links)


# Lector y error de lectura de cada extensión.
_READERS: dict[str, tuple[Callable[[str, str], _Parsed], type[ValueError]]] = {
    ".reqif": (_reqif, ReqifParseError),
    ".sysml": (_sysml, SysmlParseError),
    ".feature": (_gherkin, GherkinParseError),
}

SOURCE_SUFFIXES = tuple(_READERS)
"""Extensiones de los ficheros fuente: ReqIF, SysML v2 y Gherkin."""


def find_base(start: Path | None = None) -> Path:
    """Raíz del repositorio: la primera carpeta, de ``start`` hacia arriba, con ``pyproject.toml``
    o ``.git``. Si no hay ninguna, ``start``, que por defecto es el directorio actual."""
    start = (start or Path.cwd()).resolve()
    for folder in (start, *start.parents):
        if any((folder / marker).exists() for marker in _ROOT_MARKERS):
            return folder
    return start


def find_sources(paths: Iterable[str | Path]) -> list[Path]:
    """Ficheros fuente de ``paths``, sin repetir.

    Un fichero se toma tal cual y debe tener una extensión de ``SOURCE_SUFFIXES``. De una carpeta
    se toman, recorriéndola entera, los ficheros con esas extensiones, salvo los que estén dentro
    de una carpeta oculta (``.git``, ``.venv``…).
    """
    paths = [Path(path) for path in paths]
    found: dict[Path, None] = {}
    for path in paths:
        for file in _sources_in(path) if path.is_dir() else [_source_file(path)]:
            found.setdefault(file.resolve(), None)
    if not found:
        listed = ", ".join(path.as_posix() for path in paths) or "las rutas indicadas"
        raise IngestError(f"No hay ficheros {', '.join(SOURCE_SUFFIXES)} en {listed}.")
    return list(found)


def _sources_in(folder: Path) -> list[Path]:
    return [
        file
        for file in folder.rglob("*")
        if file.suffix in SOURCE_SUFFIXES
        and file.is_file()
        and not any(part.startswith(".") for part in file.relative_to(folder).parts)
    ]


def _source_file(path: Path) -> Path:
    if not path.is_file():
        raise IngestError(f"{path.as_posix()}: no existe.")
    if path.suffix not in SOURCE_SUFFIXES:
        raise IngestError(
            f"{path.as_posix()}: no es un fichero ReqIF, SysML v2 ni Gherkin "
            f"(extensiones {', '.join(SOURCE_SUFFIXES)})."
        )
    return path


def _relative(file: Path, base: Path) -> str:
    try:
        return file.relative_to(base).as_posix()
    except ValueError:
        raise IngestError(
            f"{file.as_posix()} está fuera de la carpeta base {base.as_posix()}: la procedencia "
            "de los artefactos se guarda relativa a ella para que no dependa de la máquina."
        ) from None


def _parse(file: Path, name: str) -> _Parsed:
    reader, error = _READERS[file.suffix]
    data = file.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as decode_error:
        line = data[: decode_error.start].count(b"\n") + 1
        raise error(name, line, "El fichero no está codificado en UTF-8.") from decode_error
    return reader(text, name)


def read_sources(paths: Iterable[str | Path], base: str | Path | None = None) -> Ingestion:
    """Lee los ficheros fuente de ``paths`` y construye su grafo, sin cargarlo en ningún almacén.

    ``base`` es la carpeta respecto a la que se guarda la ruta de cada fichero; por defecto, la de
    ``find_base``. Lanza uno de ``PARSE_ERRORS`` si un fichero no se puede leer e ``IngestError``
    si las rutas no son válidas o si dos artefactos tienen el mismo identificador. Las referencias
    rotas no lo impiden: el enlace no entra en el grafo y se devuelve un aviso.
    """
    base = Path(base).resolve() if base is not None else find_base()
    named = sorted((_relative(file, base), file) for file in find_sources(paths))

    artifacts: list[Artifact] = []
    links: list[Link] = []
    declared_ids: list[str] = []
    for name, file in named:
        parsed = _parse(file, name)
        artifacts.extend(parsed.artifacts)
        links.extend(parsed.links)
        declared_ids.extend(parsed.declared_ids)

    resolved = resolve_explicit_links(artifacts, links, declared_ids=declared_ids)
    if resolved.duplicates:
        listed = "\n".join(f"  {duplicate}" for duplicate in resolved.duplicates)
        raise IngestError(f"Hay identificadores repetidos:\n{listed}")

    return Ingestion(
        files=tuple(name for name, _file in named),
        artifacts=tuple(artifacts),
        links=resolved.links,
        warnings=resolved.warnings,
        graph=to_graph(artifacts, resolved.links),
    )


def ingest(
    store: GraphStore,
    paths: Iterable[str | Path],
    base: str | Path | None = None,
    graph_uri: str = MAIN_GRAPH,
) -> Ingestion:
    """Lee los ficheros y reemplaza con su grafo el contenido completo de ``graph_uri`` (RF-31).

    Si la lectura falla no se carga nada, y si falla la carga el almacén conserva el contenido
    anterior (RF-20).
    """
    ingestion = read_sources(paths, base)
    store.put_graph(graph_uri, ingestion.graph)
    return ingestion


# --- Consultas ------------------------------------------------------------------------


def bind(sparql: str, **parameters: str) -> str:
    """Fija las variables de una consulta con un bloque ``VALUES`` al final (SPARQL 1.1, 10.2).

    Así una consulta de ``dt.queries`` con ``?id`` se puede ejecutar igual en Fuseki que en
    ``rdflib``. Los valores se escriben como literales de texto escapados.
    """
    if not parameters:
        return sparql
    variables = " ".join(f"?{name}" for name in parameters)
    values = " ".join(Literal(value).n3() for value in parameters.values())
    return f"{sparql.rstrip()}\nVALUES ({variables}) {{ ({values}) }}\n"


def _run(store: GraphStore, sparql: str, graph_uri: str, **parameters: str) -> list[dict]:
    return store.query(bind(sparql, **parameters), default_graph=graph_uri)


def _column(rows: list[dict[str, str]], variable: str) -> tuple[str, ...]:
    return tuple(row[variable] for row in rows if variable in row)


@dataclass(frozen=True)
class ArtifactInfo:
    """Un artefacto del grafo: identificador, tipo y título."""

    id: str
    kind: ArtifactKind
    title: str


def find_artifact(store: GraphStore, artifact_id: str, graph_uri: str = MAIN_GRAPH) -> ArtifactInfo:
    """Busca un artefacto por su identificador o lanza ``ArtifactNotFoundError``.

    Lanza ``InvalidIdentifierError`` si el identificador no sigue la convención.
    """
    kind = kind_of(artifact_id)
    titles = _column(_run(store, _LOOKUP, graph_uri, id=artifact_id), "titulo")
    if not titles:
        raise ArtifactNotFoundError(f"{artifact_id} no está en el grafo <{graph_uri}>.")
    return ArtifactInfo(artifact_id, kind, titles[0])


@dataclass(frozen=True)
class Trace:
    """Cadena de trazabilidad de un requisito (Q1) o de una parte (Q2 y Q4).

    De un requisito, ``parts`` y ``test_cases`` son las partes que lo satisfacen y las pruebas que
    lo validan. De una parte, ``requirements`` son los requisitos que satisface y ``test_cases``
    las pruebas que validan alguno de ellos.
    """

    artifact: ArtifactInfo
    requirements: tuple[str, ...] = ()
    parts: tuple[str, ...] = ()
    test_cases: tuple[str, ...] = ()


def trace(store: GraphStore, artifact_id: str, graph_uri: str = MAIN_GRAPH) -> Trace:
    """Cadena de trazabilidad de un requisito o de una parte.

    Lanza ``ValueError`` si es un caso de prueba, que no tiene consulta de cadena propia: lo que
    alcanza se obtiene con ``impact``.
    """
    artifact = find_artifact(store, artifact_id, graph_uri)
    if artifact.kind is ArtifactKind.REQUIREMENT:
        rows = _run(store, cargar("Q1"), graph_uri, id=artifact_id)
        return Trace(artifact, parts=_column(rows, "parte"), test_cases=_column(rows, "prueba"))
    if artifact.kind is ArtifactKind.PART:
        requirements = _run(store, cargar("Q2"), graph_uri, id=artifact_id)
        test_cases = _run(store, cargar("Q4"), graph_uri, id=artifact_id)
        return Trace(
            artifact,
            requirements=_column(requirements, "requisito"),
            test_cases=_column(test_cases, "prueba"),
        )
    raise ValueError(
        f"{artifact_id} es un caso de prueba: la cadena se traza desde un requisito o una parte."
    )


@dataclass(frozen=True)
class Impact:
    """Artefactos alcanzables desde uno dado por los enlaces, en ambos sentidos (Q5)."""

    artifact: ArtifactInfo
    affected: tuple[str, ...]

    def affected_of(self, kind: ArtifactKind) -> tuple[str, ...]:
        """Los afectados de un tipo, en orden."""
        return tuple(artifact_id for artifact_id in self.affected if kind_of(artifact_id) is kind)


def impact(store: GraphStore, artifact_id: str, graph_uri: str = MAIN_GRAPH) -> Impact:
    """Artefactos afectados por un cambio en ``artifact_id``."""
    artifact = find_artifact(store, artifact_id, graph_uri)
    rows = _run(store, cargar("Q5"), graph_uri, id=artifact_id)
    return Impact(artifact, _column(rows, "afectado"))


# --- Validación -----------------------------------------------------------------------


@dataclass(frozen=True)
class Coverage:
    """Resumen de cobertura (Q6). Sin requisitos, los porcentajes son ``None``."""

    requirements: int
    satisfied: int
    verified: int
    satisfied_percent: float | None
    verified_percent: float | None


@dataclass(frozen=True)
class ValidationReport:
    """Huecos de trazabilidad (SHACL), cobertura (Q6) y requisitos sin prueba (Q3)."""

    artifacts: int
    violations: tuple[Violacion, ...]
    coverage: Coverage
    untested: tuple[str, ...]

    @property
    def conforms(self) -> bool:
        return not self.violations


def _number(row: dict[str, str], variable: str) -> float | None:
    return float(row[variable]) if variable in row else None


def validate(store: GraphStore, graph_uri: str = MAIN_GRAPH) -> ValidationReport:
    """Valida el grafo ``graph_uri`` del almacén. Los huecos no son errores (RF-24)."""
    graph = store.get_graph(graph_uri)
    q6 = _run(store, cargar("Q6"), graph_uri)
    row = q6[0] if q6 else {}
    coverage = Coverage(
        requirements=int(row.get("requisitos", 0)),
        satisfied=int(row.get("satisfechos", 0)),
        verified=int(row.get("verificados", 0)),
        satisfied_percent=_number(row, "porcentaje_satisfechos"),
        verified_percent=_number(row, "porcentaje_verificados"),
    )
    return ValidationReport(
        artifacts=len(set(graph.subjects(DCTERMS.identifier, None))),
        violations=tuple(validar(graph)),
        coverage=coverage,
        untested=_column(_run(store, cargar("Q3"), graph_uri), "requisito"),
    )


# --- Sugerencias ----------------------------------------------------------------------


DEFAULT_SUGGESTION_SOURCES = Path("data") / "con-defectos"
"""Caso de estudio sobre el que se piden las sugerencias, relativo a la raíz del repositorio."""
DEFAULT_PRECOMPUTED_FILE = Path("data") / "suggestions.ttl"
"""Sugerencias precalculadas (E3), relativas a la raíz del repositorio. Se buscan desde la raíz y
no desde el paquete instalado para que también se encuentren en la imagen de Docker."""


class SuggestionMode(Enum):
    """De dónde salen las sugerencias publicadas."""

    LIVE = "en vivo"
    """Generadas ahora por el modelo con el Copilot SDK."""
    PRECOMPUTED = "precalculadas"
    """Cargadas del fichero porque no hay credenciales en el entorno."""
    FALLBACK = "respaldo"
    """Cargadas del fichero porque hay credenciales pero el Copilot SDK no está disponible."""


@dataclass(frozen=True)
class Suggestion:
    """Una sugerencia del grafo ``suggestions``, lista para mostrarla."""

    source: str
    relation: str
    target: str
    confidence: float
    rationale: str


@dataclass(frozen=True)
class Suggestions:
    """Resultado de ``suggest``: el modo, las sugerencias publicadas y su origen."""

    mode: SuggestionMode
    suggestions: tuple[Suggestion, ...]
    model: str | None
    """Modelo pedido al SDK (``DT_COPILOT_MODEL``); ``None`` si se usa el predeterminado."""
    precomputed: Path
    """Fichero de sugerencias precalculadas, se haya usado o no."""

    @property
    def notice(self) -> str:
        """Aviso del modo, el mismo en la línea de comandos y en la interfaz."""
        if self.mode is SuggestionMode.LIVE:
            return (
                "Sugerencias generadas en vivo con el Copilot SDK "
                f"(modelo: {self.model or 'el predeterminado del SDK'})."
            )
        source = _shown(self.precomputed)
        if self.mode is SuggestionMode.PRECOMPUTED:
            return f"Sugerencias precalculadas, sin credenciales (cargadas de {source})."
        return (
            "Sugerencias precalculadas: hay credenciales, pero el Copilot SDK no está "
            f"disponible (cargadas de {source})."
        )


def _shown(path: Path) -> str:
    """La ruta relativa a la raíz del repositorio si está dentro de ella; si no, tal cual."""
    try:
        return path.resolve().relative_to(find_base()).as_posix()
    except ValueError:
        return path.as_posix()


def suggestions_in(graph: Graph) -> tuple[Suggestion, ...]:
    """Las ``dt:SuggestedLink`` de un grafo, de mayor a menor confianza."""
    found = [
        Suggestion(
            source=id_from_uri(str(graph.value(node, RDF.subject))),
            relation=str(graph.value(node, RDF.predicate)).rsplit("#", 1)[-1],
            target=id_from_uri(str(graph.value(node, RDF.object))),
            confidence=float(graph.value(node, DT.confidence).toPython()),
            rationale=str(graph.value(node, DT.rationale) or ""),
        )
        for node in graph.subjects(RDF.type, DT.SuggestedLink)
    ]
    return tuple(sorted(found, key=lambda s: (-s.confidence, s.source, s.relation, s.target)))


def suggest(
    store: GraphStore,
    paths: Iterable[str | Path] | None = None,
    base: str | Path | None = None,
    *,
    precomputed: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> Suggestions:
    """Genera las sugerencias de enlaces y reemplaza con ellas el grafo ``suggestions`` (RF-14).

    Con un token del Copilot SDK en el entorno, lee los ficheros de ``paths`` (por defecto, la
    versión con defectos del caso de estudio) y pide al modelo los enlaces que faltan. Sin token,
    o si el SDK no está disponible, carga ``precomputed`` (RF-15), por defecto
    ``data/suggestions.ttl`` en la raíz del repositorio. Nunca escribe en ``main``.

    Lanza ``SuggestionsUnavailableError`` si hay que cargar las precalculadas y el fichero no
    existe; en ese caso el grafo ``suggestions`` conserva lo que tenía.
    """
    precomputed = precomputed or find_base() / DEFAULT_PRECOMPUTED_FILE
    settings = settings_from_env(env)
    if settings.has_credentials:
        sources = list(paths) if paths else [find_base() / DEFAULT_SUGGESTION_SOURCES]
        ingestion = read_sources(sources, base)
        run = generate_suggestions(
            ingestion.artifacts,
            ingestion.links,
            suggester=CopilotLinkSuggester(settings),
            precomputed=precomputed,
        )
        mode = SuggestionMode.LIVE if run.origin == "copilot" else SuggestionMode.FALLBACK
        graph = run.graph
    else:
        mode = SuggestionMode.PRECOMPUTED
        graph = load_precomputed(precomputed) if precomputed.is_file() else Graph()

    if mode is not SuggestionMode.LIVE and not precomputed.is_file():
        raise SuggestionsUnavailableError(
            f"No hay sugerencias precalculadas en {_shown(precomputed)}. Configura un token del "
            "Copilot SDK (ver README) o indica el fichero con --precalculadas."
        )
    publish_suggestions(store, graph)
    return Suggestions(mode, suggestions_in(graph), settings.model, precomputed)
