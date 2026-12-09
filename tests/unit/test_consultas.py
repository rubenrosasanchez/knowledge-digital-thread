"""Pruebas de las consultas SPARQL Q1 a Q6 (C5).

Se ejecutan con rdflib sobre dos grafos: el grafo de ejemplo (resultados calculados a mano) y
el grafo de cada versión del caso de estudio, construido aquí a partir de
``data/ground-truth.csv`` (resultados de ``data/referencia/consultas-esperadas.json``).

Las pruebas del caso de estudio no llevan marcador ``req`` (RF-25 a RF-30): el criterio de esos
requisitos es consultar el caso de estudio ingerido por la herramienta, y aquí el grafo se
construye a partir de los datos de referencia. Los marca la prueba funcional
``test_las_ordenes_dan_las_respuestas_esperadas_a_q1_q6`` (``tests/functional/test_cli_fuseki.py``),
que ingiere el caso en Fuseki y compara con las mismas respuestas esperadas.
"""

import csv
import json
import re
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Literal, Namespace, URIRef

from dt.queries import FICHEROS, cargar, ejecutar

RAIZ = Path(__file__).resolve().parents[2]
DATA = RAIZ / "data"
EJEMPLO = RAIZ / "tests" / "fixtures" / "grafo-ejemplo.ttl"
VERSIONES = ("con-defectos", "sin-defectos")

DCTERMS = Namespace("http://purl.org/dc/terms/")
DT = Namespace("https://w3id.org/kdt/def#")
OSLC_QM = Namespace("http://open-services.net/ns/qm#")
OSLC_RM = Namespace("http://open-services.net/ns/rm#")
ID = "https://w3id.org/kdt/id/"
RELACIONES = {
    "satisfiedBy": OSLC_RM.satisfiedBy,
    "validatesRequirement": OSLC_QM.validatesRequirement,
}


# --- Construcción del grafo del caso de estudio -----------------------------------------------


def identificadores(version: str) -> dict[str, set[str]]:
    """Lee de los ficheros fuente los identificadores de requisitos, partes y pruebas."""
    carpeta = DATA / version
    reqif = (carpeta / "requisitos.reqif").read_text(encoding="utf-8")
    sysml = (carpeta / "modelo.sysml").read_text(encoding="utf-8")
    gherkin = "\n".join(
        ruta.read_text(encoding="utf-8") for ruta in sorted((carpeta / "pruebas").glob("*.feature"))
    )
    return {
        "req": set(re.findall(r'THE-VALUE="(REQ-\d+)"', reqif)),
        "part": set(re.findall(r"part <'(PART-\w+)'>", sysml)),
        "tc": set(re.findall(r"Escenario: (TC-\d+) ", gherkin)),
    }


def uri(identificador: str) -> URIRef:
    tipo = {"REQ": "req", "PART": "part", "TC": "tc"}[identificador.split("-")[0]]
    return URIRef(f"{ID}{tipo}/{identificador}")


def grafo_caso(version: str) -> Graph:
    grafo = Graph()
    tipos = {"req": OSLC_RM.Requirement, "part": DT.Part, "tc": OSLC_QM.TestCase}
    for clave, artefactos in identificadores(version).items():
        for identificador in artefactos:
            grafo.add((uri(identificador), RDF.type, tipos[clave]))
            grafo.add((uri(identificador), DCTERMS.identifier, Literal(identificador)))
    columna = "explicito_con_defectos" if version == "con-defectos" else "explicito_sin_defectos"
    with (DATA / "ground-truth.csv").open(encoding="utf-8", newline="") as fichero:
        for fila in csv.DictReader(fichero):
            if fila[columna] == "si":
                grafo.add((uri(fila["origen"]), RELACIONES[fila["relacion"]], uri(fila["destino"])))
    return grafo


@pytest.fixture(scope="module", params=VERSIONES)
def caso(request) -> tuple[Graph, dict]:
    esperadas = json.loads(
        (DATA / "referencia" / "consultas-esperadas.json").read_text(encoding="utf-8")
    )
    return grafo_caso(request.param), esperadas[request.param]


@pytest.fixture(scope="module")
def ejemplo() -> Graph:
    grafo = Graph()
    grafo.parse(EJEMPLO, format="turtle")
    return grafo


def columna(filas: list[dict], variable: str) -> list:
    return [fila[variable] for fila in filas if variable in fila]


# --- Catálogo -------------------------------------------------------------------------------


