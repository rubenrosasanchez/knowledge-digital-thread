"""Pruebas unitarias de la lógica del explorador del grafo (E5)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF

from dt.model import ArtifactKind
from dt.ui.explorer import (
    DEFAULT_EXAMPLE_GRAPH,
    DT,
    KIND_COLORS,
    OSLC_QM,
    OSLC_RM,
    available_data_sources,
    build_cytoscape_elements,
    build_cytoscape_stylesheet,
    build_sample_suggestions_graph,
    compute_traceability_chain,
    get_node_details,
    load_explorer_data,
    load_ttl_graph,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
GROUND_TRUTH_CSV = REPO_ROOT / "data" / "ground-truth.csv"
CONSULTAS_ESPERADAS_JSON = REPO_ROOT / "data" / "referencia" / "consultas-esperadas.json"

REQ = Namespace("https://w3id.org/kdt/id/req/")
PART = Namespace("https://w3id.org/kdt/id/part/")
TC = Namespace("https://w3id.org/kdt/id/tc/")


def _grafo_caso_estudio(columna_explicito: str) -> Graph:
    grafo = Graph()
    nodos: dict[str, tuple[URIRef, URIRef]] = {}

    def registrar(art_id: str) -> URIRef:
        if art_id not in nodos:
            if art_id.startswith("REQ-"):
                nodos[art_id] = (REQ[art_id], OSLC_RM.Requirement)
            elif art_id.startswith("PART-"):
                nodos[art_id] = (PART[art_id], DT.Part)
            else:
                nodos[art_id] = (TC[art_id], OSLC_QM.TestCase)
            uri, clase = nodos[art_id]
            grafo.add((uri, RDF.type, clase))
            grafo.add((uri, DCTERMS.identifier, Literal(art_id)))
        return nodos[art_id][0]

    with GROUND_TRUTH_CSV.open(encoding="utf-8", newline="") as fh:
        for fila in csv.DictReader(fh):
            origen_uri = registrar(fila["origen"])
            destino_uri = registrar(fila["destino"])
            if fila[columna_explicito] != "si":
                continue
            if fila["relacion"] == "satisfiedBy":
                grafo.add((origen_uri, OSLC_RM.satisfiedBy, destino_uri))
            elif fila["relacion"] == "validatesRequirement":
                grafo.add((origen_uri, OSLC_QM.validatesRequirement, destino_uri))

    return grafo


@pytest.mark.req("RF-33")
def test_nodos_coloreados_por_tipo_en_grafo_ejemplo() -> None:
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    explorer = load_explorer_data(main_graph)

    assert len(explorer.nodes) == 13
    assert explorer.nodes["REQ-001"].kind is ArtifactKind.REQUIREMENT
    assert explorer.nodes["PART-Battery"].kind is ArtifactKind.PART
    assert explorer.nodes["TC-07"].kind is ArtifactKind.TEST_CASE

    elements = build_cytoscape_elements(explorer)
    node_elements = [el for el in elements if "source" not in el["data"]]
    assert len(node_elements) == 13

    by_id = {el["data"]["id"]: el for el in node_elements}
    assert by_id["REQ-001"]["classes"] == "requirement"
    assert by_id["PART-Battery"]["classes"] == "part"
    assert by_id["TC-07"]["classes"] == "test_case"

    stylesheet = build_cytoscape_stylesheet()
    styles_by_selector = {entry["selector"]: entry["style"] for entry in stylesheet}
    assert (
        styles_by_selector[".requirement"]["background-color"]
        == (KIND_COLORS[ArtifactKind.REQUIREMENT])
    )
    assert styles_by_selector[".part"]["background-color"] == KIND_COLORS[ArtifactKind.PART]
    assert (
        styles_by_selector[".test_case"]["background-color"]
        == (KIND_COLORS[ArtifactKind.TEST_CASE])
    )


@pytest.mark.req("RF-33")
def test_detalle_vecinos_y_cadena_directa_al_seleccionar_nodo() -> None:
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    explorer = load_explorer_data(main_graph)

    details = get_node_details(explorer, "REQ-001")
    assert details is not None
    assert details.node.id == "REQ-001"
    assert details.node.kind is ArtifactKind.REQUIREMENT
    assert details.node.title == "Autonomía mínima"
    assert details.node.source_file == "data/requisitos.reqif"

    neighbor_ids = {nb.node_id for nb in details.neighbors}
    assert neighbor_ids == {"PART-Battery", "TC-07"}
    assert details.chain_node_ids == ["PART-Battery", "REQ-001", "TC-07"]

    chain_nodes, chain_edges = compute_traceability_chain(explorer, "REQ-001")
    assert chain_nodes == {"REQ-001", "PART-Battery", "TC-07"}
    assert chain_edges == {
        "REQ-001->PART-Battery:satisfiedBy",
        "TC-07->REQ-001:validatesRequirement",
    }

    elements = build_cytoscape_elements(explorer, selected_id="REQ-001")
    by_id = {el["data"]["id"]: el for el in elements}
    assert "highlighted" in by_id["REQ-001"]["classes"]
    assert "highlighted" in by_id["PART-Battery"]["classes"]
    assert "highlighted" in by_id["TC-07"]["classes"]
    assert "dimmed" in by_id["REQ-002"]["classes"]
    assert "highlighted" in by_id["REQ-001->PART-Battery:satisfiedBy"]["classes"]
    assert "dimmed" in by_id["REQ-002->PART-Frame:satisfiedBy"]["classes"]


@pytest.mark.req("RF-33")
def test_cadena_directa_coincide_con_q1_en_caso_de_estudio() -> None:
    esperadas = json.loads(CONSULTAS_ESPERADAS_JSON.read_text(encoding="utf-8"))
    q1 = esperadas["con-defectos"]["Q1"]
    req_id = q1["parametro"]

    grafo = _grafo_caso_estudio("explicito_con_defectos")
    explorer = load_explorer_data(grafo)

    details = get_node_details(explorer, req_id)
    assert details is not None

    partes_cadena = sorted(
        nb.node_id for nb in details.neighbors if nb.node_kind is ArtifactKind.PART
    )
    pruebas_cadena = sorted(
        nb.node_id for nb in details.neighbors if nb.node_kind is ArtifactKind.TEST_CASE
    )
    assert partes_cadena == q1["partes"]
    assert pruebas_cadena == q1["pruebas"]

    chain_nodes, _ = compute_traceability_chain(explorer, req_id)
    assert chain_nodes == {req_id, *q1["partes"], *q1["pruebas"]}
    assert "REQ-006" not in chain_nodes


@pytest.mark.req("RF-34")
def test_enlaces_sugeridos_con_linea_discontinua_y_deduplicados() -> None:
    main_graph = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
    sug_graph = build_sample_suggestions_graph()

    dup_uri = URIRef("https://w3id.org/kdt/id/suggestion/1-dup")
    sug_graph.add((dup_uri, RDF.type, DT.SuggestedLink))
    sug_graph.add((dup_uri, RDF.subject, REQ["REQ-004"]))
    sug_graph.add((dup_uri, RDF.predicate, OSLC_RM.satisfiedBy))
    sug_graph.add((dup_uri, RDF.object, PART["PART-Radio"]))
    sug_graph.add((dup_uri, DT.confidence, Literal(0.84)))
    sug_graph.add((dup_uri, DT.status, Literal("pending")))

    accepted_uri = URIRef("https://w3id.org/kdt/id/suggestion/accepted-1")
    sug_graph.add((accepted_uri, RDF.type, DT.SuggestedLink))
    sug_graph.add((accepted_uri, RDF.subject, REQ["REQ-005"]))
    sug_graph.add((accepted_uri, RDF.predicate, OSLC_RM.satisfiedBy))
    sug_graph.add((accepted_uri, RDF.object, PART["PART-Radio"]))
    sug_graph.add((accepted_uri, DT.confidence, Literal(0.77)))
    sug_graph.add((accepted_uri, DT.rationale, Literal("Aceptada por ingeniería.")))
    sug_graph.add((accepted_uri, DT.status, Literal("accepted")))

    rejected_uri = URIRef("https://w3id.org/kdt/id/suggestion/rejected-1")
    sug_graph.add((rejected_uri, RDF.type, DT.SuggestedLink))
    sug_graph.add((rejected_uri, RDF.subject, TC["TC-12"]))
    sug_graph.add((rejected_uri, RDF.predicate, OSLC_QM.validatesRequirement))
    sug_graph.add((rejected_uri, RDF.object, REQ["REQ-001"]))
    sug_graph.add((rejected_uri, DT.status, Literal("rejected")))

    explorer = load_explorer_data(main_graph, sug_graph)
    elements = build_cytoscape_elements(explorer)
    edge_elements = [el for el in elements if "source" in el["data"]]
    edge_ids = [el["data"]["id"] for el in edge_elements]
    assert len(edge_ids) == len(set(edge_ids))

    by_id = {el["data"]["id"]: el for el in edge_elements}
    assert "suggested" in by_id["sug:REQ-004->PART-Radio:satisfiedBy"]["classes"]
    assert by_id["sug:REQ-004->PART-Radio:satisfiedBy"]["data"]["suggested"] is True
    assert "suggested" in by_id["sug:TC-12->REQ-005:validatesRequirement"]["classes"]

    assert "confirmed" in by_id["acc:REQ-005->PART-Radio:satisfiedBy"]["classes"]
    assert by_id["acc:REQ-005->PART-Radio:satisfiedBy"]["data"]["suggested"] is False
    assert "confirmed" in by_id["REQ-001->PART-Battery:satisfiedBy"]["classes"]

    assert not any("TC-12->REQ-001" in edge_id for edge_id in by_id)

    stylesheet = build_cytoscape_stylesheet()
    styles_by_selector = {entry["selector"]: entry["style"] for entry in stylesheet}
    assert styles_by_selector[".suggested"]["line-style"] == "dashed"
    assert styles_by_selector[".confirmed"]["line-style"] == "solid"


@pytest.mark.req("RF-33")
def test_fuentes_disponibles_segun_existencia_de_ejemplo(tmp_path: Path) -> None:
    missing = tmp_path / "no-existe.ttl"
    assert available_data_sources(fuseki_ok=True, example_path=missing) == ["Almacén Fuseki"]
    assert available_data_sources(fuseki_ok=False, example_path=missing) == []

    sources_local = available_data_sources(fuseki_ok=True, example_path=DEFAULT_EXAMPLE_GRAPH)
    assert sources_local == ["Grafo de ejemplo (local)", "Almacén Fuseki"]


@pytest.mark.req("RF-33")
def test_nodo_inexistente_devuelve_none_y_cadena_vacia() -> None:
    explorer = load_explorer_data(Graph())
    assert get_node_details(explorer, "REQ-999") is None
    assert compute_traceability_chain(explorer, "REQ-999") == (set(), set())
