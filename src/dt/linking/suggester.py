"""Interfaz de sugerencia de enlaces, esquema JSON y doble de pruebas"""

from __future__ import annotations

import json
import logging
import math
from abc import ABC, abstractmethod
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from jsonschema import Draft202012Validator, validators
from jsonschema.exceptions import best_match

from dt.model import (
    InvalidIdentifierError,
    Link,
    LinkKind,
    Part,
    Requirement,
    TestCase,
)

logger = logging.getLogger(__name__)

_RELATION_TO_KIND: dict[str, LinkKind] = {kind.local_name: kind for kind in LinkKind}

_NON_BLANK = {"type": "string", "pattern": r"\S"}

# El enum de relaciones sale de LinkKind para que esquema y modelo no puedan divergir.
SUGGESTION_RESPONSE_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["suggestions"],
    "additionalProperties": False,
    "properties": {
        "suggestions": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["source", "relation", "target", "confidence", "rationale"],
                "additionalProperties": False,
                "properties": {
                    "source": _NON_BLANK,
                    "relation": {"type": "string", "enum": [kind.local_name for kind in LinkKind]},
                    "target": _NON_BLANK,
                    "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "rationale": _NON_BLANK,
                },
            },
        }
    },
}


def _is_finite_number(_checker: Any, instance: Any) -> bool:
    """JSON Schema acepta NaN e infinito como números; una confianza así no tiene sentido."""
    return (
        isinstance(instance, int | float)
        and not isinstance(instance, bool)
        and math.isfinite(instance)
    )


_VALIDATOR = validators.extend(
    Draft202012Validator,
    type_checker=Draft202012Validator.TYPE_CHECKER.redefine("number", _is_finite_number),
)(SUGGESTION_RESPONSE_SCHEMA)


