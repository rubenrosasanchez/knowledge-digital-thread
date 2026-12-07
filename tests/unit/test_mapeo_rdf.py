"""Pruebas del mapeo de los objetos de dominio a RDF (D5)."""

import pytest
from rdflib import RDF, BNode, Graph, Literal, URIRef
from rdflib.compare import graph_diff, isomorphic, to_isomorphic
from rdflib.namespace import DCTERMS
from test_ontologia import EJEMPLO, ESPACIOS_PERMITIDOS, ONTOLOGIA, PATRON_URI

from dt.mapping import DT, OSLC_QM, OSLC_RM, add_link, to_graph
from dt.model import Link, LinkKind, Part, Requirement, SourceLocation, TestCase

REQIF = SourceLocation("data/requisitos.reqif", 12)
SYSML = SourceLocation("data/modelo.sysml", 3)


def requisito(n: int, titulo: str, texto: str) -> Requirement:
    return Requirement(id=f"REQ-00{n}", title=titulo, text=texto, source=REQIF)


def prueba(n: int, titulo: str, fichero: str) -> TestCase:
    return TestCase(id=f"TC-{n:02d}", title=titulo, source=SourceLocation(fichero, 1))


# Los mismos artefactos y enlaces que tests/fixtures/grafo-ejemplo.ttl.
ARTEFACTOS = [
    requisito(1, "Autonomía mínima", "El dron debe tener una autonomía mínima de 30 minutos."),
    requisito(2, "Peso máximo", "El dron debe pesar como máximo 2 kg con la carga."),
    requisito(3, "Alcance de radio", "El dron debe mantener el enlace de radio hasta 5 km."),
    requisito(
        4,
        "Aterrizaje de emergencia",
        "El dron debe aterrizar de forma automática si pierde el enlace de radio.",
    ),
    requisito(5, "Operación con viento", "El dron debe operar con viento de hasta 40 km/h."),
    Part(id="PART-Battery", title="Batería", source=SYSML),
    Part(id="PART-Frame", title="Estructura", source=SYSML),
    Part(id="PART-Radio", title="Radio", source=SYSML),
    prueba(7, "Autonomía en vuelo", "data/pruebas/autonomia.feature"),
    prueba(8, "Pesaje con carga", "data/pruebas/peso.feature"),
    prueba(9, "Alcance del enlace de radio", "data/pruebas/radio.feature"),
    prueba(10, "Pérdida de enlace y aterrizaje", "data/pruebas/aterrizaje.feature"),
    prueba(12, "Aterrizar con viento de 40 km/h", "data/pruebas/viento.feature"),
]
ENLACES = [
    Link("REQ-001", LinkKind.SATISFIED_BY, "PART-Battery"),
    Link("REQ-002", LinkKind.SATISFIED_BY, "PART-Frame"),
    Link("REQ-003", LinkKind.SATISFIED_BY, "PART-Radio"),
    Link("REQ-005", LinkKind.SATISFIED_BY, "PART-Frame"),
    Link("TC-07", LinkKind.VALIDATES_REQUIREMENT, "REQ-001"),
    Link("TC-08", LinkKind.VALIDATES_REQUIREMENT, "REQ-002"),
    Link("TC-09", LinkKind.VALIDATES_REQUIREMENT, "REQ-003"),
    Link("TC-10", LinkKind.VALIDATES_REQUIREMENT, "REQ-004"),
]


def uri(recurso: str) -> URIRef:
    """La URI de un artefacto, escrita a mano para que la prueba no dependa del código."""
    tipo = {"REQ": "req", "PART": "part", "TC": "tc"}[recurso.split("-")[0]]
    return URIRef(f"https://w3id.org/kdt/id/{tipo}/{recurso}")


@pytest.fixture(scope="module")
def grafo() -> Graph:
    return to_graph(ARTEFACTOS, ENLACES)


