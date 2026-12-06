"""Pruebas funcionales del cliente de Fuseki contra un Fuseki real.

Usan grafos con nombre propios de la prueba (no ``urn:dt:graph:main`` ni
``urn:dt:graph:suggestions``) para no pisar los datos de la plataforma, y los borran
al terminar.
"""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from rdflib import Graph, Literal, Namespace

from dt.store.client import FusekiClient, FusekiError
from dt.store.health import fuseki_is_up, fuseki_url

pytestmark = pytest.mark.functional

GRAFO_EJEMPLO = Path(__file__).parents[1] / "fixtures" / "grafo-ejemplo.ttl"
EX = Namespace("urn:dt:test:")


@pytest.fixture
def fuseki() -> Iterator[FusekiClient]:
    if not fuseki_is_up(fuseki_url()):
        pytest.skip(f"Fuseki no responde en {fuseki_url()}")
    with FusekiClient() as client:
        yield client


@pytest.fixture
def grafos(fuseki: FusekiClient) -> Iterator[tuple[str, str]]:
    """URIs de un grafo main y otro suggestions exclusivos de la prueba."""
    prefijo = f"urn:dt:test:{uuid.uuid4()}"
    main, suggestions = f"{prefijo}:main", f"{prefijo}:suggestions"
    yield main, suggestions
    fuseki.delete_graph(main)
    fuseki.delete_graph(suggestions)


def _sugerencia() -> Graph:
    graph = Graph()
    graph.add((EX.sugerencia1, EX.propone, Literal("REQ-004 satisfiedBy PART-Motor")))
    return graph


@pytest.mark.req("RF-19")
def test_main_and_suggestions_are_stored_separately(
    fuseki: FusekiClient, grafos: tuple[str, str]
) -> None:
    main, suggestions = grafos
    ejemplo = Graph().parse(GRAFO_EJEMPLO, format="turtle")

    fuseki.put_graph(main, GRAFO_EJEMPLO.read_text(encoding="utf-8"))
    fuseki.put_graph(suggestions, _sugerencia())

    # Graph Store Protocol: cada grafo contiene exactamente lo que se cargó en él.
    assert set(fuseki.get_graph(main)) == set(ejemplo)
    assert set(fuseki.get_graph(suggestions)) == set(_sugerencia())

    # SPARQL sobre cada grafo por separado.
    contar = "SELECT (COUNT(*) AS ?n) WHERE { GRAPH <%s> { ?s ?p ?o } }"
    assert fuseki.query(contar % main) == [{"n": str(len(ejemplo))}]
    assert fuseki.query(contar % suggestions) == [{"n": "1"}]

    requisitos = """
        PREFIX oslc_rm: <http://open-services.net/ns/rm#>
        PREFIX dcterms: <http://purl.org/dc/terms/>
        SELECT ?id WHERE { ?r a oslc_rm:Requirement ; dcterms:identifier ?id } ORDER BY ?id
    """
    ids = [fila["id"] for fila in fuseki.query(requisitos, default_graph=main)]
    assert ids == ["REQ-001", "REQ-002", "REQ-003", "REQ-004", "REQ-005"]
    assert fuseki.query(requisitos, default_graph=suggestions) == []

    assert fuseki.ask(f"ASK {{ GRAPH <{suggestions}> {{ <{EX.sugerencia1}> ?p ?o }} }}")
    assert not fuseki.ask(f"ASK {{ GRAPH <{main}> {{ <{EX.sugerencia1}> ?p ?o }} }}")


@pytest.mark.req("RF-20")
def test_put_replaces_graph_atomically(fuseki: FusekiClient, grafos: tuple[str, str]) -> None:
    main, _ = grafos
    primera = (EX.v1, EX.version, Literal(1))
    segunda = (EX.v2, EX.version, Literal(2))

    fuseki.put_graph(main, f"<{EX.v1}> <{EX.version}> 1 .")
    assert set(fuseki.get_graph(main)) == {primera}

    # Segunda versión con Turtle mal formado: las primeras tripletas son válidas, pero
    # la carga falla y Fuseki debe conservar la primera versión completa.
    mal_formado = f"<{EX.v2}> <{EX.version}> 2 .\n<{EX.roto}> <{EX.p}> ."
    with pytest.raises(FusekiError, match="rechazado"):
        fuseki.put_graph(main, mal_formado)
    assert set(fuseki.get_graph(main)) == {primera}

    # Segunda versión válida: reemplaza el grafo entero, sin restos de la primera.
    fuseki.put_graph(main, f"<{EX.v2}> <{EX.version}> 2 .")
    assert set(fuseki.get_graph(main)) == {segunda}
    assert not fuseki.ask(f"ASK {{ GRAPH <{main}> {{ <{EX.v1}> ?p ?o }} }}")
