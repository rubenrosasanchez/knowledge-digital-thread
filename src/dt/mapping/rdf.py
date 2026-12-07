"""Mapeo de los objetos de dominio a RDF (arquitectura 4.3).

Convierte los requisitos, las partes, los casos de prueba y los enlaces de ``dt.model`` en un
``rdflib.Graph`` en memoria con el vocabulario de ``ontology/dt.ttl``:

=================  ==========================================================================
Objeto             Tripletas
=================  ==========================================================================
``Requirement``    ``a oslc_rm:Requirement`` con ``dcterms:identifier``, ``dcterms:title`` y,
                   si tiene texto, ``dcterms:description``
``Part``           ``a dt:Part`` con ``dcterms:identifier`` y ``dcterms:title``
``TestCase``       ``a oslc_qm:TestCase`` con ``dcterms:identifier`` y ``dcterms:title``
``source``         ``dt:sourceFile`` con el nombre del fichero (sin la línea)
``Link``           del origen al destino, con ``oslc_rm:satisfiedBy`` o
                   ``oslc_qm:validatesRequirement`` según ``LinkKind``
=================  ==========================================================================

Las URIs salen siempre de ``Artifact.uri`` y de ``artifact_uri`` (RF-07): dependen solo del
identificador y no hay nodos en blanco, así que mapear dos veces los mismos objetos da grafos
idénticos. El mapeo no comprueba que los extremos de un enlace existan: de eso se ocupa la
resolución de enlaces.
"""

from __future__ import annotations

from collections.abc import Iterable

from rdflib import RDF, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS

from dt.model import ID_BASE, Artifact, ArtifactKind, Link, LinkKind, Requirement, artifact_uri

DT = Namespace("https://w3id.org/kdt/def#")
OSLC_QM = Namespace("http://open-services.net/ns/qm#")
OSLC_RM = Namespace("http://open-services.net/ns/rm#")

# Tipo RDF de cada tipo de artefacto.
_TYPE_OF_KIND = {
    ArtifactKind.REQUIREMENT: OSLC_RM.Requirement,
    ArtifactKind.PART: DT.Part,
    ArtifactKind.TEST_CASE: OSLC_QM.TestCase,
}

# Propiedad OSLC de cada tipo de enlace. ``LinkKind`` solo guarda el nombre local, así que el
# espacio de nombres se decide aquí.
_PROPERTY_OF_KIND = {
    LinkKind.SATISFIED_BY: OSLC_RM.satisfiedBy,
    LinkKind.VALIDATES_REQUIREMENT: OSLC_QM.validatesRequirement,
}


def new_graph() -> Graph:
    """Un grafo vacío con los prefijos del proyecto, para que se serialice legible."""
    graph = Graph()
    graph.bind("dcterms", DCTERMS)
    graph.bind("oslc_qm", OSLC_QM)
    graph.bind("oslc_rm", OSLC_RM)
    graph.bind("dt", DT)
    for kind in ArtifactKind:
        graph.bind(kind.segment, Namespace(f"{ID_BASE}{kind.segment}/"))
    return graph


def add_artifact(graph: Graph, artifact: Artifact) -> None:
    """Añade al grafo el recurso de un requisito, una parte o un caso de prueba."""
    resource = URIRef(artifact.uri)
    graph.add((resource, RDF.type, _TYPE_OF_KIND[artifact.KIND]))
    graph.add((resource, DCTERMS.identifier, Literal(artifact.id)))
    graph.add((resource, DCTERMS.title, Literal(artifact.title)))
    if isinstance(artifact, Requirement) and artifact.text:
        graph.add((resource, DCTERMS.description, Literal(artifact.text)))
    if artifact.source is not None:
        graph.add((resource, DT.sourceFile, Literal(artifact.source.file)))


def add_link(graph: Graph, link: Link) -> None:
    """Añade al grafo la tripleta de un enlace, del origen al destino."""
    graph.add(
        (
            URIRef(artifact_uri(link.source)),
            _PROPERTY_OF_KIND[link.kind],
            URIRef(artifact_uri(link.target)),
        )
    )


def to_graph(artifacts: Iterable[Artifact], links: Iterable[Link] = ()) -> Graph:
    """Convierte los artefactos y los enlaces en un grafo RDF en memoria."""
    graph = new_graph()
    for artifact in artifacts:
        add_artifact(graph, artifact)
    for link in links:
        add_link(graph, link)
    return graph
