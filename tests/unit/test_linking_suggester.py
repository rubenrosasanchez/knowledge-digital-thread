"""Tests unitarios de la interfaz LinkSuggester, el esquema JSON y el doble de pruebas."""

from __future__ import annotations

import json
import logging

import pytest
from jsonschema import Draft202012Validator

from dt.linking import (
    SUGGESTION_RESPONSE_SCHEMA,
    CandidatePair,
    LinkSuggester,
    LinkSuggestion,
    RecordedLinkSuggester,
    SuggestionStatus,
    build_candidate_pairs,
    parse_suggestions_response,
)
from dt.model import Link, LinkKind, Part, Requirement, TestCase


def item(**cambios: object) -> dict[str, object]:
    """Una sugerencia válida de la que cada prueba cambia lo que necesita."""
    base: dict[str, object] = {
        "source": "REQ-009",
        "relation": "satisfiedBy",
        "target": "PART-Rotor",
        "confidence": 0.8,
        "rationale": "Los rotores estabilizan el dron.",
    }
    return base | cambios


@pytest.mark.req("RF-12", "RNF-06")
def test_esquema_json_es_valido_y_define_campos_obligatorios() -> None:
    Draft202012Validator.check_schema(SUGGESTION_RESPONSE_SCHEMA)
    assert SUGGESTION_RESPONSE_SCHEMA["type"] == "object"
    assert SUGGESTION_RESPONSE_SCHEMA["required"] == ["suggestions"]
    assert SUGGESTION_RESPONSE_SCHEMA["additionalProperties"] is False

    item_schema = SUGGESTION_RESPONSE_SCHEMA["properties"]["suggestions"]["items"]
    assert set(item_schema["required"]) == {
        "source",
        "relation",
        "target",
        "confidence",
        "rationale",
    }
    # El enum sale de LinkKind: si se añade una relación, el esquema la admite sola.
    assert item_schema["properties"]["relation"]["enum"] == [k.local_name for k in LinkKind]


@pytest.mark.req("RF-12", "RNF-06")
def test_doble_devuelve_sugerencias_validas_requisito_parte_y_requisito_prueba() -> None:
    req_1 = Requirement(id="REQ-001", title="Autonomía mínima", text="30 minutos de vuelo")
    req_9 = Requirement(id="REQ-009", title="Resistencia al viento", text="Viento hasta 40 km/h")
    battery = Part(id="PART-Battery", title="Batería principal")
    rotor = Part(id="PART-Rotor", title="Conjunto de rotores")
    tc_7 = TestCase(id="TC-07", title="Prueba de autonomía")
    tc_12 = TestCase(id="TC-12", title="Aterrizaje con viento")

    # REQ-001 ya está enlazado explícitamente con PART-Battery y TC-07.
    explicit_links = [
        Link(source="REQ-001", kind=LinkKind.SATISFIED_BY, target="PART-Battery"),
        Link(source="TC-07", kind=LinkKind.VALIDATES_REQUIREMENT, target="REQ-001"),
    ]

    candidates = build_candidate_pairs(
        requirements=[req_1, req_9],
        parts=[battery, rotor],
        test_cases=[tc_7, tc_12],
        existing_links=explicit_links,
    )

    candidate_triples = {pair.as_triple_key() for pair in candidates}
    assert ("REQ-001", LinkKind.SATISFIED_BY, "PART-Battery") not in candidate_triples
    assert ("TC-07", LinkKind.VALIDATES_REQUIREMENT, "REQ-001") not in candidate_triples
    assert ("REQ-009", LinkKind.SATISFIED_BY, "PART-Rotor") in candidate_triples
    assert ("TC-12", LinkKind.VALIDATES_REQUIREMENT, "REQ-009") in candidate_triples

    recorded_json = json.dumps(
        {
            "suggestions": [
                {
                    "source": "REQ-009",
                    "relation": "satisfiedBy",
                    "target": "PART-Rotor",
                    "confidence": 0.84,
                    "rationale": "Los rotores estabilizan el dron frente a rachas de viento.",
                },
                {
                    "source": "TC-12",
                    "relation": "validatesRequirement",
                    "target": "REQ-009",
                    "confidence": 0.91,
                    "rationale": "El escenario comprueba el aterrizaje con viento de 40 km/h.",
                },
            ]
        }
    )

    suggester: LinkSuggester = RecordedLinkSuggester([recorded_json])
    suggestions = suggester.suggest(candidates)

    assert len(suggestions) == 2
    assert all(isinstance(s, LinkSuggestion) for s in suggestions)
    assert all(s.status is SuggestionStatus.PENDING for s in suggestions)
    assert all(0.0 <= s.confidence <= 1.0 and s.rationale for s in suggestions)

    kinds = {s.link.kind for s in suggestions}
    assert kinds == {LinkKind.SATISFIED_BY, LinkKind.VALIDATES_REQUIREMENT}

    explicit_triples = {(lnk.source, lnk.kind, lnk.target) for lnk in explicit_links}
    suggested_triples = {(s.source, s.link.kind, s.target) for s in suggestions}
    assert suggested_triples.isdisjoint(explicit_triples)


