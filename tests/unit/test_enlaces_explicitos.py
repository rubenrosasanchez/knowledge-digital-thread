"""Pruebas de la resolución de enlaces explícitos (D6)."""

import csv
import logging
from pathlib import Path

import pytest
from rdflib import URIRef

from dt.ingest.gherkin_parser import parse_gherkin, parse_gherkin_file
from dt.ingest.reqif_parser import parse_reqif_file
from dt.ingest.sysml_parser import parse_sysml, parse_sysml_file
from dt.linking import (
    BrokenReference,
    DuplicateIdentifier,
    ResolvedLinks,
    resolve_explicit_links,
)
from dt.mapping import OSLC_QM, OSLC_RM, to_graph
from dt.model import (
    Link,
    LinkKind,
    Part,
    Requirement,
    SourceLocation,
    TestCase,
    artifact_uri,
)

DATA = Path(__file__).resolve().parents[2] / "data"

SYSML = """\
package Dron {
    part <'PART-Battery'> battery;
    part <'PART-Radio'> radio;
    requirement <'REQ-001'> autonomia;
    requirement <'REQ-002'> alcance;
    satisfy autonomia by battery;
    satisfy alcance by radio;
    verification <'TC-07'> pruebaAutonomia {
        objective {
            verify autonomia;
        }
    }
}
"""

GHERKIN = """\
# language: es
Característica: Autonomía

  @REQ-001
  Escenario: TC-01 Autonomía en vuelo
    Dado un dron cargado
"""


def requisitos(*numeros: int) -> list[Requirement]:
    return [Requirement(id=f"REQ-{n:03d}", title=f"Requisito {n}") for n in numeros]


def pruebas(*numeros: int) -> list[TestCase]:
    return [TestCase(id=f"TC-{n:02d}", title=f"Prueba {n}") for n in numeros]


def tripletas(enlaces) -> set[tuple[str, str, str]]:
    return {(e.source, e.kind.local_name, e.target) for e in enlaces}


@pytest.mark.req("RF-08")
def test_cada_satisfy_del_modelo_da_un_enlace_de_satisfaccion():
    modelo = parse_sysml(SYSML, "dron.sysml")

    resultado = resolve_explicit_links(
        [*requisitos(1, 2), *pruebas(7), *modelo.parts], modelo.links
    )

    satisfaccion = [e for e in resultado.links if e.kind is LinkKind.SATISFIED_BY]
    assert tripletas(satisfaccion) == {
        ("REQ-001", "satisfiedBy", "PART-Battery"),
        ("REQ-002", "satisfiedBy", "PART-Radio"),
    }
    assert resultado.warnings == ()


@pytest.mark.req("RF-09")
def test_cada_verify_del_modelo_da_un_enlace_de_verificacion():
    modelo = parse_sysml(SYSML, "dron.sysml")

    resultado = resolve_explicit_links(
        [*requisitos(1, 2), *pruebas(7), *modelo.parts], modelo.links
    )

    verificacion = [e for e in resultado.links if e.kind is LinkKind.VALIDATES_REQUIREMENT]
    assert tripletas(verificacion) == {("TC-07", "validatesRequirement", "REQ-001")}
    assert resultado.warnings == ()


@pytest.mark.req("RF-10")
def test_cada_etiqueta_de_requisito_da_un_enlace_de_verificacion():
    prueba = parse_gherkin(GHERKIN, "autonomia.feature")

    resultado = resolve_explicit_links([*requisitos(1), *prueba.test_cases], prueba.links)

    assert tripletas(resultado.links) == {("TC-01", "validatesRequirement", "REQ-001")}
    assert resultado.warnings == ()


