"""Interfaz web en Streamlit: explorador, sugerencias IA, cobertura, impacto y recarga."""

from __future__ import annotations

import streamlit as st
from rdflib import Graph
from st_cytoscape import cytoscape

from dt import __version__
from dt.store.client import MAIN_GRAPH, SUGGESTIONS_GRAPH, FusekiClient, FusekiError
from dt.store.health import fuseki_is_up, fuseki_url
from dt.ui.coverage_impact import (
    build_coverage_report,
    build_impact_cytoscape_elements,
    build_impact_report,
    build_impact_stylesheet,
    format_coverage_matrix_records,
    format_impacted_records,
    reingest_data,
)
from dt.ui.explorer import (
    DEFAULT_EXAMPLE_GRAPH,
    KIND_LABELS,
    available_data_sources,
    build_cytoscape_elements,
    build_cytoscape_stylesheet,
    build_sample_suggestions_graph,
    get_node_details,
    load_explorer_data,
    load_ttl_graph,
)
from dt.ui.suggestions_review import (
    SuggestionItem,
    accept_suggestion,
    list_suggestions,
    reject_suggestion,
)

CUSTOM_CSS = """
<style>
    .stApp {
        background: radial-gradient(circle at top right, #0E1A33 0%, #060A14 60%);
    }
    section[data-testid="stSidebar"] {
        background-color: #090F1E;
        border-right: 1px solid #1E293B;
    }
    .legend-card {
        background-color: #0F172A;
        border: 1px solid #1E293B;
        border-radius: 10px;
        padding: 12px 14px;
        display: flex;
        flex-direction: column;
        gap: 10px;
    }
    .legend-row {
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 0.88rem;
        color: #E2E8F0;
    }
    .legend-meta {
        display: flex;
        flex-direction: column;
        line-height: 1.25;
    }
    .legend-code {
        font-family: monospace;
        font-size: 0.74rem;
        color: #94A3B8;
    }
    .shape-req {
        width: 15px;
        height: 15px;
        background-color: #3B82F6;
        border-radius: 4px;
        flex-shrink: 0;
    }
    .shape-part {
        width: 15px;
        height: 15px;
        background-color: #10B981;
        border-radius: 50%;
        flex-shrink: 0;
    }
    .shape-tc {
        width: 12px;
        height: 12px;
        background-color: #F59E0B;
        transform: rotate(45deg);
        margin: 0 2px;
        flex-shrink: 0;
    }
    .line-confirmed {
        width: 22px;
        border-top: 2.5px solid #94A3B8;
        flex-shrink: 0;
    }
    .line-suggested {
        width: 22px;
        border-top: 2.5px dashed #A855F7;
        flex-shrink: 0;
    }
    .gap-alert {
        background-color: rgba(239, 68, 68, 0.14);
        border: 1px solid #EF4444;
        border-left: 5px solid #EF4444;
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 8px;
        color: #FCA5A5;
    }
    .suggestion-card {
        background-color: #0F172A;
        border: 1px solid #1E293B;
        border-left: 4px solid #A855F7;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 10px;
    }
</style>
"""

LEGEND_HTML = """
<div class="legend-card">
  <div class="legend-row">
    <span class="shape-req"></span>
    <div class="legend-meta">
      <strong>Requisito</strong>
      <span class="legend-code">oslc_rm:Requirement</span>
    </div>
  </div>
  <div class="legend-row">
    <span class="shape-part"></span>
    <div class="legend-meta">
      <strong>Parte</strong>
      <span class="legend-code">dt:Part</span>
    </div>
  </div>
  <div class="legend-row">
    <span class="shape-tc"></span>
    <div class="legend-meta">
      <strong>Caso de prueba</strong>
      <span class="legend-code">oslc_qm:TestCase</span>
    </div>
  </div>
  <hr style="border-color: #1E293B; margin: 2px 0;" />
  <div class="legend-row">
    <span class="line-confirmed"></span>
    <span>Enlace confirmado</span>
  </div>
  <div class="legend-row">
    <span class="line-suggested"></span>
    <span>Sugerencia IA (pendiente)</span>
  </div>
</div>
"""


def _ensure_local_graphs(reset: bool = False) -> tuple[Graph, Graph]:
    if (
        reset
        or "local_main_graph" not in st.session_state
        or "local_suggestions_graph" not in st.session_state
    ):
        st.session_state["local_main_graph"] = load_ttl_graph(DEFAULT_EXAMPLE_GRAPH)
        st.session_state["local_suggestions_graph"] = build_sample_suggestions_graph()
    return st.session_state["local_main_graph"], st.session_state["local_suggestions_graph"]


