"""Pruebas de la línea de comandos (D7) con un almacén en memoria en lugar de Fuseki.

``dt.cli.open_store`` se sustituye por un ``MemoryStore``, así que las órdenes recorren el mismo
código que con Fuseki salvo el cliente HTTP. Las pruebas contra un Fuseki real están en
``tests/functional/test_cli_fuseki.py``.
"""

import shutil
from contextlib import nullcontext
from importlib.metadata import entry_points

import pytest

from dt import cli
from dt.core import MemoryStore
from dt.store.client import MAIN_GRAPH

VERSIONES = ("sin-defectos", "con-defectos")
ORDENES = ("ingest", "validate", "trace", "impact")
# Un puerto en el que no escucha nada: la conexión se rechaza enseguida.
SIN_FUSEKI = "http://127.0.0.1:9"


@pytest.fixture
def almacen(monkeypatch, dt) -> MemoryStore:
    """Un almacén en memoria en lugar de Fuseki, con la raíz del repositorio como directorio."""
    store = MemoryStore()
    monkeypatch.setattr(cli, "open_store", lambda url: nullcontext(store))
    monkeypatch.chdir(dt.repositorio)
    return store


def test_el_ejecutable_dt_es_la_aplicacion_de_typer():
    (punto_de_entrada,) = entry_points(group="console_scripts", name="dt")
    assert punto_de_entrada.load() is cli.app


@pytest.mark.parametrize("orden", ORDENES)
def test_cada_orden_tiene_ayuda(dt, orden):
    resultado = dt(orden, "--help")
    assert resultado.exit_code == 0
    assert f"dt {orden}" in resultado.stdout


def test_sin_orden_se_muestra_la_ayuda_con_todas_las_ordenes(dt):
    salida = dt().output
    assert "Usage: dt" in salida
    assert all(orden in salida for orden in ORDENES)


# --- ingest -----------------------------------------------------------------------------


@pytest.mark.parametrize("version", VERSIONES)
def test_ingest_carga_los_artefactos_y_los_enlaces_explicitos(dt, almacen, version):
    salida = dt.ok("ingest", f"data/{version}")

    artefactos, enlaces = dt.contenido(almacen.get_graph(MAIN_GRAPH))
    assert artefactos == dt.artefactos_esperados()
    assert enlaces == dt.enlaces_esperados(version)
    assert "Artefactos: 10 requisitos, 8 partes, 10 casos de prueba." in salida
    assert f"Enlaces: {len(enlaces)} (" in salida
    assert f"Grafo <{MAIN_GRAPH}> cargado" in salida


def test_ingest_reemplaza_lo_que_habia_en_el_grafo(dt, almacen):
    dt.ok("ingest", "data/sin-defectos")
    dt.ok("ingest", "data/con-defectos")

    _artefactos, enlaces = dt.contenido(almacen.get_graph(MAIN_GRAPH))
    assert enlaces == dt.enlaces_esperados("con-defectos")


@pytest.mark.parametrize("directorio", [".", "data", "data/sin-defectos/pruebas"])
def test_la_procedencia_es_relativa_a_la_raiz_del_repositorio(dt, almacen, monkeypatch, directorio):
    monkeypatch.chdir(dt.repositorio / directorio)
    dt.ok("ingest", dt.repositorio / "data" / "sin-defectos")

    ficheros = {
        str(fichero)
        for _s, p, fichero in almacen.get_graph(MAIN_GRAPH)
        if p.endswith("#sourceFile")
    }
    assert ficheros == {
        "data/sin-defectos/requisitos.reqif",
        "data/sin-defectos/modelo.sysml",
        *(
            f"data/sin-defectos/pruebas/{nombre}.feature"
            for nombre in ("autonomia", "carga", "comunicaciones", "navegacion", "vuelo")
        ),
    }


def test_con_base_la_procedencia_es_relativa_a_esa_carpeta(dt, almacen, tmp_path):
    shutil.copytree(dt.repositorio / "data" / "sin-defectos", tmp_path / "caso")

    salida = dt.ok("ingest", tmp_path / "caso", "--base", tmp_path)

    assert "  caso/modelo.sysml" in salida
    assert "caso/requisitos.reqif" in {
        str(fichero)
        for _s, p, fichero in almacen.get_graph(MAIN_GRAPH)
        if p.endswith("#sourceFile")
    }


