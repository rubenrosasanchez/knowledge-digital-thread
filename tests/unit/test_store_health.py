import httpx
import pytest

from dt.store.health import DEFAULT_FUSEKI_URL, fuseki_is_up, fuseki_url


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_fuseki_is_up_when_ping_succeeds() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text="ok")

    assert fuseki_is_up("http://fuseki:3030/", client=_client(handler))
    assert seen == ["http://fuseki:3030/$/ping"]


def test_fuseki_is_down_on_error_status() -> None:
    assert not fuseki_is_up("http://fuseki:3030", client=_client(lambda r: httpx.Response(503)))


def test_fuseki_is_down_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    assert not fuseki_is_up("http://fuseki:3030", client=_client(handler))


def test_fuseki_url_defaults_to_localhost(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FUSEKI_URL", raising=False)
    assert fuseki_url() == DEFAULT_FUSEKI_URL


def test_fuseki_url_reads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FUSEKI_URL", "http://fuseki:3030/")
    assert fuseki_url() == "http://fuseki:3030"
