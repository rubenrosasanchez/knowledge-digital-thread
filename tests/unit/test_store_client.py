from urllib.error import URLError

import httpx
import pytest
from rdflib import Graph, Literal, URIRef
from SPARQLWrapper.SPARQLExceptions import QueryBadFormed

from dt.store import client as client_module
from dt.store.client import (
    MAIN_GRAPH,
    SUGGESTIONS_GRAPH,
    FusekiClient,
    FusekiError,
)

BASE = "http://fuseki:3030"
TURTLE = '<urn:s> <urn:p> "o" .\n'


def _fuseki(handler) -> FusekiClient:
    return FusekiClient(BASE, client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_graph_constants_match_fuseki_config() -> None:
    assert MAIN_GRAPH == "urn:dt:graph:main"
    assert SUGGESTIONS_GRAPH == "urn:dt:graph:suggestions"


def test_base_url_defaults_to_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FUSEKI_URL", "http://otro:3030/")
    with FusekiClient() as fuseki:
        assert fuseki.data_url == "http://otro:3030/dt/data"
        assert fuseki.query_url == "http://otro:3030/dt/query"


def test_put_graph_sends_turtle_by_gsp() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(201)

    _fuseki(handler).put_graph(MAIN_GRAPH, TURTLE)

    (request,) = seen
    assert request.method == "PUT"
    assert request.url.copy_with(query=None) == f"{BASE}/dt/data"
    assert request.url.params["graph"] == MAIN_GRAPH
    assert request.headers["Content-Type"] == "text/turtle; charset=utf-8"
    assert request.content.decode("utf-8") == TURTLE


def test_put_graph_serializes_rdflib_graph() -> None:
    graph = Graph()
    graph.add((URIRef("urn:s"), URIRef("urn:p"), Literal("ñandú")))
    bodies: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(request.content)
        return httpx.Response(204)

    _fuseki(handler).put_graph(SUGGESTIONS_GRAPH, graph)

    sent = Graph().parse(data=bodies[0].decode("utf-8"), format="turtle")
    assert set(sent) == set(graph)


def test_put_graph_raises_when_fuseki_rejects() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, text="Parse error: [line: 1, col: 5] Bad syntax")

    with pytest.raises(FusekiError, match=r"rechazado.*HTTP 400.*Bad syntax"):
        _fuseki(handler).put_graph(MAIN_GRAPH, "esto no es turtle")


def test_put_graph_raises_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(FusekiError, match="No se puede conectar"):
        _fuseki(handler).put_graph(MAIN_GRAPH, TURTLE)


def test_get_graph_parses_turtle() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, text=TURTLE, headers={"Content-Type": "text/turtle"})

    graph = _fuseki(handler).get_graph(MAIN_GRAPH)

    assert (URIRef("urn:s"), URIRef("urn:p"), Literal("o")) in graph
    assert seen[0].method == "GET"
    assert seen[0].url.params["graph"] == MAIN_GRAPH
    assert seen[0].headers["Accept"] == "text/turtle"


def test_get_graph_returns_empty_when_missing() -> None:
    assert len(_fuseki(lambda r: httpx.Response(404)).get_graph(MAIN_GRAPH)) == 0


def test_get_graph_raises_on_error_status() -> None:
    with pytest.raises(FusekiError, match="HTTP 500"):
        _fuseki(lambda r: httpx.Response(500, text="boom")).get_graph(MAIN_GRAPH)


def test_delete_graph_tolerates_missing_graph() -> None:
    methods: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        methods.append(request.method)
        return httpx.Response(404)

    _fuseki(handler).delete_graph(MAIN_GRAPH)
    assert methods == ["DELETE"]


def test_delete_graph_raises_on_error_status() -> None:
    with pytest.raises(FusekiError, match="HTTP 500"):
        _fuseki(lambda r: httpx.Response(500)).delete_graph(MAIN_GRAPH)


# --- Consultas SPARQL (SPARQLWrapper simulado) ----------------------------------------