def test_un_fichero_fuera_de_la_carpeta_base_es_un_error(dt, almacen, tmp_path):
    fichero = tmp_path / "modelo.sysml"
    shutil.copy(dt.repositorio / "data" / "sin-defectos" / "modelo.sysml", fichero)

    resultado = dt("ingest", fichero)

    assert resultado.exit_code == 1
    assert "fuera de la carpeta base" in resultado.stderr
    assert len(almacen.get_graph(MAIN_GRAPH)) == 0


@pytest.mark.req("RF-04")
@pytest.mark.parametrize(
    ("nombre", "contenido", "esperado"),
    [
        ("requisitos.reqif", b"<REQ-IF>\n<sin-cerrar>", "requisitos.reqif:2:"),
        ("modelo.sysml", b"package Dron {\n  part battery\n}", "modelo.sysml:3:"),
        ("vuelo.feature", b"# language: es\nEscenario sin caracteristica", "vuelo.feature:2:"),
        ("vuelo.feature", b"# language: es\n\xff", "vuelo.feature:2: El fichero no est"),
    ],
    ids=["reqif", "sysml", "gherkin", "utf-8"],
)
def test_un_fichero_mal_formado_no_carga_nada_y_dice_donde_esta_el_error(
    dt, almacen, tmp_path, nombre, contenido, esperado
):
    dt.ok("ingest", "data/con-defectos")
    antes = almacen.get_graph(MAIN_GRAPH)
    (tmp_path / nombre).write_bytes(contenido)

    resultado = dt("ingest", tmp_path, "--base", tmp_path)

    assert resultado.exit_code == 1
    assert resultado.stderr.startswith(f"Error: {esperado}")
    assert set(almacen.get_graph(MAIN_GRAPH)) == set(antes)


def test_los_identificadores_repetidos_no_cargan_nada(dt, almacen):
    # data/ tiene las dos versiones del caso de estudio: todos los artefactos están dos veces.
    resultado = dt("ingest", "data")

    assert resultado.exit_code == 1
    assert "identificadores repetidos" in resultado.stderr
    assert "REQ-001: está repetido (data/sin-defectos/requisitos.reqif:" in resultado.stderr
    assert len(almacen.get_graph(MAIN_GRAPH)) == 0


def test_las_referencias_rotas_se_avisan_y_no_impiden_la_carga(dt, almacen):
    # Solo las pruebas: las etiquetas @REQ-xxx apuntan a requisitos que no se han leído.
    resultado = dt("ingest", "data/sin-defectos/pruebas")

    assert resultado.exit_code == 0
    assert (
        "Aviso: data/sin-defectos/pruebas/autonomia.feature:4: validatesRequirement de TC-01 "
        "a REQ-001: el destino REQ-001 no existe."
    ) in resultado.stderr
    assert "10 referencias rotas: esos enlaces no entran en el grafo." in resultado.stderr
    artefactos, enlaces = dt.contenido(almacen.get_graph(MAIN_GRAPH))
    assert len(artefactos) == 10
    assert enlaces == set()


@pytest.mark.parametrize(
    ("argumentos", "mensaje"),
    [
        (["README.md"], "no es un fichero ReqIF, SysML v2 ni Gherkin"),
        (["docs/adr"], "No hay ficheros .reqif, .sysml, .feature en docs/adr."),
    ],
    ids=["extension", "carpeta-sin-ficheros"],
)
def test_rutas_sin_ficheros_fuente(dt, almacen, argumentos, mensaje):
    resultado = dt("ingest", *argumentos)
    assert resultado.exit_code == 1
    assert mensaje in resultado.stderr


def test_una_ruta_que_no_existe_es_un_error_de_uso(dt, almacen):
    assert dt("ingest", "data/no-existe").exit_code == 2


# --- trace, impact y validate -----------------------------------------------------------


@pytest.mark.req("RF-32")
@pytest.mark.parametrize("version", VERSIONES)
def test_trace_impact_y_validate_dan_las_respuestas_esperadas_a_q1_q6(dt, almacen, version):
    dt.ok("ingest", f"data/{version}")
    dt.comprobar_consultas(version)


def test_trace_de_un_requisito_muestra_su_titulo_y_su_cadena(dt, almacen):
    dt.ok("ingest", "data/con-defectos")

    assert dt.ok("trace", "REQ-004").splitlines() == [
        "REQ-004 · Alcance del enlace de radio (requisito)",
        "Partes que lo satisfacen (Q1): ninguna",
        "Pruebas que lo validan (Q1): ninguna",
    ]