@pytest.fixture(scope="module")
def ejemplo() -> Graph:
    return Graph().parse(EJEMPLO, format="turtle")


# --- RF-06: tipos, propiedades y enlaces --------------------------------------------------


@pytest.mark.req("RF-06")
def test_el_mapeo_produce_el_grafo_de_ejemplo(grafo, ejemplo):
    solo_mapeo, solo_ejemplo = graph_diff(to_isomorphic(grafo), to_isomorphic(ejemplo))[1:]
    assert not solo_mapeo, solo_mapeo.serialize(format="turtle")
    assert not solo_ejemplo, solo_ejemplo.serialize(format="turtle")
    assert isomorphic(grafo, ejemplo)


@pytest.mark.req("RF-06")
@pytest.mark.parametrize(
    ("artefacto", "tipo"),
    [
        (Requirement(id="REQ-001", title="R"), OSLC_RM.Requirement),
        (Part(id="PART-A", title="P"), DT.Part),
        (TestCase(id="TC-01", title="T"), OSLC_QM.TestCase),
    ],
    ids=["requisito", "parte", "prueba"],
)
def test_cada_artefacto_es_un_recurso_con_su_tipo_identificador_y_titulo(artefacto, tipo):
    grafo = to_graph([artefacto])
    recurso = URIRef(artefacto.uri)
    assert set(grafo.triples((recurso, RDF.type, None))) == {(recurso, RDF.type, tipo)}
    assert grafo.value(recurso, DCTERMS.identifier) == Literal(artefacto.id)
    assert grafo.value(recurso, DCTERMS.title) == Literal(artefacto.title)


@pytest.mark.req("RF-06")
def test_el_texto_del_requisito_es_su_descripcion_y_solo_si_lo_tiene():
    con_texto = Requirement(id="REQ-001", title="R", text="Texto del requisito.")
    sin_texto = Requirement(id="REQ-002", title="R")
    grafo = to_graph([con_texto, sin_texto])
    assert grafo.value(uri("REQ-001"), DCTERMS.description) == Literal("Texto del requisito.")
    assert (uri("REQ-002"), DCTERMS.description, None) not in grafo


def test_la_procedencia_es_el_nombre_del_fichero_sin_la_linea():
    con_origen = Part(id="PART-A", title="P", source=SourceLocation("data/modelo.sysml", 42))
    sin_origen = Part(id="PART-B", title="P")
    grafo = to_graph([con_origen, sin_origen])
    assert grafo.value(uri("PART-A"), DT.sourceFile) == Literal("data/modelo.sysml")
    assert (uri("PART-B"), DT.sourceFile, None) not in grafo


@pytest.mark.req("RF-06")
def test_cada_enlace_es_una_tripleta_del_origen_al_destino_con_su_propiedad():
    grafo = to_graph(
        [],
        [
            Link("REQ-001", LinkKind.SATISFIED_BY, "PART-A"),
            Link("TC-01", LinkKind.VALIDATES_REQUIREMENT, "REQ-001"),
        ],
    )
    assert set(grafo) == {
        (uri("REQ-001"), OSLC_RM.satisfiedBy, uri("PART-A")),
        (uri("TC-01"), OSLC_QM.validatesRequirement, uri("REQ-001")),
    }


@pytest.mark.req("RF-06")
@pytest.mark.parametrize("tipo", list(LinkKind), ids=lambda tipo: tipo.local_name)
def test_todo_tipo_de_enlace_se_mapea_a_la_propiedad_oslc_de_su_nombre(tipo):
    # Si se añade un LinkKind, esta prueba obliga a decidir su propiedad en el mapeo.
    origen = {"REQ": "REQ-001", "PART": "PART-A", "TC": "TC-01"}
    enlace = Link(
        origen[tipo.source_kind.prefix.rstrip("-")],
        tipo,
        origen[tipo.target_kind.prefix.rstrip("-")],
    )
    grafo = Graph()
    add_link(grafo, enlace)
    ((_, propiedad, _),) = grafo
    assert str(propiedad).endswith("#" + tipo.local_name)
    assert str(propiedad).startswith(ESPACIOS_PERMITIDOS)


