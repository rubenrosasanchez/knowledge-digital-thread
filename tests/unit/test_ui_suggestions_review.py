"""Pruebas unitarias de aceptación y rechazo de sugerencias en Streamlit (E7)."""

from __future__ import annotations

import pytest
from rdflib import Graph, Literal, URIRef
from rdflib.compare import isomorphic

from dt.linking import (
    LinkSuggestion,
    SuggestionStatus,
    accept_suggestion_in_graphs,
    reject_suggestion_in_graphs,
    suggestions_to_graph,
)
from dt.linking.suggestions_rdf import suggestion_uri
from dt.mapping import DT, OSLC_QM, OSLC_RM
from dt.model import Link, LinkKind
from dt.store.client import MAIN_GRAPH, SUGGESTIONS_GRAPH
from dt.ui.explorer import (
    DEFAULT_EXAMPLE_GRAPH,
    build_cytoscape_elements,
    build_sample_suggestions_graph,
    load_explorer_data,
    load_ttl_graph,
)
from dt.ui.suggestions_review import (
    SuggestionItem,
    accept_suggestion,
    list_suggestions,
    reject_suggestion,
    suggestion_card_html,
)


class _FakeFusekiStore:
    def __init__(self, main_graph: Graph, suggestions_graph: Graph) -> None:
        self.graphs: dict[str, Graph] = {
            MAIN_GRAPH: main_graph,
            SUGGESTIONS_GRAPH: suggestions_graph,
        }
        self.put_history: list[str] = []

    def put_graph(self, graph_uri: str, data: Graph | str) -> None:
        self.put_history.append(graph_uri)
        turtle = data.serialize(format="turtle") if isinstance(data, Graph) else data
        parsed = Graph()
        parsed.parse(data=turtle, format="turtle")
        self.graphs[graph_uri] = parsed

    def get_graph(self, graph_uri: str) -> Graph:
        return self.graphs.get(graph_uri, Graph())


@pytest.mark.req("RF-16", "RF-17", "RF-37")
def test_aceptar_sugerencia_cambia_estado_y_copia_a_main() -> None:
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    suggestions_graph = build_sample_suggestions_graph()

    items_before = list_suggestions(main_graph, suggestions_graph)
    assert len(items_before) == 2
    assert all(item.status == "pending" for item in items_before)

    target_item = next(item for item in items_before if item.source_id == "REQ-004")
    expected_triple = (
        URIRef("https://w3id.org/kdt/id/req/REQ-004"),
        OSLC_RM.satisfiedBy,
        URIRef("https://w3id.org/kdt/id/part/PART-Radio"),
    )
    assert expected_triple not in main_graph

    accepted_link = accept_suggestion(main_graph, suggestions_graph, target_item.uri)
    assert accepted_link == Link(
        source="REQ-004",
        kind=LinkKind.SATISFIED_BY,
        target="PART-Radio",
    )

    # El estado en suggestions pasa a accepted y el enlace aparece en main
    assert suggestions_graph.value(URIRef(target_item.uri), DT.status) == Literal("accepted")
    assert expected_triple in main_graph

    # La segunda sugerencia sigue pendiente y no entra en main
    other_triple = (
        URIRef("https://w3id.org/kdt/id/tc/TC-12"),
        OSLC_QM.validatesRequirement,
        URIRef("https://w3id.org/kdt/id/req/REQ-005"),
    )
    assert other_triple not in main_graph

    # En el explorador la aceptada pasa a continua (confirmed) y la pendiente sigue discontinua
    explorer = load_explorer_data(main_graph, suggestions_graph)
    elements = build_cytoscape_elements(explorer)
    edge_classes = {el["data"]["id"]: el["classes"] for el in elements if "source" in el["data"]}
    assert "confirmed" in edge_classes["REQ-004->PART-Radio:satisfiedBy"]
    assert "suggested" not in edge_classes["REQ-004->PART-Radio:satisfiedBy"]
    assert "suggested" in edge_classes["sug:TC-12->REQ-005:validatesRequirement"]


@pytest.mark.req("RF-18", "RF-38")
def test_rechazar_sugerencia_cambia_estado_y_no_altera_main() -> None:
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    main_snapshot = Graph()
    for triple in main_graph:
        main_snapshot.add(triple)

    suggestions_graph = build_sample_suggestions_graph()
    items = list_suggestions(main_graph, suggestions_graph)
    target_item = next(item for item in items if item.source_id == "TC-12")

    rejected_link = reject_suggestion(suggestions_graph, target_item.uri)
    assert rejected_link == Link(
        source="TC-12",
        kind=LinkKind.VALIDATES_REQUIREMENT,
        target="REQ-005",
    )

    assert suggestions_graph.value(URIRef(target_item.uri), DT.status) == Literal("rejected")
    assert isomorphic(main_graph, main_snapshot)

    # En el explorador deja de dibujarse la sugerencia rechazada
    explorer = load_explorer_data(main_graph, suggestions_graph)
    edge_ids = {edge.id for edge in explorer.edges}
    assert "sug:TC-12->REQ-005:validatesRequirement" not in edge_ids
    assert "TC-12->REQ-005:validatesRequirement" not in edge_ids


