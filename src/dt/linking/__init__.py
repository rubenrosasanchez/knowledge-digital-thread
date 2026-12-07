"""Módulo de enlazado de artefactos (explícito y sugerido por IA)"""

from dt.linking.explicit import (
    BrokenReference,
    DuplicateIdentifier,
    ResolvedLinks,
    resolve_explicit_links,
)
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
    "BrokenReference",
    "CandidatePair",
    "DuplicateIdentifier",
    "LinkSuggester",
    "LinkSuggestion",
    "RecordedLinkSuggester",
    "ResolvedLinks",
    "SuggestionStatus",
    "build_candidate_pairs",
    "parse_suggestions_response",
    "resolve_explicit_links",
]
