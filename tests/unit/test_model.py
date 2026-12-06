"""Pruebas del modelo de dominio y de la convención de identificadores (D1)."""

import csv
import dataclasses
from pathlib import Path

import pytest
from rdflib import RDF, Graph

from dt.model import (
    ArtifactKind,
    InvalidIdentifierError,
    Link,
    LinkKind,
    Part,
    Requirement,
    SourceLocation,
    TestCase,
    artifact_uri,
    id_from_uri,
    kind_of,
)

RAIZ = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    ("identificador", "tipo", "uri"),
    [
        ("REQ-001", ArtifactKind.REQUIREMENT, "https://w3id.org/kdt/id/req/REQ-001"),
        ("PART-Battery", ArtifactKind.PART, "https://w3id.org/kdt/id/part/PART-Battery"),
        ("PART-Flight-Ctrl", ArtifactKind.PART, "https://w3id.org/kdt/id/part/PART-Flight-Ctrl"),
        ("TC-07", ArtifactKind.TEST_CASE, "https://w3id.org/kdt/id/tc/TC-07"),
    ],
)
def test_la_uri_se_construye_con_el_tipo_y_el_identificador(identificador, tipo, uri):
    assert kind_of(identificador) is tipo
    assert artifact_uri(identificador) == uri
    assert id_from_uri(uri) == identificador


@pytest.mark.parametrize(
    "identificador",
    [
        "",
        "REQ-",
        "req-001",
        "REQ001",
        "REQ-0 1",
        "REQ-001/x",
        "PART--Battery",
        "TC-07-",
        "X-1",
        "REQ-001\n",
    ],
)
def test_un_identificador_fuera_de_la_convencion_se_rechaza(identificador):
    with pytest.raises(InvalidIdentifierError):
        artifact_uri(identificador)


@pytest.mark.parametrize(
    "uri",
    [
        "https://w3id.org/kdt/id/req/TC-07",  # el segmento no corresponde al tipo
        "https://w3id.org/kdt/id/REQ-001",  # falta el segmento
        "https://example.org/id/req/REQ-001",  # otra base
        "https://w3id.org/kdt/id/req/REQ-001/",
    ],
)
def test_una_uri_fuera_de_la_convencion_se_rechaza(uri):
    with pytest.raises(InvalidIdentifierError):
        id_from_uri(uri)


def test_la_uri_depende_solo_del_identificador():
    antes = Requirement(id="REQ-001", title="Autonomía", source=SourceLocation("a.reqif", 3))
    despues = Requirement(
        id="REQ-001", title="Autonomía de vuelo", source=SourceLocation("b.reqif")
    )
    assert antes.uri == despues.uri == "https://w3id.org/kdt/id/req/REQ-001"


def test_cada_artefacto_exige_el_prefijo_de_su_tipo():
    assert Requirement(id="REQ-001", title="Autonomía", text="El dron deberá…").text
    assert Part(id="PART-Battery", title="battery").uri.endswith("/part/PART-Battery")
    assert TestCase(id="TC-01", title="Autonomía").uri.endswith("/tc/TC-01")
    with pytest.raises(InvalidIdentifierError, match="Requirement"):
        Requirement(id="PART-Battery", title="Batería")
    with pytest.raises(InvalidIdentifierError):
        TestCase(id="REQ-001", title="Autonomía")


def test_los_objetos_de_dominio_son_inmutables_y_comparables():
    parte = Part(id="PART-Battery", title="battery")
    assert parte == Part(id="PART-Battery", title="battery")
    assert len({parte, Part(id="PART-Battery", title="battery")}) == 1
    with pytest.raises(dataclasses.FrozenInstanceError):
        parte.title = "otra"  # type: ignore[misc]


def test_los_enlaces_van_en_el_sentido_de_la_propiedad_oslc():
    satisfecho = Link("REQ-001", LinkKind.SATISFIED_BY, "PART-Battery")
    valida = Link(
        "TC-01",
        LinkKind.VALIDATES_REQUIREMENT,
        "REQ-001",
        location=SourceLocation("pruebas/autonomia.feature", 4),
    )
    assert satisfecho.kind.local_name == "satisfiedBy"
    assert valida.kind.local_name == "validatesRequirement"
    assert str(valida.location) == "pruebas/autonomia.feature:4"


@pytest.mark.parametrize(
    ("origen", "tipo", "destino"),
    [
        ("PART-Battery", LinkKind.SATISFIED_BY, "REQ-001"),
        ("REQ-001", LinkKind.VALIDATES_REQUIREMENT, "TC-01"),
        ("REQ-001", LinkKind.SATISFIED_BY, "TC-01"),
        ("TC-01", LinkKind.VALIDATES_REQUIREMENT, "PART-Battery"),
    ],
)
def test_un_enlace_con_tipos_cambiados_se_rechaza(origen, tipo, destino):
    with pytest.raises(InvalidIdentifierError):
        Link(origen, tipo, destino)


def test_los_identificadores_del_caso_de_estudio_siguen_la_convencion():
    with (RAIZ / "data" / "ground-truth.csv").open(encoding="utf-8") as fichero:
        for fila in csv.DictReader(fichero):
            Link(fila["origen"], LinkKind[_constante(fila["relacion"])], fila["destino"])


def test_las_uris_del_grafo_de_ejemplo_son_las_de_la_convencion():
    grafo = Graph().parse(RAIZ / "tests" / "fixtures" / "grafo-ejemplo.ttl", format="turtle")
    for uri in set(grafo.subjects(RDF.type, None)):
        assert artifact_uri(id_from_uri(str(uri))) == str(uri)


def _constante(nombre_local: str) -> str:
    return next(tipo.name for tipo in LinkKind if tipo.local_name == nombre_local)
