"""Pruebas del parser de ReqIF (D2)."""

import csv
import re
import xml.etree.ElementTree as ET
from pathlib import Path, PureWindowsPath
from xml.sax.saxutils import quoteattr

import pytest

from dt.ingest.reqif_parser import REQIF_NAMESPACE, ReqifParseError, parse_reqif, parse_reqif_file
from dt.model import Requirement, SourceLocation

DATA = Path(__file__).resolve().parents[2] / "data"

# Documento ReqIF 1.2 mínimo y válido: un tipo de requisito con los tres atributos de texto y
# otro tipo cuyo identificador es un entero, para probar los valores que no son de texto.
CABECERA = f"""\
<?xml version="1.0" encoding="UTF-8"?>
<REQ-IF xmlns="{REQIF_NAMESPACE}">
  <THE-HEADER>
    <REQ-IF-HEADER IDENTIFIER="HDR">
      <CREATION-TIME>2026-12-06T00:00:00Z</CREATION-TIME>
      <REQ-IF-TOOL-ID>pruebas</REQ-IF-TOOL-ID>
      <REQ-IF-VERSION>1.0</REQ-IF-VERSION>
      <SOURCE-TOOL-ID>pruebas</SOURCE-TOOL-ID>
      <TITLE>Pruebas del parser de ReqIF</TITLE>
    </REQ-IF-HEADER>
  </THE-HEADER>
  <CORE-CONTENT>
    <REQ-IF-CONTENT>
      <DATATYPES>
        <DATATYPE-DEFINITION-STRING IDENTIFIER="DT-TEXTO" LAST-CHANGE="2026-12-06T00:00:00Z" MAX-LENGTH="2000"/>
        <DATATYPE-DEFINITION-INTEGER IDENTIFIER="DT-ENTERO" LAST-CHANGE="2026-12-06T00:00:00Z" MAX="1000" MIN="0"/>
      </DATATYPES>
      <SPEC-TYPES>
        <SPEC-OBJECT-TYPE IDENTIFIER="SOT-REQ" LAST-CHANGE="2026-12-06T00:00:00Z" LONG-NAME="Requisito">
          <SPEC-ATTRIBUTES>
            <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="AD-ID" LAST-CHANGE="2026-12-06T00:00:00Z" LONG-NAME="ReqIF.ForeignID">
              <TYPE><DATATYPE-DEFINITION-STRING-REF>DT-TEXTO</DATATYPE-DEFINITION-STRING-REF></TYPE>
            </ATTRIBUTE-DEFINITION-STRING>
            <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="AD-NOMBRE" LAST-CHANGE="2026-12-06T00:00:00Z" LONG-NAME="ReqIF.Name">
              <TYPE><DATATYPE-DEFINITION-STRING-REF>DT-TEXTO</DATATYPE-DEFINITION-STRING-REF></TYPE>
            </ATTRIBUTE-DEFINITION-STRING>
            <ATTRIBUTE-DEFINITION-STRING IDENTIFIER="AD-TEXTO" LAST-CHANGE="2026-12-06T00:00:00Z" LONG-NAME="ReqIF.Text">
              <TYPE><DATATYPE-DEFINITION-STRING-REF>DT-TEXTO</DATATYPE-DEFINITION-STRING-REF></TYPE>
            </ATTRIBUTE-DEFINITION-STRING>
          </SPEC-ATTRIBUTES>
        </SPEC-OBJECT-TYPE>
        <SPEC-OBJECT-TYPE IDENTIFIER="SOT-NUM" LAST-CHANGE="2026-12-06T00:00:00Z" LONG-NAME="Requisito numerado">
          <SPEC-ATTRIBUTES>
            <ATTRIBUTE-DEFINITION-INTEGER IDENTIFIER="AD-NUM" LAST-CHANGE="2026-12-06T00:00:00Z" LONG-NAME="ReqIF.ForeignID">
              <TYPE><DATATYPE-DEFINITION-INTEGER-REF>DT-ENTERO</DATATYPE-DEFINITION-INTEGER-REF></TYPE>
            </ATTRIBUTE-DEFINITION-INTEGER>
          </SPEC-ATTRIBUTES>
        </SPEC-OBJECT-TYPE>
      </SPEC-TYPES>
      <SPEC-OBJECTS>
"""  # noqa: E501
PIE = """\
      </SPEC-OBJECTS>
    </REQ-IF-CONTENT>
  </CORE-CONTENT>
</REQ-IF>
"""


