"""Resolución de enlaces explícitos (D6, arquitectura 4.4, fase A).

Los parsers de SysML v2 y de Gherkin crean los enlaces que declaran los artefactos (``satisfy``,
``verify`` y las etiquetas ``@REQ-xxx``) sin saber si los dos extremos existen: cada parser lee un
solo formato. Aquí se juntan los artefactos de los tres formatos y los enlaces de los parsers:

- Un enlace cuyos dos extremos existen se conserva, una sola vez aunque se declare varias veces.
- Un enlace con un extremo que no existe se descarta y produce un aviso (``BrokenReference``) con
  el lugar donde se declara y el identificador que falta. Si faltan los dos extremos, hay un aviso
  por cada uno. El aviso también se registra en el log (RF-11).
- Un requisito o una prueba que declara el modelo SysML y no existe en ReqIF ni en Gherkin también
  produce un ``BrokenReference``, aunque ningún enlace lo use (ADR-003: lo comprueba esta
  resolución, no el parser). No lleva lugar de declaración porque el modelo SysML no guarda las
  líneas de sus declaraciones.
- Un identificador que aparece en más de un artefacto (por ejemplo, el mismo ``TC-01`` en dos
  ficheros ``.feature``) produce un ``DuplicateIdentifier``. Cada parser solo ve los de su fichero.
  Aquí solo se avisa: qué hacer con el repetido lo decide quien llama.

El resultado se pasa a ``dt.mapping.to_graph``. Los enlaces con una referencia rota no entran en
el grafo: un identificador inexistente no se puede trazar, y el aviso es lo que permite
corregirlo en el fichero de origen.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass

from dt.model import Artifact, Link, SourceLocation

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BrokenReference:
    """Una referencia a un identificador que no existe.

    Puede venir de un enlace explícito (``link`` lleva el lugar donde se declaró y ``role`` es
    «origen» o «destino») o de un requisito o una prueba que declara el modelo SysML (``link`` es
    ``None`` y ``role`` es «declaración»).
    """

    link: Link | None
    missing_id: str
    role: str  # "origen", "destino" o "declaración": qué falta y dónde se hace referencia

    def __str__(self) -> str:
        if self.link is None:
            return (
                f"{self.missing_id}: el modelo SysML lo declara, pero no existe entre los "
                f"requisitos ni las pruebas leídos."
            )
        where = f"{self.link.location}: " if self.link.location is not None else ""
        return (
            f"{where}{self.link.kind.local_name} de {self.link.source} a {self.link.target}: "
            f"el {self.role} {self.missing_id} no existe."
        )


@dataclass(frozen=True)
class DuplicateIdentifier:
    """Un identificador que usan dos artefactos."""

    id: str
    first: SourceLocation | None
    repeated: SourceLocation | None

    def __str__(self) -> str:
        def at(location: SourceLocation | None) -> str:
            return str(location) if location is not None else "origen desconocido"

        return f"{self.id}: está repetido ({at(self.repeated)}); ya lo declara {at(self.first)}."


@dataclass(frozen=True)
class ResolvedLinks:
    """Enlaces cuyos dos extremos existen y avisos de lo que no cuadra."""

    links: tuple[Link, ...]
    warnings: tuple[BrokenReference, ...]
    duplicates: tuple[DuplicateIdentifier, ...] = ()


def resolve_explicit_links(
    artifacts: Iterable[Artifact],
    links: Iterable[Link],
    log: logging.Logger | None = None,
    declared_ids: Iterable[str] = (),
) -> ResolvedLinks:
    """Conserva los enlaces con los dos extremos entre ``artifacts`` y avisa de los demás.

    ``artifacts`` son los requisitos, las partes y los casos de prueba de todos los ficheros;
    ``links`` son los de los parsers. Se conserva el orden de ``links``.

    ``declared_ids`` son los requisitos y las pruebas que declara el modelo SysML
    (``SysmlModel.requirement_ids`` y ``SysmlModel.test_case_ids``): si alguno no está entre
    ``artifacts``, hay un aviso aunque ningún enlace lo use. Si ya hay un aviso de un enlace por ese
    mismo identificador, no se repite.
    """
    log = log or logger
    artifacts = list(artifacts)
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

    reported = {warning.missing_id for warning in warnings}
    for declared_id in dict.fromkeys(declared_ids):
        if declared_id not in known and declared_id not in reported:
            warning = BrokenReference(None, declared_id, "declaración")
            log.warning("%s", warning)
            warnings.append(warning)

    duplicates: list[DuplicateIdentifier] = []
    first_seen: dict[str, Artifact] = {}
    for artifact in artifacts:
        previous = first_seen.setdefault(artifact.id, artifact)
        if previous is not artifact:
            duplicate = DuplicateIdentifier(artifact.id, previous.source, artifact.source)
            log.warning("%s", duplicate)
            duplicates.append(duplicate)

    return ResolvedLinks(
        links=tuple(resolved.values()),
        warnings=tuple(warnings),
        duplicates=tuple(duplicates),
    )
