"""Construcción de datos, estilos y consultas de detalle para el explorador del grafo."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF

from dt.model import ArtifactKind, InvalidIdentifierError, id_from_uri

DT = Namespace("https://w3id.org/kdt/def#")
OSLC_QM = Namespace("http://open-services.net/ns/qm#")
OSLC_RM = Namespace("http://open-services.net/ns/rm#")

DEFAULT_EXAMPLE_GRAPH = Path(__file__).resolve().parents[3] / "tests/fixtures/grafo-ejemplo.ttl"

KIND_CLASSES: dict[URIRef, ArtifactKind] = {
    OSLC_RM.Requirement: ArtifactKind.REQUIREMENT,
    DT.Part: ArtifactKind.PART,
    OSLC_QM.TestCase: ArtifactKind.TEST_CASE,
}

KIND_LABELS: dict[ArtifactKind, str] = {
    ArtifactKind.REQUIREMENT: "Requisito",
    ArtifactKind.PART: "Parte",
    ArtifactKind.TEST_CASE: "Caso de prueba",
}

KIND_COLORS: dict[ArtifactKind, str] = {
    ArtifactKind.REQUIREMENT: "#3B82F6",
    ArtifactKind.PART: "#10B981",
    ArtifactKind.TEST_CASE: "#F59E0B",
}

RELATION_LABELS: dict[URIRef, str] = {
    OSLC_RM.satisfiedBy: "satisfiedBy",
    OSLC_QM.validatesRequirement: "validatesRequirement",
}


@dataclass(frozen=True)
class ExplorerNode:
    """Nodo del grafo visual."""

    id: str
    uri: str
    kind: ArtifactKind
    title: str
    description: str = ""
    source_file: str = ""

    @property
    def css_class(self) -> str:
        return self.kind.name.lower()


@dataclass(frozen=True)
class ExplorerEdge:
    """Arista del grafo visual (confirmada o sugerida por IA)."""

    id: str
    source: str
    target: str
    relation: str
    suggested: bool = False
    status: str = "confirmed"
    confidence: float | None = None
    rationale: str = ""


@dataclass
class ExplorerGraph:
    """Modelo completo listo para renderizar en el explorador."""

    nodes: dict[str, ExplorerNode] = field(default_factory=dict)
    edges: list[ExplorerEdge] = field(default_factory=list)


@dataclass(frozen=True)
class NeighborInfo:
    """Vecino directo de un nodo seleccionado."""

    node_id: str
    node_title: str
    node_kind: ArtifactKind
    relation: str
    direction: str
    suggested: bool
    confidence: float | None = None
    rationale: str = ""


@dataclass(frozen=True)
class NodeDetails:
    """Información mostrada en el panel lateral al seleccionar un nodo."""

    node: ExplorerNode
    neighbors: list[NeighborInfo]
    chain_node_ids: list[str]


def available_data_sources(
    fuseki_ok: bool,
    example_path: Path = DEFAULT_EXAMPLE_GRAPH,
) -> list[str]:
    """Devuelve las fuentes de datos disponibles manteniendo el grafo de ejemplo por defecto."""
    options: list[str] = []
    if example_path.exists():
        options.append("Grafo de ejemplo (local)")
    if fuseki_ok:
        options.append("Almacén Fuseki")
    return options


def load_ttl_graph(path: Path = DEFAULT_EXAMPLE_GRAPH) -> Graph:
    """Carga un fichero Turtle en un grafo RDF en memoria."""
    graph = Graph()
    graph.parse(path, format="turtle")
    return graph


def build_sample_suggestions_graph() -> Graph:
    """Construye sugerencias pendientes de ejemplo coherentes con ``grafo-ejemplo.ttl``."""
    graph = Graph()
    suggestions = [
        (
            URIRef("https://w3id.org/kdt/id/suggestion/1"),
            URIRef("https://w3id.org/kdt/id/req/REQ-004"),
            OSLC_RM.satisfiedBy,
            URIRef("https://w3id.org/kdt/id/part/PART-Radio"),
            0.84,
            "El aterrizaje automático por pérdida de enlace depende del subsistema de radio.",
            "pending",
        ),
        (
            URIRef("https://w3id.org/kdt/id/suggestion/2"),
            URIRef("https://w3id.org/kdt/id/tc/TC-12"),
            OSLC_QM.validatesRequirement,
            URIRef("https://w3id.org/kdt/id/req/REQ-005"),
            0.91,
            "La prueba evalúa el comportamiento con viento de 40 km/h definido en REQ-005.",
            "pending",
        ),
    ]
    for node, subj, pred, obj, conf, rationale, status in suggestions:
        graph.add((node, RDF.type, DT.SuggestedLink))
        graph.add((node, RDF.subject, subj))
        graph.add((node, RDF.predicate, pred))
        graph.add((node, RDF.object, obj))
        graph.add((node, DT.confidence, Literal(conf)))
        graph.add((node, DT.rationale, Literal(rationale)))
        graph.add((node, DT.status, Literal(status)))
    return graph


def _literal_str(graph: Graph, subject: URIRef, predicate: URIRef) -> str:
    value = graph.value(subject, predicate)
    return str(value) if value is not None else ""


def _resolve_id(uri: URIRef) -> str | None:
    try:
        return id_from_uri(str(uri))
    except InvalidIdentifierError:
        return None


def load_explorer_data(
    main_graph: Graph,
    suggestions_graph: Graph | None = None,
) -> ExplorerGraph:
    """Extrae nodos y aristas (confirmadas y sugeridas) desde grafos ``rdflib``."""
    nodes: dict[str, ExplorerNode] = {}
    for rdf_class, kind in KIND_CLASSES.items():
        for subject in main_graph.subjects(RDF.type, rdf_class):
            if not isinstance(subject, URIRef):
                continue
            art_id = _literal_str(main_graph, subject, DCTERMS.identifier) or _resolve_id(subject)
            if not art_id:
                continue
            title = _literal_str(main_graph, subject, DCTERMS.title) or art_id
            description = _literal_str(main_graph, subject, DCTERMS.description)
            source_file = _literal_str(main_graph, subject, DT.sourceFile)
            nodes[art_id] = ExplorerNode(
                id=art_id,
                uri=str(subject),
                kind=kind,
                title=title,
                description=description,
                source_file=source_file,
            )

    edges: list[ExplorerEdge] = []
    seen_confirmed: set[tuple[str, str, str]] = set()

    for predicate, rel_name in RELATION_LABELS.items():
        for subj, obj in main_graph.subject_objects(predicate):
            if not isinstance(subj, URIRef) or not isinstance(obj, URIRef):
                continue
            src_id = _resolve_id(subj)
            tgt_id = _resolve_id(obj)
            if src_id in nodes and tgt_id in nodes:
                key = (src_id, rel_name, tgt_id)
                if key not in seen_confirmed:
                    seen_confirmed.add(key)
                    edges.append(
                        ExplorerEdge(
                            id=f"{src_id}->{tgt_id}:{rel_name}",
                            source=src_id,
                            target=tgt_id,
                            relation=rel_name,
                            suggested=False,
                            status="confirmed",
                        )
                    )

    if suggestions_graph is not None:
        seen_suggestions: set[tuple[str, str, str]] = set()
        sug_nodes = sorted(
            (
                node
                for node in suggestions_graph.subjects(RDF.type, DT.SuggestedLink)
                if isinstance(node, URIRef)
            ),
            key=str,
        )
        for sug_node in sug_nodes:
            status = _literal_str(suggestions_graph, sug_node, DT.status) or "pending"
            if status == "rejected":
                continue
            subj = suggestions_graph.value(sug_node, RDF.subject)
            pred = suggestions_graph.value(sug_node, RDF.predicate)
            obj = suggestions_graph.value(sug_node, RDF.object)
            if (
                not isinstance(subj, URIRef)
                or not isinstance(pred, URIRef)
                or not isinstance(obj, URIRef)
            ):
                continue
            src_id = _resolve_id(subj)
            tgt_id = _resolve_id(obj)
            rel_name = RELATION_LABELS.get(pred)
            if src_id not in nodes or tgt_id not in nodes or rel_name is None:
                continue

            sug_key = (src_id, rel_name, tgt_id)
            if sug_key in seen_suggestions:
                continue

            is_pending = status == "pending"
            if not is_pending and sug_key in seen_confirmed:
                continue

            seen_suggestions.add(sug_key)
            conf_raw = suggestions_graph.value(sug_node, DT.confidence)
            confidence = float(str(conf_raw)) if conf_raw is not None else None
            rationale = _literal_str(suggestions_graph, sug_node, DT.rationale)
            edge_prefix = "sug" if is_pending else "acc"
            edges.append(
                ExplorerEdge(
                    id=f"{edge_prefix}:{src_id}->{tgt_id}:{rel_name}",
                    source=src_id,
                    target=tgt_id,
                    relation=rel_name,
                    suggested=is_pending,
                    status=status,
                    confidence=confidence,
                    rationale=rationale,
                )
            )

    nodes_sorted = dict(sorted(nodes.items()))
    edges_sorted = sorted(edges, key=lambda edge: edge.id)
    return ExplorerGraph(nodes=nodes_sorted, edges=edges_sorted)


def compute_traceability_chain(
    explorer: ExplorerGraph,
    start_id: str,
) -> tuple[set[str], set[str]]:
    """Calcula los nodos y aristas directamente enlazados con ``start_id`` (como Q1)."""
    if start_id not in explorer.nodes:
        return set(), set()

    visited_nodes: set[str] = {start_id}
    visited_edges: set[str] = set()

    for edge in explorer.edges:
        if edge.source == start_id or edge.target == start_id:
            visited_edges.add(edge.id)
            other = edge.target if edge.source == start_id else edge.source
            visited_nodes.add(other)

    # Recorrido completo en ambos sentidos (reservado para la pantalla de Impacto en E6):
    # from collections import deque
    # queue: deque[str] = deque([start_id])
    # while queue:
    #     current = queue.popleft()
    #     for edge in explorer.edges:
    #         if edge.source == current or edge.target == current:
    #             visited_edges.add(edge.id)
    #             other = edge.target if edge.source == current else edge.source
    #             if other not in visited_nodes:
    #                 visited_nodes.add(other)
    #                 queue.append(other)

    return visited_nodes, visited_edges


def get_node_details(explorer: ExplorerGraph, node_id: str) -> NodeDetails | None:
    """Obtiene los detalles, vecinos directos y cadena resaltada de ``node_id``."""
    node = explorer.nodes.get(node_id)
    if node is None:
        return None

    neighbors: list[NeighborInfo] = []
    for edge in explorer.edges:
        if edge.source == node_id and edge.target in explorer.nodes:
            other = explorer.nodes[edge.target]
            neighbors.append(
                NeighborInfo(
                    node_id=other.id,
                    node_title=other.title,
                    node_kind=other.kind,
                    relation=edge.relation,
                    direction="saliente",
                    suggested=edge.suggested,
                    confidence=edge.confidence,
                    rationale=edge.rationale,
                )
            )
        elif edge.target == node_id and edge.source in explorer.nodes:
            other = explorer.nodes[edge.source]
            neighbors.append(
                NeighborInfo(
                    node_id=other.id,
                    node_title=other.title,
                    node_kind=other.kind,
                    relation=edge.relation,
                    direction="entrante",
                    suggested=edge.suggested,
                    confidence=edge.confidence,
                    rationale=edge.rationale,
                )
            )

    chain_nodes, _ = compute_traceability_chain(explorer, node_id)
    return NodeDetails(
        node=node,
        neighbors=neighbors,
        chain_node_ids=sorted(chain_nodes),
    )


def build_cytoscape_elements(
    explorer: ExplorerGraph,
    selected_id: str | None = None,
) -> list[dict[str, Any]]:
    """Convierte ``ExplorerGraph`` al formato de elementos de ``st-cytoscape``."""
    has_selection = selected_id is not None and selected_id in explorer.nodes
    chain_nodes, chain_edges = (
        compute_traceability_chain(explorer, selected_id)
        if has_selection and selected_id is not None
        else (set(), set())
    )

    elements: list[dict[str, Any]] = []
    for node in explorer.nodes.values():
        classes = [node.css_class]
        if has_selection:
            classes.append("highlighted" if node.id in chain_nodes else "dimmed")
        elements.append(
            {
                "data": {
                    "id": node.id,
                    "label": f"{node.id}\n{node.title}",
                    "kind": node.css_class,
                },
                "selected": node.id == selected_id,
                "classes": " ".join(classes),
            }
        )

    for edge in explorer.edges:
        classes = ["suggested" if edge.suggested else "confirmed"]
        if has_selection:
            classes.append("highlighted" if edge.id in chain_edges else "dimmed")
        label = (
            f"{edge.relation} ({edge.confidence:.0%})"
            if edge.suggested and edge.confidence is not None
            else edge.relation
        )
        elements.append(
            {
                "data": {
                    "id": edge.id,
                    "source": edge.source,
                    "target": edge.target,
                    "label": label,
                    "suggested": edge.suggested,
                },
                "classes": " ".join(classes),
            }
        )

    return elements


def build_cytoscape_stylesheet() -> list[dict[str, Any]]:
    """Devuelve la hoja de estilos de Cytoscape adaptada al tema azul oscuro."""
    return [
        {
            "selector": "node",
            "style": {
                "label": "data(label)",
                "text-wrap": "wrap",
                "text-valign": "bottom",
                "text-halign": "center",
                "text-margin-y": 6,
                "font-size": "11px",
                "font-weight": "600",
                "width": 44,
                "height": 44,
                "color": "#F8FAFC",
                "text-background-color": "#090F1E",
                "text-background-opacity": 0.9,
                "text-background-padding": "3px",
                "text-background-shape": "roundrectangle",
            },
        },
        {
            "selector": ".requirement",
            "style": {
                "background-color": KIND_COLORS[ArtifactKind.REQUIREMENT],
                "shape": "round-rectangle",
            },
        },
        {
            "selector": ".part",
            "style": {
                "background-color": KIND_COLORS[ArtifactKind.PART],
                "shape": "ellipse",
            },
        },
        {
            "selector": ".test_case",
            "style": {
                "background-color": KIND_COLORS[ArtifactKind.TEST_CASE],
                "shape": "diamond",
            },
        },
        {
            "selector": "edge",
            "style": {
                "label": "data(label)",
                "curve-style": "bezier",
                "target-arrow-shape": "triangle",
                "font-size": "9px",
                "width": 2,
                "color": "#CBD5E1",
                "text-background-color": "#060A14",
                "text-background-opacity": 0.85,
                "text-background-padding": "2px",
                "text-rotation": "none",
            },
        },
        {
            "selector": ".confirmed",
            "style": {
                "line-style": "solid",
                "line-color": "#64748B",
                "target-arrow-color": "#64748B",
            },
        },
        {
            "selector": ".suggested",
            "style": {
                "line-style": "dashed",
                "line-dash-pattern": [6, 4],
                "line-color": "#A855F7",
                "target-arrow-color": "#A855F7",
            },
        },
        {
            "selector": ".highlighted",
            "style": {
                "border-width": 3,
                "border-color": "#38BDF8",
                "line-width": 3,
                "opacity": 1,
            },
        },
        {
            "selector": ".dimmed",
            "style": {
                "opacity": 0.22,
            },
        },
        {
            "selector": ":selected",
            "style": {
                "border-width": 4,
                "border-color": "#F43F5E",
            },
        },
    ]
