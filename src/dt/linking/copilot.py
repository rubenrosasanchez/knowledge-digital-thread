"""Sugerencias de enlaces con el GitHub Copilot SDK (fase B del enlazado, ADR-004).

``CopilotLinkSuggester`` agrupa los pares candidatos por requisito, envía un prompt por lote al
modelo y valida cada respuesta con ``parse_suggestions_response`` (RF-12 y RF-13).

Configuración, siempre desde el entorno y nunca desde el repositorio (RNF-03):

- El token se lee de ``COPILOT_GITHUB_TOKEN``, ``GH_TOKEN`` o ``GITHUB_TOKEN``, en ese orden.
  Valen los tipos ``gho_``, ``ghu_`` y ``github_pat_`` con el permiso "Copilot Requests"; los
  clásicos ``ghp_`` no los admite el SDK y se tratan como si no hubiera token.
- El modelo es opcional y se lee de ``DT_COPILOT_MODEL``. Sin él se usa el que elija el SDK.

El SDK se importa dentro de la llamada, así que los tests y el CI no lo necesitan (RNF-06): en
los tests la llamada al modelo se sustituye por respuestas grabadas.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from dt.linking.suggester import (
    CandidatePair,
    LinkSuggester,
    LinkSuggestion,
    parse_suggestions_response,
)
from dt.model import Requirement

logger = logging.getLogger(__name__)

TOKEN_ENV_VARS = ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
"""Variables de entorno de las que se lee el token, por orden de preferencia."""

MODEL_ENV_VAR = "DT_COPILOT_MODEL"
"""Variable de entorno opcional con el modelo que se pide al SDK."""

_UNSUPPORTED_TOKEN_PREFIXES = ("ghp_",)

DEFAULT_TIMEOUT = 120.0
"""Segundos que se espera la respuesta de cada lote."""

Ask = Callable[[Sequence[str]], list[str | None]]
"""Envía cada prompt al modelo y devuelve su respuesta en texto, o ``None`` si esa llamada falló."""


class CopilotUnavailableError(RuntimeError):
    """El Copilot SDK no está instalado, no arranca o no acepta las credenciales."""


@dataclass(frozen=True)
class CopilotSettings:
    """Token y modelo leídos del entorno."""

    token: str | None = field(repr=False)
    model: str | None = None
    token_source: str | None = field(default=None, compare=False)
    """Variable de entorno de la que salió el token, para mostrarla en el log."""

    @property
    def has_credentials(self) -> bool:
        return self.token is not None


def settings_from_env(env: Mapping[str, str] | None = None) -> CopilotSettings:
    """Lee el token y el modelo del entorno sin mostrar nunca el token en el log."""
    env = os.environ if env is None else env
    token: str | None = None
    source: str | None = None
    for name in TOKEN_ENV_VARS:
        value = env.get(name, "").strip()
        if not value:
            continue
        if value.startswith(_UNSUPPORTED_TOKEN_PREFIXES):
            logger.warning(
                "El token de %s es clásico (ghp_) y el Copilot SDK no lo admite; se ignora. "
                "Usa un token gho_, ghu_ o github_pat_ con el permiso Copilot Requests.",
                name,
            )
            continue
        token, source = value, name
        break
    model = env.get(MODEL_ENV_VAR, "").strip() or None
    logger.info(
        "Copilot SDK: token de %s, modelo %s.",
        source or "ninguna variable",
        model or "por defecto del SDK",
    )
    return CopilotSettings(token=token, model=model, token_source=source)


_INSTRUCTIONS = """\
Eres un ingeniero de sistemas que revisa la trazabilidad de un dron de reparto.
Para el requisito indicado, decide qué partes lo satisfacen y qué casos de prueba lo validan.
Usa solo estas dos relaciones:
- "satisfiedBy": source es el requisito (REQ-…) y target es la parte (PART-…).
- "validatesRequirement": source es el caso de prueba (TC-…) y target es el requisito (REQ-…).
Propón solo los pares de la lista de candidatos y solo cuando haya una relación real. No
inventes identificadores. Si ningún candidato encaja, devuelve una lista vacía.
Para cada enlace indica una confianza entre 0 y 1 y una justificación breve en español.

Responde solo con un objeto JSON, sin Markdown ni texto adicional, con esta forma:
{"suggestions": [{"source": "REQ-001", "relation": "satisfiedBy", "target": "PART-Battery",
"confidence": 0.8, "rationale": "..."}]}
"""


def _describe_requirement(requirement: Requirement) -> str:
    text = f": {requirement.text}" if requirement.text else ""
    return f"{requirement.id} ({requirement.title}){text}"


def build_prompt(batch: Sequence[CandidatePair]) -> str:
    """Prompt de un lote de pares candidatos que comparten requisito."""
    requirement = batch[0].requirement
    lines = [_INSTRUCTIONS, f"Requisito: {_describe_requirement(requirement)}", ""]
    lines.append("Candidatos (source, relation, target y descripción del otro artefacto):")
    for pair in batch:
        lines.append(
            f"- {pair.source_id} {pair.expected_kind.local_name} {pair.target_id}: "
            f"{pair.target.id} ({pair.target.title})"
        )
    return "\n".join(lines)


def batch_by_requirement(candidates: Sequence[CandidatePair]) -> list[list[CandidatePair]]:
    """Agrupa los pares por requisito, en el orden en que aparecen."""
    batches: dict[str, list[CandidatePair]] = {}
    for pair in candidates:
        batches.setdefault(pair.requirement.id, []).append(pair)
    return list(batches.values())


def strip_code_fences(text: str) -> str:
    """Quita el bloque ```json que a veces añade el modelo alrededor del JSON."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.removeprefix("```json").removeprefix("```")
        cleaned = cleaned.removesuffix("```")
    return cleaned.strip()


