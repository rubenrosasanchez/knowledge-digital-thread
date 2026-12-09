"""Cliente de Fuseki: carga de grafos por Graph Store Protocol y consultas SPARQL.

La carga usa el SPARQL 1.1 Graph Store Protocol: un ``PUT`` de Turtle reemplaza el
grafo con nombre completo. Fuseki (TDB2) ejecuta cada ``PUT`` en una transacción,
así que si el Turtle está mal formado rechaza la carga y conserva el contenido
anterior (RF-20). Las consultas se hacen con ``SPARQLWrapper`` contra el endpoint
de solo lectura ``/query``.
"""

from urllib.error import URLError

import httpx
from rdflib import Graph
from SPARQLWrapper import JSON, SPARQLWrapper
from SPARQLWrapper.SPARQLExceptions import SPARQLWrapperException

from dt.store.health import fuseki_url

MAIN_GRAPH = "urn:dt:graph:main"
"""Grafo de trazabilidad consolidado (enlaces explícitos y sugerencias aceptadas)."""

SUGGESTIONS_GRAPH = "urn:dt:graph:suggestions"
"""Enlaces propuestos por la IA, pendientes de revisión."""

DEFAULT_DATASET = "dt"

TURTLE = "text/turtle"


class FusekiError(RuntimeError):
    """Fuseki no está accesible o ha rechazado la operación."""


class FusekiClient:
    """Acceso a un dataset de Fuseki.

    Si no se indica ``base_url`` se toma de :func:`dt.store.health.fuseki_url`. El
    cliente ``httpx`` es inyectable para poder probar el Graph Store Protocol sin red;
    si no se pasa, el cliente crea uno propio y lo cierra en :meth:`close`.
    """

    def __init__(
        self,
        base_url: str | None = None,
        dataset: str = DEFAULT_DATASET,
        client: httpx.Client | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = (base_url or fuseki_url()).rstrip("/")
        self.dataset = dataset
        self.timeout = timeout
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout)

    @property
    def data_url(self) -> str:
        """Endpoint del Graph Store Protocol (lectura y escritura)."""
        return f"{self.base_url}/{self.dataset}/data"

    @property
    def query_url(self) -> str:
        """Endpoint de consultas SPARQL."""
        return f"{self.base_url}/{self.dataset}/query"

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "FusekiClient":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    # --- Graph Store Protocol ---------------------------------------------------------

    def put_graph(self, graph_uri: str, data: Graph | str) -> None:
        """Reemplaza el contenido completo del grafo ``graph_uri``.

        ``data`` puede ser un ``rdflib.Graph`` o un texto Turtle. Lanza
        :class:`FusekiError` si Fuseki rechaza la carga; en ese caso el grafo
        conserva su contenido anterior.
        """
        turtle = data.serialize(format="turtle") if isinstance(data, Graph) else data
        response = self._request(
            "PUT",
            graph_uri,
            content=turtle.encode("utf-8"),
            headers={"Content-Type": f"{TURTLE}; charset=utf-8"},
        )
        if not response.is_success:
            raise FusekiError(
                f"Fuseki ha rechazado la carga del grafo <{graph_uri}> "
                f"(HTTP {response.status_code}): {_resumen(response.text)}"
            )

    def get_graph(self, graph_uri: str) -> Graph:
        """Devuelve el contenido del grafo ``graph_uri`` (vacío si no existe)."""
        response = self._request("GET", graph_uri, headers={"Accept": TURTLE})
        if response.status_code == 404:
            return Graph()
        if not response.is_success:
            raise FusekiError(
                f"No se ha podido leer el grafo <{graph_uri}> "
                f"(HTTP {response.status_code}): {_resumen(response.text)}"
            )
        return Graph().parse(data=response.text, format="turtle")

    def delete_graph(self, graph_uri: str) -> None:
        """Borra el grafo ``graph_uri``. No es un error que no exista."""
        response = self._request("DELETE", graph_uri)
        if not response.is_success and response.status_code != 404:
            raise FusekiError(
                f"No se ha podido borrar el grafo <{graph_uri}> "
                f"(HTTP {response.status_code}): {_resumen(response.text)}"
            )

    def _request(self, method: str, graph_uri: str, **kwargs: object) -> httpx.Response:
        try:
            return self._client.request(
                method, self.data_url, params={"graph": graph_uri}, **kwargs
            )
        except httpx.HTTPError as exc:
            raise FusekiError(f"No se puede conectar con Fuseki en {self.base_url}: {exc}") from exc

    # --- Consultas SPARQL -------------------------------------------------------------

    def query(self, sparql: str, default_graph: str | None = None) -> list[dict[str, str]]:
        """Ejecuta una consulta ``SELECT`` y devuelve una fila por solución.

        Cada fila es un diccionario variable → valor (como texto); las variables sin
        valor en una solución no aparecen. Con ``default_graph`` la consulta se
        restringe a ese grafo con nombre; sin él, el grafo por defecto de Fuseki es
        la unión de todos los grafos.
        """
        result = self._run(sparql, default_graph)
        if "results" not in result:
            raise FusekiError("La consulta no es un SELECT; usa ask() para consultas ASK.")
        return [
            {var: binding["value"] for var, binding in row.items()}
            for row in result["results"]["bindings"]
        ]

    def ask(self, sparql: str, default_graph: str | None = None) -> bool:
        """Ejecuta una consulta ``ASK`` y devuelve su resultado."""
        result = self._run(sparql, default_graph)
        if "boolean" not in result:
            raise FusekiError("La consulta no es un ASK; usa query() para consultas SELECT.")
        return bool(result["boolean"])

    def _run(self, sparql: str, default_graph: str | None) -> dict:
        wrapper = SPARQLWrapper(self.query_url)
        wrapper.setQuery(sparql)
        wrapper.setReturnFormat(JSON)
        wrapper.setTimeout(int(self.timeout))
        if default_graph is not None:
            wrapper.addDefaultGraph(default_graph)
        try:
            return wrapper.queryAndConvert()
        except (SPARQLWrapperException, URLError) as exc:
            raise FusekiError(
                f"Error en la consulta SPARQL contra {self.query_url}: {exc}"
            ) from exc


def _resumen(texto: str, limite: int = 300) -> str:
    """Recorta el cuerpo de una respuesta de error para incluirlo en un mensaje."""
    texto = " ".join(texto.split())
    return texto if len(texto) <= limite else texto[:limite] + "…"
