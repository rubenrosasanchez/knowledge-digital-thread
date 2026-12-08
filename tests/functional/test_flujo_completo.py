"""Recorrido completo (ficheros fuente, RDF, Fuseki, sugerencias, SHACL y consultas) contra Fuseki.

Recorre el camino de la plataforma con el caso de estudio y un Fuseki real: lee los ficheros
fuente, carga el grafo ``main`` por Graph Store Protocol, publica las sugerencias en su grafo
aparte y comprueba que las respuestas a Q1 a Q6 y las violaciones SHACL son las esperadas.
Usa grafos con nombre propio, no ``urn:dt:graph:main`` ni ``urn:dt:graph:suggestions``, para no
pisar los datos de la plataforma, y los borra al terminar.
"""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from rdflib import RDF, Graph
from rdflib.compare import isomorphic

from dt.core import ingest, validate
from dt.linking.copilot import TOKEN_ENV_VARS
from dt.linking.suggestions_rdf import (
    DEFAULT_PRECOMPUTED,
    generate_suggestions,
    publish_suggestions,
)
from dt.mapping import DT
from dt.store.client import SUGGESTIONS_GRAPH, FusekiClient

pytestmark = pytest.mark.functional

VERSION = "con-defectos"
RAIZ = Path(__file__).resolve().parents[2]


class SugerenciasDePrueba:
    """Almacén que redirige el grafo ``suggestions`` a uno exclusivo de la prueba."""

    def __init__(self, fuseki: FusekiClient, grafo: str) -> None:
        self._fuseki = fuseki
        self._grafo = grafo

    def put_graph(self, graph_uri: str, data: Graph | str) -> None:
        assert graph_uri == SUGGESTIONS_GRAPH
        self._fuseki.put_graph(self._grafo, data)


@pytest.fixture
def grafos(fuseki: FusekiClient, dt, monkeypatch) -> Iterator[tuple[str, str]]:
    """URIs de un grafo main y otro suggestions exclusivos de la prueba."""
    monkeypatch.chdir(dt.repositorio)
    prefijo = f"urn:dt:test:{uuid.uuid4()}"
    main, suggestions = f"{prefijo}:main", f"{prefijo}:suggestions"
    yield main, suggestions
    fuseki.delete_graph(main)
    fuseki.delete_graph(suggestions)


@pytest.mark.req("RF-14", "RF-15", "RF-31", "RF-32")
def test_las_sugerencias_precalculadas_no_tocan_el_grafo_validado(
    dt, fuseki: FusekiClient, grafos: tuple[str, str], monkeypatch
) -> None:
    main, suggestions = grafos
    # Sin credenciales se cargan las precalculadas, aunque quien ejecute la prueba tenga token.
    for variable in TOKEN_ENV_VARS:
        monkeypatch.delenv(variable, raising=False)

    lectura = ingest(fuseki, [f"data/{VERSION}"], graph_uri=main)
    validado = fuseki.get_graph(main)
    assert isomorphic(validado, lectura.graph)

    resultado = generate_suggestions(lectura.artifacts, lectura.links)
    assert resultado.origin == "precalculadas"
    publish_suggestions(SugerenciasDePrueba(fuseki, suggestions), resultado.graph)

    # Las sugerencias quedan en su grafo, pendientes de revisión, y no en main (RF-14).
    precalculadas = Graph().parse(DEFAULT_PRECOMPUTED, format="turtle")
    en_fuseki = fuseki.get_graph(suggestions)
    assert isomorphic(en_fuseki, precalculadas)
    nodos = set(en_fuseki.subjects(RDF.type, DT.SuggestedLink))
    assert nodos
    assert {str(estado) for estado in en_fuseki.objects(None, DT.status)} == {"pending"}
    assert not set(fuseki.get_graph(main).subjects(RDF.type, DT.SuggestedLink))
    for nodo in nodos:
        propuesto = (
            en_fuseki.value(nodo, RDF.subject),
            en_fuseki.value(nodo, RDF.predicate),
            en_fuseki.value(nodo, RDF.object),
        )
        assert propuesto not in validado

    # El grafo validado sigue igual y da las respuestas esperadas a Q1 a Q6 y a SHACL.
    assert isomorphic(fuseki.get_graph(main), validado)
    dt.comprobar_consultas(VERSION, "--graph", main)
    informe = validate(fuseki, main)
    assert {(v.shape, v.nodo) for v in informe.violations} == dt.huecos_esperados(VERSION)
