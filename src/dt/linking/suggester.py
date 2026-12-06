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

from dt.model import (
    InvalidIdentifierError,
    Link,
    LinkKind,
    Part,
    Requirement,
    TestCase,
)

logger = logging.getLogger(__name__)

_REQUIRED_ITEM_KEYS = frozenset({"source", "relation", "target", "confidence", "rationale"})
_RELATION_TO_KIND: dict[str, LinkKind] = {kind.local_name: kind for kind in LinkKind}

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
                    "source": {"type": "string", "minLength": 1},
                    "relation": {
                        "type": "string",
                        "enum": ["satisfiedBy", "validatesRequirement"],
                    },
                    "target": {"type": "string", "minLength": 1},
                    "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "rationale": {"type": "string", "minLength": 1},
                },
            },
        }
    },
}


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


def _parse_single_item(
    item: Any,
    index: int,
    allowed_triples: set[tuple[str, LinkKind, str]] | None,
    log: logging.Logger,
) -> LinkSuggestion | None:
    if not isinstance(item, dict):
        log.warning("Sugerencia #%d descartada: el elemento no es un objeto JSON.", index)
        return None

    keys = set(item)
    missing = _REQUIRED_ITEM_KEYS - keys
    if missing:
        log.warning(
            "Sugerencia #%d descartada: faltan campos obligatorios %s.",
            index,
            sorted(missing),
        )
        return None

    extra = keys - _REQUIRED_ITEM_KEYS
    if extra:
        log.warning(
            "Sugerencia #%d descartada: campos no permitidos %s.",
            index,
            sorted(extra),
        )
        return None

    source = item["source"]
    relation = item["relation"]
    target = item["target"]
    confidence = item["confidence"]
    rationale = item["rationale"]

    text_fields = (source, relation, target, rationale)
    if not all(isinstance(val, str) and val.strip() for val in text_fields):
        log.warning(
            "Sugerencia #%d descartada: los campos textuales deben ser cadenas no vacías.",
            index,
        )
        return None

    kind = _RELATION_TO_KIND.get(relation)
    if kind is None:
        log.warning("Sugerencia #%d descartada: relación no válida %r.", index, relation)
        return None

    if (
        isinstance(confidence, bool)
        or not isinstance(confidence, int | float)
        or not math.isfinite(confidence)
        or not (0.0 <= float(confidence) <= 1.0)
    ):
        log.warning(
            "Sugerencia #%d descartada: confianza fuera de [0, 1] (%r).",
            index,
            confidence,
        )
        return None

    try:
        link = Link(source=source.strip(), kind=kind, target=target.strip())
    except InvalidIdentifierError as exc:
        log.warning("Sugerencia #%d descartada: %s", index, exc)
        return None

    triple_key = (link.source, link.kind, link.target)
    if allowed_triples is not None and triple_key not in allowed_triples:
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
        confidence=float(confidence),
        rationale=rationale.strip(),
    )


def parse_suggestions_response(
    raw_response: str | dict[str, Any],
    *,
    allowed_pairs: Iterable[CandidatePair] | None = None,
    log: logging.Logger | None = None,
) -> list[LinkSuggestion]:
    """Valida una respuesta JSON contra el esquema y descarta entradas mal formadas."""
    active_logger = log or logger

    if isinstance(raw_response, str):
        try:
            payload = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            active_logger.warning("Respuesta de sugerencias descartada: JSON inválido (%s).", exc)
            return []
    else:
        payload = raw_response

    if not isinstance(payload, dict):
        active_logger.warning("Respuesta de sugerencias descartada: se esperaba un objeto JSON.")
        return []

    extra_top = set(payload) - {"suggestions"}
    if extra_top:
        active_logger.warning(
            "Respuesta de sugerencias descartada: campos raíz no permitidos %s.",
            sorted(extra_top),
        )
        return []

    raw_items = payload.get("suggestions")
    if not isinstance(raw_items, list):
        active_logger.warning(
            "Respuesta de sugerencias descartada: 'suggestions' debe ser una lista."
        )
        return []

    allowed_triples = (
        {pair.as_triple_key() for pair in allowed_pairs} if allowed_pairs is not None else None
    )

    valid_suggestions: list[LinkSuggestion] = []
    for index, item in enumerate(raw_items):
        parsed = _parse_single_item(item, index, allowed_triples, active_logger)
        if parsed is not None:
            valid_suggestions.append(parsed)

    return valid_suggestions


class LinkSuggester(ABC):
    """Interfaz que aísla el proveedor de IA para proponer enlaces implícitos."""

    @abstractmethod
    def suggest(self, candidates: Sequence[CandidatePair]) -> list[LinkSuggestion]:
        """Propone enlaces válidos para los pares candidatos recibidos."""


class RecordedLinkSuggester(LinkSuggester):
    """Doble de pruebas que devuelve respuestas grabadas sin llamar al LLM."""

    def __init__(
        self,
        responses: Sequence[str | dict[str, Any]],
        *,
        enforce_candidates: bool = True,
    ) -> None:
        self._responses = list(responses)
        self._enforce_candidates = enforce_candidates
        self._cursor = 0
        self.calls: list[list[CandidatePair]] = []

    def suggest(self, candidates: Sequence[CandidatePair]) -> list[LinkSuggestion]:
        batch = list(candidates)
        self.calls.append(batch)

        if not self._responses:
            return []

        index = min(self._cursor, len(self._responses) - 1)
        self._cursor += 1
        recorded = self._responses[index]

        return parse_suggestions_response(
            recorded,
            allowed_pairs=batch if self._enforce_candidates else None,
        )
