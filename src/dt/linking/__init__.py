"""Módulo de enlazado de artefactos (explícito y sugerido por IA)"""

from dt.linking.suggester import (
    SUGGESTION_RESPONSE_SCHEMA,
    CandidatePair,
    LinkSuggester,
    LinkSuggestion,
    RecordedLinkSuggester,
    SuggestionStatus,
    build_candidate_pairs,
    parse_suggestions_response,
)

__all__ = [
    "SUGGESTION_RESPONSE_SCHEMA",
    "CandidatePair",
    "LinkSuggester",
    "LinkSuggestion",
    "RecordedLinkSuggester",
    "SuggestionStatus",
    "build_candidate_pairs",
    "parse_suggestions_response",
]