ESQUEMA = "no cumple el esquema"

# (respuesta, fragmento del motivo que se registra)
MALFORMADAS = {
    "JSON roto": ("{json roto", "JSON inválido"),
    "no es un objeto": ('["no", "es", "objeto"]', ESQUEMA),
    "campo raíz de más": ('{"suggestions": [], "extra": 1}', ESQUEMA),
    "suggestions no es una lista": ('{"suggestions": "no-es-lista"}', ESQUEMA),
    "falta suggestions": ("{}", ESQUEMA),
    "faltan campos": (json.dumps({"suggestions": [{"source": "REQ-009"}]}), "suggestions/0"),
    "campo de más en la sugerencia": (
        json.dumps({"suggestions": [item(extra=1)]}),
        "suggestions/0",
    ),
    "relación inventada": (
        json.dumps({"suggestions": [item(relation="relacionInventada")]}),
        "suggestions/0/relation",
    ),
    "confianza mayor que 1": (
        json.dumps({"suggestions": [item(confidence=1.5)]}),
        "suggestions/0/confidence",
    ),
    "confianza negativa": (
        json.dumps({"suggestions": [item(confidence=-0.2)]}),
        "suggestions/0/confidence",
    ),
    "confianza booleana": (
        json.dumps({"suggestions": [item(confidence=True)]}),
        "suggestions/0/confidence",
    ),
    "confianza NaN": (
        json.dumps({"suggestions": [item(confidence=0.5)]}).replace("0.5", "NaN"),
        "suggestions/0/confidence",
    ),
    "justificación en blanco": (
        json.dumps({"suggestions": [item(rationale="   ")]}),
        "suggestions/0/rationale",
    ),
    "origen vacío": (json.dumps({"suggestions": [item(source="")]}), "suggestions/0/source"),
}


@pytest.mark.req("RF-13", "RNF-06")
@pytest.mark.parametrize(
    ("malformed_response", "expected_fragment"), MALFORMADAS.values(), ids=MALFORMADAS.keys()
)
def test_respuestas_mal_formadas_se_descartan_y_registran(
    caplog: pytest.LogCaptureFixture,
    malformed_response: str,
    expected_fragment: str,
) -> None:
    caplog.set_level(logging.WARNING)
    suggester = RecordedLinkSuggester([malformed_response], enforce_candidates=False)

    result = suggester.suggest([])

    assert result == []
    assert len(caplog.records) == 1
    assert expected_fragment in caplog.records[0].getMessage()


@pytest.mark.req("RF-13", "RNF-06")
def test_una_sugerencia_mala_descarta_toda_la_respuesta(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING)
    buena = item(target="PART-Camera", confidence=0.78)
    mala = item(target="PART-Camera", confidence=-0.2)

    assert parse_suggestions_response({"suggestions": [mala, buena]}) == []
    assert parse_suggestions_response({"suggestions": [buena, mala]}) == []
    assert len(caplog.records) == 2
    assert all(ESQUEMA in r.getMessage() for r in caplog.records)

    # Sin la mala, la misma sugerencia buena sí entra.
    aceptadas = parse_suggestions_response({"suggestions": [buena]})
    assert [(s.target, s.confidence) for s in aceptadas] == [("PART-Camera", 0.78)]


