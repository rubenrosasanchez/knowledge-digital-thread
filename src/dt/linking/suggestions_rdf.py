"""Sugerencias de enlaces en RDF y su paso por el grafo ``suggestions`` (RF-14 y RF-15).

Cada ``LinkSuggestion`` se representa como un ``dt:SuggestedLink`` (subclase de
``rdf:Statement``, ver ``ontology/dt.ttl``)::

    sug:REQ-002_satisfiedBy_PART-Motors a dt:SuggestedLink ;
        rdf:subject   req:REQ-002 ;
        rdf:predicate oslc_rm:satisfiedBy ;
        rdf:object    part:PART-Motors ;
        dt:confidence 0.85 ;
        dt:rationale  "..." ;
        dt:status     "pending" .

La URI de la sugerencia sale solo de su origen, relación y destino, así que generar dos veces
las mismas sugerencias da grafos isomorfos. Estas funciones solo escriben en el grafo
``suggestions``: el grafo ``main`` no se toca hasta que una persona acepta una sugerencia (E7).
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Protocol

from rdflib import RDF, Graph, Literal, Namespace, URIRef

from dt.linking.copilot import CopilotLinkSuggester, CopilotUnavailableError, settings_from_env
from dt.linking.suggester import (
    LinkSuggester,
    LinkSuggestion,
    SuggestionStatus,
    build_candidate_pairs,
)
from dt.mapping import DT, OSLC_QM, OSLC_RM, new_graph
from dt.model import (
    ID_BASE,
    Artifact,
    Link,
    LinkKind,
    Part,
    Requirement,
    TestCase,
    artifact_uri,
    id_from_uri,
)
from dt.store.client import SUGGESTIONS_GRAPH

logger = logging.getLogger(__name__)

SUGGESTION_BASE = Namespace(f"{ID_BASE}suggestion/")

DEFAULT_PRECOMPUTED = Path(__file__).resolve().parents[3] / "data" / "suggestions.ttl"
"""Sugerencias precalculadas que se cargan cuando no hay credenciales (RF-15)."""

_PROPERTY_OF_KIND = {
    LinkKind.SATISFIED_BY: OSLC_RM.satisfiedBy,
    LinkKind.VALIDATES_REQUIREMENT: OSLC_QM.validatesRequirement,
}

_KIND_OF_PROPERTY = {prop: kind for kind, prop in _PROPERTY_OF_KIND.items()}


def suggestion_uri(suggestion: LinkSuggestion) -> URIRef:
    """URI estable de una sugerencia, a partir de su origen, relación y destino."""
    return SUGGESTION_BASE[f"{suggestion.source}_{suggestion.predicate}_{suggestion.target}"]


def add_suggestion(graph: Graph, suggestion: LinkSuggestion) -> None:
    """Añade al grafo el ``dt:SuggestedLink`` de una sugerencia."""
    node = suggestion_uri(suggestion)
    graph.add((node, RDF.type, DT.SuggestedLink))
    graph.add((node, RDF.subject, URIRef(artifact_uri(suggestion.source))))
    graph.add((node, RDF.predicate, _PROPERTY_OF_KIND[suggestion.link.kind]))
    graph.add((node, RDF.object, URIRef(artifact_uri(suggestion.target))))
    graph.add((node, DT.confidence, Literal(Decimal(str(round(suggestion.confidence, 4))))))
    graph.add((node, DT.rationale, Literal(suggestion.rationale)))
    graph.add((node, DT.status, Literal(suggestion.status.value)))


def suggestions_to_graph(suggestions: Iterable[LinkSuggestion]) -> Graph:
    """Grafo RDF con una ``dt:SuggestedLink`` por sugerencia."""
    graph = new_graph()
    graph.bind("sug", SUGGESTION_BASE)
    for suggestion in suggestions:
        add_suggestion(graph, suggestion)
    return graph


def load_precomputed(path: Path = DEFAULT_PRECOMPUTED) -> Graph:
    """Lee las sugerencias precalculadas; si el fichero no existe, avisa y da un grafo vacío."""
    graph = new_graph()
    graph.bind("sug", SUGGESTION_BASE)
    if not path.is_file():
        logger.warning("No hay sugerencias precalculadas en %s.", path)
        return graph
    graph.parse(path, format="turtle")
    return graph


@dataclass(frozen=True)
class SuggestionRun:
    """Resultado de generar sugerencias: el grafo y de dónde salieron."""

    graph: Graph
    origin: str
    """``"copilot"`` si las generó el modelo o ``"precalculadas"`` si se cargaron del fichero."""


def generate_suggestions(
    artifacts: Sequence[Artifact],
    explicit_links: Iterable[Link],
    *,
    suggester: LinkSuggester | None = None,
    precomputed: Path = DEFAULT_PRECOMPUTED,
    fallback: bool = True,
) -> SuggestionRun:
    """Propone enlaces para los pares sin enlace explícito (RF-12).

    Sin ``suggester`` se usa el Copilot SDK con las credenciales del entorno. Si no hay
    credenciales, o el SDK no está disponible, se cargan las sugerencias precalculadas (RF-15).
    Con ``fallback=False`` el error ``CopilotUnavailableError`` se propaga.
    """
    if suggester is None:
        settings = settings_from_env()
        if not settings.has_credentials:
            logger.info("Sin credenciales del Copilot SDK: se cargan las precalculadas.")
            return SuggestionRun(load_precomputed(precomputed), "precalculadas")
        suggester = CopilotLinkSuggester(settings)

    candidates = build_candidate_pairs(
        [a for a in artifacts if isinstance(a, Requirement)],
        [a for a in artifacts if isinstance(a, Part)],
        [a for a in artifacts if isinstance(a, TestCase)],
        explicit_links,
    )
    try:
        suggestions = suggester.suggest(candidates)
    except CopilotUnavailableError as exc:
        if not fallback:
            raise
        logger.warning("%s Se cargan las sugerencias precalculadas.", exc)
        return SuggestionRun(load_precomputed(precomputed), "precalculadas")

    pending = [s for s in suggestions if s.status is SuggestionStatus.PENDING]
    return SuggestionRun(suggestions_to_graph(pending), "copilot")


class GraphStore(Protocol):
    """Lo que se necesita del almacén para publicar las sugerencias (``FusekiClient``)."""

    def put_graph(self, graph_uri: str, data: Graph | str) -> None: ...


def publish_suggestions(store: GraphStore, graph: Graph) -> None:
    """Reemplaza el grafo ``suggestions`` del almacén. Nunca escribe en ``main`` (RF-14)."""
    store.put_graph(SUGGESTIONS_GRAPH, graph)


def _extract_suggestion_link(graph: Graph, node: URIRef) -> Link:
    """Valida que ``node`` sea un ``dt:SuggestedLink`` en ``graph`` y devuelve su ``Link``."""
    if (node, RDF.type, DT.SuggestedLink) not in graph:
        raise ValueError(f"La sugerencia <{node}> no existe en el grafo suggestions.")

    subj = graph.value(node, RDF.subject)
    pred = graph.value(node, RDF.predicate)
    obj = graph.value(node, RDF.object)
    if (
        not isinstance(subj, URIRef)
        or not isinstance(pred, URIRef)
        or not isinstance(obj, URIRef)
        or pred not in _KIND_OF_PROPERTY
    ):
        raise ValueError(f"La sugerencia <{node}> no tiene una terna OSLC válida.")

    return Link(
        source=id_from_uri(str(subj)),
        kind=_KIND_OF_PROPERTY[pred],
        target=id_from_uri(str(obj)),
    )


def _require_pending(graph: Graph, node: URIRef) -> None:
    """Comprueba que la sugerencia esté pendiente antes de aceptar o rechazar."""
    status = graph.value(node, DT.status)
    if status is not None and str(status) != SuggestionStatus.PENDING.value:
        raise ValueError(
            f"La sugerencia <{node}> ya está {status}; solo se revisan las pendientes."
        )


def accept_suggestion_in_graphs(
    main_graph: Graph,
    suggestions_graph: Graph,
    suggestion_uri: str | URIRef,
) -> Link:
    """Marca la sugerencia como ``accepted`` y copia su enlace al grafo ``main`` (RF-16, RF-17)."""
    node = suggestion_uri if isinstance(suggestion_uri, URIRef) else URIRef(str(suggestion_uri))
    link = _extract_suggestion_link(suggestions_graph, node)
    _require_pending(suggestions_graph, node)

    subj = URIRef(artifact_uri(link.source))
    pred = _PROPERTY_OF_KIND[link.kind]
    obj = URIRef(artifact_uri(link.target))

    suggestions_graph.remove((node, DT.status, None))
    suggestions_graph.add((node, DT.status, Literal(SuggestionStatus.ACCEPTED.value)))
    main_graph.add((subj, pred, obj))
    return link


def reject_suggestion_in_graphs(
    suggestions_graph: Graph,
    suggestion_uri: str | URIRef,
) -> Link:
    """Marca la sugerencia como ``rejected`` sin modificar el grafo ``main`` (RF-18)."""
    node = suggestion_uri if isinstance(suggestion_uri, URIRef) else URIRef(str(suggestion_uri))
    link = _extract_suggestion_link(suggestions_graph, node)
    _require_pending(suggestions_graph, node)

    suggestions_graph.remove((node, DT.status, None))
    suggestions_graph.add((node, DT.status, Literal(SuggestionStatus.REJECTED.value)))
    return link