def requisito(
    identificador: str | None = "REQ-001",
    nombre: str | None = "Autonomía de vuelo",
    texto: str | None = "El dron deberá volar al menos 30 minutos.",
    *,
    objeto: str = "SO-1",
) -> str:
    """Un SPEC-OBJECT de tipo requisito; el atributo que vale ``None`` no se escribe."""
    valores = "".join(
        f"            <ATTRIBUTE-VALUE-STRING THE-VALUE={quoteattr(valor)}>\n"
        f"              <DEFINITION><ATTRIBUTE-DEFINITION-STRING-REF>{definicion}"
        "</ATTRIBUTE-DEFINITION-STRING-REF></DEFINITION>\n"
        "            </ATTRIBUTE-VALUE-STRING>\n"
        for valor, definicion in (
            (identificador, "AD-ID"),
            (nombre, "AD-NOMBRE"),
            (texto, "AD-TEXTO"),
        )
        if valor is not None
    )
    return (
        f'        <SPEC-OBJECT IDENTIFIER="{objeto}" LAST-CHANGE="2026-12-06T00:00:00Z">\n'
        f"          <VALUES>\n{valores}          </VALUES>\n"
        "          <TYPE><SPEC-OBJECT-TYPE-REF>SOT-REQ</SPEC-OBJECT-TYPE-REF></TYPE>\n"
        "        </SPEC-OBJECT>\n"
    )


REQUISITO_NUMERADO = """\
        <SPEC-OBJECT IDENTIFIER="SO-NUM" LAST-CHANGE="2026-12-06T00:00:00Z">
          <VALUES>
            <ATTRIBUTE-VALUE-INTEGER THE-VALUE="1">
              <DEFINITION><ATTRIBUTE-DEFINITION-INTEGER-REF>AD-NUM</ATTRIBUTE-DEFINITION-INTEGER-REF></DEFINITION>
            </ATTRIBUTE-VALUE-INTEGER>
          </VALUES>
          <TYPE><SPEC-OBJECT-TYPE-REF>SOT-NUM</SPEC-OBJECT-TYPE-REF></TYPE>
        </SPEC-OBJECT>
"""  # noqa: E501


def documento(*objetos: str) -> str:
    return CABECERA + "".join(objetos) + PIE


def linea(texto: str, fragmento: str) -> int:
    """Línea (desde 1) en la que aparece por primera vez ``fragmento``."""
    return texto[: texto.index(fragmento)].count("\n") + 1


def campos(requisitos: tuple[Requirement, ...]) -> list[tuple[str, str, str]]:
    return [(r.id, r.title, r.text) for r in requisitos]


TRES_REQUISITOS = documento(
    requisito("REQ-001", "Autonomía", "El dron deberá volar 30 minutos.", objeto="SO-1"),
    requisito("REQ-002", "Carga", "El dron deberá transportar 2 kg.", objeto="SO-2"),
    requisito("REQ-003", "Peso", "El dron deberá pesar como máximo 5 kg.", objeto="SO-3"),
)


@pytest.mark.req("RF-01")
def test_lee_un_requisito_por_cada_spec_object_con_identificador_titulo_y_texto():
    requisitos = parse_reqif(TRES_REQUISITOS, "requisitos.reqif")
    assert all(isinstance(r, Requirement) for r in requisitos)
    assert campos(requisitos) == [
        ("REQ-001", "Autonomía", "El dron deberá volar 30 minutos."),
        ("REQ-002", "Carga", "El dron deberá transportar 2 kg."),
        ("REQ-003", "Peso", "El dron deberá pesar como máximo 5 kg."),
    ]


def test_cada_requisito_recuerda_su_fichero_y_la_linea_de_su_spec_object():
    requisitos = parse_reqif(TRES_REQUISITOS, "requisitos.reqif")
    assert [r.source for r in requisitos] == [
        SourceLocation("requisitos.reqif", linea(TRES_REQUISITOS, f'IDENTIFIER="SO-{n}"'))
        for n in (1, 2, 3)
    ]


def test_ingerir_dos_veces_el_mismo_fichero_da_los_mismos_identificadores():
    primera = parse_reqif(TRES_REQUISITOS, "requisitos.reqif")
    segunda = parse_reqif(TRES_REQUISITOS, "requisitos.reqif")
    assert [r.id for r in primera] == [r.id for r in segunda]
    assert primera == segunda