@pytest.mark.req("RF-37", "RF-38")
def test_sincronizacion_con_fuseki_al_aceptar_y_rechazar() -> None:
    sug_a = LinkSuggestion(
        link=Link(source="REQ-002", kind=LinkKind.SATISFIED_BY, target="PART-Motors"),
        confidence=0.81,
        rationale="Los motores aportan el empuje necesario.",
        status=SuggestionStatus.PENDING,
    )
    sug_b = LinkSuggestion(
        link=Link(source="TC-08", kind=LinkKind.VALIDATES_REQUIREMENT, target="REQ-002"),
        confidence=0.74,
        rationale="La prueba mide la carga máxima.",
        status=SuggestionStatus.PENDING,
    )
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    suggestions_graph = suggestions_to_graph([sug_a, sug_b])
    store = _FakeFusekiStore(main_graph, suggestions_graph)

    # Rechazar sug_b solo escribe en SUGGESTIONS_GRAPH y no toca MAIN_GRAPH
    reject_suggestion(
        suggestions_graph,
        str(suggestion_uri(sug_b)),
        use_fuseki=True,
        fuseki_client=store,  # type: ignore[arg-type]
    )
    assert store.put_history == [SUGGESTIONS_GRAPH]
    assert store.get_graph(SUGGESTIONS_GRAPH).value(suggestion_uri(sug_b), DT.status) == Literal(
        "rejected"
    )

    # Aceptar sug_a escribe en MAIN_GRAPH y en SUGGESTIONS_GRAPH
    store.put_history.clear()
    accept_suggestion(
        main_graph,
        suggestions_graph,
        str(suggestion_uri(sug_a)),
        use_fuseki=True,
        fuseki_client=store,  # type: ignore[arg-type]
    )
    assert store.put_history == [MAIN_GRAPH, SUGGESTIONS_GRAPH]
    assert (
        URIRef("https://w3id.org/kdt/id/req/REQ-002"),
        OSLC_RM.satisfiedBy,
        URIRef("https://w3id.org/kdt/id/part/PART-Motors"),
    ) in store.get_graph(MAIN_GRAPH)
    assert store.get_graph(SUGGESTIONS_GRAPH).value(suggestion_uri(sug_a), DT.status) == Literal(
        "accepted"
    )


def test_sugerencia_inexistente_lanza_error_sin_modificar_grafos() -> None:
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    suggestions_graph = build_sample_suggestions_graph()

    with pytest.raises(ValueError):
        accept_suggestion_in_graphs(
            main_graph,
            suggestions_graph,
            "https://w3id.org/kdt/id/suggestion/no-existe",
        )

    with pytest.raises(ValueError):
        reject_suggestion_in_graphs(
            suggestions_graph,
            "https://w3id.org/kdt/id/suggestion/no-existe",
        )


@pytest.mark.req("RF-16", "RF-17", "RF-18")
def test_aceptar_dos_veces_lanza_error() -> None:
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    suggestions_graph = build_sample_suggestions_graph()
    item = list_suggestions(main_graph, suggestions_graph)[0]

    accept_suggestion_in_graphs(main_graph, suggestions_graph, item.uri)
    with pytest.raises(ValueError, match="accepted"):
        accept_suggestion_in_graphs(main_graph, suggestions_graph, item.uri)


@pytest.mark.req("RF-16", "RF-18")
def test_rechazar_sugerencia_aceptada_lanza_error_y_no_altera_main() -> None:
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    suggestions_graph = build_sample_suggestions_graph()
    item = list_suggestions(main_graph, suggestions_graph)[0]

    accept_suggestion_in_graphs(main_graph, suggestions_graph, item.uri)
    main_snapshot = Graph()
    for triple in main_graph:
        main_snapshot.add(triple)

    with pytest.raises(ValueError, match="accepted"):
        reject_suggestion_in_graphs(suggestions_graph, item.uri)

    assert suggestions_graph.value(URIRef(item.uri), DT.status) == Literal("accepted")
    assert isomorphic(main_graph, main_snapshot)


def test_suggestion_card_html_escapa_html() -> None:
    item = SuggestionItem(
        uri="https://w3id.org/kdt/id/suggestion/test",
        source_id="REQ-004",
        source_title="<b>NEGRITA</b><img src=x>",
        relation="satisfiedBy",
        target_id="PART-Radio",
        target_title="<script>alert(1)</script>",
        status="pending",
        confidence=0.84,
    )
    rendered = suggestion_card_html(item)
    assert "&lt;img src=x&gt;" in rendered
    assert "<img" not in rendered
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered
    assert "<script>" not in rendered