def _load_graphs(source_mode: str, include_suggestions: bool) -> tuple[Graph, Graph]:
    if source_mode == "Almacén Fuseki":
        client = FusekiClient(fuseki_url())
        main_graph = client.get_graph(MAIN_GRAPH)
        sug_graph = client.get_graph(SUGGESTIONS_GRAPH)
        return main_graph, sug_graph

    _ = include_suggestions
    return _ensure_local_graphs(reset=False)


def _handle_accept(
    item: SuggestionItem,
    main_graph: Graph,
    suggestions_graph: Graph,
    source_mode: str,
    url: str,
) -> None:
    use_fuseki = source_mode == "Almacén Fuseki"
    client = FusekiClient(url) if use_fuseki else None
    accept_suggestion(
        main_graph,
        suggestions_graph,
        item.uri,
        use_fuseki=use_fuseki,
        fuseki_client=client,
    )
    st.session_state["review_feedback"] = (
        f"Sugerencia aceptada: {item.source_id} ({item.relation}) → {item.target_id} "
        "añadida al grafo main."
    )


def _handle_reject(
    item: SuggestionItem,
    suggestions_graph: Graph,
    source_mode: str,
    url: str,
) -> None:
    use_fuseki = source_mode == "Almacén Fuseki"
    client = FusekiClient(url) if use_fuseki else None
    reject_suggestion(
        suggestions_graph,
        item.uri,
        use_fuseki=use_fuseki,
        fuseki_client=client,
    )
    st.session_state["review_feedback"] = (
        f"Sugerencia rechazada: {item.source_id} ({item.relation}) → {item.target_id}."
    )


def _render_explorer(
    main_graph: Graph,
    suggestions_graph: Graph,
    include_suggestions: bool,
    source_mode: str,
    url: str,
) -> None:
    visible_suggestions = suggestions_graph if include_suggestions else None
    explorer = load_explorer_data(main_graph, visible_suggestions)
    if not explorer.nodes:
        st.warning("El grafo seleccionado no contiene artefactos para mostrar.")
        return

    pending_by_pair: dict[tuple[str, str, str], SuggestionItem] = {
        (item.source_id, item.relation, item.target_id): item
        for item in list_suggestions(main_graph, suggestions_graph)
        if item.is_pending
    }

    node_ids = list(explorer.nodes.keys())
    current_selected: str | None = st.session_state.get("selected_node_id")
    if current_selected not in explorer.nodes:
        current_selected = None

    last_cyto_nodes: list[str] = st.session_state.get("last_cyto_nodes", [])
    col_graph, col_detail = st.columns([2.2, 1], gap="large")

    with col_graph:
        elements = build_cytoscape_elements(explorer, selected_id=current_selected)
        stylesheet = build_cytoscape_stylesheet()
        selection = cytoscape(
            elements,
            stylesheet,
            layout={
                "name": "breadthfirst",
                "directed": True,
                "fit": True,
                "padding": 32,
                "spacingFactor": 1.35,
            },
            selection_type="single",
            user_zooming_enabled=True,
            user_panning_enabled=True,
            min_zoom=0.35,
            max_zoom=2.5,
            key="explorer_cytoscape",
            height="620px",
        )
        st.caption("Arrastra el lienzo con el ratón para moverte y usa la rueda para hacer zoom.")

        clicked_nodes = selection.get("nodes", []) if isinstance(selection, dict) else []
        if clicked_nodes != last_cyto_nodes:
            st.session_state["last_cyto_nodes"] = clicked_nodes
            if clicked_nodes and clicked_nodes[0] != current_selected:
                st.session_state["selected_node_id"] = clicked_nodes[0]
                st.rerun()

    with col_detail:
        st.subheader("Detalle del artefacto")
        picker_options = ["(Ninguno)"] + node_ids
        picker_index = picker_options.index(current_selected) if current_selected else 0
        picked = st.selectbox(
            "Seleccionar nodo",
            options=picker_options,
            index=picker_index,
        )
        chosen_id = None if picked == "(Ninguno)" else picked
        if chosen_id != current_selected:
            st.session_state["selected_node_id"] = chosen_id
            st.session_state["last_cyto_nodes"] = []
            st.rerun()

        if chosen_id is None:
            st.info("Haz clic en un nodo del grafo o elígelo en el desplegable para ver su cadena.")
            return

        if st.button("Limpiar selección", use_container_width=True):
            st.session_state["selected_node_id"] = None
            st.session_state["last_cyto_nodes"] = []
            st.rerun()

        details = get_node_details(explorer, chosen_id)
        if details is None:
            return

        node = details.node
        st.markdown(f"### `{node.id}` — {node.title}")
        st.markdown(f"**Tipo:** {KIND_LABELS[node.kind]}")
        if node.description:
            st.markdown(f"**Descripción:** {node.description}")
        if node.source_file:
            st.markdown(f"**Fichero de origen:** `{node.source_file}`")

        st.divider()
        st.markdown("**Cadena de trazabilidad resaltada**")
        st.code(" -> ".join(details.chain_node_ids), language="text")

        st.divider()
        st.markdown(f"**Vecinos directos ({len(details.neighbors)})**")
        if not details.neighbors:
            st.caption("Este artefacto no tiene enlaces directos.")
        for idx, nb in enumerate(details.neighbors):
            badge = "Sugerido (pendiente)" if nb.suggested else "Confirmado"
            conf_text = f" · confianza {nb.confidence:.0%}" if nb.confidence is not None else ""
            st.markdown(
                f"- **`{nb.node_id}`** ({nb.node_title}) — `{nb.relation}` "
                f"[{nb.direction}, {badge}{conf_text}]"
            )
            if nb.rationale:
                st.caption(nb.rationale)

            if nb.suggested:
                pair = (
                    (node.id, nb.relation, nb.node_id)
                    if nb.direction == "saliente"
                    else (nb.node_id, nb.relation, node.id)
                )
                sug_item = pending_by_pair.get(pair)
                if sug_item is not None:
                    b_acc, b_rej = st.columns(2)
                    with b_acc:
                        if st.button(
                            "Aceptar",
                            key=f"exp_acc_{idx}_{sug_item.uri}",
                            type="primary",
                            use_container_width=True,
                        ):
                            try:
                                _handle_accept(
                                    sug_item, main_graph, suggestions_graph, source_mode, url
                                )
                                st.rerun()
                            except (FusekiError, ValueError) as exc:
                                st.error(f"No se pudo aceptar la sugerencia: {exc}")
                    with b_rej:
                        if st.button(
                            "Rechazar",
                            key=f"exp_rej_{idx}_{sug_item.uri}",
                            use_container_width=True,
                        ):
                            try:
                                _handle_reject(sug_item, suggestions_graph, source_mode, url)
                                st.rerun()
                            except (FusekiError, ValueError) as exc:
                                st.error(f"No se pudo rechazar la sugerencia: {exc}")