@pytest.mark.req("RF-11")
def test_una_etiqueta_a_un_requisito_inexistente_da_un_aviso_con_el_origen_y_el_identificador():
    prueba = parse_gherkin(GHERKIN, "autonomia.feature")

    resultado = resolve_explicit_links([*requisitos(2), *prueba.test_cases], prueba.links)

    assert resultado.links == ()
    (aviso,) = resultado.warnings
    assert isinstance(aviso, BrokenReference)
    assert aviso.missing_id == "REQ-001"
    assert aviso.role == "destino"
    assert aviso.link.location == SourceLocation("autonomia.feature", 4)
    assert "autonomia.feature:4" in str(aviso)
    assert "REQ-001" in str(aviso)


@pytest.mark.req("RF-11")
def test_un_satisfy_hacia_un_requisito_inexistente_da_un_aviso_con_el_origen_y_el_identificador():
    modelo = parse_sysml(SYSML, "dron.sysml")

    # Falta REQ-002, que `satisfy alcance by radio` (línea 7) toma como origen.
    resultado = resolve_explicit_links([*requisitos(1), *pruebas(7), *modelo.parts], modelo.links)

    assert tripletas(resultado.links) == {
        ("REQ-001", "satisfiedBy", "PART-Battery"),
        ("TC-07", "validatesRequirement", "REQ-001"),
    }
    (aviso,) = resultado.warnings
    assert aviso.missing_id == "REQ-002"
    assert aviso.role == "origen"
    assert "dron.sysml:7" in str(aviso)
    assert "REQ-002" in str(aviso)


@pytest.mark.req("RF-11")
def test_si_faltan_los_dos_extremos_hay_un_aviso_por_cada_uno():
    enlace = Link("TC-09", LinkKind.VALIDATES_REQUIREMENT, "REQ-009")

    resultado = resolve_explicit_links([], [enlace])

    assert resultado.links == ()
    assert [(a.role, a.missing_id) for a in resultado.warnings] == [
        ("origen", "TC-09"),
        ("destino", "REQ-009"),
    ]


@pytest.mark.req("RF-11")
def test_los_avisos_se_registran_en_el_log(caplog):
    enlace = Link(
        "TC-09",
        LinkKind.VALIDATES_REQUIREMENT,
        "REQ-001",
        location=SourceLocation("pruebas/vuelo.feature", 4),
    )

    with caplog.at_level(logging.WARNING, logger="dt.linking.explicit"):
        resolve_explicit_links(requisitos(1), [enlace])

    (registro,) = caplog.records
    assert registro.levelno == logging.WARNING
    assert "pruebas/vuelo.feature:4" in registro.getMessage()
    assert "TC-09" in registro.getMessage()


def test_los_avisos_van_al_log_indicado():
    class Recolector(logging.Handler):
        def __init__(self):
            super().__init__()
            self.mensajes: list[str] = []

        def emit(self, record):
            self.mensajes.append(record.getMessage())

    recolector = Recolector()
    log = logging.getLogger("prueba.recolector")
    log.addHandler(recolector)
    log.propagate = False

    resolve_explicit_links([], [Link("REQ-001", LinkKind.SATISFIED_BY, "PART-A")], log)

    assert len(recolector.mensajes) == 2


def test_un_enlace_declarado_varias_veces_se_conserva_una_vez_con_la_primera_procedencia():
    primero = Link(
        "TC-01", LinkKind.VALIDATES_REQUIREMENT, "REQ-001", location=SourceLocation("a.sysml", 3)
    )
    repetido = Link(
        "TC-01", LinkKind.VALIDATES_REQUIREMENT, "REQ-001", location=SourceLocation("b.feature", 5)
    )

    resultado = resolve_explicit_links([*requisitos(1), *pruebas(1)], [primero, repetido])

    assert resultado.links == (primero,)
    assert resultado.warnings == ()


def test_un_enlace_roto_no_impide_conservar_los_demas_y_se_mantiene_el_orden():
    buenos = [
        Link("REQ-001", LinkKind.SATISFIED_BY, "PART-A"),
        Link("TC-01", LinkKind.VALIDATES_REQUIREMENT, "REQ-001"),
    ]
    roto = Link("REQ-002", LinkKind.SATISFIED_BY, "PART-A")
    artefactos = [*requisitos(1), Part(id="PART-A", title="a"), *pruebas(1)]

    resultado = resolve_explicit_links(artefactos, [buenos[0], roto, buenos[1]])

    assert resultado.links == tuple(buenos)
    assert [a.missing_id for a in resultado.warnings] == ["REQ-002"]


