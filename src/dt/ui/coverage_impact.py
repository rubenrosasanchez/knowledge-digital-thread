"""Lógica de cobertura SHACL/SPARQL, análisis de impacto y re-ingesta para Streamlit (E6)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF

from dt.model import InvalidIdentifierError, id_from_uri
from dt.queries import ejecutar
from dt.store.client import MAIN_GRAPH, FusekiClient
from dt.ui.explorer import (
    DEFAULT_EXAMPLE_GRAPH,
    ExplorerEdge,
    ExplorerGraph,
    ExplorerNode,
    build_cytoscape_elements,
    load_explorer_data,
    load_ttl_graph,
)
from dt.validation import Violacion, validar

DT = Namespace("https://w3id.org/kdt/def#")
OSLC_QM = Namespace("http://open-services.net/ns/qm#")
OSLC_RM = Namespace("http://open-services.net/ns/rm#")


@dataclass(frozen=True)
class CoverageRow:
    """Fila de la matriz de cobertura para un requisito."""

    requirement_id: str
    title: str
    parts: list[str]
    test_cases: list[str]
    is_satisfied: bool
    is_verified: bool
    has_gap: bool
    violations: list[Violacion] = field(default_factory=list)


@dataclass(frozen=True)
class CoverageReport:
    """Resumen de cobertura (Q6), informe SHACL y matriz requisito × (partes, pruebas)."""

    total_requirements: int
    satisfied_count: int
    verified_count: int
    satisfied_pct: float
    verified_pct: float
    rows: list[CoverageRow]
    violations: list[Violacion]
    gap_count: int


@dataclass(frozen=True)
class ImpactReport:
    """Resultado del análisis de impacto (Q5) al marcar un artefacto como modificado."""

    source_id: str
    affected_ids: list[str]
    affected_nodes: list[ExplorerNode]
    highlighted_node_ids: set[str]
    highlighted_edge_ids: set[str]


@dataclass(frozen=True)
class ReingestResult:
    """Resultado de ejecutar una re-ingesta de datos."""

    graph: Graph
    source_label: str
    node_count: int
    edge_count: int
    pushed_to_fuseki: bool = False


def _node_identifier(graph: Graph, term: URIRef) -> str | None:
    ident = graph.value(term, DCTERMS.identifier)
    if ident is not None:
        return str(ident)
    try:
        return id_from_uri(str(term))
    except InvalidIdentifierError:
        return None


def _to_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _to_int(value: Any, default: int = 0) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def build_coverage_report(
    graph: Graph,
    shapes_path: Path | None = None,
) -> CoverageReport:
    """Construye la matriz de cobertura y el resumen de huecos SHACL sobre ``graph``."""
    violations = validar(graph, shapes_path) if shapes_path is not None else validar(graph)
    violations_by_node: dict[str, list[Violacion]] = {}
    for violation in violations:
        violations_by_node.setdefault(violation.nodo, []).append(violation)

    req_titles: dict[str, str] = {}
    req_parts: dict[str, set[str]] = {}
    req_tests: dict[str, set[str]] = {}

    for req_uri in graph.subjects(RDF.type, OSLC_RM.Requirement):
        if not isinstance(req_uri, URIRef):
            continue
        req_id = _node_identifier(graph, req_uri)
        if not req_id:
            continue
        title = str(graph.value(req_uri, DCTERMS.title) or req_id)
        req_titles[req_id] = title
        req_parts.setdefault(req_id, set())
        req_tests.setdefault(req_id, set())

        for part_uri in graph.objects(req_uri, OSLC_RM.satisfiedBy):
            if isinstance(part_uri, URIRef):
                part_id = _node_identifier(graph, part_uri)
                if part_id:
                    req_parts[req_id].add(part_id)

    for tc_uri, req_uri in graph.subject_objects(OSLC_QM.validatesRequirement):
        if not isinstance(tc_uri, URIRef) or not isinstance(req_uri, URIRef):
            continue
        req_id = _node_identifier(graph, req_uri)
        tc_id = _node_identifier(graph, tc_uri)
        if req_id and tc_id:
            req_titles.setdefault(req_id, req_id)
            req_parts.setdefault(req_id, set())
            req_tests.setdefault(req_id, set()).add(tc_id)

    rows: list[CoverageRow] = []
    for req_id in sorted(req_titles):
        parts = sorted(req_parts.get(req_id, set()))
        tests = sorted(req_tests.get(req_id, set()))
        node_violations = sorted(violations_by_node.get(req_id, []))
        is_satisfied = len(parts) > 0
        is_verified = len(tests) > 0
        has_gap = len(node_violations) > 0 or not is_satisfied or not is_verified
        rows.append(
            CoverageRow(
                requirement_id=req_id,
                title=req_titles[req_id],
                parts=parts,
                test_cases=tests,
                is_satisfied=is_satisfied,
                is_verified=is_verified,
                has_gap=has_gap,
                violations=node_violations,
            )
        )

    q6_rows = ejecutar(graph, "Q6")
    summary = q6_rows[0] if q6_rows else {}

    total_reqs = _to_int(summary.get("requisitos"), default=len(rows))
    satisfied_count = _to_int(
        summary.get("satisfechos"),
        default=sum(1 for row in rows if row.is_satisfied),
    )
    verified_count = _to_int(
        summary.get("verificados"),
        default=sum(1 for row in rows if row.is_verified),
    )

    fallback_sat_pct = round((satisfied_count / total_reqs) * 100, 1) if total_reqs else 0.0
    fallback_ver_pct = round((verified_count / total_reqs) * 100, 1) if total_reqs else 0.0

    satisfied_pct = (
        _to_float(summary.get("porcentaje_satisfechos"), default=fallback_sat_pct)
        if total_reqs
        else 0.0
    )
    verified_pct = (
        _to_float(summary.get("porcentaje_verificados"), default=fallback_ver_pct)
        if total_reqs
        else 0.0
    )

    return CoverageReport(
        total_requirements=total_reqs,
        satisfied_count=satisfied_count,
        verified_count=verified_count,
        satisfied_pct=satisfied_pct,
        verified_pct=verified_pct,
        rows=rows,
        violations=violations,
        gap_count=len(violations),
    )


def build_impact_report(
    graph: Graph,
    explorer: ExplorerGraph,
    source_id: str,
) -> ImpactReport:
    """Calcula los artefactos afectados desde ``source_id`` mediante la consulta ``Q5``."""
    if source_id not in explorer.nodes:
        return ImpactReport(
            source_id=source_id,
            affected_ids=[],
            affected_nodes=[],
            highlighted_node_ids=set(),
            highlighted_edge_ids=set(),
        )

    rows = ejecutar(graph, "Q5", id=source_id)
    affected_ids = sorted(
        {
            str(row["afectado"])
            for row in rows
            if row.get("afectado") and str(row["afectado"]) in explorer.nodes
        }
    )

    highlighted_nodes: set[str] = {source_id, *affected_ids}
    highlighted_edges: set[str] = {
        edge.id
        for edge in explorer.edges
        if edge.source in highlighted_nodes and edge.target in highlighted_nodes
    }

    affected_nodes = [explorer.nodes[node_id] for node_id in affected_ids]
    return ImpactReport(
        source_id=source_id,
        affected_ids=affected_ids,
        affected_nodes=affected_nodes,
        highlighted_node_ids=highlighted_nodes,
        highlighted_edge_ids=highlighted_edges,
    )


def build_impact_cytoscape_elements(
    explorer: ExplorerGraph,
    impact: ImpactReport,
) -> list[dict[str, Any]]:
    """Genera elementos de Cytoscape resaltando el origen, afectados y aristas implicadas."""
    if impact.source_id not in explorer.nodes:
        return build_cytoscape_elements(explorer)

    elements: list[dict[str, Any]] = []
    for node in explorer.nodes.values():
        classes = [node.css_class]
        if node.id == impact.source_id:
            classes.append("impact-source")
        elif node.id in impact.highlighted_node_ids:
            classes.append("impacted")
        else:
            classes.append("dimmed")

        elements.append(
            {
                "data": {
                    "id": node.id,
                    "label": f"{node.id}\n{node.title}",
                    "kind": node.css_class,
                },
                "selected": node.id == impact.source_id,
                "classes": " ".join(classes),
            }
        )

    for edge in explorer.edges:
        classes = ["suggested" if edge.suggested else "confirmed"]
        if edge.id in impact.highlighted_edge_ids:
            classes.append("impacted")
        else:
            classes.append("dimmed")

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


def build_impact_stylesheet(base_stylesheet: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Añade estilos de origen modificado y artefactos afectados sobre la hoja base."""
    extra_styles = [
        {
            "selector": ".impact-source",
            "style": {
                "border-width": 4,
                "border-color": "#EF4444",
                "opacity": 1,
            },
        },
        {
            "selector": ".impacted",
            "style": {
                "border-width": 3,
                "border-color": "#F97316",
                "line-width": 3,
                "opacity": 1,
            },
        },
    ]
    return [*base_stylesheet, *extra_styles]


