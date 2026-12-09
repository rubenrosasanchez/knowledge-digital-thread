"""Pruebas de los scripts de evaluación (A13, RF-43): M1 a M5 de ``docs/06``.

Los cálculos se comprueban con conjuntos reducidos cuyos resultados están hechos a mano, y la
ejecución sobre el caso de estudio con los valores que se esperan de él. Ninguna prueba usa
Fuseki ni el servicio de IA.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dt.core import MemoryStore
from dt.evaluation import metrics, reference, runner, session
from dt.evaluation.__main__ import app
from dt.evaluation.metrics import Suggestion
from dt.evaluation.session import COLUMNAS, REPARTO, HojaError

pytestmark = pytest.mark.req("RF-43")

cli = CliRunner()


# --- Precisión y exhaustividad ----------------------------------------------------------------


def test_score_con_aciertos_parciales():
    # Esperados {a, b, c, d}; devueltos {a, b, x}: 2 aciertos.
    resultado = metrics.score({"a", "b", "c", "d"}, {"a", "b", "x"})
    assert (resultado.expected, resultado.returned, resultado.hits) == (4, 3, 2)
    assert resultado.precision == pytest.approx(2 / 3)
    assert resultado.recall == pytest.approx(2 / 4)


def test_score_vacio_contra_vacio_vale_uno():
    resultado = metrics.score(set(), set())
    assert (resultado.precision, resultado.recall) == (1.0, 1.0)


def test_score_sin_devueltos_pero_con_esperados_vale_cero():
    resultado = metrics.score({"a"}, set())
    assert (resultado.precision, resultado.recall) == (0.0, 0.0)


def test_score_con_devueltos_pero_sin_esperados():
    resultado = metrics.score(set(), {"x"})
    assert (resultado.precision, resultado.recall) == (0.0, 1.0)


def test_score_ignora_el_orden_y_los_repetidos():
    assert metrics.score(["a", "b"], ["b", "a", "a"]) == metrics.Score(2, 2, 2)


# --- M3 ---------------------------------------------------------------------------------------


def test_query_score_lista_lo_que_falta_y_lo_que_sobra():
    resultado = metrics.query_score("con-defectos", "Q2", "PART-X", ["R1", "R2"], ["R2", "R9"])
    assert resultado.missing == ("R1",)
    assert resultado.unexpected == ("R9",)
    assert not resultado.passed


def test_query_score_exacta_cumple():
    resultado = metrics.query_score("con-defectos", "Q3", None, ["R1", "R2"], ["R2", "R1"])
    assert resultado.passed
    assert resultado.missing == resultado.unexpected == ()


def test_query_score_umbral_es_0_95_por_los_dos_lados():
    esperados = [f"R{i}" for i in range(20)]
    # 19 de 20 devueltos y todos acertados: exhaustividad 0,95, justo en el umbral.
    assert metrics.query_score("v", "Q2", "P", esperados, esperados[:19]).passed
    # 18 de 20: exhaustividad 0,90.
    assert not metrics.query_score("v", "Q2", "P", esperados, esperados[:18]).passed
    # Todos más uno que sobra: precisión 20/21 = 0,952, todavía por encima del umbral.
    assert metrics.query_score("v", "Q2", "P", esperados, [*esperados, "x"]).passed
    # Todos más dos que sobran: precisión 20/22 = 0,91.
    assert not metrics.query_score("v", "Q2", "P", esperados, [*esperados, "x", "y"]).passed


ESPERADA_Q6 = {
    "requisitos": 10,
    "satisfechos": 8,
    "verificados": 6,
    "porcentaje_satisfechos": 80.0,
    "porcentaje_verificados": 60.0,
}


def test_q6_igual_cumple():
    assert metrics.coverage_score("v", ESPERADA_Q6, dict(ESPERADA_Q6)).passed


def test_q6_tolera_una_decima_en_los_porcentajes_pero_no_en_los_recuentos():
    cerca = {**ESPERADA_Q6, "porcentaje_satisfechos": 80.1}
    lejos = {**ESPERADA_Q6, "porcentaje_satisfechos": 80.2}
    recuento = {**ESPERADA_Q6, "verificados": 5}
    assert metrics.coverage_score("v", ESPERADA_Q6, cerca).passed
    assert not metrics.coverage_score("v", ESPERADA_Q6, lejos).passed
    assert not metrics.coverage_score("v", ESPERADA_Q6, recuento).passed


def test_q6_un_valor_ausente_no_cumple():
    sin_valor = {**ESPERADA_Q6, "porcentaje_verificados": None}
    resultado = metrics.coverage_score("v", ESPERADA_Q6, sin_valor)
    assert resultado.errors["porcentaje_verificados"] == float("inf")
    assert not resultado.passed


# --- M4 ---------------------------------------------------------------------------------------


def test_shacl_score_a_mano():
    esperadas = {"con-defectos": {("S1", "n1"), ("S2", "n2")}, "sin-defectos": set()}
    obtenidas = {
        "con-defectos": {("S1", "n1"), ("S3", "n3")},
        "sin-defectos": {("S4", "n4")},
    }
    resultado = metrics.shacl_score(esperadas, obtenidas)
    assert (resultado.expected, resultado.detected) == (2, 1)
    assert resultado.detected_percent == 50.0
    assert resultado.missing == (("con-defectos", ("S2", "n2")),)
    assert resultado.false_positives == (
        ("con-defectos", ("S3", "n3")),
        ("sin-defectos", ("S4", "n4")),
    )
    assert not resultado.passed


def test_shacl_score_se_identifica_por_shape_y_nodo():
    # El mismo nodo con otra shape no es la violación esperada.
    resultado = metrics.shacl_score({"v": {("S1", "n1")}}, {"v": {("S2", "n1")}})
    assert resultado.detected == 0
    assert len(resultado.missing) == len(resultado.false_positives) == 1


def test_shacl_score_todo_detectado_y_sin_falsos_positivos_cumple():
    resultado = metrics.shacl_score({"v": {("S1", "n1")}, "w": set()}, {"v": {("S1", "n1")}})
    assert resultado.passed
    assert resultado.detected_percent == 100.0


# --- M5 ---------------------------------------------------------------------------------------

A = ("REQ-1", "satisfiedBy", "PART-A")
B = ("REQ-2", "satisfiedBy", "PART-B")
C = ("REQ-3", "satisfiedBy", "PART-C")
D = ("TC-1", "validatesRequirement", "REQ-4")
X = ("REQ-9", "satisfiedBy", "PART-X")
Y = ("TC-9", "validatesRequirement", "REQ-9")

IMPLICITOS = {A, B, C, D}
SUGERENCIAS = [
    Suggestion(A, 0.90),
    Suggestion(B, 0.80),
    Suggestion(X, 0.75),
    Suggestion(Y, 0.60),
    Suggestion(C, 0.50),
]


def test_m5_a_mano_con_umbral_070():
    # Se cuentan A, B y X (0,90, 0,80, 0,75). Aciertos: A y B. Precisión 2/3.
    resultado = metrics.suggestion_score(SUGERENCIAS, IMPLICITOS, 0.70)
    assert (resultado.total, resultado.counted, resultado.hits) == (5, 3, 2)
    assert resultado.precision == pytest.approx(2 / 3)
    assert resultado.recall == pytest.approx(2 / 4)
    assert resultado.false_positives == (X,)
    assert resultado.missing == (C, D)
    assert not resultado.passed


def test_m5_el_umbral_es_un_parametro_y_cambia_el_resultado():
    # Con 0,80 se cuentan A y B, que acertaron: precisión 1.
    resultado = metrics.suggestion_score(SUGERENCIAS, IMPLICITOS, 0.80)
    assert resultado.counted == 2
    assert resultado.precision == 1.0
    assert resultado.recall == pytest.approx(2 / 4)
    assert resultado.passed


def test_m5_la_confianza_igual_al_umbral_se_cuenta():
    resultado = metrics.suggestion_score(SUGERENCIAS, IMPLICITOS, 0.75)
    assert resultado.counted == 3


def test_m5_precision_sin_umbral_cuenta_todas():
    # Acertaron A, B y C de las 5.
    resultado = metrics.suggestion_score(SUGERENCIAS, IMPLICITOS, 0.99)
    assert resultado.precision_without_threshold == pytest.approx(3 / 5)


def test_m5_sin_sugerencias_sobre_el_umbral_no_se_cumple():
    resultado = metrics.suggestion_score(SUGERENCIAS, IMPLICITOS, 0.95)
    assert resultado.counted == 0
    assert resultado.precision is None
    assert not resultado.passed


def test_m5_por_tipo_de_relacion():
    resultado = metrics.suggestion_score(SUGERENCIAS, IMPLICITOS, 0.70)
    satisfied = resultado.by_relation["satisfiedBy"]
    validates = resultado.by_relation["validatesRequirement"]
    # satisfiedBy: se cuentan A, B y X, esperadas A, B, C.
    assert (satisfied.expected, satisfied.returned, satisfied.hits) == (3, 3, 2)
    # validatesRequirement: no se cuenta ninguna, y se esperaba D.
    assert (validates.expected, validates.returned, validates.hits) == (1, 0, 0)


def test_m5_una_terna_repetida_cuenta_una_vez():
    repetidas = [Suggestion(A, 0.9), Suggestion(A, 0.9)]
    resultado = metrics.suggestion_score(repetidas, {A}, 0.7)
    assert (resultado.total, resultado.counted, resultado.hits) == (1, 1, 1)


def test_read_suggestions_del_fichero_del_caso():
    from rdflib import Graph

    sugerencias = metrics.read_suggestions(
        Graph().parse(reference.DATA / "suggestions.ttl", format="turtle")
    )
    assert len(sugerencias) == 13
    assert all(0.0 <= s.confidence <= 1.0 for s in sugerencias)
    assert sugerencias == tuple(sorted(sugerencias, key=lambda s: (-s.confidence, s.triple)))


# --- Caso de estudio completo -----------------------------------------------------------------


@pytest.fixture(scope="module")
def automaticas():
    return runner.medir_consultas_y_shacl(MemoryStore())


def test_m3_el_caso_de_estudio_responde_lo_esperado(automaticas):
    assert [v.version for v in automaticas.versions] == ["con-defectos", "sin-defectos"]
    for version in automaticas.versions:
        assert [q.query for q in version.queries] == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q5"]
        for consulta in version.queries:
            assert consulta.score.precision == 1.0, consulta
            assert consulta.score.recall == 1.0, consulta
        assert version.coverage.passed
    assert automaticas.m3_passed


def test_m4_detecta_los_ocho_defectos_sin_falsos_positivos(automaticas):
    assert automaticas.shacl.expected == 8
    assert automaticas.shacl.detected == 8
    assert automaticas.shacl.false_positives == ()
    assert automaticas.shacl.passed


class AlmacenConBorrado(MemoryStore):
    """Como Fuseki: se puede borrar un grafo. Recuerda los grafos que se han escrito."""

    def __init__(self) -> None:
        super().__init__()
        self.escritos: list[str] = []

    def put_graph(self, graph_uri, data) -> None:
        self.escritos.append(graph_uri)
        super().put_graph(graph_uri, data)

    def delete_graph(self, graph_uri: str) -> None:
        self._graphs.pop(graph_uri, None)


def test_la_medicion_usa_grafos_propios_y_los_borra():
    store = AlmacenConBorrado()
    runner.medir_consultas_y_shacl(store)
    assert len(store.escritos) == 2
    assert all(uri.startswith("urn:dt:eval:") for uri in store.escritos)
    assert "main" not in store.escritos
    assert store._graphs == {}


def test_m5_del_caso_de_estudio_con_los_valores_hechos_a_mano():
    # De data/suggestions.ttl y data/ground-truth.csv, a mano: 13 sugerencias, todas con confianza
    # de 0,76 o más; 8 de ellas son enlaces implícitos de los 9 que hay, y las 5 restantes no.
    resultado = runner.medir_sugerencias(umbral=0.70)
    assert (resultado.total, resultado.counted, resultado.hits, resultado.implicit) == (
        13,
        13,
        8,
        9,
    )
    assert resultado.precision == pytest.approx(8 / 13)
    assert resultado.recall == pytest.approx(8 / 9)
    assert resultado.by_relation["satisfiedBy"].hits == 5
    assert resultado.by_relation["validatesRequirement"].hits == 3
    assert resultado.missing == (("REQ-003", "satisfiedBy", "PART-Battery"),)
    assert len(resultado.false_positives) == 5
    # 8/13 queda por debajo de la precisión mínima de 0,70.
    assert not resultado.passed


@pytest.mark.parametrize(
    ("umbral", "contadas", "aciertos"),
    [(0.70, 13, 8), (0.80, 11, 7), (0.85, 8, 6), (0.90, 6, 5), (1.01, 0, 0)],
)
def test_m5_con_distintos_umbrales(umbral, contadas, aciertos):
    # Las confianzas del fichero son 0,76 (2), 0,82 (3), 0,86, 0,88, 0,98, 0,99 (4) y 1,0.
    resultado = runner.medir_sugerencias(umbral=umbral)
    assert (resultado.counted, resultado.hits) == (contadas, aciertos)


# --- Fallos que las métricas deben notar ------------------------------------------------------


@pytest.fixture
def datos_alterados(tmp_path: Path) -> Path:
    destino = tmp_path / "data"
    shutil.copytree(reference.DATA, destino)
    return destino


def test_m3_falla_si_lo_esperado_no_coincide_con_lo_que_responde_la_herramienta(datos_alterados):
    ruta = datos_alterados / "referencia" / "consultas-esperadas.json"
    esperadas = json.loads(ruta.read_text(encoding="utf-8"))
    esperadas["con-defectos"]["Q2"]["requisitos"].append("REQ-999")
    ruta.write_text(json.dumps(esperadas), encoding="utf-8")

    resultado = runner.medir_consultas_y_shacl(MemoryStore(), datos_alterados, ("con-defectos",))
    q2 = next(q for q in resultado.versions[0].queries if q.query == "Q2")
    assert q2.missing == ("REQ-999",)
    assert not resultado.m3_passed


def test_m4_falla_si_falta_una_violacion_esperada_o_sobra_otra(datos_alterados):
    ruta = datos_alterados / "referencia" / "violaciones-shacl-esperadas.csv"
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    # Quitar una violación esperada hace que la herramienta parezca dar un falso positivo.
    ruta.write_text("\n".join(lineas[:-1]) + "\n", encoding="utf-8")

    resultado = runner.medir_consultas_y_shacl(MemoryStore(), datos_alterados, ("con-defectos",))
    assert resultado.shacl.expected == 7
    assert len(resultado.shacl.false_positives) == 1
    assert not resultado.shacl.passed


# --- Hoja de registro y M1 y M2 ---------------------------------------------------------------

TIEMPOS_HERRAMIENTA = {("P1", "PG1"): 60, ("P1", "PG2"): 90, ("P2", "PG3"): 120, ("P2", "PG4"): 30}
TIEMPOS_MANUAL = {("P1", "PG3"): 300, ("P1", "PG4"): 200, ("P2", "PG1"): 150, ("P2", "PG2"): 250}


def hoja(tiempos: dict, fallos: tuple = (), omitir: tuple = (), cambios: dict | None = None) -> str:
    """Una hoja rellena: cada fila del reparto con su tiempo, acertada salvo las de ``fallos``."""
    filas = [",".join(COLUMNAS)]
    for persona, pregunta, condicion in REPARTO:
        clave = (persona, pregunta)
        if clave in omitir:
            continue
        acierto = "no" if clave in fallos else "si"
        valores = {
            "persona": persona,
            "pregunta": pregunta,
            "condicion": condicion,
            "tiempo_s": str(tiempos[clave]),
            "acierto": acierto,
            "respuesta": "x",
            "observaciones": "",
        }
        valores.update((cambios or {}).get(clave, {}))
        filas.append(",".join(valores[columna] for columna in COLUMNAS))
    return "\n".join(filas) + "\n"


TIEMPOS = {**TIEMPOS_HERRAMIENTA, **TIEMPOS_MANUAL}


def test_la_plantilla_tiene_las_columnas_del_protocolo_y_el_reparto():
    filas = session.plantilla_hoja().splitlines()
    assert filas[0] == "persona,pregunta,condicion,tiempo_s,acierto,respuesta,observaciones"
    assert len(filas) == 9
    assert filas[1] == "P1,PG1,herramienta,,,,"
    assert filas[8] == "P2,PG4,herramienta,,,,"


def test_la_hoja_guardada_en_el_repositorio_es_la_plantilla():
    ruta = reference.DATA / "referencia" / "hoja-registro.csv"
    assert ruta.read_text(encoding="utf-8") == session.plantilla_hoja()


def test_una_hoja_vacia_no_se_puede_analizar():
    with pytest.raises(HojaError, match="falta tiempo_s"):
        session.leer_hoja(session.plantilla_hoja())


def test_m1_y_m2_a_mano():
    # Herramienta: 30, 60, 90, 120 -> mediana 75. Manual: 150, 200, 250, 300 -> mediana 225.
    resultado = session.analizar(session.leer_hoja(hoja(TIEMPOS)))
    assert resultado.herramienta.mediana_s == 75
    assert resultado.manual.mediana_s == 225
    assert resultado.reduccion == pytest.approx((225 - 75) / 225)
    assert resultado.m1_cumple
    assert resultado.herramienta.errores == resultado.manual.errores == 0
    assert resultado.m2_cumple


def test_m1_no_se_cumple_con_menos_del_cincuenta_por_ciento():
    tiempos = {**TIEMPOS, ("P1", "PG1"): 150, ("P1", "PG2"): 160}
    # Herramienta: 120, 150, 160, 30 -> 30, 120, 150, 160 -> mediana 135. Manual: 225.
    resultado = session.analizar(session.leer_hoja(hoja(tiempos)))
    assert resultado.herramienta.mediana_s == 135
    assert resultado.reduccion == pytest.approx(0.4)
    assert not resultado.m1_cumple


def test_m1_justo_en_el_cincuenta_por_ciento_se_cumple():
    tiempos = {key: 100 for key in TIEMPOS_HERRAMIENTA} | {key: 200 for key in TIEMPOS_MANUAL}
    resultado = session.analizar(session.leer_hoja(hoja(tiempos)))
    assert resultado.reduccion == pytest.approx(0.5)
    assert resultado.m1_cumple


def test_m2_no_se_cumple_si_la_herramienta_falla_mas_que_a_mano():
    resultado = session.analizar(session.leer_hoja(hoja(TIEMPOS, fallos=(("P1", "PG1"),))))
    assert resultado.herramienta.tasa_error == pytest.approx(1 / 4)
    assert resultado.manual.tasa_error == 0
    assert not resultado.m2_cumple


def test_m2_se_cumple_con_la_misma_tasa_de_error():
    fallos = (("P1", "PG1"), ("P1", "PG3"))
    resultado = session.analizar(session.leer_hoja(hoja(TIEMPOS, fallos=fallos)))
    assert resultado.herramienta.tasa_error == resultado.manual.tasa_error == pytest.approx(1 / 4)
    assert resultado.m2_cumple


def test_pasar_el_tope_de_600_s_cuenta_como_error_con_ese_tiempo():
    tiempos = {**TIEMPOS, ("P2", "PG2"): 900}
    resultado = session.analizar(session.leer_hoja(hoja(tiempos)))
    # La respuesta decía "si", pero superó el tope.
    assert resultado.manual.topes == 1
    assert resultado.manual.errores == 1
    # Manual: 150, 200, 300, 600 -> mediana 250.
    assert resultado.manual.mediana_s == 250
    assert max(r.tiempo_s for r in resultado.registros) == 600


def test_el_tope_es_estricto_600_s_exactos_no_lo_superan():
    # "Si se supera": con 600 s justos una respuesta acertada sigue siendo un acierto.
    exacto = session.leer_hoja(hoja({**TIEMPOS, ("P2", "PG2"): 600}))
    fila = next(r for r in exacto if (r.persona, r.pregunta) == ("P2", "PG2"))
    assert (fila.tiempo_s, fila.capped, fila.acierto) == (600, False, True)
    # Un poco más ya es un error, con 600 s.
    pasado = session.leer_hoja(hoja({**TIEMPOS, ("P2", "PG2"): "600.5"}))
    fila = next(r for r in pasado if (r.persona, r.pregunta) == ("P2", "PG2"))
    assert (fila.tiempo_s, fila.capped, fila.acierto) == (600, True, False)


def test_el_tiempo_admite_coma_decimal():
    leida = session.leer_hoja(hoja({**TIEMPOS, ("P1", "PG1"): '"61,5"'}))
    assert leida[0].tiempo_s == 61.5


@pytest.mark.parametrize(
    ("texto", "mensaje"),
    [
        ("persona,pregunta\nP1,PG1\n", "cabecera"),
        (hoja(TIEMPOS, omitir=(("P2", "PG4"),)), "Faltan filas: P2 PG4"),
        (hoja(TIEMPOS, cambios={("P1", "PG1"): {"condicion": "manual"}}), "condición"),
        (hoja(TIEMPOS, cambios={("P1", "PG1"): {"acierto": "quizá"}}), "acierto"),
        (hoja(TIEMPOS, cambios={("P1", "PG1"): {"tiempo_s": "rápido"}}), "tiempo_s"),
        (hoja(TIEMPOS, cambios={("P1", "PG1"): {"persona": "P3"}}), "no está en el reparto"),
        (hoja(TIEMPOS) + "P1,PG1,herramienta,10,si,x,\n", "repetida"),
    ],
)
def test_hojas_invalidas_se_rechazan_con_un_mensaje(texto, mensaje):
    with pytest.raises(HojaError, match=mensaje):
        session.leer_hoja(texto)


# --- Línea de comandos ------------------------------------------------------------------------


def test_cli_m4_cumple_y_sale_con_0():
    resultado = cli.invoke(app, ["m4"])
    assert resultado.exit_code == 0, resultado.output
    assert "Detectadas 8 de 8" in resultado.output


def test_cli_m3_json():
    resultado = cli.invoke(app, ["m3", "--json"])
    assert resultado.exit_code == 0, resultado.output
    datos = json.loads(resultado.output)
    assert datos["cumple"] is True
    assert set(datos["versiones"]) == {"con-defectos", "sin-defectos"}


def test_cli_m5_con_el_umbral_por_defecto_no_cumple_y_sale_con_1():
    resultado = cli.invoke(app, ["m5"])
    assert resultado.exit_code == 1, resultado.output
    assert "8 de 13" in resultado.output
    assert "NO CUMPLE" in resultado.output


def test_cli_m5_acepta_el_umbral_como_parametro():
    resultado = cli.invoke(app, ["m5", "--umbral", "0.85", "--json"])
    assert resultado.exit_code == 0, resultado.output
    datos = json.loads(resultado.output)
    assert datos["umbral_confianza"] == 0.85
    assert (datos["contadas"], datos["aciertos"]) == (8, 6)


def test_cli_m5_rechaza_un_umbral_fuera_de_rango():
    assert cli.invoke(app, ["m5", "--umbral", "1.5"]).exit_code == 2


def test_cli_todo_resume_las_tres_metricas():
    resultado = cli.invoke(app, ["todo", "--json"])
    datos = json.loads(resultado.output)
    assert resultado.exit_code == 1
    assert (datos["m3"]["cumple"], datos["m4"]["cumple"], datos["m5"]["cumple"]) == (
        True,
        True,
        False,
    )


def test_cli_hoja_imprime_y_guarda_la_plantilla(tmp_path):
    assert cli.invoke(app, ["hoja"]).output == session.plantilla_hoja()
    destino = tmp_path / "hoja.csv"
    assert cli.invoke(app, ["hoja", "--salida", str(destino)]).exit_code == 0
    assert destino.read_text(encoding="utf-8") == session.plantilla_hoja()


def test_cli_sesion_calcula_m1_y_m2(tmp_path):
    ruta = tmp_path / "hoja.csv"
    ruta.write_text(hoja(TIEMPOS), encoding="utf-8")
    resultado = cli.invoke(app, ["sesion", str(ruta)])
    assert resultado.exit_code == 0, resultado.output
    assert "67 %" in resultado.output


def test_cli_sesion_con_una_hoja_invalida_sale_con_2(tmp_path):
    ruta = tmp_path / "hoja.csv"
    ruta.write_text(session.plantilla_hoja(), encoding="utf-8")
    resultado = cli.invoke(app, ["sesion", str(ruta)])
    assert resultado.exit_code == 2
    assert "falta tiempo_s" in resultado.output
