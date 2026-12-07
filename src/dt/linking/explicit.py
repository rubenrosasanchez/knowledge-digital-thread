"""Resolución de enlaces explícitos (D6, arquitectura 4.4, fase A).

Los parsers de SysML v2 y de Gherkin crean los enlaces que declaran los artefactos (``satisfy``,
``verify`` y las etiquetas ``@REQ-xxx``) sin saber si los dos extremos existen: cada parser lee un
solo formato. Aquí se juntan los artefactos de los tres formatos y los enlaces de los parsers:

- Un enlace cuyos dos extremos existen se conserva, una sola vez aunque se declare varias veces.
- Un enlace con un extremo que no existe se descarta y produce un aviso (``BrokenReference``) con
  el lugar donde se declara y el identificador que falta. Si faltan los dos extremos, hay un aviso
  por cada uno. El aviso también se registra en el log (RF-11).

El resultado se pasa a ``dt.mapping.to_graph``. Los enlaces con una referencia rota no entran en
el grafo: un identificador inexistente no se puede trazar, y el aviso es lo que permite
corregirlo en el fichero de origen.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass

from dt.model import Artifact, Link

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BrokenReference:
    """Un enlace explícito que apunta a un identificador que no existe."""

    link: Link
    missing_id: str
    role: str  # "origen" o "destino": qué extremo del enlace falta

    def __str__(self) -> str:
        where = f"{self.link.location}: " if self.link.location is not None else ""
        return (
            f"{where}{self.link.kind.local_name} de {self.link.source} a {self.link.target}: "
            f"el {self.role} {self.missing_id} no existe."
        )


@dataclass(frozen=True)
class ResolvedLinks:
    """Enlaces cuyos dos extremos existen y avisos de los que no."""

    links: tuple[Link, ...]
    warnings: tuple[BrokenReference, ...]


def resolve_explicit_links(
    artifacts: Iterable[Artifact],
    links: Iterable[Link],
    log: logging.Logger | None = None,
) -> ResolvedLinks:
    """Conserva los enlaces con los dos extremos entre ``artifacts`` y avisa de los demás.

    ``artifacts`` son los requisitos, las partes y los casos de prueba de todos los ficheros;
    ``links`` son los de los parsers. Se conserva el orden de ``links``.
    """
    log = log or logger
    known = {artifact.id for artifact in artifacts}
    resolved: dict[tuple[str, str, str], Link] = {}
    warnings: list[BrokenReference] = []

    for link in links:
        broken = [
            BrokenReference(link, artifact_id, role)
            for role, artifact_id in (("origen", link.source), ("destino", link.target))
            if artifact_id not in known
        ]
        for warning in broken:
            log.warning("%s", warning)
        warnings.extend(broken)
        if not broken:
            resolved.setdefault((link.source, link.kind.local_name, link.target), link)

    return ResolvedLinks(links=tuple(resolved.values()), warnings=tuple(warnings))
