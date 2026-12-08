"""Módulo de enlazado de artefactos (explícito y sugerido por IA)"""

from dt.linking.copilot import (
    CopilotLinkSuggester,
    CopilotSettings,
    CopilotUnavailableError,
    settings_from_env,
)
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
from dt.linking.suggestions_rdf import (
    SuggestionRun,
    accept_suggestion_in_graphs,
    generate_suggestions,
    load_precomputed,
    publish_suggestions,
    reject_suggestion_in_graphs,
    suggestions_to_graph,
)

__all__ = [
    "SUGGESTION_RESPONSE_SCHEMA",
    "BrokenReference",
    "CandidatePair",
    "CopilotLinkSuggester",
    "CopilotSettings",
    "CopilotUnavailableError",
    "DuplicateIdentifier",
    "LinkSuggester",
    "LinkSuggestion",
    "RecordedLinkSuggester",
    "ResolvedLinks",
    "SuggestionRun",
    "SuggestionStatus",
    "accept_suggestion_in_graphs",
    "build_candidate_pairs",
    "generate_suggestions",
    "load_precomputed",
    "parse_suggestions_response",
    "publish_suggestions",
    "reject_suggestion_in_graphs",
    "resolve_explicit_links",
    "settings_from_env",
    "suggestions_to_graph",
]
