"""Pruebas de la validación SHACL de trazabilidad (C4)."""

import csv
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Literal, Namespace, URIRef

from dt.validation import Violacion, validar

RAIZ = Path(__file__).resolve().parents[2]
EJEMPLO = RAIZ / "tests" / "fixtures" / "grafo-ejemplo.ttl"
DATA = RAIZ / "data"

DCTERMS = Namespace("http://purl.org/dc/terms/")
DT = Namespace("https://w3id.org/kdt/def#")
OSLC_QM = Namespace("http://open-services.net/ns/qm#")
OSLC_RM = Namespace("http://open-services.net/ns/rm#")
ID = "https://w3id.org/kdt/id"

SIN_SATISFACER = "El requisito no tiene ninguna parte que lo satisfaga."
SIN_VERIFICAR = "Ningún caso de prueba valida el requisito."
HUERFANA = "El caso de prueba no valida ningún requisito."

# Prefijo del identificador -> (segmento de la URI, clase RDF).
TIPOS = {
    "REQ": ("req", OSLC_RM.Requirement),
    "PART": ("part", DT.Part),
    "TC": ("tc", OSLC_QM.TestCase),
}
RELACIONES = {
    "satisfiedBy": OSLC_RM.satisfiedBy,
    "validatesRequirement": OSLC_QM.validatesRequirement,
}


@pytest.fixture(scope="module")
def informe_ejemplo() -> list[Violacion]:
    return validar(Graph().parse(EJEMPLO, format="turtle"))


def nodos(informe: list[Violacion], shape: str) -> set[str]:
    return {v.nodo for v in informe if v.shape == shape}


def uri(identificador: str) -> URIRef:
    segmento, _clase = TIPOS[identificador.split("-", 1)[0]]
    return URIRef(f"{ID}/{segmento}/{identificador}")


def anadir_artefacto(grafo: Graph, identificador: str) -> None:
    _segmento, clase = TIPOS[identificador.split("-", 1)[0]]
    grafo.add((uri(identificador), RDF.type, clase))
    grafo.add((uri(identificador), DCTERMS.identifier, Literal(identificador)))


def leer_csv(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8", newline="") as fichero:
        return list(csv.DictReader(fichero))


def grafo_caso_de_estudio(version: str) -> Graph:
    """Construye el grafo de una versión del caso de estudio a partir de ground-truth.csv.

    Incluye los 10 requisitos, las 8 partes y las 10 pruebas aunque no tengan enlaces en esa
    versión, igual que hará la ingesta a partir de los ficheros fuente.
    """
    columna = "explicito_con_defectos" if version == "con-defectos" else "explicito_sin_defectos"
    filas = leer_csv(DATA / "ground-truth.csv")
    grafo = Graph()
    for identificador in {f["origen"] for f in filas} | {f["destino"] for f in filas}:
        anadir_artefacto(grafo, identificador)
    for fila in filas:
        if fila[columna] == "si":
            grafo.add((uri(fila["origen"]), RELACIONES[fila["relacion"]], uri(fila["destino"])))
    return grafo


@pytest.mark.req("RF-21")
def test_detecta_exactamente_los_requisitos_sin_satisfacer(informe_ejemplo):
    assert nodos(informe_ejemplo, "RequirementSatisfiedShape") == {"REQ-004"}
    assert Violacion("RequirementSatisfiedShape", "REQ-004", SIN_SATISFACER) in informe_ejemplo


@pytest.mark.req("RF-22")
def test_detecta_exactamente_los_requisitos_sin_verificar(informe_ejemplo):
    assert nodos(informe_ejemplo, "RequirementVerifiedShape") == {"REQ-005"}
    assert Violacion("RequirementVerifiedShape", "REQ-005", SIN_VERIFICAR) in informe_ejemplo


@pytest.mark.req("RF-23")
def test_detecta_exactamente_las_pruebas_huerfanas(informe_ejemplo):
    assert nodos(informe_ejemplo, "TestCaseLinkedShape") == {"TC-12"}
    assert Violacion("TestCaseLinkedShape", "TC-12", HUERFANA) in informe_ejemplo


# Sin marcador req: el RF-24 pide comprobar que los datos quedan cargados en el almacén, y la
# carga aún no existe. Esta prueba comprueba que la validación no lanza excepción ni toca el grafo.
def test_la_validacion_no_es_bloqueante_y_no_modifica_el_grafo():
    grafo = Graph().parse(EJEMPLO, format="turtle")
    tripletas = set(grafo)
    informe = validar(grafo)
    assert len(informe) == 3
    assert set(grafo) == tripletas


def test_un_grafo_sin_huecos_no_da_violaciones():
    grafo = Graph()
    for identificador in ("REQ-001", "PART-Battery", "TC-01"):
        anadir_artefacto(grafo, identificador)
    grafo.add((uri("REQ-001"), OSLC_RM.satisfiedBy, uri("PART-Battery")))
    grafo.add((uri("TC-01"), OSLC_QM.validatesRequirement, uri("REQ-001")))
    assert validar(grafo) == []


# Sin marcador req: los RF-21 a RF-24 se verifican sobre el grafo que genera la herramienta al
# ingerir el caso de estudio, y la ingesta aún no existe. Esta prueba construye el grafo a
# partir de ground-truth.csv y se marcará cuando la ingesta lo genere.
def test_el_caso_de_estudio_da_exactamente_las_violaciones_esperadas():
    esperadas = {
        Violacion(f["shape"], f["nodo"], f["mensaje"])
        for f in leer_csv(DATA / "referencia" / "violaciones-shacl-esperadas.csv")
    }
    grafo = grafo_caso_de_estudio("con-defectos")
    assert len(set(grafo.subjects(RDF.type, None))) == 28
    informe = validar(grafo)
    assert len(informe) == 8
    assert set(informe) == esperadas


def test_el_caso_de_estudio_sin_defectos_no_da_violaciones():
    assert validar(grafo_caso_de_estudio("sin-defectos")) == []
