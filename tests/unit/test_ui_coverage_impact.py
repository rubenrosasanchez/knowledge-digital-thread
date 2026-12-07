"""Pruebas unitarias de cobertura, impacto y re-ingesta para Streamlit (E6)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from rdflib import Graph, Literal, Namespace
from rdflib.namespace import DCTERMS, RDF

from dt.store.client import MAIN_GRAPH
from dt.ui.coverage_impact import (
    build_coverage_report,
    build_impact_cytoscape_elements,
    build_impact_report,
    reingest_data,
)
from dt.ui.explorer import (
    DEFAULT_EXAMPLE_GRAPH,
    build_sample_suggestions_graph,
    load_explorer_data,
    load_ttl_graph,
)

KDT = Namespace("https://w3id.org/kdt/id/")
DT = Namespace("https://w3id.org/kdt/def#")
OSLC_RM = Namespace("http://open-services.net/ns/rm#")
OSLC_QM = Namespace("http://open-services.net/ns/qm#")


class _FakeFusekiClient:
    def __init__(self) -> None:
        self.put_calls: list[tuple[str, str]] = []
        self.stored: Graph = Graph()

    def put_graph(self, graph_uri: str, data: Graph | str) -> None:
        turtle = data.serialize(format="turtle") if isinstance(data, Graph) else data
        self.put_calls.append((graph_uri, turtle))
        self.stored = Graph().parse(data=turtle, format="turtle")

    def get_graph(self, graph_uri: str) -> Graph:
        _ = graph_uri
        return self.stored


@pytest.mark.req("RF-35")
def test_matriz_cobertura_huecos_shacl_y_porcentaje(tmp_path: Path) -> None:
    shapes_file = tmp_path / "shapes.ttl"
    shapes_file.write_text(
        """
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix oslc_rm: <http://open-services.net/ns/rm#> .
@prefix oslc_qm: <http://open-services.net/ns/qm#> .
@prefix ex: <https://example.org/shapes#> .

ex:RequirementSatisfiedShape
    a sh:NodeShape ;
    sh:targetClass oslc_rm:Requirement ;
    sh:property [
        sh:path oslc_rm:satisfiedBy ;
        sh:minCount 1 ;
        sh:message "Requisito sin parte que lo satisfaga" ;
    ] .

ex:RequirementVerifiedShape
    a sh:NodeShape ;
    sh:targetClass oslc_rm:Requirement ;
    sh:property [
        sh:path [ sh:inversePath oslc_qm:validatesRequirement ] ;
        sh:minCount 1 ;
        sh:message "Requisito sin caso de prueba que lo verifique" ;
    ] .
""",
        encoding="utf-8",
    )

    graph = Graph()
    req1 = KDT["req/REQ-001"]
    req2 = KDT["req/REQ-002"]
    part1 = KDT["part/PART-1"]
    tc1 = KDT["tc/TC-01"]

    graph.add((req1, RDF.type, OSLC_RM.Requirement))
    graph.add((req1, DCTERMS.identifier, Literal("REQ-001")))
    graph.add((req1, DCTERMS.title, Literal("Requisito cubierto")))
    graph.add((req1, OSLC_RM.satisfiedBy, part1))

    graph.add((req2, RDF.type, OSLC_RM.Requirement))
    graph.add((req2, DCTERMS.identifier, Literal("REQ-002")))
    graph.add((req2, DCTERMS.title, Literal("Requisito con huecos")))

    graph.add((part1, RDF.type, DT.Part))
    graph.add((part1, DCTERMS.identifier, Literal("PART-1")))

    graph.add((tc1, RDF.type, OSLC_QM.TestCase))
    graph.add((tc1, DCTERMS.identifier, Literal("TC-01")))
    graph.add((tc1, OSLC_QM.validatesRequirement, req1))

    report = build_coverage_report(graph, shapes_path=shapes_file)

    assert report.total_requirements == 2
    assert report.satisfied_count == 1
    assert report.verified_count == 1
    assert report.satisfied_pct == 50.0
    assert report.verified_pct == 50.0
    assert report.gap_count == 2

    by_req = {row.requirement_id: row for row in report.rows}
    assert by_req["REQ-001"].parts == ["PART-1"]
    assert by_req["REQ-001"].test_cases == ["TC-01"]
    assert by_req["REQ-001"].has_gap is False

    assert by_req["REQ-002"].parts == []
    assert by_req["REQ-002"].test_cases == []
    assert by_req["REQ-002"].has_gap is True
    assert len(by_req["REQ-002"].violations) == 2


@pytest.mark.req("RF-36")
def test_pantalla_impacto_resalta_artefactos_afectados_y_lista() -> None:
    graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    explorer = load_explorer_data(graph)

    impact = build_impact_report(graph, explorer, "REQ-001")
    assert impact.source_id == "REQ-001"
    assert impact.affected_ids == ["PART-Battery", "TC-07"]
    assert [node.id for node in impact.affected_nodes] == ["PART-Battery", "TC-07"]
    assert impact.highlighted_node_ids == {"REQ-001", "PART-Battery", "TC-07"}

    elements: list[dict[str, Any]] = build_impact_cytoscape_elements(explorer, impact)
    node_elements = {el["data"]["id"]: el for el in elements if "source" not in el["data"]}

    assert "impact-source" in node_elements["REQ-001"]["classes"]
    assert "impacted" in node_elements["PART-Battery"]["classes"]
    assert "impacted" in node_elements["TC-07"]["classes"]
    assert "dimmed" in node_elements["REQ-002"]["classes"]


@pytest.mark.req("RF-36")
def test_impacto_excluye_aristas_sugeridas() -> None:
    graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    suggestions = build_sample_suggestions_graph()
    explorer = load_explorer_data(graph, suggestions)

    suggested_edge_ids = {edge.id for edge in explorer.edges if edge.suggested}
    assert suggested_edge_ids

    impact = build_impact_report(graph, explorer, "REQ-001")
    assert impact.highlighted_edge_ids.isdisjoint(suggested_edge_ids)

    elements = build_impact_cytoscape_elements(explorer, impact)
    edge_elements = {el["data"]["id"]: el for el in elements if "source" in el["data"]}
    for edge_id in suggested_edge_ids:
        assert "impacted" not in edge_elements[edge_id]["classes"]
        assert "dimmed" in edge_elements[edge_id]["classes"]


def test_reingesta_local_y_con_fuseki_no_sobrescribe() -> None:
    local_result = reingest_data(source_path=DEFAULT_EXAMPLE_GRAPH, use_fuseki=False)
    assert local_result.pushed_to_fuseki is False
    assert local_result.node_count == 13
    assert local_result.edge_count > 0

    fake_client = _FakeFusekiClient()
    fake_client.stored = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    fuseki_result = reingest_data(
        source_path=DEFAULT_EXAMPLE_GRAPH,
        use_fuseki=True,
        fuseki_client=fake_client,
        graph_uri=MAIN_GRAPH,
    )
    assert fuseki_result.pushed_to_fuseki is False
    assert fake_client.put_calls == []
    assert fuseki_result.node_count == 13