@pytest.mark.req("RF-11")
def test_un_requisito_o_una_prueba_declarados_en_sysml_que_no_existen_dan_un_aviso():
    modelo = parse_sysml(SYSML, "dron.sysml")
    # Solo existen REQ-001 y TC-07: REQ-002 no está en ReqIF, aunque el modelo lo declara.
    artefactos = [*requisitos(1), *pruebas(7), *modelo.parts]
    declarados = [*modelo.requirement_ids, *modelo.test_case_ids]

    resultado = resolve_explicit_links([*artefactos], [], declared_ids=declarados)

    (aviso,) = resultado.warnings
    assert aviso.link is None
    assert aviso.missing_id == "REQ-002"
    assert aviso.role == "declaración"
    assert "REQ-002" in str(aviso)
    assert "SysML" in str(aviso)


@pytest.mark.req("RF-11")
def test_una_prueba_declarada_en_sysml_que_no_esta_en_gherkin_da_un_aviso_aunque_nadie_la_enlace():
    resultado = resolve_explicit_links(requisitos(1), [], declared_ids=["TC-09"])

    assert [(a.role, a.missing_id) for a in resultado.warnings] == [("declaración", "TC-09")]


@pytest.mark.req("RF-11")
def test_un_identificador_declarado_que_ya_se_avisa_por_un_enlace_no_se_repite(caplog):
    modelo = parse_sysml(SYSML, "dron.sysml")
    artefactos = [*requisitos(1), *pruebas(7), *modelo.parts]
    declarados = [*modelo.requirement_ids, *modelo.test_case_ids]

    with caplog.at_level(logging.WARNING, logger="dt.linking.explicit"):
        resultado = resolve_explicit_links(artefactos, modelo.links, declared_ids=declarados)

    # REQ-002 falta: el aviso del `satisfy` (con línea) basta, sin otro de la declaración.
    (aviso,) = resultado.warnings
    assert aviso.link is not None
    assert aviso.missing_id == "REQ-002"
    assert len(caplog.records) == 1


@pytest.mark.req("RF-11")
def test_un_identificador_declarado_dos_veces_da_un_solo_aviso():
    resultado = resolve_explicit_links([], [], declared_ids=["REQ-009", "REQ-009"])

    assert [a.missing_id for a in resultado.warnings] == ["REQ-009"]


@pytest.mark.req("RF-11")
def test_un_identificador_repetido_entre_ficheros_da_un_aviso_con_los_dos_lugares(caplog):
    en_a = TestCase(id="TC-01", title="a", source=SourceLocation("pruebas/a.feature", 3))
    en_b = TestCase(id="TC-01", title="b", source=SourceLocation("pruebas/b.feature", 8))

    with caplog.at_level(logging.WARNING, logger="dt.linking.explicit"):
        resultado = resolve_explicit_links([en_a, en_b], [])

    assert resultado.duplicates == (DuplicateIdentifier("TC-01", en_a.source, en_b.source),)
    texto = str(resultado.duplicates[0])
    assert "TC-01" in texto
    assert "pruebas/a.feature:3" in texto
    assert "pruebas/b.feature:8" in texto
    assert resultado.warnings == ()
    assert len(caplog.records) == 1


@pytest.mark.req("RF-11")
def test_un_identificador_repetido_sin_origen_conocido_tambien_se_avisa():
    resultado = resolve_explicit_links([*requisitos(1), *requisitos(1)], [])

    (duplicado,) = resultado.duplicates
    assert duplicado.id == "REQ-001"
    assert "origen desconocido" in str(duplicado)


