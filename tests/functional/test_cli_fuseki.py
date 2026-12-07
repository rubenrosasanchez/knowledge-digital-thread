"""Pruebas funcionales de la línea de comandos (D7) contra un Fuseki real.

Ejecutan las órdenes de ``dt`` sobre el caso de estudio. Cada prueba trabaja en un grafo con
nombre propio (``--graph``), no en ``urn:dt:graph:main``, para no pisar los datos de la
plataforma, y lo borra al terminar.
"""

import shutil
import uuid
from collections.abc import Iterator

import pytest
from rdflib.compare import isomorphic

from dt.store.client import FusekiClient
from dt.store.health import fuseki_is_up, fuseki_url

pytestmark = pytest.mark.functional

VERSIONES = ("sin-defectos", "con-defectos")
# Defecto DEF-01: el satisfy de REQ-004, que es el único enlace de PART-Radio a REQ-004.
SATISFY_DE_REQ_004 = "satisfy alcanceRadio by radio;"


@pytest.fixture
def fuseki() -> Iterator[FusekiClient]:
    if not fuseki_is_up(fuseki_url()):
        pytest.skip(f"Fuseki no responde en {fuseki_url()}")
    with FusekiClient() as client:
        yield client


@pytest.fixture
def grafo(fuseki: FusekiClient, dt, monkeypatch) -> Iterator[str]:
    """URI de un grafo exclusivo de la prueba, con la raíz del repositorio como directorio."""
    monkeypatch.chdir(dt.repositorio)
    uri = f"urn:dt:test:{uuid.uuid4()}:main"
    yield uri
    fuseki.delete_graph(uri)


@pytest.mark.req("RF-31", "RNF-02")
def test_ingest_carga_el_caso_de_estudio_y_una_nueva_ingesta_lo_reemplaza(
    dt, fuseki, grafo, tmp_path
):
    dt.ok("ingest", "data/sin-defectos", "--graph", grafo)

    primera = fuseki.get_graph(grafo)
    artefactos, enlaces = dt.contenido(primera)
    assert artefactos == dt.artefactos_esperados()
    assert enlaces == dt.enlaces_esperados("sin-defectos")
    q1 = dt.ok("trace", "REQ-001", "--graph", grafo)
    assert dt.ids(q1, "Partes que lo satisfacen") == ["PART-Battery", "PART-Motors"]
    assert dt.ids(q1, "Pruebas que lo validan") == ["TC-01"]
    assert "REQ-004" in dt.afectados(dt.ok("impact", "PART-Radio", "--graph", grafo))

    # Los mismos ficheros dan el mismo grafo (RNF-02).
    dt.ok("ingest", "data/sin-defectos", "--graph", grafo)
    assert isomorphic(fuseki.get_graph(grafo), primera)

    # Se quita un satisfy del modelo y se vuelve a ingerir: el grafo y el impacto lo reflejan.
    caso = tmp_path / "sin-defectos"
    shutil.copytree(dt.repositorio / "data" / "sin-defectos", caso)
    modelo = caso / "modelo.sysml"
    texto = modelo.read_text(encoding="utf-8")
    assert SATISFY_DE_REQ_004 in texto
    modelo.write_text(texto.replace(SATISFY_DE_REQ_004, ""), encoding="utf-8")

    dt.ok("ingest", caso, "--base", tmp_path, "--graph", grafo)

    artefactos, enlaces = dt.contenido(fuseki.get_graph(grafo))
    assert artefactos == dt.artefactos_esperados()
    assert enlaces == dt.enlaces_esperados("sin-defectos") - {
        ("REQ-004", "satisfiedBy", "PART-Radio")
    }
    afectados = dt.afectados(dt.ok("impact", "PART-Radio", "--graph", grafo))
    assert "REQ-004" not in afectados
    assert "TC-04" not in afectados


@pytest.mark.req("RF-32")
@pytest.mark.parametrize("version", VERSIONES)
def test_las_ordenes_dan_las_respuestas_esperadas_a_q1_q6(dt, grafo, version):
    dt.ok("ingest", f"data/{version}", "--graph", grafo)
    dt.comprobar_consultas(version, "--graph", grafo)


@pytest.mark.req("RF-24", "RF-41")
@pytest.mark.parametrize("version", VERSIONES)
def test_validate_informa_de_los_huecos_sin_impedir_la_carga(dt, fuseki, grafo, version):
    dt.ok("ingest", f"data/{version}", "--graph", grafo)

    informe = dt.ok("validate", "--graph", grafo)

    assert dt.huecos(informe) == dt.huecos_esperados(version)
    assert dt.contenido(fuseki.get_graph(grafo))[0] == dt.artefactos_esperados()
    assert f"Grafo <{grafo}> en {fuseki_url()}: 28 artefactos." in informe
    assert dt("validate", "--graph", grafo, "--strict").exit_code == (
        1 if version == "con-defectos" else 0
    )


@pytest.mark.req("RF-04")
def test_una_ingesta_con_un_fichero_mal_formado_conserva_el_grafo_anterior(
    dt, fuseki, grafo, tmp_path
):
    dt.ok("ingest", "data/con-defectos", "--graph", grafo)
    antes = fuseki.get_graph(grafo)
    caso = tmp_path / "con-defectos"
    shutil.copytree(dt.repositorio / "data" / "con-defectos", caso)
    (caso / "modelo.sysml").write_text("package Dron {\n  part battery\n}\n", encoding="utf-8")

    resultado = dt("ingest", caso, "--base", tmp_path, "--graph", grafo)

    assert resultado.exit_code == 1
    assert resultado.stderr.startswith("Error: con-defectos/modelo.sysml:3:")
    assert isomorphic(fuseki.get_graph(grafo), antes)