def _render_suggestions(
    main_graph: Graph,
    suggestions_graph: Graph,
    source_mode: str,
    url: str,
) -> None:
    st.subheader("Revisión de enlaces sugeridos por IA")
    items = list_suggestions(main_graph, suggestions_graph)

    pending = [item for item in items if item.status == "pending"]
    accepted = [item for item in items if item.status == "accepted"]
    rejected = [item for item in items if item.status == "rejected"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Pendientes", len(pending))
    c2.metric("Aceptadas (en main)", len(accepted))
    c3.metric("Rechazadas", len(rejected))

    st.divider()
    st.markdown("**Sugerencias pendientes de revisión**")
    if not pending:
        st.info("No hay sugerencias pendientes en el grafo de sugerencias.")
    else:
        for idx, item in enumerate(pending):
            conf_badge = f"{item.confidence:.0%}" if item.confidence is not None else "—"
            col_info, col_actions = st.columns([3.2, 1], gap="medium")
            with col_info:
                st.markdown(
                    f'<div class="suggestion-card">'
                    f"<strong><code>{item.source_id}</code></strong> ({item.source_title}) "
                    f"&rarr; <code>{item.relation}</code> &rarr; "
                    f"<strong><code>{item.target_id}</code></strong> ({item.target_title})"
                    f"<br/><small>Confianza: <strong>{conf_badge}</strong></small>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                if item.rationale:
                    st.caption(f"Justificación: {item.rationale}")
            with col_actions:
                if st.button(
                    "Aceptar",
                    key=f"sug_accept_{idx}_{item.uri}",
                    type="primary",
                    use_container_width=True,
                ):
                    try:
                        _handle_accept(item, main_graph, suggestions_graph, source_mode, url)
                        st.rerun()
                    except (FusekiError, ValueError) as exc:
                        st.error(f"No se pudo aceptar la sugerencia: {exc}")
                if st.button(
                    "Rechazar",
                    key=f"sug_reject_{idx}_{item.uri}",
                    use_container_width=True,
                ):
                    try:
                        _handle_reject(item, suggestions_graph, source_mode, url)
                        st.rerun()
                    except (FusekiError, ValueError) as exc:
                        st.error(f"No se pudo rechazar la sugerencia: {exc}")

    reviewed = accepted + rejected
    if reviewed:
        st.divider()
        st.markdown("**Historial de sugerencias revisadas**")
        records = [
            {
                "Origen": f"{item.source_id} — {item.source_title}",
                "Relación": item.relation,
                "Destino": f"{item.target_id} — {item.target_title}",
                "Confianza": f"{item.confidence:.0%}" if item.confidence is not None else "—",
                "Estado": "Aceptada" if item.status == "accepted" else "Rechazada",
            }
            for item in reviewed
        ]
        st.dataframe(records, use_container_width=True, hide_index=True)


def _render_coverage(main_graph: Graph) -> None:
    st.subheader("Matriz de cobertura y validación SHACL")
    report = build_coverage_report(main_graph)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Requisitos", report.total_requirements)
    m2.metric("Cobertura partes (Q6)", f"{report.satisfied_pct:.1f}%", f"{report.satisfied_count}")
    m3.metric("Cobertura pruebas (Q6)", f"{report.verified_pct:.1f}%", f"{report.verified_count}")
    m4.metric("Huecos SHACL", report.gap_count)

    st.divider()
    st.markdown("**Matriz requisito × (partes, casos de prueba)**")
    records = format_coverage_matrix_records(report)
    if records:

        def _style_gap_row(row: object) -> list[str]:
            hueco_val = str(getattr(row, "get", lambda *_: "")("Hueco SHACL", ""))
            if hueco_val and hueco_val != "OK":
                return ["background-color: rgba(239, 68, 68, 0.22); color: #FECACA;"] * len(row)
            return [""] * len(row)

        try:
            import pandas as pd

            df = pd.DataFrame(records)
            styled = df.style.apply(_style_gap_row, axis=1)
            st.dataframe(styled, use_container_width=True, hide_index=True)
        except ImportError:
            st.dataframe(records, use_container_width=True, hide_index=True)
    else:
        st.info("No hay requisitos en el grafo actual.")

    st.divider()
    st.markdown("**Huecos detectados por SHACL**")
    if not report.violations:
        st.success("No se han encontrado violaciones SHACL en el grafo.")
    else:
        for violation in report.violations:
            st.markdown(
                f'<div class="gap-alert"><strong>{violation.nodo}</strong> '
                f"(<code>{violation.shape}</code>): {violation.mensaje}</div>",
                unsafe_allow_html=True,
            )


def _render_impact(
    main_graph: Graph,
    suggestions_graph: Graph,
    include_suggestions: bool,
) -> None:
    st.subheader("Análisis de impacto ante cambios (Q5)")
    visible_suggestions = suggestions_graph if include_suggestions else None
    explorer = load_explorer_data(main_graph, visible_suggestions)
    if not explorer.nodes:
        st.warning("El grafo seleccionado no contiene artefactos para analizar impacto.")
        return

    node_ids = list(explorer.nodes.keys())
    if (
        "impact_source_id" not in st.session_state
        or st.session_state["impact_source_id"] not in explorer.nodes
    ):
        st.session_state["impact_source_id"] = node_ids[0]

    active_source: str = st.session_state["impact_source_id"]

    if (
        "impact_candidate_id" not in st.session_state
        or st.session_state["impact_candidate_id"] not in explorer.nodes
    ):
        st.session_state["impact_candidate_id"] = active_source

    candidate_id: str = st.session_state["impact_candidate_id"]

    col_ctrl, col_info = st.columns([1.4, 1], gap="large")
    with col_ctrl:
        picked = st.selectbox(
            "Artefacto candidato",
            options=node_ids,
            index=node_ids.index(candidate_id),
        )
        if picked != candidate_id:
            st.session_state["impact_candidate_id"] = picked
            st.session_state["impact_last_cyto_nodes"] = []
            st.rerun()

        if (
            st.button(
                "Marcar como modificado",
                type="primary",
                use_container_width=True,
            )
            and active_source != candidate_id
        ):
            st.session_state["impact_source_id"] = candidate_id
            st.rerun()

    impact = build_impact_report(main_graph, explorer, active_source)

    with col_info:
        st.markdown(f"**Artefacto marcado como modificado:** `{impact.source_id}`")
        st.metric("Artefactos afectados", len(impact.affected_ids))

    last_cyto_nodes: list[str] = st.session_state.get("impact_last_cyto_nodes", [])
    col_graph, col_list = st.columns([2, 1], gap="large")
    with col_graph:
        elements = build_impact_cytoscape_elements(explorer, impact)
        stylesheet = build_impact_stylesheet(build_cytoscape_stylesheet())
        selection = cytoscape(
            elements,
            stylesheet,
            layout={
                "name": "breadthfirst",
                "directed": True,
                "fit": True,
                "padding": 32,
                "spacingFactor": 1.35,
            },
            selection_type="single",
            user_zooming_enabled=True,
            user_panning_enabled=True,
            min_zoom=0.35,
            max_zoom=2.5,
            key="impact_cytoscape",
            height="540px",
        )
        st.caption(
            "Haz clic en un nodo para elegirlo como candidato y pulsa «Marcar como modificado»."
        )

        clicked_nodes = selection.get("nodes", []) if isinstance(selection, dict) else []
        if clicked_nodes != last_cyto_nodes:
            st.session_state["impact_last_cyto_nodes"] = clicked_nodes
            if (
                clicked_nodes
                and clicked_nodes[0] in explorer.nodes
                and clicked_nodes[0] != candidate_id
            ):
                st.session_state["impact_candidate_id"] = clicked_nodes[0]
                st.rerun()

    with col_list:
        st.markdown("**Lista de artefactos afectados**")
        if not impact.affected_nodes:
            st.info("No hay otros artefactos alcanzables desde el elemento modificado.")
        else:
            st.dataframe(
                format_impacted_records(impact),
                use_container_width=True,
                hide_index=True,
            )


def main() -> None:
    st.set_page_config(page_title="Digital Thread — Trazabilidad", layout="wide")
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    st.title("Digital Thread — Trazabilidad del grafo")
    st.caption(f"dt {__version__}")

    url = fuseki_url()
    fuseki_ok = fuseki_is_up(url)
    options = available_data_sources(fuseki_ok)
    if not options:
        st.error(
            f"No hay origen de datos disponible: Fuseki no responde en {url} "
            "y no existe el grafo de ejemplo local."
        )
        return

    with st.sidebar:
        st.header("Navegación")
        screen = st.radio(
            "Pantalla",
            options=["Explorador", "Sugerencias", "Cobertura", "Impacto"],
            index=0,
        )

        st.divider()
        st.header("Origen de datos")
        source_mode = st.radio("Fuente del grafo", options=options, index=0)
        include_suggestions = st.checkbox(
            "Mostrar enlaces sugeridos por IA",
            value=True,
            help="Dibuja con línea discontinua las sugerencias pendientes de revisión.",
        )

        if st.button(
            "Re-ingerir datos",
            use_container_width=True,
            help="Recarga el grafo desde la fuente seleccionada",
        ):
            try:
                use_fuseki = source_mode == "Almacén Fuseki"
                if not use_fuseki:
                    _ensure_local_graphs(reset=True)
                client = FusekiClient(url) if use_fuseki else None
                result = reingest_data(
                    source_path=DEFAULT_EXAMPLE_GRAPH,
                    use_fuseki=use_fuseki,
                    fuseki_client=client,
                )
                st.success(
                    f"Grafo recargado ({result.source_label}): "
                    f"{result.node_count} nodos, {result.edge_count} enlaces."
                )
            except FusekiError as exc:
                st.error(f"Error al recargar desde Fuseki: {exc}")

        st.divider()
        st.subheader("Leyenda")
        st.markdown(LEGEND_HTML, unsafe_allow_html=True)

        st.divider()
        if fuseki_ok:
            st.success(f"Fuseki accesible en {url}")
        else:
            st.info(f"Fuseki no disponible ({url}); usando modo local.")

    feedback = st.session_state.pop("review_feedback", None)
    if feedback:
        st.success(feedback)

    try:
        main_graph, suggestions_graph = _load_graphs(source_mode, include_suggestions)
    except FusekiError as exc:
        st.error(f"Error al consultar Fuseki: {exc}")
        return

    if screen == "Explorador":
        _render_explorer(main_graph, suggestions_graph, include_suggestions, source_mode, url)
    elif screen == "Sugerencias":
        _render_suggestions(main_graph, suggestions_graph, source_mode, url)
    elif screen == "Cobertura":
        _render_coverage(main_graph)
    else:
        _render_impact(main_graph, suggestions_graph, include_suggestions)


if __name__ == "__main__":
    main()