def test_sin_enlaces_no_hay_nada_que_resolver():
    assert resolve_explicit_links(requisitos(1), []) == ResolvedLinks(
        links=(), warnings=(), duplicates=()
    )


def test_los_enlaces_resueltos_se_convierten_en_tripletas_del_grafo():
    modelo = parse_sysml(SYSML, "dron.sysml")
    artefactos = [*requisitos(1, 2), *pruebas(7), *modelo.parts]

    resultado = resolve_explicit_links(artefactos, modelo.links)
    grafo = to_graph(artefactos, resultado.links)

    def uri(identificador: str) -> URIRef:
        return URIRef(artifact_uri(identificador))

    assert (uri("REQ-001"), OSLC_RM.satisfiedBy, uri("PART-Battery")) in grafo
    assert (uri("REQ-002"), OSLC_RM.satisfiedBy, uri("PART-Radio")) in grafo
    assert (uri("TC-07"), OSLC_QM.validatesRequirement, uri("REQ-001")) in grafo
    assert len(list(grafo.triples((None, OSLC_RM.satisfiedBy, None)))) == 2
    assert len(list(grafo.triples((None, OSLC_QM.validatesRequirement, None)))) == 1


def leer_caso(version: str):
    """Artefactos, enlaces e identificadores declarados al leer los tres ficheros de una versión."""
    carpeta = DATA / version
    modelo = parse_sysml_file(carpeta / "modelo.sysml")
    requisitos_leidos = parse_reqif_file(carpeta / "requisitos.reqif")
    pruebas_leidas = [
        parse_gherkin_file(f) for f in sorted((carpeta / "pruebas").glob("*.feature"))
    ]
    artefactos = [
        *requisitos_leidos,
        *modelo.parts,
        *(t for p in pruebas_leidas for t in p.test_cases),
    ]
    enlaces = [*modelo.links, *(e for p in pruebas_leidas for e in p.links)]
    declarados = [*modelo.requirement_ids, *modelo.test_case_ids]
    return artefactos, enlaces, declarados


def enlaces_explicitos_esperados(columna: str) -> set[tuple[str, str, str]]:
    with (DATA / "ground-truth.csv").open(encoding="utf-8", newline="") as f:
        return {
            (fila["origen"], fila["relacion"], fila["destino"])
            for fila in csv.DictReader(f)
            if fila[columna] == "si"
        }


@pytest.mark.req("RF-08", "RF-10", "RF-11")
@pytest.mark.parametrize(
    ("version", "columna", "total"),
    [
        ("sin-defectos", "explicito_sin_defectos", 29),
        ("con-defectos", "explicito_con_defectos", 20),
    ],
)
def test_el_caso_de_estudio_da_exactamente_sus_enlaces_explicitos_y_ningun_aviso(
    version, columna, total
):
    artefactos, enlaces, declarados = leer_caso(version)

    resultado = resolve_explicit_links(artefactos, enlaces, declared_ids=declarados)

    assert tripletas(resultado.links) == enlaces_explicitos_esperados(columna)
    assert len(resultado.links) == total
    assert declarados
    assert resultado.warnings == ()
    assert resultado.duplicates == ()


@pytest.mark.req("RF-08", "RF-09", "RF-10")
def test_se_resuelven_a_la_vez_los_enlaces_de_un_modelo_y_de_unas_pruebas():
    modelo = parse_sysml(SYSML, "dron.sysml")
    prueba = parse_gherkin(GHERKIN, "autonomia.feature")
    artefactos = [*requisitos(1, 2), *pruebas(7), *modelo.parts, *prueba.test_cases]

    resultado = resolve_explicit_links(artefactos, [*modelo.links, *prueba.links])

    assert tripletas(resultado.links) == {
        ("REQ-001", "satisfiedBy", "PART-Battery"),
        ("REQ-002", "satisfiedBy", "PART-Radio"),
        ("TC-07", "validatesRequirement", "REQ-001"),
        ("TC-01", "validatesRequirement", "REQ-001"),
    }
    assert resultado.warnings == ()
