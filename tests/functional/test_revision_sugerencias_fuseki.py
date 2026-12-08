"""Pruebas funcionales de aceptación y rechazo de sugerencias contra Fuseki real (E7)."""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from rdflib import Literal, URIRef

from dt.core import ingest, validate
from dt.linking.suggestions_rdf import load_precomputed
from dt.mapping import DT, OSLC_RM
from dt.store.client import FusekiClient
from dt.ui.suggestions_review import (
    accept_suggestion,
    list_suggestions,
    reject_suggestion,
)

pytestmark = pytest.mark.functional


@pytest.fixture
def grafos(fuseki: FusekiClient, dt, monkeypatch) -> Iterator[tuple[str, str]]:
    """URIs de un grafo main y otro suggestions exclusivos de la prueba."""
    monkeypatch.chdir(dt.repositorio)
    prefijo = f"urn:dt:test:{uuid.uuid4()}"
    main_uri, suggestions_uri = f"{prefijo}:main", f"{prefijo}:suggestions"
    yield main_uri, suggestions_uri
    fuseki.delete_graph(main_uri)
    fuseki.delete_graph(suggestions_uri)


@pytest.mark.req("RF-16", "RF-17", "RF-18", "RF-37", "RF-38")
def test_aceptar_y_rechazar_sugerencias_en_fuseki(
    dt,
    fuseki: FusekiClient,
    grafos: tuple[str, str],
) -> None:
    main_uri, suggestions_uri = grafos
    ingest(fuseki, ["data/con-defectos"], graph_uri=main_uri)
    fuseki.put_graph(suggestions_uri, load_precomputed())

    main_antes = fuseki.get_graph(main_uri)
    total_antes = len(main_antes)
    informe_antes = validate(fuseki, main_uri)
    items = list_suggestions(main_antes, fuseki.get_graph(suggestions_uri))

    sug_aceptar = next(
        (it for it in items if it.source_id == "REQ-004" and it.target_id == "PART-Radio"),
        items[0],
    )
    sug_rechazar = next(it for it in items if it.uri != sug_aceptar.uri)

    accept_suggestion(
        main_antes,
        fuseki.get_graph(suggestions_uri),
        sug_aceptar.uri,
        use_fuseki=True,
        fuseki_client=fuseki,
        main_graph_uri=main_uri,
        suggestions_graph_uri=suggestions_uri,
    )
    reject_suggestion(
        fuseki.get_graph(suggestions_uri),
        sug_rechazar.uri,
        use_fuseki=True,
        fuseki_client=fuseki,
        suggestions_graph_uri=suggestions_uri,
    )

    main_despues = fuseki.get_graph(main_uri)
    sug_despues = fuseki.get_graph(suggestions_uri)

    assert len(main_despues) == total_antes + 1
    if sug_aceptar.source_id == "REQ-004" and sug_aceptar.target_id == "PART-Radio":
        assert (
            URIRef("https://w3id.org/kdt/id/req/REQ-004"),
            OSLC_RM.satisfiedBy,
            URIRef("https://w3id.org/kdt/id/part/PART-Radio"),
        ) in main_despues

    assert sug_despues.value(URIRef(sug_aceptar.uri), DT.status) == Literal("accepted")
    assert sug_despues.value(URIRef(sug_rechazar.uri), DT.status) == Literal("rejected")

    restantes = [
        str(sug_despues.value(node, DT.status))
        for node in sug_despues.subjects(DT.status, None)
        if str(node) not in {sug_aceptar.uri, sug_rechazar.uri}
    ]
    assert restantes and all(estado == "pending" for estado in restantes)

    informe_despues = validate(fuseki, main_uri)
    assert len(informe_despues.violations) < len(informe_antes.violations)