def reingest_data(
    source_path: Path = DEFAULT_EXAMPLE_GRAPH,
    use_fuseki: bool = False,
    fuseki_client: FusekiClient | None = None,
    graph_uri: str = MAIN_GRAPH,
) -> ReingestResult:
    """Recarga los datos desde el origen configurado y, si procede, sincroniza con Fuseki."""
    graph = load_ttl_graph(source_path)
    pushed = False

    if use_fuseki and fuseki_client is not None:
        fuseki_client.put_graph(graph_uri, graph)
        graph = fuseki_client.get_graph(graph_uri)
        pushed = True

    explorer: ExplorerGraph = load_explorer_data(graph)
    label = f"Fuseki ({graph_uri})" if pushed else str(source_path.name)
    return ReingestResult(
        graph=graph,
        source_label=label,
        node_count=len(explorer.nodes),
        edge_count=len(explorer.edges),
        pushed_to_fuseki=pushed,
    )


def format_coverage_matrix_records(report: CoverageReport) -> list[dict[str, str]]:
    """Convierte las filas de cobertura en registros legibles para tabla o exportación."""
    records: list[dict[str, str]] = []
    for row in report.rows:
        parts_text = ", ".join(row.parts) if row.parts else "— (sin parte)"
        tests_text = ", ".join(row.test_cases) if row.test_cases else "— (sin prueba)"
        if row.violations:
            gaps_text = "; ".join(f"{v.shape}: {v.mensaje}" for v in row.violations)
        elif row.has_gap:
            gaps_text = "Hueco de trazabilidad detectado"
        else:
            gaps_text = "OK"

        records.append(
            {
                "Requisito": f"{row.requirement_id} — {row.title}",
                "Partes": parts_text,
                "Casos de prueba": tests_text,
                "Hueco SHACL": gaps_text,
            }
        )
    return records


def format_impacted_records(
    edges: list[ExplorerEdge], report: ImpactReport
) -> list[dict[str, str]]:
    """Devuelve registros tabulares de los artefactos afectados para la pantalla de impacto."""
    _ = edges
    return [
        {
            "Artefacto": node.id,
            "Tipo": node.kind.value,
            "Título": node.title,
            "Origen": node.source_file or "—",
        }
        for node in report.affected_nodes
    ]
