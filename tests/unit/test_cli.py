"""Pruebas de la línea de comandos (D7 y E4) con un almacén en memoria en lugar de Fuseki.

``dt.cli.open_store`` se sustituye por un ``MemoryStore``, así que las órdenes recorren el mismo
código que con Fuseki salvo el cliente HTTP. Las pruebas contra un Fuseki real están en
``tests/functional/test_cli_fuseki.py``.

Ninguna prueba llama al servicio de IA (RNF-06): se quitan los tokens del entorno y, en las de
``dt suggest`` con credenciales, ``dt.core.CopilotLinkSuggester`` se cambia por uno con una
función ``ask`` que devuelve respuestas grabadas.
"""

import csv
import json
import re
import shutil
from contextlib import nullcontext
from importlib.metadata import entry_points
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Literal
from rdflib.compare import isomorphic

from dt import cli, core
from dt.core import MemoryStore
from dt.linking import CopilotLinkSuggester, load_precomputed
from dt.linking.copilot import MODEL_ENV_VAR, TOKEN_ENV_VARS
from dt.mapping import DT
from dt.store.client import MAIN_GRAPH, SUGGESTIONS_GRAPH

VERSIONES = ("sin-defectos", "con-defectos")
ORDENES = ("ingest", "validate", "trace", "impact", "suggest")
# Un puerto en el que no escucha nada: la conexión se rechaza enseguida.
SIN_FUSEKI = "http://127.0.0.1:9"


@pytest.fixture(autouse=True)
def sin_credenciales(monkeypatch):
    """Sin token del Copilot SDK en el entorno, para no llamar nunca al servicio de IA."""
    for nombre in (*TOKEN_ENV_VARS, MODEL_ENV_VAR):
        monkeypatch.delenv(nombre, raising=False)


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
    assert dt(orden, "--help").exit_code == 0
    assert f"Usage: dt {orden}" in dt.ayuda(orden, "--help")


def test_sin_orden_se_muestra_la_ayuda_con_todas_las_ordenes(dt):
    salida = dt.ayuda()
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
    [
        ["ingest", "data/sin-defectos"],
        ["validate"],
        ["trace", "REQ-001"],
        ["impact", "REQ-001"],
        ["suggest"],
    ],
    ids=ORDENES,
)
def test_sin_fuseki_cada_orden_lo_dice_y_termina_con_error(dt, monkeypatch, argumentos):
    monkeypatch.chdir(dt.repositorio)

    resultado = dt(*argumentos, "--fuseki", SIN_FUSEKI)

    assert resultado.exit_code == 1
    assert resultado.stderr.startswith("Error: ")
    assert SIN_FUSEKI in resultado.stderr


# --- suggest ----------------------------------------------------------------------------

AVISO_SIN_CREDENCIALES = "Sugerencias precalculadas, sin credenciales"
PRECALCULADAS = Path(__file__).resolve().parents[2] / "data" / "suggestions.ttl"


@pytest.fixture
def con_defectos(dt, almacen) -> MemoryStore:
    """El almacén en memoria con la versión con defectos ya cargada en main."""
    dt.ok("ingest", "data/con-defectos")
    return almacen


def respuestas_implicitas(dt) -> dict[str, str]:
    """Respuesta grabada por requisito con los enlaces implícitos de ``ground-truth.csv``."""
    por_requisito: dict[str, list[dict]] = {}
    with (dt.repositorio / "data" / "ground-truth.csv").open(encoding="utf-8") as fichero:
        for fila in csv.DictReader(fichero):
            if fila["implicito_con_defectos"] != "si":
                continue
            requisito = fila["origen"] if fila["origen"].startswith("REQ-") else fila["destino"]
            por_requisito.setdefault(requisito, []).append(
                {
                    "source": fila["origen"],
                    "relation": fila["relacion"],
                    "target": fila["destino"],
                    "confidence": 0.9,
                    "rationale": "Enlace implícito del caso de estudio.",
                }
            )
    return {req: json.dumps({"suggestions": s}) for req, s in por_requisito.items()}


def modelo_grabado(monkeypatch, respuestas: dict[str, str] | None) -> None:
    """Sustituye la llamada al Copilot SDK. Con ``None`` todas las llamadas fallan."""

    def ask(prompts):
        if respuestas is None:
            return [None] * len(prompts)
        requisitos = [re.search(r"^Requisito: (\S+)", p, re.MULTILINE).group(1) for p in prompts]
        return [respuestas.get(r, '{"suggestions": []}') for r in requisitos]

    monkeypatch.setattr(
        core, "CopilotLinkSuggester", lambda ajustes: CopilotLinkSuggester(ajustes, ask=ask)
    )


def sugeridas(grafo: Graph) -> set:
    return set(grafo.subjects(RDF.type, DT.SuggestedLink))