def test_el_identificador_sale_de_foreign_id_y_no_del_identifier_del_spec_object():
    # Las herramientas suelen exportar un UUID como IDENTIFIER del SPEC-OBJECT.
    texto = documento(requisito("REQ-005", objeto="_9f3c2a1e-7b4d-4c1e-8a2f-5d6e7f8a9b0c"))
    assert [r.id for r in parse_reqif(texto)] == ["REQ-005"]


def test_el_texto_es_opcional():
    (requisito_sin_texto,) = parse_reqif(documento(requisito(texto=None)))
    assert requisito_sin_texto.text == ""


def test_los_caracteres_especiales_de_xml_se_leen_tal_cual():
    texto = 'Si la batería baja del 20 % & hay "viento", el dron deberá volver (< 5 min).'
    (leido,) = parse_reqif(documento(requisito(texto=texto)))
    assert leido.text == texto


def test_un_documento_sin_spec_objects_no_produce_requisitos():
    assert parse_reqif(documento()) == ()


def test_los_finales_de_linea_de_windows_no_cambian_el_resultado():
    windows = parse_reqif(TRES_REQUISITOS.replace("\n", "\r\n"), "requisitos.reqif")
    assert windows == parse_reqif(TRES_REQUISITOS, "requisitos.reqif")


# --- Caso de estudio ------------------------------------------------------------------

NS = {"r": REQIF_NAMESPACE}
ATRIBUTOS = {"AD-ID": "id", "AD-NOMBRE": "titulo", "AD-TEXTO": "texto"}


def requisitos_del_fichero(ruta: Path) -> list[tuple[str, str, str]]:
    """Lectura independiente del parser, con ElementTree: (identificador, título, texto)."""
    leidos = []
    for objeto in ET.parse(ruta).getroot().iterfind(".//r:SPEC-OBJECT", NS):
        valores = {
            ATRIBUTOS[v.findtext(".//r:ATTRIBUTE-DEFINITION-STRING-REF", namespaces=NS)]: v.get(
                "THE-VALUE"
            )
            for v in objeto.iterfind("r:VALUES/r:ATTRIBUTE-VALUE-STRING", NS)
        }
        leidos.append((valores["id"], valores["titulo"], valores["texto"]))
    return leidos


def requisitos_de_la_verdad_conocida() -> set[str]:
    with (DATA / "ground-truth.csv").open(encoding="utf-8", newline="") as fichero:
        return {
            identificador
            for fila in csv.DictReader(fichero)
            for identificador in (fila["origen"], fila["destino"])
            if identificador.startswith("REQ-")
        }


@pytest.mark.req("RF-01")
@pytest.mark.parametrize("carpeta", ["sin-defectos", "con-defectos"])
def test_el_caso_de_estudio_produce_sus_diez_requisitos(carpeta):
    ruta = DATA / carpeta / "requisitos.reqif"
    requisitos = parse_reqif_file(ruta)
    assert len(requisitos) == 10
    assert campos(requisitos) == requisitos_del_fichero(ruta)
    assert {r.id for r in requisitos} == requisitos_de_la_verdad_conocida()
    assert all(r.source.file == ruta.as_posix() for r in requisitos)


REPOSITORIO = DATA.parent
RELATIVA = "data/sin-defectos/requisitos.reqif"


@pytest.mark.parametrize(
    "ruta",
    [RELATIVA, Path(RELATIVA), PureWindowsPath(r"data\sin-defectos\requisitos.reqif")],
    ids=["texto", "Path", "Windows"],
)
def test_la_procedencia_es_la_ruta_indicada_en_formato_posix(ruta, monkeypatch):
    # D5 guarda este nombre en dt:sourceFile: no debe depender de la máquina ni del sistema.
    monkeypatch.chdir(REPOSITORIO)
    requisitos = parse_reqif_file(ruta)
    assert {r.source.file for r in requisitos} == {RELATIVA}


def test_parse_reqif_file_indica_la_ruta_del_fichero_en_los_errores(tmp_path):
    fichero = tmp_path / "roto.reqif"
    fichero.write_text("esto no es XML\n", encoding="utf-8")
    with pytest.raises(ReqifParseError) as error:
        parse_reqif_file(fichero)
    assert error.value.file == fichero.as_posix()