def test_un_enlace_hacia_un_artefacto_que_no_esta_en_el_grafo_se_mapea_igual():
    # Que el destino exista lo comprueba la resolución de enlaces, no el mapeo.
    grafo = to_graph([], [Link("REQ-099", LinkKind.SATISFIED_BY, "PART-Fantasma")])
    assert (uri("REQ-099"), OSLC_RM.satisfiedBy, uri("PART-Fantasma")) in grafo


def test_add_link_anade_a_un_grafo_existente_sin_tocar_lo_demas(grafo):
    copia = Graph()
    for tripleta in grafo:
        copia.add(tripleta)
    add_link(copia, Link("TC-12", LinkKind.VALIDATES_REQUIREMENT, "REQ-005"))
    assert set(copia) - set(grafo) == {(uri("TC-12"), OSLC_QM.validatesRequirement, uri("REQ-005"))}


def test_el_grafo_se_serializa_a_turtle_y_se_lee_igual(grafo):
    turtle = grafo.serialize(format="turtle")
    assert "req:REQ-001" in turtle
    assert isomorphic(Graph().parse(data=turtle, format="turtle"), grafo)


# --- RF-07: URIs estables -----------------------------------------------------------------


@pytest.mark.req("RF-07")
def test_las_uris_siguen_el_patron_y_coinciden_con_el_identificador(grafo):
    recursos = set(grafo.subjects(RDF.type, None))
    assert recursos == {uri(a.id) for a in ARTEFACTOS}
    for recurso in recursos:
        assert PATRON_URI.match(str(recurso)), recurso
        assert str(recurso).rsplit("/", 1)[1] == str(grafo.value(recurso, DCTERMS.identifier))


@pytest.mark.req("RF-07")
def test_mapear_dos_veces_los_mismos_objetos_da_el_mismo_grafo(grafo):
    segunda = to_graph(ARTEFACTOS, ENLACES)
    assert set(segunda) == set(grafo)
    assert isomorphic(segunda, grafo)


@pytest.mark.req("RF-07")
def test_el_grafo_no_tiene_nodos_en_blanco_ni_depende_del_orden(grafo):
    assert not [n for t in grafo for n in t if isinstance(n, BNode)]
    al_reves = to_graph(reversed(ARTEFACTOS), reversed(ENLACES))
    assert set(al_reves) == set(grafo)


@pytest.mark.req("RF-07")
def test_la_uri_no_cambia_si_el_artefacto_pasa_a_otro_fichero():
    aqui = Part(id="PART-A", title="P", source=SourceLocation("data/uno.sysml", 1))
    alli = Part(id="PART-A", title="P", source=SourceLocation("data/otro.sysml", 9))
    assert set(to_graph([aqui]).subjects()) == set(to_graph([alli]).subjects()) == {uri("PART-A")}


# --- RNF-01: solo vocabularios permitidos -------------------------------------------------


@pytest.mark.req("RNF-01")
def test_el_grafo_solo_usa_terminos_de_los_vocabularios_permitidos(grafo):
    terminos = set(grafo.predicates()) | set(grafo.objects(None, RDF.type))
    ajenos = {str(t) for t in terminos if not str(t).startswith(ESPACIOS_PERMITIDOS)}
    assert not ajenos


@pytest.mark.req("RNF-01")
def test_los_terminos_dt_del_grafo_estan_definidos_en_la_ontologia(grafo):
    ontologia = Graph().parse(ONTOLOGIA, format="turtle")
    definidos = {s for s in ontologia.subjects() if str(s).startswith(str(DT))}
    usados = {
        t
        for t in set(grafo.predicates()) | set(grafo.objects(None, RDF.type))
        if str(t).startswith(str(DT))
    }
    assert usados
    assert usados <= definidos
