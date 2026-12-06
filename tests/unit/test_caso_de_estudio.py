"""Pruebas de coherencia del caso de estudio del dron (C2).

Comprueban que los ficheros fuente, el fichero de referencia y las respuestas esperadas
cuentan la misma historia. No usan los analizadores de la herramienta: leen los ficheros
con expresiones regulares y con la biblioteca estándar.
"""

import csv
import json
import re
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[2] / "data"
VERSIONES = ("con-defectos", "sin-defectos")
NS = {"r": "http://www.omg.org/spec/ReqIF/20110401/reqif.xsd"}

EARS = (
    r"^El dron deberá .+\.$",
    r"^Cuando .+, el dron deberá .+\.$",
    r"^Mientras .+, el dron deberá .+\.$",
    r"^Si .+, entonces el dron deberá .+\.$",
    r"^Donde .+, el dron deberá .+\.$",
)


def leer_csv(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8", newline="") as fichero:
        return list(csv.DictReader(fichero))


def verdad() -> list[dict[str, str]]:
    return leer_csv(DATA / "ground-truth.csv")


def explicitos(version: str) -> set[tuple[str, str, str]]:
    columna = "explicito_con_defectos" if version == "con-defectos" else "explicito_sin_defectos"
    return {(f["origen"], f["relacion"], f["destino"]) for f in verdad() if f[columna] == "si"}


def requisitos_reqif(version: str) -> dict[str, tuple[str, str]]:
    """Devuelve, por identificador, el título y la descripción de cada requisito."""
    raiz = ET.parse(DATA / version / "requisitos.reqif").getroot()
    salida = {}
    for objeto in raiz.iter(f"{{{NS['r']}}}SPEC-OBJECT"):
        valores = {}
        for valor in objeto.iter(f"{{{NS['r']}}}ATTRIBUTE-VALUE-STRING"):
            referencia = valor.find("r:DEFINITION/r:ATTRIBUTE-DEFINITION-STRING-REF", NS)
            valores[referencia.text] = valor.get("THE-VALUE")
        salida[valores["AD-ID"]] = (valores["AD-NOMBRE"], valores["AD-TEXTO"])
    return salida


def enlaces_sysml(version: str) -> set[tuple[str, str, str]]:
    texto = (DATA / version / "modelo.sysml").read_text(encoding="utf-8")
    partes = dict(re.findall(r"part <'(PART-\w+)'> (\w+);", texto))
    por_nombre_parte = {nombre: ident for ident, nombre in partes.items()}
    requisitos = {
        nombre: ident for ident, nombre in re.findall(r"requirement <'(REQ-\d+)'> (\w+);", texto)
    }
    return {
        (requisitos[req], "satisfiedBy", por_nombre_parte[parte])
        for req, parte in re.findall(r"satisfy (\w+) by (\w+);", texto)
    }


def enlaces_gherkin(version: str) -> tuple[set[tuple[str, str, str]], set[str]]:
    """Devuelve los enlaces de las etiquetas y el conjunto de todos los escenarios."""
    enlaces, escenarios = set(), set()
    for ruta in sorted((DATA / version / "pruebas").glob("*.feature")):
        etiquetas: list[str] = []
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea.startswith("@"):
                etiquetas += linea.split()
            elif coincidencia := re.match(r"Escenario: (TC-\d+) ", linea):
                prueba = coincidencia.group(1)
                escenarios.add(prueba)
                enlaces |= {(prueba, "validatesRequirement", e[1:]) for e in etiquetas}
                etiquetas = []
    return enlaces, escenarios


def vecinos(enlaces: set[tuple[str, str, str]]) -> dict[str, set[str]]:
    grafo: dict[str, set[str]] = {}
    for origen, _relacion, destino in enlaces:
        grafo.setdefault(origen, set()).add(destino)
        grafo.setdefault(destino, set()).add(origen)
    return grafo


def distancias(grafo: dict[str, set[str]], origen: str) -> dict[str, int]:
    visto = {origen: 0}
    cola = deque([origen])
    while cola:
        actual = cola.popleft()
        for siguiente in grafo.get(actual, ()):
            if siguiente not in visto:
                visto[siguiente] = visto[actual] + 1
                cola.append(siguiente)
    return visto


def huecos(version: str) -> set[tuple[str, str]]:
    """Calcula las violaciones SHACL esperadas (shape, nodo) a partir de los enlaces explícitos."""
    enlaces = explicitos(version)
    requisitos = set(requisitos_reqif(version))
    pruebas = enlaces_gherkin(version)[1]
    satisfechos = {o for o, rel, _d in enlaces if rel == "satisfiedBy"}
    verificados = {d for _o, rel, d in enlaces if rel == "validatesRequirement"}
    con_requisito = {o for o, rel, _d in enlaces if rel == "validatesRequirement"}
    return (
        {("RequirementSatisfiedShape", r) for r in requisitos - satisfechos}
        | {("RequirementVerifiedShape", r) for r in requisitos - verificados}
        | {("TestCaseLinkedShape", t) for t in pruebas - con_requisito}
    )


@pytest.mark.parametrize("version", VERSIONES)
def test_cada_version_tiene_los_tres_formatos_y_el_tamano_previsto(version):
    carpeta = DATA / version
    assert (carpeta / "requisitos.reqif").is_file()
    assert (carpeta / "modelo.sysml").is_file()
    assert len(requisitos_reqif(version)) == 10
    assert (
        len(re.findall(r"part <'PART-", (carpeta / "modelo.sysml").read_text(encoding="utf-8")))
        == 8
    )
    assert len(enlaces_gherkin(version)[1]) == 10


def test_los_requisitos_son_los_mismos_en_las_dos_versiones():
    con = (DATA / "con-defectos" / "requisitos.reqif").read_bytes()
    sin = (DATA / "sin-defectos" / "requisitos.reqif").read_bytes()
    assert con == sin


def test_los_requisitos_siguen_un_patron_ears():
    for ident, (_titulo, texto) in requisitos_reqif("sin-defectos").items():
        assert any(re.match(patron, texto) for patron in EARS), f"{ident}: {texto}"


@pytest.mark.parametrize("version", VERSIONES)
def test_los_enlaces_de_los_ficheros_coinciden_con_el_fichero_de_referencia(version):
    en_ficheros = enlaces_sysml(version) | enlaces_gherkin(version)[0]
    assert en_ficheros == explicitos(version)


def test_todos_los_enlaces_de_referencia_apuntan_a_artefactos_que_existen():
    requisitos = set(requisitos_reqif("sin-defectos"))
    partes = {p for _o, rel, p in explicitos("sin-defectos") if rel == "satisfiedBy"}
    pruebas = enlaces_gherkin("sin-defectos")[1]
    existentes = requisitos | partes | pruebas
    for fila in verdad():
        assert fila["origen"] in existentes
        assert fila["destino"] in existentes


def test_hay_al_menos_ocho_enlaces_implicitos_y_son_los_que_faltan_en_la_version_con_defectos():
    implicitos = {
        (f["origen"], f["relacion"], f["destino"])
        for f in verdad()
        if f["implicito_con_defectos"] == "si"
    }
    assert len(implicitos) >= 8
    assert implicitos == explicitos("sin-defectos") - explicitos("con-defectos")


def test_la_version_con_defectos_tiene_una_cadena_de_al_menos_tres_saltos():
    grafo = vecinos(explicitos("con-defectos"))
    mayor = max(max(distancias(grafo, nodo).values()) for nodo in grafo)
    assert mayor >= 3


def test_la_version_sin_defectos_no_tiene_huecos():
    assert huecos("sin-defectos") == set()


def test_las_violaciones_esperadas_son_las_que_dan_los_huecos_de_la_version_con_defectos():
    esperadas = leer_csv(DATA / "referencia" / "violaciones-shacl-esperadas.csv")
    assert {(f["shape"], f["nodo"]) for f in esperadas} == huecos("con-defectos")
    defectos = {
        f["id"]
        for f in leer_csv(DATA / "referencia" / "defectos.csv")
        if f["tipo"] != "omisión sin violación"
    }
    assert {f["defecto"] for f in esperadas} == defectos


def test_cada_defecto_indica_el_lugar_donde_se_inyecta():
    defectos = leer_csv(DATA / "referencia" / "defectos.csv")
    for defecto in defectos:
        sin = (DATA / "sin-defectos" / defecto["fichero"]).read_text(encoding="utf-8")
        con = (DATA / "con-defectos" / defecto["fichero"]).read_text(encoding="utf-8")
        linea = sin.splitlines()[int(defecto["linea_sin_defectos"]) - 1]
        assert linea.strip() == defecto["elemento_omitido"], defecto["id"]
        assert defecto["elemento_omitido"] not in con, defecto["id"]


def test_cada_enlace_implicito_tiene_su_defecto_documentado():
    defectos = {
        f["id"]: f["enlace_omitido"] for f in leer_csv(DATA / "referencia" / "defectos.csv")
    }
    implicitos = [f for f in verdad() if f["implicito_con_defectos"] == "si"]
    assert {f["motivo"] for f in implicitos} == set(defectos)
    for f in implicitos:
        assert defectos[f["motivo"]] == f"{f['origen']} {f['relacion']} {f['destino']}"


def test_las_respuestas_esperadas_coinciden_con_los_enlaces_de_referencia():
    esperadas = json.loads(
        (DATA / "referencia" / "consultas-esperadas.json").read_text(encoding="utf-8")
    )
    for version in VERSIONES:
        enlaces = explicitos(version)
        requisitos = sorted(requisitos_reqif(version))
        satisfaccion = {
            r: {p for o, rel, p in enlaces if rel == "satisfiedBy" and o == r} for r in requisitos
        }
        pruebas_de = {
            r: {t for t, rel, d in enlaces if rel == "validatesRequirement" and d == r}
            for r in requisitos
        }
        respuesta = esperadas[version]

        assert respuesta["Q1"]["partes"] == sorted(satisfaccion["REQ-001"])
        assert respuesta["Q1"]["pruebas"] == sorted(pruebas_de["REQ-001"])
        assert respuesta["Q2"]["requisitos"] == [
            r for r in requisitos if "PART-Battery" in satisfaccion[r]
        ]
        assert respuesta["Q3"]["requisitos_sin_prueba"] == [
            r for r in requisitos if not pruebas_de[r]
        ]
        de_vuelo = [r for r in requisitos if "PART-FlightCtrl" in satisfaccion[r]]
        assert respuesta["Q4"]["pruebas"] == sorted({t for r in de_vuelo for t in pruebas_de[r]})
        grafo = vecinos(enlaces)
        for caso in respuesta["Q5"]:
            alcanzables = set(distancias(grafo, caso["parametro"])) - {caso["parametro"]}
            assert caso["afectados"] == sorted(alcanzables)
        satisfechos = sum(1 for r in requisitos if satisfaccion[r])
        verificados = sum(1 for r in requisitos if pruebas_de[r])
        assert respuesta["Q6"]["satisfechos"] == satisfechos
        assert respuesta["Q6"]["verificados"] == verificados
        assert respuesta["Q6"]["porcentaje_satisfechos"] == round(
            100 * satisfechos / len(requisitos), 1
        )
        assert respuesta["Q6"]["porcentaje_verificados"] == round(
            100 * verificados / len(requisitos), 1
        )
