"""Pruebas de las sugerencias de enlaces con el Copilot SDK (E3).

Ninguna prueba llama al servicio de IA (RNF-06): la llamada al modelo se sustituye por
respuestas grabadas, con ``RecordedLinkSuggester`` o con una función ``ask`` falsa.
"""

import csv
import json
import logging
import re
from decimal import Decimal
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Literal, URIRef
from rdflib.compare import isomorphic

from dt.linking import (
    CopilotLinkSuggester,
    CopilotSettings,
    CopilotUnavailableError,
    LinkSuggester,
    RecordedLinkSuggester,
    build_candidate_pairs,
    generate_suggestions,
    load_precomputed,
    publish_suggestions,
    settings_from_env,
    suggestions_to_graph,
)
from dt.linking.copilot import (
    TOKEN_ENV_VARS,
    batch_by_requirement,
    build_prompt,
    strip_code_fences,
)
from dt.linking.generate import main as generate_main
from dt.linking.generate import read_case_study
from dt.mapping import DT, OSLC_QM, OSLC_RM, to_graph
from dt.model import Link, LinkKind, Part, Requirement, TestCase, artifact_uri
from dt.store.client import MAIN_GRAPH, SUGGESTIONS_GRAPH

DATA = Path(__file__).resolve().parents[2] / "data"

REQ_1 = Requirement(id="REQ-001", title="Autonomía", text="El dron volará 30 minutos.")
REQ_2 = Requirement(id="REQ-002", title="Carga", text="El dron transportará 2 kg.")
BATTERY = Part(id="PART-Battery", title="Batería")
MOTORS = Part(id="PART-Motors", title="Motores")
TC_1 = TestCase(id="TC-01", title="Autonomía en vuelo")


def sugerencia(source, relation, target, confidence=0.8, rationale="Encaja con el requisito."):
    return {
        "source": source,
        "relation": relation,
        "target": target,
        "confidence": confidence,
        "rationale": rationale,
    }


def ask_grabado(respuestas_por_requisito: dict[str, object]):
    """Función ``ask`` falsa: responde a cada prompt según el requisito del lote."""
    llamadas: list[str] = []

    def ask(prompts):
        respuestas = []
        for prompt in prompts:
            llamadas.append(prompt)
            requisito = re.search(r"^Requisito: (REQ-\S+)", prompt, re.MULTILINE).group(1)
            respuesta = respuestas_por_requisito.get(requisito, {"suggestions": []})
            respuestas.append(
                respuesta
                if respuesta is None or isinstance(respuesta, str)
                else json.dumps(respuesta)
            )
        return respuestas

    ask.llamadas = llamadas
    return ask


def limpiar_entorno(monkeypatch):
    for nombre in (*TOKEN_ENV_VARS, "DT_COPILOT_MODEL"):
        monkeypatch.delenv(nombre, raising=False)


# --- Configuración desde el entorno ----------------------------------------------------------


@pytest.mark.req("RNF-03")
def test_el_token_y_el_modelo_se_leen_del_entorno():
    ajustes = settings_from_env({"GH_TOKEN": "gho_abc", "DT_COPILOT_MODEL": "claude-sonnet-4.5"})

    assert ajustes == CopilotSettings(token="gho_abc", model="claude-sonnet-4.5")
    assert ajustes.has_credentials


@pytest.mark.req("RNF-03")
def test_se_prefiere_copilot_github_token_y_el_modelo_es_opcional():
    ajustes = settings_from_env(
        {"COPILOT_GITHUB_TOKEN": "github_pat_1", "GH_TOKEN": "gho_2", "GITHUB_TOKEN": "ghu_3"}
    )

    assert ajustes.token == "github_pat_1"
    assert ajustes.model is None