class _FakeWrapper:
    """Sustituto de ``SPARQLWrapper`` que registra la configuración y devuelve un JSON fijo."""

    instances: list["_FakeWrapper"] = []
    result: object = None

    def __init__(self, endpoint: str) -> None:
        self.endpoint = endpoint
        self.default_graphs: list[str] = []
        _FakeWrapper.instances.append(self)

    def setQuery(self, query: str) -> None:  # noqa: N802 (API de SPARQLWrapper)
        self.query = query

    def setReturnFormat(self, fmt: str) -> None:  # noqa: N802
        self.fmt = fmt

    def setTimeout(self, timeout: int) -> None:  # noqa: N802
        self.timeout = timeout

    def addDefaultGraph(self, uri: str) -> None:  # noqa: N802
        self.default_graphs.append(uri)

    def queryAndConvert(self) -> object:  # noqa: N802
        if isinstance(_FakeWrapper.result, Exception):
            raise _FakeWrapper.result
        return _FakeWrapper.result


@pytest.fixture
def fake_wrapper(monkeypatch: pytest.MonkeyPatch) -> type[_FakeWrapper]:
    _FakeWrapper.instances = []
    _FakeWrapper.result = None
    monkeypatch.setattr(client_module, "SPARQLWrapper", _FakeWrapper)
    return _FakeWrapper


def _fuseki_sin_red() -> FusekiClient:
    return _fuseki(lambda r: pytest.fail("no debería usar el Graph Store Protocol"))


def test_query_returns_simple_rows(fake_wrapper: type[_FakeWrapper]) -> None:
    fake_wrapper.result = {
        "head": {"vars": ["s", "label"]},
        "results": {
            "bindings": [
                {
                    "s": {"type": "uri", "value": "urn:a"},
                    "label": {"type": "literal", "value": "A"},
                },
                {"s": {"type": "uri", "value": "urn:b"}},
            ]
        },
    }

    rows = _fuseki_sin_red().query("SELECT ?s ?label WHERE { ?s ?p ?o }")

    assert rows == [{"s": "urn:a", "label": "A"}, {"s": "urn:b"}]
    (wrapper,) = fake_wrapper.instances
    assert wrapper.endpoint == f"{BASE}/dt/query"
    assert wrapper.query == "SELECT ?s ?label WHERE { ?s ?p ?o }"
    assert wrapper.fmt == "json"
    assert wrapper.default_graphs == []


def test_query_restricts_to_default_graph(fake_wrapper: type[_FakeWrapper]) -> None:
    fake_wrapper.result = {"head": {"vars": []}, "results": {"bindings": []}}

    assert _fuseki_sin_red().query("SELECT * {}", default_graph=SUGGESTIONS_GRAPH) == []
    assert fake_wrapper.instances[0].default_graphs == [SUGGESTIONS_GRAPH]


def test_ask_returns_boolean(fake_wrapper: type[_FakeWrapper]) -> None:
    fake_wrapper.result = {"head": {}, "boolean": True}
    assert _fuseki_sin_red().ask("ASK { ?s ?p ?o }") is True


def test_query_rejects_ask_result(fake_wrapper: type[_FakeWrapper]) -> None:
    fake_wrapper.result = {"head": {}, "boolean": False}
    with pytest.raises(FusekiError, match="ask"):
        _fuseki_sin_red().query("ASK {}")


def test_ask_rejects_select_result(fake_wrapper: type[_FakeWrapper]) -> None:
    fake_wrapper.result = {"head": {"vars": []}, "results": {"bindings": []}}
    with pytest.raises(FusekiError, match="query"):
        _fuseki_sin_red().ask("SELECT * {}")


@pytest.mark.parametrize("error", [QueryBadFormed("mal"), URLError("refused")])
def test_query_wraps_errors(fake_wrapper: type[_FakeWrapper], error: Exception) -> None:
    fake_wrapper.result = error
    with pytest.raises(FusekiError, match="consulta SPARQL"):
        _fuseki_sin_red().query("SELECT")