class CopilotLinkSuggester(LinkSuggester):
    """``LinkSuggester`` que pide los enlaces al modelo a través del Copilot SDK.

    ``ask`` es la función que habla con el modelo. Por defecto usa el SDK con ``settings``; los
    tests le pasan una función con respuestas grabadas. Un lote cuya llamada falla o cuya
    respuesta no cumple el esquema se descarta y se registra, sin afectar a los demás. Si fallan
    todas las llamadas se lanza ``CopilotUnavailableError``, para que quien llama use el respaldo.
    """

    def __init__(
        self,
        settings: CopilotSettings | None = None,
        *,
        ask: Ask | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        log: logging.Logger | None = None,
    ) -> None:
        self.settings = settings or settings_from_env()
        self._ask = ask or (lambda prompts: ask_copilot(prompts, self.settings, timeout=timeout))
        self._log = log or logger

    def suggest(self, candidates: Sequence[CandidatePair]) -> list[LinkSuggestion]:
        batches = batch_by_requirement(candidates)
        if not batches:
            return []
        responses = self._ask([build_prompt(batch) for batch in batches])
        if all(response is None for response in responses):
            # Típico de un token sin permiso o de un modelo no disponible: mejor el respaldo
            # que un resultado vacío que parezca que el modelo no encontró nada.
            raise CopilotUnavailableError("Fallaron todas las llamadas al Copilot SDK.")

        suggestions: list[LinkSuggestion] = []
        for batch, response in zip(batches, responses, strict=True):
            requirement_id = batch[0].requirement.id
            if response is None:
                self._log.warning(
                    "Lote de %s descartado: falló la llamada al modelo.", requirement_id
                )
                continue
            suggestions.extend(
                parse_suggestions_response(
                    strip_code_fences(response), allowed_pairs=batch, log=self._log
                )
            )
        return suggestions


def ask_copilot(
    prompts: Sequence[str],
    settings: CopilotSettings,
    *,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[str | None]:
    """Envía cada prompt en una sesión nueva del Copilot SDK y devuelve las respuestas.

    Lanza ``CopilotUnavailableError`` si el SDK no está instalado o el cliente no arranca. Si
    falla una sola llamada, su respuesta es ``None`` y se sigue con las demás.
    """
    return asyncio.run(_ask_copilot(list(prompts), settings, timeout))


async def _ask_copilot(
    prompts: list[str], settings: CopilotSettings, timeout: float
) -> list[str | None]:
    try:
        from copilot import CopilotClient, PermissionHandler
    except ImportError as exc:  # pragma: no cover - depende del entorno
        raise CopilotUnavailableError(
            f"El paquete github-copilot-sdk no está instalado ({exc})."
        ) from exc

    client = CopilotClient(github_token=settings.token)
    try:
        await client.start()
    except Exception as exc:  # pragma: no cover - depende del servicio
        raise CopilotUnavailableError(f"No se pudo arrancar el Copilot SDK: {exc}") from exc

    try:
        return [
            await _ask_one(client, PermissionHandler, prompt, settings, timeout)
            for prompt in prompts
        ]
    finally:
        try:
            await client.stop()
        except Exception:  # pragma: no cover - limpieza
            logger.debug("No se pudo parar el cliente del Copilot SDK.", exc_info=True)


async def _ask_one(
    client, permission_handler, prompt: str, settings: CopilotSettings, timeout: float
) -> str | None:  # pragma: no cover - llama al servicio real
    try:
        session = await client.create_session(
            model=settings.model,
            available_tools=[],
            on_permission_request=permission_handler.approve_all,
        )
        try:
            event = await session.send_and_wait(prompt, timeout=timeout)
        finally:
            await session.disconnect()
    except Exception as exc:
        logger.warning("Llamada al Copilot SDK fallida: %s", exc)
        return None
    content = getattr(getattr(event, "data", None), "content", None)
    if not isinstance(content, str):
        logger.warning("El Copilot SDK no devolvió texto en la respuesta.")
        return None
    return content


__all__ = [
    "MODEL_ENV_VAR",
    "TOKEN_ENV_VARS",
    "CopilotLinkSuggester",
    "CopilotSettings",
    "CopilotUnavailableError",
    "ask_copilot",
    "batch_by_requirement",
    "build_prompt",
    "settings_from_env",
    "strip_code_fences",
]