@pytest.mark.parametrize("nombre", sorted(FICHEROS))
def test_cada_consulta_declara_sus_prefijos_y_tiene_cabecera(nombre):
    texto = cargar(nombre)
    assert texto.startswith(f"# {nombre}.")
    usados = set(re.findall(r"\b(\w+):\w", texto.split("SELECT", 1)[1]))
    declarados = set(re.findall(r"^PREFIX (\w+):", texto, flags=re.MULTILINE))
    assert usados <= declarados


# --- Grafo de ejemplo -----------------------------------------------------------------------


def test_q1_en_el_grafo_de_ejemplo(ejemplo):
    filas = ejecutar(ejemplo, "Q1", id="REQ-001")
    assert columna(filas, "parte") == ["PART-Battery"]
    assert columna(filas, "prueba") == ["TC-07"]


def test_q1_de_un_requisito_sin_satisfacer_solo_trae_pruebas(ejemplo):
    filas = ejecutar(ejemplo, "Q1", id="REQ-004")
    assert columna(filas, "parte") == []
    assert columna(filas, "prueba") == ["TC-10"]


def test_q2_en_el_grafo_de_ejemplo(ejemplo):
    assert columna(ejecutar(ejemplo, "Q2", id="PART-Frame"), "requisito") == [
        "REQ-002",
        "REQ-005",
    ]


def test_q3_en_el_grafo_de_ejemplo(ejemplo):
    assert columna(ejecutar(ejemplo, "Q3"), "requisito") == ["REQ-005"]


def test_q4_en_el_grafo_de_ejemplo(ejemplo):
    assert columna(ejecutar(ejemplo, "Q4", id="PART-Frame"), "prueba") == ["TC-08"]


@pytest.mark.parametrize(
    ("origen", "afectados"),
    [
        ("REQ-001", ["PART-Battery", "TC-07"]),
        ("PART-Frame", ["REQ-002", "REQ-005", "TC-08"]),
        ("TC-12", []),
    ],
)
def test_q5_en_el_grafo_de_ejemplo(ejemplo, origen, afectados):
    assert columna(ejecutar(ejemplo, "Q5", id=origen), "afectado") == afectados


def test_q6_en_el_grafo_de_ejemplo(ejemplo):
    assert ejecutar(ejemplo, "Q6") == [
        {
            "requisitos": 5,
            "satisfechos": 4,
            "verificados": 4,
            "porcentaje_satisfechos": 80.0,
            "porcentaje_verificados": 80.0,
        }
    ]


def test_un_identificador_que_no_existe_no_devuelve_nada(ejemplo):
    for nombre in ("Q1", "Q2", "Q4", "Q5"):
        assert ejecutar(ejemplo, nombre, id="NO-EXISTE") == []


# --- Caso de estudio ------------------------------------------------------------------------


def test_el_grafo_del_caso_tiene_todos_los_artefactos(caso):
    grafo, _esperadas = caso
    assert len(set(grafo.subjects(RDF.type, OSLC_RM.Requirement))) == 10
    assert len(set(grafo.subjects(RDF.type, DT.Part))) == 8
    assert len(set(grafo.subjects(RDF.type, OSLC_QM.TestCase))) == 10


def test_q1_en_el_caso_de_estudio(caso):
    grafo, esperadas = caso
    filas = ejecutar(grafo, "Q1", id=esperadas["Q1"]["parametro"])
    assert columna(filas, "parte") == esperadas["Q1"]["partes"]
    assert columna(filas, "prueba") == esperadas["Q1"]["pruebas"]


def test_q2_en_el_caso_de_estudio(caso):
    grafo, esperadas = caso
    filas = ejecutar(grafo, "Q2", id=esperadas["Q2"]["parametro"])
    assert columna(filas, "requisito") == esperadas["Q2"]["requisitos"]


def test_q3_en_el_caso_de_estudio(caso):
    grafo, esperadas = caso
    assert columna(ejecutar(grafo, "Q3"), "requisito") == esperadas["Q3"]["requisitos_sin_prueba"]


def test_q4_en_el_caso_de_estudio(caso):
    grafo, esperadas = caso
    filas = ejecutar(grafo, "Q4", id=esperadas["Q4"]["parametro"])
    assert columna(filas, "prueba") == esperadas["Q4"]["pruebas"]


def test_q5_en_el_caso_de_estudio(caso):
    grafo, esperadas = caso
    assert len(esperadas["Q5"]) == 2
    for consulta in esperadas["Q5"]:
        filas = ejecutar(grafo, "Q5", id=consulta["parametro"])
        assert columna(filas, "afectado") == consulta["afectados"], consulta["parametro"]


def test_q6_en_el_caso_de_estudio(caso):
    grafo, esperadas = caso
    assert ejecutar(grafo, "Q6") == [esperadas["Q6"]]