@pytest.mark.req("RNF-03")
def test_el_token_no_aparece_en_el_log_ni_en_la_representacion(caplog):
    with caplog.at_level(logging.INFO):
        ajustes = settings_from_env({"GH_TOKEN": "gho_secreto"})

    assert "GH_TOKEN" in caplog.text
    assert "gho_secreto" not in caplog.text
    assert "gho_secreto" not in repr(ajustes)


@pytest.mark.req("RNF-03", "RF-15")
def test_un_token_clasico_se_ignora_y_cuenta_como_sin_credenciales(caplog):
    with caplog.at_level(logging.WARNING):
        ajustes = settings_from_env({"GITHUB_TOKEN": "ghp_clasico"})

    assert not ajustes.has_credentials
    assert "GITHUB_TOKEN" in caplog.text
    assert "ghp_clasico" not in caplog.text


# --- Prompt y lotes --------------------------------------------------------------------------


def test_los_pares_se_agrupan_por_requisito_y_el_prompt_los_describe():
    candidatos = build_candidate_pairs([REQ_1, REQ_2], [BATTERY], [TC_1])

    lotes = batch_by_requirement(candidatos)
    prompt = build_prompt(lotes[0])

    assert [[p.requirement.id for p in lote] for lote in lotes] == [
        ["REQ-001", "REQ-001"],
        ["REQ-002", "REQ-002"],
    ]
    assert "Requisito: REQ-001 (Autonomía): El dron volará 30 minutos." in prompt
    assert "- REQ-001 satisfiedBy PART-Battery: PART-Battery (Batería)" in prompt
    assert "- TC-01 validatesRequirement REQ-001: TC-01 (Autonomía en vuelo)" in prompt
    assert '"suggestions"' in prompt


@pytest.mark.parametrize(
    "texto",
    ['```json\n{"suggestions": []}\n```', '```\n{"suggestions": []}```', '{"suggestions": []}'],
)
def test_se_quitan_los_bloques_de_codigo_de_la_respuesta(texto):
    assert json.loads(strip_code_fences(texto)) == {"suggestions": []}


# --- Suggester del Copilot con respuestas grabadas -------------------------------------------


@pytest.mark.req("RF-12", "RNF-06")
def test_el_suggester_propone_enlaces_requisito_parte_y_requisito_prueba():
    ask = ask_grabado(
        {
            "REQ-001": {
                "suggestions": [
                    sugerencia("REQ-001", "satisfiedBy", "PART-Battery", 0.9),
                    sugerencia("TC-01", "validatesRequirement", "REQ-001", 0.7),
                ]
            }
        }
    )
    candidatos = build_candidate_pairs([REQ_1, REQ_2], [BATTERY, MOTORS], [TC_1])

    sugerencias = CopilotLinkSuggester(CopilotSettings(token="gho_x"), ask=ask).suggest(candidatos)

    assert {(s.source, s.predicate, s.target) for s in sugerencias} == {
        ("REQ-001", "satisfiedBy", "PART-Battery"),
        ("TC-01", "validatesRequirement", "REQ-001"),
    }
    assert all(0.0 <= s.confidence <= 1.0 and s.rationale for s in sugerencias)
    assert len(ask.llamadas) == 2  # un lote por requisito


@pytest.mark.req("RF-12", "RNF-06")
def test_no_se_sugiere_un_par_ya_enlazado_de_forma_explicita(caplog):
    explicitos = [Link("REQ-001", LinkKind.SATISFIED_BY, "PART-Battery")]
    candidatos = build_candidate_pairs([REQ_1], [BATTERY, MOTORS], [], explicitos)
    ask = ask_grabado(
        {
            "REQ-001": {
                "suggestions": [
                    sugerencia("REQ-001", "satisfiedBy", "PART-Battery"),
                    sugerencia("REQ-001", "satisfiedBy", "PART-Motors"),
                ]
            }
        }
    )

    with caplog.at_level(logging.WARNING):
        sugerencias = CopilotLinkSuggester(CopilotSettings("gho_x"), ask=ask).suggest(candidatos)

    assert [(s.source, s.target) for s in sugerencias] == [("REQ-001", "PART-Motors")]
    assert "no es un candidato permitido" in caplog.text