def test_impact_de_un_caso_de_prueba(dt, almacen):
    dt.ok("ingest", "data/con-defectos")

    assert dt.ok("impact", "TC-02").splitlines() == [
        "Impacto de un cambio en TC-02 · Transporte de la carga máxima (Q5): "
        "5 artefactos afectados",
        "  Requisitos: REQ-002, REQ-003",
        "  Partes: PART-Frame, PART-Payload",
        "  Casos de prueba: TC-03",
    ]


@pytest.mark.parametrize("orden", ["trace", "impact"])
def test_un_artefacto_que_no_esta_en_el_grafo(dt, almacen, orden):
    dt.ok("ingest", "data/con-defectos")

    resultado = dt(orden, "REQ-999")

    assert resultado.exit_code == 1
    assert resultado.stderr == f"Error: REQ-999 no está en el grafo <{MAIN_GRAPH}>.\n"


@pytest.mark.parametrize(
    "argumentos",
    [["trace", "TC-01"], ["trace", "REQ_001"], ["impact", "requisito-1"]],
    ids=["trace-de-una-prueba", "trace-id-no-valido", "impact-id-no-valido"],
)
def test_un_identificador_no_admitido_es_un_error_de_uso(dt, almacen, argumentos):
    assert dt(*argumentos).exit_code == 2


def test_validate_de_un_grafo_vacio_pide_ejecutar_ingest(dt, almacen):
    resultado = dt("validate")

    assert resultado.exit_code == 1
    assert "no hay artefactos que validar. ¿Has ejecutado dt ingest?" in resultado.stderr


def test_las_ordenes_usan_el_grafo_indicado(dt, almacen):
    dt.ok("ingest", "data/sin-defectos", "--graph", "urn:dt:graph:otro")

    assert len(almacen.get_graph(MAIN_GRAPH)) == 0
    dt.comprobar_consultas("sin-defectos", "--graph", "urn:dt:graph:otro")


# --- validate de ficheros, sin Fuseki ---------------------------------------------------


@pytest.mark.req("RF-41")
@pytest.mark.parametrize("version", VERSIONES)
def test_validate_de_los_ficheros_del_caso_de_estudio(dt, monkeypatch, version):
    monkeypatch.chdir(dt.repositorio)

    informe = dt.ok("validate", f"data/{version}", "--fuseki", SIN_FUSEKI)

    assert informe.startswith(f"Ficheros de data/{version}: 28 artefactos.\n")
    assert dt.huecos(informe) == dt.huecos_esperados(version)
    if version == "sin-defectos":
        assert "Huecos de trazabilidad (SHACL): ninguno" in informe
    else:
        assert "Huecos de trazabilidad (SHACL): 8" in informe


@pytest.mark.parametrize(("version", "codigo"), [("sin-defectos", 0), ("con-defectos", 1)])
def test_validate_strict_falla_si_hay_huecos(dt, monkeypatch, version, codigo):
    monkeypatch.chdir(dt.repositorio)

    resultado = dt("validate", f"data/{version}", "--strict")

    assert resultado.exit_code == codigo
    if codigo:
        assert resultado.stderr == "Error: 8 huecos de trazabilidad (--strict).\n"


def test_validate_de_ficheros_avisa_de_las_referencias_rotas(dt, monkeypatch):
    monkeypatch.chdir(dt.repositorio)

    resultado = dt("validate", "data/sin-defectos/pruebas")

    assert resultado.exit_code == 0
    assert "Aviso: data/sin-defectos/pruebas/autonomia.feature:4:" in resultado.stderr
    assert "TestCaseLinkedShape" in resultado.stdout


# --- Fuseki no disponible ---------------------------------------------------------------


@pytest.mark.parametrize(
    "argumentos",
    [["ingest", "data/sin-defectos"], ["validate"], ["trace", "REQ-001"], ["impact", "REQ-001"]],
    ids=ORDENES,
)
def test_sin_fuseki_cada_orden_lo_dice_y_termina_con_error(dt, monkeypatch, argumentos):
    monkeypatch.chdir(dt.repositorio)

    resultado = dt(*argumentos, "--fuseki", SIN_FUSEKI)

    assert resultado.exit_code == 1
    assert resultado.stderr.startswith("Error: ")
    assert SIN_FUSEKI in resultado.stderr
