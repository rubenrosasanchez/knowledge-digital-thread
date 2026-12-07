"""Pruebas del parser del subconjunto de SysML v2 (D3)."""

import csv
import re
from pathlib import Path

import pytest

from dt.ingest.sysml_parser import SysmlParseError, parse_sysml, parse_sysml_file
from dt.model import Link, LinkKind, Part, SourceLocation

DATA = Path(__file__).resolve().parents[2] / "data"

# Un modelo con todas las construcciones del subconjunto (RF-02).
MODELO_COMPLETO = """\
// Comentario de línea.
package Dron {
    /* Comentario
       de bloque. */
    part def <'PART-Tipo'> Tipo;
    part def SinIdentificador;
    part <'PART-Battery'> battery;
    part <'PART-Radio'> radio;

    package Interno {
        part <'PART-GPS'> gps;
    }

    requirement <'REQ-001'> autonomia;
    requirement <'REQ-002'> alcance;

    satisfy autonomia by battery;
    satisfy alcance by radio;

    verification <'TC-07'> pruebaAutonomia {
        objective {
            verify autonomia;
            verify alcance;
        }
    }
    verification <'TC-08'> pruebaSinObjetivo { }
}
"""

# Un modelo mínimo con un requisito y una parte, para añadir lo que cada prueba necesita.
BASE = "requirement <'REQ-001'> r;\npart <'PART-A'> a;\n"


def enlace(origen: str, tipo: LinkKind, destino: str) -> tuple[str, LinkKind, str]:
    return (origen, tipo, destino)


def tripletas(enlaces: tuple[Link, ...]) -> set[tuple[str, LinkKind, str]]:
    return {(e.source, e.kind, e.target) for e in enlaces}


@pytest.fixture(scope="module")
def modelo_completo():
    return parse_sysml(MODELO_COMPLETO, "dron.sysml")


@pytest.mark.req("RF-02")
def test_el_modelo_completo_produce_las_partes_esperadas(modelo_completo):
    assert {p.id: p.title for p in modelo_completo.parts} == {
        "PART-Tipo": "Tipo",
        "PART-Battery": "battery",
        "PART-Radio": "radio",
        "PART-GPS": "gps",
    }


@pytest.mark.req("RF-02")
def test_el_modelo_completo_referencia_requisitos_y_pruebas_por_su_nombre_corto(modelo_completo):
    assert modelo_completo.requirement_ids == ("REQ-001", "REQ-002")
    assert modelo_completo.test_case_ids == ("TC-07", "TC-08")


@pytest.mark.req("RF-02")
def test_el_modelo_completo_produce_los_enlaces_esperados(modelo_completo):
    assert tripletas(modelo_completo.links) == {
        enlace("REQ-001", LinkKind.SATISFIED_BY, "PART-Battery"),
        enlace("REQ-002", LinkKind.SATISFIED_BY, "PART-Radio"),
        enlace("TC-07", LinkKind.VALIDATES_REQUIREMENT, "REQ-001"),
        enlace("TC-07", LinkKind.VALIDATES_REQUIREMENT, "REQ-002"),
    }


@pytest.mark.req("RF-02")
def test_verify_va_de_la_prueba_que_lo_contiene_al_requisito():
    modelo = parse_sysml(BASE + "verification <'TC-07'> t { objective { verify r; } }")
    assert tripletas(modelo.links) == {enlace("TC-07", LinkKind.VALIDATES_REQUIREMENT, "REQ-001")}


def test_los_elementos_recuerdan_su_fichero_y_su_linea(modelo_completo):
    bateria = next(p for p in modelo_completo.parts if p.id == "PART-Battery")
    assert bateria.source == SourceLocation("dron.sysml", 7)
    lineas = {(e.source, e.target): e.location.line for e in modelo_completo.links}
    assert lineas[("REQ-001", "PART-Battery")] == 17
    assert lineas[("TC-07", "REQ-002")] == 23


def test_un_modelo_vacio_o_solo_con_comentarios_no_produce_nada():
    modelo = parse_sysml("// nada que declarar\n")
    assert modelo == parse_sysml("")
    assert (modelo.parts, modelo.requirement_ids, modelo.test_case_ids, modelo.links) == (
        (),
        (),
        (),
        (),
    )


def test_se_puede_referenciar_un_elemento_declarado_mas_abajo():
    modelo = parse_sysml(
        "verification <'TC-01'> t { objective { verify r; } }\nsatisfy r by a;\n" + BASE,
    )
    assert tripletas(modelo.links) == {
        enlace("REQ-001", LinkKind.SATISFIED_BY, "PART-A"),
        enlace("TC-01", LinkKind.VALIDATES_REQUIREMENT, "REQ-001"),
    }


def test_un_requisito_o_una_prueba_declarados_aqui_pueden_no_existir_en_otros_ficheros():
    # Que REQ-099 o TC-99 existan en ReqIF o en Gherkin lo comprueba la resolución de enlaces.
    modelo = parse_sysml(
        "requirement <'REQ-099'> fantasma;\n"
        "verification <'TC-99'> t { objective { verify fantasma; } }\n"
    )
    assert tripletas(modelo.links) == {enlace("TC-99", LinkKind.VALIDATES_REQUIREMENT, "REQ-099")}


def test_las_palabras_clave_no_impiden_nombres_que_empiezan_igual():
    modelo = parse_sysml("part <'PART-A'> partial; requirement <'REQ-001'> verification_r;")
    assert [p.title for p in modelo.parts] == ["partial"]