@pytest.mark.req("RF-13", "RNF-06")
def test_una_respuesta_valida_sin_sugerencias_no_registra_nada(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING)
    assert parse_suggestions_response({"suggestions": []}) == []
    assert caplog.records == []


@pytest.mark.req("RF-12", "RF-13", "RNF-06")
def test_descarta_sugerencia_sobre_par_ya_enlazado_explicitamente(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING)
    req = Requirement(id="REQ-001", title="Autonomía")
    part = Part(id="PART-Battery", title="Batería")
    explicit = [Link(source="REQ-001", kind=LinkKind.SATISFIED_BY, target="PART-Battery")]

    candidates = build_candidate_pairs([req], [part], [], existing_links=explicit)
    assert candidates == []

    response = json.dumps(
        {
            "suggestions": [
                item(
                    source="REQ-001",
                    target="PART-Battery",
                    confidence=0.95,
                    rationale="Ya estaba enlazado explícitamente.",
                )
            ]
        }
    )

    suggester = RecordedLinkSuggester([response])
    assert suggester.suggest(candidates) == []
    assert any("candidato permitido" in record.getMessage() for record in caplog.records)


@pytest.mark.req("RF-12", "RF-13", "RNF-06")
def test_una_regla_de_negocio_incumplida_descarta_solo_esa_sugerencia(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING)
    candidatas = build_candidate_pairs(
        [Requirement(id="REQ-009", title="Viento")],
        [Part(id="PART-Rotor", title="Rotores"), Part(id="PART-Camera", title="Cámara")],
        [],
    )
    respuesta = {
        "suggestions": [
            item(target="PART-Rotor"),
            item(target="PART-Rotor", confidence=0.5),  # repetida
            item(target="PART-Ala"),  # no es candidata
            item(source="PART-Rotor", target="REQ-009"),  # dirección invertida
            item(target="PART-Camera", confidence=0.4),
        ]
    }

    aceptadas = parse_suggestions_response(respuesta, allowed_pairs=candidatas)

    assert [(s.target, s.confidence) for s in aceptadas] == [
        ("PART-Rotor", 0.8),
        ("PART-Camera", 0.4),
    ]
    mensajes = [r.getMessage() for r in caplog.records]
    assert len(mensajes) == 3
    assert any("#1" in m and "repite" in m for m in mensajes)
    assert any("#2" in m and "candidato permitido" in m for m in mensajes)
    assert any("#3" in m and "origen de satisfiedBy" in m for m in mensajes)


@pytest.mark.req("RNF-06")
def test_el_doble_sin_respuestas_falla_con_un_mensaje_claro() -> None:
    with pytest.raises(ValueError, match="al menos una respuesta"):
        RecordedLinkSuggester([])


@pytest.mark.req("RNF-06")
def test_el_doble_consume_las_respuestas_en_orden_y_repite_la_ultima() -> None:
    primera = {"suggestions": [item(target="PART-Rotor")]}
    segunda = {"suggestions": [item(target="PART-Camera")]}
    doble = RecordedLinkSuggester([primera, segunda], enforce_candidates=False)

    objetivos = [[s.target for s in doble.suggest([])] for _ in range(3)]

    assert objetivos == [["PART-Rotor"], ["PART-Camera"], ["PART-Camera"]]
    assert len(doble.calls) == 3


@pytest.mark.req("RNF-06")
def test_linksuggestion_valida_invariantes_directamente() -> None:
    link = Link(source="REQ-001", kind=LinkKind.SATISFIED_BY, target="PART-Battery")

    with pytest.raises(ValueError, match="intervalo"):
        LinkSuggestion(link=link, confidence=True, rationale="Booleano no permitido")

    with pytest.raises(ValueError, match="justificación"):
        LinkSuggestion(link=link, confidence=0.5, rationale=" ")

    assert CandidatePair(
        requirement=Requirement(id="REQ-001", title="T"),
        target=TestCase(id="TC-01", title="P"),
        expected_kind=LinkKind.VALIDATES_REQUIREMENT,
    ).as_triple_key() == ("TC-01", LinkKind.VALIDATES_REQUIREMENT, "REQ-001")