def test_un_fichero_que_no_esta_en_utf8_se_rechaza_con_su_linea(tmp_path):
    fichero = tmp_path / "latin1.reqif"
    fichero.write_bytes(documento(requisito(nombre="Autonomía")).encode("latin-1"))
    with pytest.raises(ReqifParseError) as error:
        parse_reqif_file(fichero)
    assert error.value.line == linea(documento(requisito()), 'THE-VALUE="Autonomía')
    assert "UTF-8" in error.value.reason


# --- Errores (RF-04) --------------------------------------------------------------------

SIN_IDENTIFIER = documento(requisito()).replace(' IDENTIFIER="SO-1"', "")
DOS_IGUALES = documento(requisito(objeto="SO-1"), requisito(objeto="SO-2"))
PRIMERO = 'IDENTIFIER="SO-1"'
NUMERADO = documento(REQUISITO_NUMERADO)
SIN_ID = documento(requisito(identificador=None))

# (texto, línea, fragmento del motivo)
ERRORES = {
    "fichero vacío": ("", 1, "No es XML bien formado"),
    "texto que no es XML": ("esto no es XML\n", 1, "No es XML bien formado"),
    "etiqueta sin cerrar": ("<REQ-IF>\n  <THE-HEADER>\n</REQ-IF>\n", 3, "THE-HEADER"),
    "raíz que no es REQ-IF": ('<?xml version="1.0"?>\n<DOC/>\n', 2, "<REQ-IF>"),
    "REQ-IF sin espacio de nombres": ("<REQ-IF/>", 1, REQIF_NAMESPACE),
    "REQ-IF de otro espacio de nombres": ('<REQ-IF xmlns="urn:otro"/>', 1, "urn:otro"),
    "documento sin cabecera": (
        f'<REQ-IF xmlns="{REQIF_NAMESPACE}">\n</REQ-IF>\n',
        1,
        "THE-HEADER",
    ),
    "SPEC-OBJECT sin IDENTIFIER": (
        SIN_IDENTIFIER,
        linea(SIN_IDENTIFIER, "<SPEC-OBJECT "),
        "IDENTIFIER",
    ),
    "requisito sin ReqIF.ForeignID": (SIN_ID, linea(SIN_ID, "<SPEC-OBJECT "), "ReqIF.ForeignID"),
    "requisito sin ReqIF.Name": (
        documento(requisito(nombre=None)),
        linea(documento(requisito()), "<SPEC-OBJECT "),
        "ReqIF.Name",
    ),
    "título vacío": (
        documento(requisito(nombre="  ")),
        linea(documento(requisito()), "<SPEC-OBJECT "),
        "vacío",
    ),
    "identificador mal formado": (
        documento(requisito(identificador="R1")),
        linea(documento(requisito()), "<SPEC-OBJECT "),
        "'R1'",
    ),
    "identificador de otro tipo": (
        documento(requisito(identificador="PART-Battery")),
        linea(documento(requisito()), "<SPEC-OBJECT "),
        "REQ-",
    ),
    "identificador repetido": (
        DOS_IGUALES,
        linea(DOS_IGUALES, 'IDENTIFIER="SO-2"'),
        f"línea {linea(DOS_IGUALES, PRIMERO)}",
    ),
    "identificador que no es de texto": (
        NUMERADO,
        linea(NUMERADO, "<ATTRIBUTE-VALUE-INTEGER"),
        "no ATTRIBUTE-VALUE-INTEGER",
    ),
}


# Sin marcador req: el RF-04 pide un fichero mal formado de cada formato (ReqIF, SysML v2 y
# Gherkin) y esta prueba solo cubre ReqIF. Se marcará con @pytest.mark.req("RF-04") cuando
# estén también los parsers de SysML v2 y de Gherkin (D3 y D4).
@pytest.mark.parametrize(("texto", "esperada", "motivo"), ERRORES.values(), ids=ERRORES.keys())
def test_los_errores_indican_fichero_linea_y_motivo(texto, esperada, motivo):
    with pytest.raises(ReqifParseError) as error:
        parse_reqif(texto, "requisitos.reqif")
    assert error.value.file == "requisitos.reqif"
    assert error.value.line == esperada
    assert motivo in error.value.reason
    assert re.fullmatch(rf"requisitos\.reqif:{esperada}: .+", str(error.value), re.DOTALL)
