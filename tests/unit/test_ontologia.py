"""Pruebas de la ontología (C1) y del grafo de ejemplo."""

import re
from pathlib import Path

import pytest
from rdflib import OWL, RDF, RDFS, Graph, Namespace, URIRef

RAIZ = Path(__file__).resolve().parents[2]
ONTOLOGIA = RAIZ / "ontology" / "dt.ttl"
EJEMPLO = RAIZ / "tests" / "fixtures" / "grafo-ejemplo.ttl"

DCTERMS = Namespace("http://purl.org/dc/terms/")
DT = Namespace("https://w3id.org/kdt/def#")
OSLC_AM = Namespace("http://open-services.net/ns/am#")
OSLC_QM = Namespace("http://open-services.net/ns/qm#")
OSLC_RM = Namespace("http://open-services.net/ns/rm#")
PREFIJOS = {
    "dcterms": str(DCTERMS),
    "oslc_qm": str(OSLC_QM),
    "oslc_rm": str(OSLC_RM),
}

# Espacios de nombres que puede usar el grafo (RNF-01): OSLC, Dublin Core, RDF y dt.
ESPACIOS_PERMITIDOS = (
    "http://open-services.net/ns/core#",
    str(OSLC_RM),
    str(OSLC_QM),
    str(OSLC_AM),
    str(DCTERMS),
    "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "http://www.w3.org/2000/01/rdf-schema#",
    "http://www.w3.org/2001/XMLSchema#",
    str(DT),
)

PATRON_URI = re.compile(r"^https://w3id\.org/kdt/id/(req|part|tc)/[A-Za-z0-9-]+$")


@pytest.fixture(scope="module")
def ontologia() -> Graph:
    grafo = Graph()
    grafo.parse(ONTOLOGIA, format="turtle")
    return grafo


@pytest.fixture(scope="module")
def ejemplo() -> Graph:
    grafo = Graph()
    grafo.parse(EJEMPLO, format="turtle")
    return grafo


def identificadores(grafo: Graph, consulta: str) -> set[str]:
    return {str(fila[0]) for fila in grafo.query(consulta, initNs=PREFIJOS)}


@pytest.mark.req("RF-05")
def test_la_ontologia_y_el_grafo_de_ejemplo_cargan_sin_errores(ontologia, ejemplo):
    assert len(ontologia) > 0
    assert len(ejemplo) > 0


@pytest.mark.req("RF-05")
def test_la_ontologia_define_los_tres_tipos_de_artefacto_y_sus_relaciones(ontologia):
    for tipo in (OSLC_RM.Requirement, OSLC_QM.TestCase, DT.Part):
        assert (tipo, RDF.type, OWL.Class) in ontologia
    for relacion in (OSLC_RM.satisfiedBy, OSLC_QM.validatesRequirement):
        assert (relacion, RDF.type, OWL.ObjectProperty) in ontologia
    assert (DT.Part, RDFS.subClassOf, OSLC_AM.Resource) in ontologia


@pytest.mark.req("RF-05")
def test_la_ontologia_anade_como_maximo_seis_terminos_propios(ontologia):
    propios = {
        sujeto
        for sujeto in ontologia.subjects()
        if isinstance(sujeto, URIRef) and str(sujeto).startswith(str(DT))
    }
    esperados = {DT.Part, DT.SuggestedLink, DT.confidence, DT.rationale, DT.status, DT.sourceFile}
    assert propios == esperados
    assert len(propios) <= 6


# Sin marcador req: el RNF-01 se verifica sobre el grafo que genera la herramienta al ingerir
# el caso de estudio. Esta prueba comprueba el grafo de ejemplo y se marcará entonces.
def test_el_grafo_de_ejemplo_solo_usa_vocabularios_permitidos(ejemplo):
    terminos = set(ejemplo.predicates()) | set(ejemplo.objects(None, RDF.type))
    ajenos = {str(t) for t in terminos if not str(t).startswith(ESPACIOS_PERMITIDOS)}
    assert not ajenos


def test_el_grafo_de_ejemplo_tiene_un_requisito_sin_satisfacer(ejemplo):
    sin_satisfacer = identificadores(
        ejemplo,
        """SELECT ?id WHERE {
            ?r a oslc_rm:Requirement ; dcterms:identifier ?id .
            FILTER NOT EXISTS { ?r oslc_rm:satisfiedBy ?parte }
        }""",
    )
    assert sin_satisfacer == {"REQ-004"}


def test_el_grafo_de_ejemplo_tiene_un_requisito_sin_verificar(ejemplo):
    sin_verificar = identificadores(
        ejemplo,
        """SELECT ?id WHERE {
            ?r a oslc_rm:Requirement ; dcterms:identifier ?id .
            FILTER NOT EXISTS { ?prueba oslc_qm:validatesRequirement ?r }
        }""",
    )
    assert sin_verificar == {"REQ-005"}


def test_el_grafo_de_ejemplo_tiene_una_prueba_huerfana(ejemplo):
    huerfanas = identificadores(
        ejemplo,
        """SELECT ?id WHERE {
            ?t a oslc_qm:TestCase ; dcterms:identifier ?id .
            FILTER NOT EXISTS { ?t oslc_qm:validatesRequirement ?r }
        }""",
    )
    assert huerfanas == {"TC-12"}


def test_las_uris_del_grafo_de_ejemplo_siguen_el_patron_y_coinciden_con_su_identificador(ejemplo):
    artefactos = set(ejemplo.subjects(RDF.type, None))
    assert artefactos
    for uri in artefactos:
        assert PATRON_URI.match(str(uri)), uri
        identificador = ejemplo.value(uri, DCTERMS.identifier)
        assert str(uri).rsplit("/", 1)[1] == str(identificador)
