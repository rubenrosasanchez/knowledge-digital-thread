"""Tests unitarios de la interfaz LinkSuggester, el esquema JSON y el doble de pruebas."""

from __future__ import annotations

import json
import logging

import pytest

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


@pytest.mark.req("RF-12", "RNF-06")
def test_esquema_json_define_campos_obligatorios() -> None:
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
    assert item_schema["properties"]["relation"]["enum"] == [
        "satisfiedBy",
        "validatesRequirement",
    ]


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


@pytest.mark.req("RF-13", "RNF-06")
@pytest.mark.parametrize(
    ("malformed_response", "expected_fragment"),
    [
        ("{json roto", "JSON inválido"),
        ('["no", "es", "objeto"]', "objeto JSON"),
        ('{"suggestions": [], "extra": 1}', "campos raíz no permitidos"),
        ('{"suggestions": "no-es-lista"}', "debe ser una lista"),
        (
            '{"suggestions": [{"source": "REQ-009", "relation": "satisfiedBy"}]}',
            "faltan campos obligatorios",
        ),
        (
            json.dumps(
                {
                    "suggestions": [
                        {
                            "source": "REQ-009",
                            "relation": "relacionInventada",
                            "target": "PART-Rotor",
                            "confidence": 0.5,
                            "rationale": "Motivo",
                        }
                    ]
                }
            ),
            "relación no válida",
        ),
        (
            json.dumps(
                {
                    "suggestions": [
                        {
                            "source": "REQ-009",
                            "relation": "satisfiedBy",
                            "target": "PART-Rotor",
                            "confidence": 1.5,
                            "rationale": "Confianza fuera de rango",
                        }
                    ]
                }
            ),
            "confianza fuera de [0, 1]",
        ),
        (
            json.dumps(
                {
                    "suggestions": [
                        {
                            "source": "PART-Rotor",
                            "relation": "satisfiedBy",
                            "target": "REQ-009",
                            "confidence": 0.8,
                            "rationale": "Dirección invertida",
                        }
                    ]
                }
            ),
            "origen de satisfiedBy",
        ),
        (
            json.dumps(
                {
                    "suggestions": [
                        {
                            "source": "REQ-009",
                            "relation": "satisfiedBy",
                            "target": "PART-Rotor",
                            "confidence": 0.8,
                            "rationale": "   ",
                        }
                    ]
                }
            ),
            "cadenas no vacías",
        ),
    ],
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
    assert any(expected_fragment in record.getMessage() for record in caplog.records)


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
                {
                    "source": "REQ-001",
                    "relation": "satisfiedBy",
                    "target": "PART-Battery",
                    "confidence": 0.95,
                    "rationale": "Ya estaba enlazado explícitamente.",
                }
            ]
        }
    )

    suggester = RecordedLinkSuggester([response])
    assert suggester.suggest(candidates) == []
    assert any("candidato permitido" in record.getMessage() for record in caplog.records)


@pytest.mark.req("RF-13", "RNF-06")
def test_parse_acepta_entrada_parcialmente_valida_descartando_solo_malas(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING)
    payload = {
        "suggestions": [
            {
                "source": "REQ-002",
                "relation": "satisfiedBy",
                "target": "PART-Camera",
                "confidence": -0.2,
                "rationale": "Inválida por confianza negativa",
            },
            {
                "source": "REQ-002",
                "relation": "satisfiedBy",
                "target": "PART-Camera",
                "confidence": 0.78,
                "rationale": "La cámara térmica cubre la detección nocturna.",
            },
        ]
    }

    suggestions = parse_suggestions_response(payload)

    assert len(suggestions) == 1
    assert suggestions[0].target == "PART-Camera"
    assert suggestions[0].confidence == pytest.approx(0.78)
    assert len(caplog.records) == 1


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
