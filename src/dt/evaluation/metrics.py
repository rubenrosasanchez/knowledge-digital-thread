"""Cálculo de M3, M4 y M5 (``docs/06-protocolo-evaluacion.md``).

Son funciones puras sobre conjuntos y grafos ya leídos: no ejecutan la herramienta ni usan
servicios. ``runner`` las alimenta con lo que devuelve la herramienta.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from decimal import Decimal

from rdflib import RDF, Graph, URIRef

from dt.evaluation.reference import Triple, Violacion
from dt.mapping import DT, OSLC_QM, OSLC_RM
from dt.model import InvalidIdentifierError, id_from_uri

MIN_QUERY_SCORE = 0.95
"""M3: precisión y exhaustividad mínimas de cada consulta."""
MAX_PERCENT_ERROR = 0.1
"""M3: error máximo, en puntos, de los porcentajes de Q6."""
MIN_SUGGESTION_PRECISION = 0.70
"""M5: precisión mínima de las sugerencias con confianza suficiente."""
DEFAULT_CONFIDENCE_THRESHOLD = 0.70
"""M5: umbral de confianza por defecto. Es un parámetro del cálculo."""

_RELATION_OF_PROPERTY = {
    OSLC_RM.satisfiedBy: "satisfiedBy",
    OSLC_QM.validatesRequirement: "validatesRequirement",
}


@dataclass(frozen=True)
class Score:
    """Aciertos de lo devuelto frente a lo esperado, con su precisión y exhaustividad.

    Precisión = aciertos / devueltos y exhaustividad = aciertos / esperados. Si lo esperado y lo
    devuelto están vacíos, las dos valen 1 (M3). Si solo lo devuelto está vacío, la precisión
    es 0, y si solo lo esperado está vacío, la exhaustividad es 1 porque no queda nada por
    encontrar.
    """

    expected: int
    returned: int
    hits: int

    @property
    def precision(self) -> float:
        if self.returned == 0:
            return 1.0 if self.expected == 0 else 0.0
        return self.hits / self.returned

    @property
    def recall(self) -> float:
        return 1.0 if self.expected == 0 else self.hits / self.expected


def score(expected: Collection, returned: Collection) -> Score:
    """Compara lo devuelto con lo esperado como conjuntos."""
    expected_set, returned_set = set(expected), set(returned)
    return Score(len(expected_set), len(returned_set), len(expected_set & returned_set))


# --- M3: corrección de las consultas ----------------------------------------------------------


@dataclass(frozen=True)
class QueryScore:
    """M3 de una consulta de Q1 a Q5 sobre una versión."""

    version: str
    query: str
    parameter: str | None
    score: Score
    missing: tuple[str, ...]
    unexpected: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return self.score.precision >= MIN_QUERY_SCORE and self.score.recall >= MIN_QUERY_SCORE


@dataclass(frozen=True)
class CoverageScore:
    """M3 de Q6: error absoluto de cada recuento y de cada porcentaje."""

    version: str
    errors: dict[str, float]

    @property
    def passed(self) -> bool:
        counts = ("requisitos", "satisfechos", "verificados")
        percents = ("porcentaje_satisfechos", "porcentaje_verificados")
        return all(self.errors[name] == 0 for name in counts) and all(
            self.errors[name] <= MAX_PERCENT_ERROR for name in percents
        )


def query_score(
    version: str,
    query: str,
    parameter: str | None,
    expected: Collection[str],
    returned: Collection[str],
) -> QueryScore:
    """M3 de una consulta de Q1 a Q5: lo devuelto frente a lo esperado."""
    expected_set, returned_set = set(expected), set(returned)
    return QueryScore(
        version=version,
        query=query,
        parameter=parameter,
        score=score(expected_set, returned_set),
        missing=tuple(sorted(expected_set - returned_set)),
        unexpected=tuple(sorted(returned_set - expected_set)),
    )


def coverage_score(
    version: str, expected: dict[str, float], obtained: dict[str, float | None]
) -> CoverageScore:
    """M3 de Q6. Un valor que falta se cuenta como un error infinito."""
    errors = {
        name: abs(value - obtained[name]) if obtained.get(name) is not None else float("inf")
        for name, value in expected.items()
    }
    return CoverageScore(version, errors)


# --- M4: defectos inyectados detectados -------------------------------------------------------


@dataclass(frozen=True)
class ShaclScore:
    """M4: violaciones esperadas detectadas y falsas violaciones, sobre una o varias versiones."""

    expected: int
    detected: int
    false_positives: tuple[tuple[str, Violacion], ...]
    missing: tuple[tuple[str, Violacion], ...]

    @property
    def detected_percent(self) -> float:
        return 100.0 if self.expected == 0 else 100.0 * self.detected / self.expected

    @property
    def passed(self) -> bool:
        return not self.missing and not self.false_positives


def shacl_score(
    expected: dict[str, set[Violacion]], obtained: dict[str, set[Violacion]]
) -> ShaclScore:
    """Compara las violaciones obtenidas con las esperadas, por versión.

    Las violaciones se identifican por la pareja (shape, nodo). Detectadas = esperadas que
    aparecen. Falsos positivos = las que no estaban esperadas, incluidas las de la versión sin
    defectos. Las listas de faltantes y de falsos positivos llevan la versión de cada una.
    """
    detected = 0
    total = 0
    missing: list[tuple[str, Violacion]] = []
    false_positives: list[tuple[str, Violacion]] = []
    for version, wanted in expected.items():
        found = obtained.get(version, set())
        total += len(wanted)
        detected += len(wanted & found)
        missing.extend((version, item) for item in sorted(wanted - found))
        false_positives.extend((version, item) for item in sorted(found - wanted))
    return ShaclScore(total, detected, tuple(false_positives), tuple(missing))


# --- M5: precisión de las sugerencias de IA ---------------------------------------------------


@dataclass(frozen=True)
class Suggestion:
    """Una sugerencia leída de ``suggestions.ttl``: su terna y su confianza."""

    triple: Triple
    confidence: float


def read_suggestions(graph: Graph) -> tuple[Suggestion, ...]:
    """Lee los ``dt:SuggestedLink`` de un grafo. Ignora los que no tienen una terna válida."""
    suggestions = []
    for node in graph.subjects(RDF.type, DT.SuggestedLink):
        subject = graph.value(node, RDF.subject)
        predicate = graph.value(node, RDF.predicate)
        target = graph.value(node, RDF.object)
        confidence = graph.value(node, DT.confidence)
        if not all(isinstance(term, URIRef) for term in (subject, predicate, target)):
            continue
        if predicate not in _RELATION_OF_PROPERTY or confidence is None:
            continue
        try:
            triple = (
                id_from_uri(str(subject)),
                _RELATION_OF_PROPERTY[predicate],
                id_from_uri(str(target)),
            )
        except InvalidIdentifierError:
            continue
        suggestions.append(Suggestion(triple, float(Decimal(str(confidence)))))
    return tuple(sorted(suggestions, key=lambda s: (-s.confidence, s.triple)))


@dataclass(frozen=True)
class SuggestionScore:
    """M5 con un umbral de confianza, más los datos de apoyo que presenta el informe."""

    threshold: float
    total: int
    counted: int
    hits: int
    implicit: int
    precision_without_threshold: float
    by_relation: dict[str, Score]
    false_positives: tuple[Triple, ...]
    missing: tuple[Triple, ...]

    @property
    def precision(self) -> float | None:
        """Precisión de las sugerencias contadas, o ``None`` si ninguna llega al umbral."""
        return self.hits / self.counted if self.counted else None

    @property
    def recall(self) -> float:
        return 1.0 if self.implicit == 0 else self.hits / self.implicit

    @property
    def passed(self) -> bool:
        """Cumple si hay sugerencias contadas y su precisión llega al mínimo (0,70)."""
        return self.precision is not None and self.precision >= MIN_SUGGESTION_PRECISION


def suggestion_score(
    suggestions: Iterable[Suggestion],
    implicit: Collection[Triple],
    threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
) -> SuggestionScore:
    """M5: precisión de las sugerencias con confianza igual o superior a ``threshold``.

    Una sugerencia acierta si su terna es uno de los enlaces implícitos de la referencia. Una
    terna que no está en la referencia es un falso positivo. La exhaustividad (aciertos entre
    los implícitos) se informa, sin umbral de precisión. Una terna repetida cuenta una vez.
    """
    by_triple = {s.triple: s for s in suggestions}
    implicit_set = set(implicit)
    counted = {triple for triple, s in by_triple.items() if s.confidence >= threshold}
    hits = counted & implicit_set

    relations = sorted({triple[1] for triple in implicit_set | counted})
    by_relation = {
        relation: score(
            {t for t in implicit_set if t[1] == relation},
            {t for t in counted if t[1] == relation},
        )
        for relation in relations
    }
    without_threshold = len(set(by_triple) & implicit_set) / len(by_triple) if by_triple else 0.0
    return SuggestionScore(
        threshold=threshold,
        total=len(by_triple),
        counted=len(counted),
        hits=len(hits),
        implicit=len(implicit_set),
        precision_without_threshold=without_threshold,
        by_relation=by_relation,
        false_positives=tuple(sorted(counted - implicit_set)),
        missing=tuple(sorted(implicit_set - counted)),
    )
