"""Pruebas del parser de Gherkin (D4)."""

import csv
import re
from pathlib import Path

import pytest

from dt.ingest.gherkin_parser import (
    GherkinFeature,
    GherkinParseError,
    parse_gherkin,
    parse_gherkin_file,
)
from dt.model import LinkKind, SourceLocation

DATA = Path(__file__).resolve().parents[2] / "data"

# Un fichero con todas las construcciones admitidas: etiquetas en la característica, en una regla
# y en los escenarios, antecedentes, un esquema de escenario y otras etiquetas que se ignoran.
EJEMPLO = """\
# language: es
@REQ-100 @humo
Característica: Ejemplo con todas las construcciones admitidas

  Antecedentes:
    Dado un dron encendido

  @REQ-001
  Escenario: TC-01 Escenario con una etiqueta propia
    Cuando despega
    Entonces vuela

  Escenario: TC-02 Escenario sin etiquetas propias
    Cuando aterriza
    Entonces se detiene

  @REQ-002 @REQ-003 @wip
  Escenario: TC-03 Escenario con dos requisitos y otra etiqueta
    Cuando gira
    Entonces mantiene la altura

  @REQ-004
  Esquema del escenario: TC-04 Esquema con ejemplos
    Cuando vuela a <altura> m
    Entonces la cámara enfoca

    Ejemplos:
      | altura |
      | 10     |
      | 50     |

  @REQ-005
  Regla: Regla con etiqueta propia

    @REQ-006
    Escenario: TC-05 Escenario dentro de una regla
      Cuando recibe una orden
      Entonces la ejecuta
"""


def feature(*lineas: str) -> str:
    """Un fichero en español con las líneas dadas bajo la característica (desde la línea 4)."""
    return "\n".join(("# language: es", "Característica: Prueba", "", *lineas, ""))


@pytest.fixture(scope="module")
def ejemplo() -> GherkinFeature:
    return parse_gherkin(EJEMPLO, "ejemplo.feature")


# --- RF-03: identificador y etiquetas de requisito de cada escenario ----------------------


@pytest.mark.req("RF-03")
def test_un_caso_de_prueba_por_escenario_con_identificador_y_titulo(ejemplo):
    assert [(tc.id, tc.title) for tc in ejemplo.test_cases] == [
        ("TC-01", "Escenario con una etiqueta propia"),
        ("TC-02", "Escenario sin etiquetas propias"),
        ("TC-03", "Escenario con dos requisitos y otra etiqueta"),
        ("TC-04", "Esquema con ejemplos"),
        ("TC-05", "Escenario dentro de una regla"),
    ]


@pytest.mark.req("RF-03")
def test_etiquetas_propias_y_heredadas(ejemplo):
    # @REQ-100 está en la característica y @REQ-005 en la regla; las dos se heredan.
    assert ejemplo.requirements_of("TC-01") == ("REQ-100", "REQ-001")
    assert ejemplo.requirements_of("TC-02") == ("REQ-100",)
    assert ejemplo.requirements_of("TC-03") == ("REQ-100", "REQ-002", "REQ-003")
    assert ejemplo.requirements_of("TC-04") == ("REQ-100", "REQ-004")
    assert ejemplo.requirements_of("TC-05") == ("REQ-100", "REQ-005", "REQ-006")


@pytest.mark.req("RF-03")
def test_escenarios_etiquetados_y_sin_etiquetar():
    texto = feature(
        "  @REQ-001",
        "  Escenario: TC-01 Etiquetado",
        "    Dado algo",
        "",
        "  Escenario: TC-02 Sin etiquetar",
        "    Dado algo",
    )
    resultado = parse_gherkin(texto)
    assert [tc.id for tc in resultado.test_cases] == ["TC-01", "TC-02"]
    assert resultado.requirements_of("TC-01") == ("REQ-001",)
    assert resultado.requirements_of("TC-02") == ()


@pytest.mark.req("RF-03")
def test_enlaces_de_validacion_con_su_procedencia(tmp_path):
    ruta = tmp_path / "ejemplo.feature"
    ruta.write_text(EJEMPLO, encoding="utf-8")
    resultado = parse_gherkin_file(ruta)
    tc01 = resultado.test_cases[0]
    assert tc01.source == SourceLocation(ruta.as_posix(), 9)
    assert tc01.uri == "https://w3id.org/kdt/id/tc/TC-01"
    enlace = next(e for e in resultado.links if (e.source, e.target) == ("TC-01", "REQ-001"))
    assert enlace.kind is LinkKind.VALIDATES_REQUIREMENT
    assert enlace.location == SourceLocation(ruta.as_posix(), 8)


@pytest.mark.req("RF-03")
def test_ignora_las_etiquetas_que_no_son_de_requisito(ejemplo):
    assert {e.target for e in ejemplo.links} == {f"REQ-00{n}" for n in range(1, 7)} | {"REQ-100"}