@pytest.mark.req("RF-13", "RNF-06")
def test_un_lote_fuera_de_esquema_se_descarta_entero_sin_afectar_a_los_demas(caplog):
    ask = ask_grabado(
        {
            "REQ-001": {"suggestions": [sugerencia("REQ-001", "satisfiedBy", "PART-Battery")]},
            "REQ-002": {
                "suggestions": [
                    sugerencia("REQ-002", "satisfiedBy", "PART-Motors"),
                    sugerencia("REQ-002", "satisfiedBy", "PART-Battery", confidence=1.5),
                ]
            },
        }
    )
    candidatos = build_candidate_pairs([REQ_1, REQ_2], [BATTERY, MOTORS], [])

    with caplog.at_level(logging.WARNING):
        sugerencias = CopilotLinkSuggester(CopilotSettings("gho_x"), ask=ask).suggest(candidatos)

    assert [(s.source, s.target) for s in sugerencias] == [("REQ-001", "PART-Battery")]
    assert "no cumple el esquema" in caplog.text


@pytest.mark.req("RF-13", "RNF-06")
def test_una_respuesta_que_no_es_json_o_una_llamada_fallida_se_registran(caplog):
    ask = ask_grabado({"REQ-001": "Claro, aquí tienes los enlaces: ...", "REQ-002": None})
    candidatos = build_candidate_pairs([REQ_1, REQ_2], [BATTERY], [])

    with caplog.at_level(logging.WARNING):
        sugerencias = CopilotLinkSuggester(CopilotSettings("gho_x"), ask=ask).suggest(candidatos)

    assert sugerencias == []
    assert "JSON inválido" in caplog.text
    assert "Lote de REQ-002 descartado" in caplog.text


@pytest.mark.req("RF-15")
def test_si_fallan_todas_las_llamadas_el_servicio_no_esta_disponible():
    ask = ask_grabado({"REQ-001": None, "REQ-002": None})
    candidatos = build_candidate_pairs([REQ_1, REQ_2], [BATTERY], [])

    with pytest.raises(CopilotUnavailableError):
        CopilotLinkSuggester(CopilotSettings("gho_x"), ask=ask).suggest(candidatos)


def test_sin_candidatos_no_se_llama_al_modelo():
    ask = ask_grabado({})

    assert CopilotLinkSuggester(CopilotSettings("gho_x"), ask=ask).suggest([]) == []
    assert ask.llamadas == []


# --- RDF y grafo suggestions -----------------------------------------------------------------


@pytest.mark.req("RF-14")
def test_cada_sugerencia_es_un_suggested_link_pendiente():
    respuesta = {
        "suggestions": [
            sugerencia("REQ-001", "satisfiedBy", "PART-Battery", 0.85, "Da la autonomía."),
            sugerencia("TC-01", "validatesRequirement", "REQ-001", 0.6),
        ]
    }
    candidatos = build_candidate_pairs([REQ_1], [BATTERY], [TC_1])
    sugerencias = RecordedLinkSuggester([respuesta]).suggest(candidatos)

    grafo = suggestions_to_graph(sugerencias)

    nodos = set(grafo.subjects(RDF.type, DT.SuggestedLink))
    assert len(nodos) == 2
    for nodo in nodos:
        assert grafo.value(nodo, DT.status) == Literal("pending")
    satisfaccion = grafo.value(predicate=RDF.predicate, object=OSLC_RM.satisfiedBy)
    assert grafo.value(satisfaccion, RDF.subject) == URIRef(artifact_uri("REQ-001"))
    assert grafo.value(satisfaccion, RDF.object) == URIRef(artifact_uri("PART-Battery"))
    assert grafo.value(satisfaccion, DT.confidence).toPython() == Decimal("0.85")
    assert str(grafo.value(satisfaccion, DT.rationale)) == "Da la autonomía."
    validacion = grafo.value(predicate=RDF.predicate, object=OSLC_QM.validatesRequirement)
    assert grafo.value(validacion, RDF.subject) == URIRef(artifact_uri("TC-01"))
    # Las sugerencias no se expresan como enlaces directos.
    assert (None, OSLC_RM.satisfiedBy, None) not in grafo