class SuggestionStatus(StrEnum):
    """Estados posibles de una sugerencia de enlace en el grafo ``suggestions``."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


@dataclass(frozen=True)
class CandidatePair:
    """Par candidato sin enlace explícito que se evalúa para sugerir una relación."""

    requirement: Requirement
    target: Part | TestCase
    expected_kind: LinkKind

    @property
    def source_id(self) -> str:
        """Identificador origen según la dirección de la propiedad OSLC."""
        if self.expected_kind is LinkKind.SATISFIED_BY:
            return self.requirement.id
        return self.target.id

    @property
    def target_id(self) -> str:
        """Identificador destino según la dirección de la propiedad OSLC."""
        if self.expected_kind is LinkKind.SATISFIED_BY:
            return self.target.id
        return self.requirement.id

    def as_triple_key(self) -> tuple[str, LinkKind, str]:
        """Clave normalizada ``(origen, relación, destino)``."""
        return (self.source_id, self.expected_kind, self.target_id)


@dataclass(frozen=True)
class LinkSuggestion:
    """Enlace implícito propuesto por IA, pendiente de revisión humana."""

    link: Link
    confidence: float
    rationale: str
    status: SuggestionStatus = SuggestionStatus.PENDING

    def __post_init__(self) -> None:
        if (
            isinstance(self.confidence, bool)
            or not isinstance(self.confidence, int | float)
            or not math.isfinite(self.confidence)
            or not (0.0 <= float(self.confidence) <= 1.0)
        ):
            raise ValueError(
                f"La confianza debe estar en el intervalo [0, 1], no {self.confidence!r}."
            )
        if not isinstance(self.rationale, str) or not self.rationale.strip():
            raise ValueError("La justificación de la sugerencia no puede estar vacía.")

    @property
    def source(self) -> str:
        return self.link.source

    @property
    def predicate(self) -> str:
        return self.link.kind.local_name

    @property
    def target(self) -> str:
        return self.link.target


def build_candidate_pairs(
    requirements: Sequence[Requirement],
    parts: Sequence[Part],
    test_cases: Sequence[TestCase],
    existing_links: Iterable[Link] = (),
) -> list[CandidatePair]:
    """Construye los pares ``requisito × parte`` y ``requisito × prueba`` sin enlace explícito."""
    explicit = {(link.source, link.kind, link.target) for link in existing_links}
    candidates: list[CandidatePair] = []

    for req in requirements:
        for part in parts:
            if (req.id, LinkKind.SATISFIED_BY, part.id) not in explicit:
                candidates.append(
                    CandidatePair(
                        requirement=req,
                        target=part,
                        expected_kind=LinkKind.SATISFIED_BY,
                    )
                )
        for test_case in test_cases:
            if (test_case.id, LinkKind.VALIDATES_REQUIREMENT, req.id) not in explicit:
                candidates.append(
                    CandidatePair(
                        requirement=req,
                        target=test_case,
                        expected_kind=LinkKind.VALIDATES_REQUIREMENT,
                    )
                )

    return candidates


def _schema_violation(payload: Any) -> str | None:
    """Describe la primera violación del esquema, o ``None`` si la respuesta lo cumple."""
    error = best_match(_VALIDATOR.iter_errors(payload))
    if error is None:
        return None
    where = "/".join(str(part) for part in error.absolute_path) or "raíz"
    return f"{where}: {error.message}"


def _to_suggestion(
    item: dict[str, Any],
    index: int,
    allowed_triples: set[tuple[str, LinkKind, str]] | None,
    log: logging.Logger,
) -> LinkSuggestion | None:
    """Aplica a un ítem ya válido según el esquema las reglas que el esquema no expresa."""
    try:
        link = Link(
            source=item["source"].strip(),
            kind=_RELATION_TO_KIND[item["relation"]],
            target=item["target"].strip(),
        )
    except InvalidIdentifierError as exc:
        log.warning("Sugerencia #%d descartada: %s", index, exc)
        return None

    if allowed_triples is not None and (link.source, link.kind, link.target) not in allowed_triples:
        log.warning(
            "Sugerencia #%d descartada: el par (%s, %s, %s) no es un candidato permitido.",
            index,
            link.source,
            link.kind.local_name,
            link.target,
        )
        return None

    return LinkSuggestion(
        link=link,
        confidence=float(item["confidence"]),
        rationale=item["rationale"].strip(),
    )


def parse_suggestions_response(
    raw_response: str | dict[str, Any],
    *,
    allowed_pairs: Iterable[CandidatePair] | None = None,
    log: logging.Logger | None = None,
) -> list[LinkSuggestion]:
    """Valida una respuesta contra ``SUGGESTION_RESPONSE_SCHEMA`` y devuelve sus sugerencias.

    Una respuesta que no es JSON o que incumple el esquema se descarta entera y se registra el
    motivo (RF-13): no entra ninguna de sus sugerencias. Una respuesta válida puede contener
    sugerencias que incumplen una regla de negocio (un par que no es candidato, un identificador
    que no corresponde al tipo de la relación o una repetida); cada una se descarta y se registra
    sin afectar a las demás.
    """
    active_logger = log or logger

    if isinstance(raw_response, str):
        try:
            payload = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            active_logger.warning("Respuesta de sugerencias descartada: JSON inválido (%s).", exc)
            return []
    else:
        payload = raw_response

    violation = _schema_violation(payload)
    if violation is not None:
        active_logger.warning(
            "Respuesta de sugerencias descartada: no cumple el esquema (%s).", violation
        )
        return []

    allowed_triples = (
        {pair.as_triple_key() for pair in allowed_pairs} if allowed_pairs is not None else None
    )

    suggestions: dict[tuple[str, LinkKind, str], LinkSuggestion] = {}
    for index, item in enumerate(payload["suggestions"]):
        suggestion = _to_suggestion(item, index, allowed_triples, active_logger)
        if suggestion is None:
            continue
        key = (suggestion.source, suggestion.link.kind, suggestion.target)
        if key in suggestions:
            active_logger.warning(
                "Sugerencia #%d descartada: repite el par (%s, %s, %s).",
                index,
                suggestion.source,
                suggestion.predicate,
                suggestion.target,
            )
            continue
        suggestions[key] = suggestion

    return list(suggestions.values())


class LinkSuggester(ABC):
    """Interfaz que aísla el proveedor de IA para proponer enlaces implícitos."""

    @abstractmethod
    def suggest(self, candidates: Sequence[CandidatePair]) -> list[LinkSuggestion]:
        """Propone enlaces válidos para los pares candidatos recibidos."""


class RecordedLinkSuggester(LinkSuggester):
    """Doble de pruebas que devuelve respuestas grabadas sin llamar al LLM.

    Cada llamada a ``suggest`` consume la siguiente respuesta grabada; cuando se acaban, repite la
    última, de modo que una sola respuesta sirve para todas las llamadas de una prueba.
    """

    def __init__(
        self,
        responses: Sequence[str | dict[str, Any]],
        *,
        enforce_candidates: bool = True,
    ) -> None:
        if not responses:
            raise ValueError(
                "RecordedLinkSuggester necesita al menos una respuesta grabada; para simular "
                'que no hay sugerencias, usa {"suggestions": []}.'
            )
        self._responses = list(responses)
        self._enforce_candidates = enforce_candidates
        self._cursor = 0
        self.calls: list[list[CandidatePair]] = []

    def suggest(self, candidates: Sequence[CandidatePair]) -> list[LinkSuggestion]:
        batch = list(candidates)
        self.calls.append(batch)

        index = min(self._cursor, len(self._responses) - 1)
        self._cursor += 1
        recorded = self._responses[index]

        return parse_suggestions_response(
            recorded,
            allowed_pairs=batch if self._enforce_candidates else None,
        )