def test_los_finales_de_linea_de_windows_no_cambian_el_resultado(modelo_completo):
    modelo = parse_sysml(MODELO_COMPLETO.replace("\n", "\r\n"), "dron.sysml")
    assert modelo == modelo_completo


# --- Caso de estudio ------------------------------------------------------------------


def satisfacciones_esperadas(columna: str) -> set[tuple[str, LinkKind, str]]:
    with (DATA / "ground-truth.csv").open(encoding="utf-8", newline="") as fichero:
        return {
            enlace(f["origen"], LinkKind.SATISFIED_BY, f["destino"])
            for f in csv.DictReader(fichero)
            if f["relacion"] == "satisfiedBy" and f[columna] == "si"
        }


@pytest.mark.req("RF-02")
@pytest.mark.parametrize(
    ("carpeta", "columna"),
    [
        ("sin-defectos", "explicito_sin_defectos"),
        ("con-defectos", "explicito_con_defectos"),
    ],
)
def test_el_caso_de_estudio_produce_los_enlaces_de_la_verdad_conocida(carpeta, columna):
    modelo = parse_sysml_file(DATA / carpeta / "modelo.sysml")
    assert tripletas(modelo.links) == satisfacciones_esperadas(columna)


def test_el_caso_de_estudio_declara_ocho_partes_y_diez_requisitos():
    modelo = parse_sysml_file(DATA / "sin-defectos" / "modelo.sysml")
    assert len(modelo.parts) == 8
    assert len(modelo.requirement_ids) == 10
    assert all(isinstance(p, Part) for p in modelo.parts)


def test_parse_sysml_file_indica_la_ruta_del_fichero_en_los_errores(tmp_path):
    fichero = tmp_path / "roto.sysml"
    fichero.write_text("part <'PART-A'> a\n", encoding="utf-8")
    with pytest.raises(SysmlParseError) as error:
        parse_sysml_file(fichero)
    assert error.value.file == fichero.as_posix()


# --- Errores (RF-04) --------------------------------------------------------------------

# (texto, línea, fragmento del motivo)
ERRORES = {
    "falta el punto y coma": ("part <'PART-A'> a\n", 1, "`;`"),
    "bloque sin cerrar": ("package P {\n  part <'PART-A'> a;\n", 2, "`}`"),
    "carácter ajeno al lenguaje": ("package P {\n  part <'PART-A'> a;\n  @\n}", 3, "'@'"),
    "relación sin by": ("part <'PART-A'> a;\nsatisfy a a;\n", 2, "`by`"),
    "palabra clave desconocida": ("\n\nconnection c;\n", 3, "`connection`"),
    "nombre corto sin cerrar": ("part <'PART-A> a;", 1, "'<'"),
    "verify fuera de una prueba": ("requirement <'REQ-001'> r;\nverify r;\n", 2, "`verify`"),
    "verify sin nombre": (
        "verification <'TC-01'> t {\n  objective {\n    verify;\n  }\n}",
        3,
        "un nombre",
    ),
    "verification sin llave": ("verification <'TC-01'> t;\n", 1, "`;`"),
    "nombre corto como referencia": (BASE + "satisfy <'REQ-001'> by a;\n", 3, "un nombre"),
    "parte sin nombre corto": ("\npart a;\n", 2, "nombre corto"),
    "requisito sin nombre corto": ("requirement r;", 1, "nombre corto"),
    "prueba sin nombre corto": ("verification t { }", 1, "nombre corto"),
    "identificador de otro tipo": ("part <'REQ-001'> a;", 1, "PART-"),
    "prueba con identificador de parte": ("verification <'PART-A'> t { }", 1, "TC-"),
    "identificador mal formado": ("part <'Battery'> a;", 1, "Battery"),
    "nombre corto vacío": ("part <''> a;", 1, "no válido"),
    "nombre repetido": ("part <'PART-A'> a;\npart <'PART-B'> a;\n", 2, "línea 1"),
    "identificador repetido": ("part <'PART-A'> a;\npart <'PART-A'> b;\n", 2, "línea 1"),
    "satisfy con un nombre sin declarar": (BASE + "satisfy r by x;\n", 3, "«x»"),
    "verify con un nombre sin declarar": (
        "verification <'TC-01'> t {\n  objective {\n    verify r;\n  }\n}",
        3,
        "«r»",
    ),
    "referencia a una definición sin nombre corto": (
        BASE + "part def Tipo;\nsatisfy r by Tipo;\n",
        4,
        "no tiene nombre corto",
    ),
    "satisfy con la parte y el requisito al revés": (BASE + "satisfy a by r;\n", 3, "REQ-"),
    "verify de algo que no es un requisito": (
        BASE + "verification <'TC-01'> t {\n  objective {\n    verify a;\n  }\n}",
        5,
        "REQ-",
    ),
}


# Sin marcador req: el RF-04 pide un fichero mal formado de cada formato (ReqIF, SysML v2 y
# Gherkin) y esta prueba solo cubre SysML v2. Se marcará con @pytest.mark.req("RF-04") cuando
# estén también los parsers de ReqIF y de Gherkin (D2 y D4).
@pytest.mark.parametrize(("texto", "linea", "motivo"), ERRORES.values(), ids=ERRORES.keys())
def test_los_errores_indican_fichero_linea_y_motivo(texto, linea, motivo):
    with pytest.raises(SysmlParseError) as error:
        parse_sysml(texto, "modelo.sysml")
    assert error.value.file == "modelo.sysml"
    assert error.value.line == linea
    assert motivo in error.value.reason
    assert re.fullmatch(rf"modelo\.sysml:{linea}: .+", str(error.value))