def test_generar_dos_veces_las_mismas_sugerencias_da_grafos_isomorfos():
    respuesta = {"suggestions": [sugerencia("REQ-001", "satisfiedBy", "PART-Battery")]}
    candidatos = build_candidate_pairs([REQ_1], [BATTERY], [])

    primero = suggestions_to_graph(RecordedLinkSuggester([respuesta]).suggest(candidatos))
    segundo = suggestions_to_graph(RecordedLinkSuggester([respuesta]).suggest(candidatos))

    assert isomorphic(primero, segundo)


def sugerencias_implicitas_del_caso() -> dict[str, dict]:
    """Respuesta grabada por requisito con los enlaces implícitos de ``ground-truth.csv``."""
    por_requisito: dict[str, dict] = {}
    with (DATA / "ground-truth.csv").open(encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            if fila["implicito_con_defectos"] != "si":
                continue
            requisito = fila["origen"] if fila["origen"].startswith("REQ-") else fila["destino"]
            por_requisito.setdefault(requisito, {"suggestions": []})["suggestions"].append(
                sugerencia(fila["origen"], fila["relacion"], fila["destino"])
            )
    return por_requisito


class AlmacenFalso:
    def __init__(self) -> None:
        self.grafos: dict[str, Graph] = {}

    def put_graph(self, graph_uri, data):
        self.grafos[graph_uri] = data


@pytest.mark.req("RF-12", "RF-14", "RNF-06")
def test_el_caso_de_estudio_solo_cambia_el_grafo_suggestions():
    artefactos, explicitos = read_case_study(DATA / "con-defectos")
    almacen = AlmacenFalso()
    almacen.put_graph(MAIN_GRAPH, to_graph(artefactos, explicitos))
    main_antes = to_graph(artefactos, explicitos)
    suggester = CopilotLinkSuggester(
        CopilotSettings("gho_x"), ask=ask_grabado(sugerencias_implicitas_del_caso())
    )

    resultado = generate_suggestions(artefactos, explicitos, suggester=suggester)
    publish_suggestions(almacen, resultado.graph)

    assert resultado.origin == "copilot"
    assert isomorphic(almacen.grafos[MAIN_GRAPH], main_antes)
    grafo = almacen.grafos[SUGGESTIONS_GRAPH]
    nodos = set(grafo.subjects(RDF.type, DT.SuggestedLink))
    assert len(nodos) == 9
    assert set(grafo.objects(None, DT.status)) == {Literal("pending")}
    predicados = set(grafo.objects(None, RDF.predicate))
    assert predicados == {OSLC_RM.satisfiedBy, OSLC_QM.validatesRequirement}


# --- Respaldo sin credenciales ---------------------------------------------------------------


PRECALCULADAS = """\
@prefix dt: <https://w3id.org/kdt/def#> .
@prefix oslc_rm: <http://open-services.net/ns/rm#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .

<https://w3id.org/kdt/id/suggestion/REQ-002_satisfiedBy_PART-Motors> a dt:SuggestedLink ;
    rdf:subject <https://w3id.org/kdt/id/req/REQ-002> ;
    rdf:predicate oslc_rm:satisfiedBy ;
    rdf:object <https://w3id.org/kdt/id/part/PART-Motors> ;
    dt:confidence 0.8 ;
    dt:rationale "Los motores levantan la carga." ;
    dt:status "pending" .
"""


@pytest.mark.req("RF-15")
def test_sin_credenciales_se_cargan_las_sugerencias_precalculadas(monkeypatch, tmp_path):
    limpiar_entorno(monkeypatch)
    fichero = tmp_path / "suggestions.ttl"
    fichero.write_text(PRECALCULADAS, encoding="utf-8")

    resultado = generate_suggestions([REQ_2], [], precomputed=fichero)

    assert resultado.origin == "precalculadas"
    assert len(set(resultado.graph.subjects(RDF.type, DT.SuggestedLink))) == 1


@pytest.mark.req("RF-15")
def test_sin_fichero_precalculado_se_avisa_y_no_falla(monkeypatch, tmp_path, caplog):
    limpiar_entorno(monkeypatch)

    with caplog.at_level(logging.WARNING):
        resultado = generate_suggestions([REQ_2], [], precomputed=tmp_path / "no-existe.ttl")

    assert len(resultado.graph) == 0
    assert "No hay sugerencias precalculadas" in caplog.text


class SuggesterSinServicio(LinkSuggester):
    def suggest(self, candidates):
        raise CopilotUnavailableError("No se pudo arrancar el Copilot SDK.")


@pytest.mark.req("RF-15")
def test_si_el_sdk_no_esta_disponible_se_usan_las_precalculadas(tmp_path):
    fichero = tmp_path / "suggestions.ttl"
    fichero.write_text(PRECALCULADAS, encoding="utf-8")

    resultado = generate_suggestions(
        [REQ_2], [], suggester=SuggesterSinServicio(), precomputed=fichero
    )

    assert resultado.origin == "precalculadas"
    assert len(resultado.graph) > 0
    with pytest.raises(CopilotUnavailableError):
        generate_suggestions([REQ_2], [], suggester=SuggesterSinServicio(), fallback=False)


@pytest.mark.req("RNF-03")
def test_el_script_de_generacion_no_escribe_nada_sin_token(monkeypatch, tmp_path):
    limpiar_entorno(monkeypatch)
    salida = tmp_path / "suggestions.ttl"

    assert generate_main(["--salida", str(salida)]) == 2
    assert not salida.exists()


def test_cargar_precalculadas_lee_el_turtle(tmp_path):
    fichero = tmp_path / "s.ttl"
    fichero.write_text(PRECALCULADAS, encoding="utf-8")

    grafo = load_precomputed(fichero)

    assert grafo.value(predicate=RDF.type, object=DT.SuggestedLink) is not None


@pytest.mark.req("RF-12", "RF-14", "RF-15")
def test_las_sugerencias_precalculadas_del_repositorio_son_validas():
    """``data/suggestions.ttl`` solo tiene sugerencias pendientes sobre pares candidatos."""
    grafo = load_precomputed(DATA / "suggestions.ttl")
    artefactos, explicitos = read_case_study(DATA / "con-defectos")
    candidatos = {
        (URIRef(artifact_uri(p.source_id)), URIRef(artifact_uri(p.target_id)))
        for p in build_candidate_pairs(
            [a for a in artefactos if isinstance(a, Requirement)],
            [a for a in artefactos if isinstance(a, Part)],
            [a for a in artefactos if isinstance(a, TestCase)],
            explicitos,
        )
    }

    nodos = set(grafo.subjects(RDF.type, DT.SuggestedLink))
    assert nodos, "data/suggestions.ttl no tiene sugerencias"
    for nodo in nodos:
        assert grafo.value(nodo, DT.status) == Literal("pending")
        assert 0 <= grafo.value(nodo, DT.confidence).toPython() <= 1
        assert str(grafo.value(nodo, DT.rationale)).strip()
        assert grafo.value(nodo, RDF.predicate) in {
            OSLC_RM.satisfiedBy,
            OSLC_QM.validatesRequirement,
        }
        par = (grafo.value(nodo, RDF.subject), grafo.value(nodo, RDF.object))
        assert par in candidatos, f"{nodo} no es un par candidato"
