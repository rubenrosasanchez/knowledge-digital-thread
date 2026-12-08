"""Lógica de revisión de sugerencias (aceptar/rechazar) para la interfaz Streamlit (E7)."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

from rdflib import Graph, URIRef
from rdflib.namespace import DCTERMS, RDF

from dt.linking.suggester import SuggestionStatus
from dt.linking.suggestions_rdf import (
    accept_suggestion_in_graphs,
    reject_suggestion_in_graphs,
)
from dt.model import InvalidIdentifierError, Link, id_from_uri
from dt.store.client import MAIN_GRAPH, SUGGESTIONS_GRAPH, FusekiClient
from dt.ui.explorer import DT, RELATION_LABELS


@dataclass(frozen=True)
class SuggestionItem:
    """Sugerencia de enlace lista para mostrar y revisar en la interfaz."""

    uri: str
    source_id: str
    source_title: str
    relation: str
    target_id: str
    target_title: str
    status: str
    confidence: float | None = None
    rationale: str = ""

    @property
    def is_pending(self) -> bool:
        return self.status == SuggestionStatus.PENDING.value


def _artifact_title(graph: Graph, uri: URIRef, fallback_id: str) -> str:
    title = graph.value(uri, DCTERMS.title)
    return str(title) if title is not None and str(title).strip() else fallback_id


def _safe_id(uri: URIRef) -> str | None:
    try:
        return id_from_uri(str(uri))
    except InvalidIdentifierError:
        return None


_STATUS_ORDER = {
    SuggestionStatus.PENDING.value: 0,
    SuggestionStatus.ACCEPTED.value: 1,
    SuggestionStatus.REJECTED.value: 2,
}


def list_suggestions(
    main_graph: Graph,
    suggestions_graph: Graph | None,
) -> list[SuggestionItem]:
    """Devuelve todas las sugerencias de ``suggestions_graph`` ordenadas por estado y confianza."""
    if suggestions_graph is None:
        return []

    items: list[SuggestionItem] = []
    sug_nodes = sorted(
        (
            node
            for node in suggestions_graph.subjects(RDF.type, DT.SuggestedLink)
            if isinstance(node, URIRef)
        ),
        key=str,
    )
    for sug_node in sug_nodes:
        subj = suggestions_graph.value(sug_node, RDF.subject)
        pred = suggestions_graph.value(sug_node, RDF.predicate)
        obj = suggestions_graph.value(sug_node, RDF.object)
        if (
            not isinstance(subj, URIRef)
            or not isinstance(pred, URIRef)
            or not isinstance(obj, URIRef)
        ):
            continue

        src_id = _safe_id(subj)
        tgt_id = _safe_id(obj)
        rel_name = RELATION_LABELS.get(pred)
        if src_id is None or tgt_id is None or rel_name is None:
            continue

        status_raw = suggestions_graph.value(sug_node, DT.status)
        status = str(status_raw) if status_raw is not None else SuggestionStatus.PENDING.value

        conf_raw = suggestions_graph.value(sug_node, DT.confidence)
        try:
            confidence = float(str(conf_raw)) if conf_raw is not None else None
        except ValueError:
            confidence = None

        rat_raw = suggestions_graph.value(sug_node, DT.rationale)
        rationale = str(rat_raw) if rat_raw is not None else ""

        items.append(
            SuggestionItem(
                uri=str(sug_node),
                source_id=src_id,
                source_title=_artifact_title(main_graph, subj, src_id),
                relation=rel_name,
                target_id=tgt_id,
                target_title=_artifact_title(main_graph, obj, tgt_id),
                status=status,
                confidence=confidence,
                rationale=rationale,
            )
        )

    items.sort(
        key=lambda item: (
            _STATUS_ORDER.get(item.status, 99),
            -(item.confidence if item.confidence is not None else -1.0),
            item.source_id,
            item.target_id,
        )
    )
    return items


def accept_suggestion(
    main_graph: Graph,
    suggestions_graph: Graph,
    suggestion_uri: str,
    *,
    use_fuseki: bool = False,
    fuseki_client: FusekiClient | None = None,
    main_graph_uri: str = MAIN_GRAPH,
    suggestions_graph_uri: str = SUGGESTIONS_GRAPH,
) -> Link:
    """Acepta una sugerencia, copia su enlace a ``main`` y sincroniza Fuseki si procede (RF-37)."""
    link = accept_suggestion_in_graphs(main_graph, suggestions_graph, suggestion_uri)
    if use_fuseki and fuseki_client is not None:
        fuseki_client.put_graph(main_graph_uri, main_graph)
        fuseki_client.put_graph(suggestions_graph_uri, suggestions_graph)
    return link


def reject_suggestion(
    suggestions_graph: Graph,
    suggestion_uri: str,
    *,
    use_fuseki: bool = False,
    fuseki_client: FusekiClient | None = None,
    suggestions_graph_uri: str = SUGGESTIONS_GRAPH,
) -> Link:
    """Rechaza una sugerencia sin alterar ``main`` y actualiza ``suggestions`` (RF-38)."""
    link = reject_suggestion_in_graphs(suggestions_graph, suggestion_uri)
    if use_fuseki and fuseki_client is not None:
        fuseki_client.put_graph(suggestions_graph_uri, suggestions_graph)
    return link


def suggestion_card_html(item: SuggestionItem) -> str:
    """Construye el HTML de la tarjeta de sugerencia escapando los campos de texto."""
    conf_badge = escape(f"{item.confidence:.0%}" if item.confidence is not None else "—")
    return (
        '<div class="suggestion-card">'
        f"<strong><code>{escape(item.source_id)}</code></strong> ({escape(item.source_title)}) "
        f"&rarr; <code>{escape(item.relation)}</code> &rarr; "
        f"<strong><code>{escape(item.target_id)}</code></strong> ({escape(item.target_title)})"
        f"<br/><small>Confianza: <strong>{conf_badge}</strong></small>"
        "</div>"
    )
