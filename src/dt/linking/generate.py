"""Genera ``data/suggestions.ttl`` con el Copilot SDK a partir del caso de estudio (E3).

Uso, con el token en el entorno y nunca en un fichero del repositorio::

    GH_TOKEN=$(gh auth token) uv run python -m dt.linking.generate

En PowerShell: ``$env:GH_TOKEN = (gh auth token); uv run python -m dt.linking.generate``.
El modelo se elige con ``DT_COPILOT_MODEL`` (opcional). Sin token el script termina con
error y no toca el fichero, para no sustituir las sugerencias del modelo por las de respaldo.
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

from rdflib import RDF

from dt.core import read_sources
from dt.linking.copilot import CopilotLinkSuggester, CopilotUnavailableError, settings_from_env
from dt.linking.suggestions_rdf import DEFAULT_PRECOMPUTED, generate_suggestions
from dt.mapping import DT
from dt.model import Artifact, Link

DATA = Path(__file__).resolve().parents[3] / "data"

logger = logging.getLogger(__name__)


def read_case_study(folder: Path) -> tuple[list[Artifact], list[Link]]:
    """Artefactos y enlaces explícitos ya resueltos de una versión del caso de estudio (D7)."""
    ingestion = read_sources([folder])
    return list(ingestion.artifacts), list(ingestion.links)


def _header(version: str, model: str | None, total: int) -> str:
    today = datetime.now(UTC).date().isoformat()
    return (
        "# Sugerencias precalculadas de enlaces (E3, RF-15).\n"
        f"# Generadas el {today} con el GitHub Copilot SDK, modelo: "
        f"{model or 'el predeterminado del SDK'}.\n"
        f"# Caso de estudio: data/{version}. Sugerencias: {total}.\n"
        f"# Comando: uv run python -m dt.linking.generate --version {version}\n\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", default="con-defectos", help="carpeta de data/")
    parser.add_argument("--salida", type=Path, default=DEFAULT_PRECOMPUTED)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    settings = settings_from_env()
    if not settings.has_credentials:
        logger.error(
            "No hay token del Copilot SDK en COPILOT_GITHUB_TOKEN, GH_TOKEN ni GITHUB_TOKEN."
        )
        return 2

    artifacts, links = read_case_study(DATA / args.version)
    try:
        run = generate_suggestions(
            artifacts, links, suggester=CopilotLinkSuggester(settings), fallback=False
        )
    except CopilotUnavailableError as exc:
        logger.error("%s", exc)
        return 1

    total = len(set(run.graph.subjects(RDF.type, DT.SuggestedLink)))
    body = run.graph.serialize(format="turtle")
    args.salida.write_text(_header(args.version, settings.model, total) + body, encoding="utf-8")
    logger.info("Escritas %d sugerencias en %s.", total, args.salida)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