@pytest.mark.req("RF-15", "RF-14", "RNF-06")
def test_suggest_sin_credenciales_carga_las_precalculadas_y_lo_dice(dt, con_defectos):
    main_antes = con_defectos.get_graph(MAIN_GRAPH)

    salida = dt.ok("suggest")

    assert salida.splitlines()[0].startswith(AVISO_SIN_CREDENCIALES)
    assert "data/suggestions.ttl" in salida.splitlines()[0]
    grafo = con_defectos.get_graph(SUGGESTIONS_GRAPH)
    assert isomorphic(grafo, load_precomputed(PRECALCULADAS))
    assert set(grafo.objects(None, DT.status)) == {Literal("pending")}
    assert f"({len(sugeridas(grafo))} sugerencias pendientes)" in salida
    assert isomorphic(con_defectos.get_graph(MAIN_GRAPH), main_antes)


@pytest.mark.req("RF-15", "RNF-06")
def test_suggest_sin_credenciales_no_llama_al_modelo_ni_lee_las_rutas(
    dt, con_defectos, monkeypatch
):
    def no_llamar(*_args, **_kwargs):
        raise AssertionError("sin credenciales no se debe llamar al Copilot SDK")

    monkeypatch.setattr(core, "CopilotLinkSuggester", no_llamar)
    monkeypatch.setattr(core, "read_sources", no_llamar)

    assert dt.ok("suggest").startswith(AVISO_SIN_CREDENCIALES)


@pytest.mark.req("RNF-03", "RF-15")
def test_suggest_con_token_clasico_avisa_y_usa_las_precalculadas(dt, con_defectos, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_clasico")

    resultado = dt("suggest")

    assert resultado.exit_code == 0
    assert resultado.stdout.startswith(AVISO_SIN_CREDENCIALES)
    assert "Aviso: El token de GITHUB_TOKEN es clásico (ghp_)" in resultado.stderr
    assert "ghp_clasico" not in resultado.output


@pytest.mark.req("RF-12", "RF-14", "RNF-03", "RNF-06")
def test_suggest_con_credenciales_genera_en_vivo_y_solo_cambia_suggestions(
    dt, con_defectos, monkeypatch
):
    monkeypatch.setenv("GH_TOKEN", "gho_secreto")
    monkeypatch.setenv(MODEL_ENV_VAR, "modelo-de-prueba")
    modelo_grabado(monkeypatch, respuestas_implicitas(dt))
    main_antes = con_defectos.get_graph(MAIN_GRAPH)

    resultado = dt("suggest", "data/con-defectos")

    assert resultado.exit_code == 0, resultado.output
    primera = resultado.stdout.splitlines()[0]
    assert primera == "Sugerencias generadas en vivo con el Copilot SDK (modelo: modelo-de-prueba)."
    assert "Sugerencias: 9 (" in resultado.stdout
    assert "gho_secreto" not in resultado.output
    grafo = con_defectos.get_graph(SUGGESTIONS_GRAPH)
    assert len(sugeridas(grafo)) == 9
    assert set(grafo.objects(None, DT.status)) == {Literal("pending")}
    assert isomorphic(con_defectos.get_graph(MAIN_GRAPH), main_antes)


@pytest.mark.req("RF-12", "RNF-06")
def test_suggest_con_credenciales_y_sin_rutas_usa_la_version_con_defectos(
    dt, con_defectos, monkeypatch
):
    monkeypatch.setenv("COPILOT_GITHUB_TOKEN", "github_pat_x")
    modelo_grabado(monkeypatch, respuestas_implicitas(dt))

    salida = dt.ok("suggest")

    assert "modelo: el predeterminado del SDK" in salida.splitlines()[0]
    assert len(sugeridas(con_defectos.get_graph(SUGGESTIONS_GRAPH))) == 9


@pytest.mark.req("RF-15", "RNF-06")
def test_suggest_si_el_modelo_no_esta_disponible_avisa_y_usa_las_precalculadas(
    dt, con_defectos, monkeypatch
):
    monkeypatch.setenv("GH_TOKEN", "gho_x")
    modelo_grabado(monkeypatch, None)

    resultado = dt("suggest")

    assert resultado.exit_code == 0, resultado.output
    assert resultado.stdout.startswith(
        "Sugerencias precalculadas: hay credenciales, pero el Copilot SDK no está disponible"
    )
    assert "Fallaron todas las llamadas al Copilot SDK" in resultado.stderr
    assert isomorphic(con_defectos.get_graph(SUGGESTIONS_GRAPH), load_precomputed(PRECALCULADAS))


@pytest.mark.req("RF-15")
def test_suggest_con_otro_fichero_de_precalculadas(dt, con_defectos, tmp_path):
    fichero = tmp_path / "otras.ttl"
    fichero.write_text(PRECALCULADAS.read_text(encoding="utf-8"), encoding="utf-8")

    salida = dt.ok("suggest", "--precalculadas", fichero)

    assert fichero.as_posix() in salida.splitlines()[0]


@pytest.mark.req("RF-15")
def test_suggest_sin_fichero_de_precalculadas_falla_y_no_toca_suggestions(
    dt, con_defectos, tmp_path
):
    dt.ok("suggest")
    antes = con_defectos.get_graph(SUGGESTIONS_GRAPH)

    resultado = dt("suggest", "--precalculadas", tmp_path / "no-existe.ttl")

    assert resultado.exit_code == 1
    assert resultado.stderr.startswith("Error: No hay sugerencias precalculadas")
    assert isomorphic(con_defectos.get_graph(SUGGESTIONS_GRAPH), antes)