@pytest.mark.req("RF-03")
def test_la_misma_etiqueta_heredada_y_propia_da_un_solo_enlace():
    texto = "# language: es\n@REQ-001\nCaracterística: X\n  @REQ-001\n  Escenario: TC-01 Y\n"
    assert parse_gherkin(texto).requirements_of("TC-01") == ("REQ-001",)


@pytest.mark.req("RF-03")
def test_fichero_en_ingles_sin_cabecera_de_idioma():
    texto = "Feature: X\n\n  @REQ-001\n  Scenario: TC-01 Takes off\n    Given a drone\n"
    resultado = parse_gherkin(texto)
    assert [(tc.id, tc.title) for tc in resultado.test_cases] == [("TC-01", "Takes off")]
    assert resultado.requirements_of("TC-01") == ("REQ-001",)


def test_fichero_vacio():
    assert parse_gherkin("# solo un comentario\n") == GherkinFeature(test_cases=(), links=())


# --- RF-03 con el caso de estudio del dron ------------------------------------------------


def enlaces_explicitos_de_pruebas(version: str) -> set[tuple[str, str]]:
    columna = "explicito_con_defectos" if version == "con-defectos" else "explicito_sin_defectos"
    with (DATA / "ground-truth.csv").open(encoding="utf-8", newline="") as fichero:
        return {
            (fila["origen"], fila["destino"])
            for fila in csv.DictReader(fichero)
            if fila["relacion"] == "validatesRequirement" and fila[columna] == "si"
        }


@pytest.mark.req("RF-03")
@pytest.mark.parametrize("version", ["sin-defectos", "con-defectos"])
def test_caso_de_estudio(version):
    leidos = [parse_gherkin_file(r) for r in sorted((DATA / version / "pruebas").glob("*.feature"))]
    casos = [tc.id for fichero in leidos for tc in fichero.test_cases]
    enlaces = {(e.source, e.target) for fichero in leidos for e in fichero.links}
    assert sorted(casos) == [f"TC-{n:02d}" for n in range(1, 11)]
    assert enlaces == enlaces_explicitos_de_pruebas(version)


# --- RF-04: errores con fichero, línea y motivo -------------------------------------------

ERRORES = {
    "línea que no es Gherkin": (
        feature("  Escenario: TC-01 A", "    Dado algo", "    esto no es un paso"),
        6,
        "esto no es un paso",
    ),
    "idioma desconocido": ("# language: xx\nFeature: X\n", 1, "xx"),
    "escenario sin identificador": (
        feature("  Escenario: TC-01 A", "", "  Escenario: Despegue sin identificador"),
        6,
        "Despegue sin identificador",
    ),
    "escenario con el identificador de otro tipo": (
        feature("  Escenario: REQ-001 No es una prueba"),
        4,
        "TC-",
    ),
    "identificador mal formado": (feature("  Escenario: TC--1 Mal"), 4, "TC--1"),
    "escenario sin nombre": (feature("  Escenario:"), 4, "TC-"),
    "etiqueta de requisito mal formada": (
        feature("  @REQ-002 @REQ-", "  Escenario: TC-01 A"),
        4,
        "@REQ-",
    ),
    "identificador repetido": (
        feature("  Escenario: TC-01 A", "", "  Escenario: TC-01 B"),
        6,
        "línea 4",
    ),
}


@pytest.mark.req("RF-04")
@pytest.mark.parametrize(("texto", "linea", "motivo"), ERRORES.values(), ids=ERRORES.keys())
def test_los_errores_indican_fichero_linea_y_motivo(texto, linea, motivo):
    with pytest.raises(GherkinParseError) as error:
        parse_gherkin(texto, "pruebas.feature")
    assert error.value.file == "pruebas.feature"
    assert error.value.line == linea
    assert motivo in error.value.reason
    assert re.fullmatch(rf"pruebas\.feature:{linea}: .+", str(error.value), re.DOTALL)


@pytest.mark.req("RF-04")
def test_error_en_un_fichero(tmp_path):
    ruta = tmp_path / "mal-formado.feature"
    ruta.write_text(feature("  Escenario: TC-01 A", "    Dado algo", "    no es un paso"), "utf-8")
    with pytest.raises(GherkinParseError) as error:
        parse_gherkin_file(ruta)
    assert (error.value.file, error.value.line) == (ruta.as_posix(), 6)
    assert error.value.reason.startswith("Error de sintaxis de Gherkin: ")


@pytest.mark.req("RF-04")
def test_varios_errores_de_sintaxis_indican_el_primero():
    texto = feature("  Escenario: TC-01 A", "    Dado algo", "    mal 1", "    mal 2")
    with pytest.raises(GherkinParseError) as error:
        parse_gherkin(texto)
    assert error.value.line == 6


@pytest.mark.req("RF-04")
def test_fichero_que_no_es_utf8(tmp_path):
    ruta = tmp_path / "latin1.feature"
    ruta.write_bytes(feature("  Escenario: TC-01 Señal").encode("latin-1"))
    with pytest.raises(GherkinParseError) as error:
        parse_gherkin_file(ruta)
    assert error.value.line == 2  # la í de "Característica"
    assert "UTF-8" in error.value.reason
