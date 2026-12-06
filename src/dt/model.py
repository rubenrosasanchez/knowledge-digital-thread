"""Modelo de dominio y convención de identificadores.

Los parsers (ReqIF, SysML v2 y Gherkin) producen estos objetos, independientes del formato
de origen, y el mapeo a RDF los convierte en tripletas. El modelo no depende de ``rdflib``.

Convención de identificadores:

- Cada artefacto tiene un identificador único y estable formado por el prefijo de su tipo y
  un sufijo alfanumérico: ``REQ-001`` (requisito), ``PART-Battery`` (parte) y ``TC-07``
  (caso de prueba).
- Su URI es ``https://w3id.org/kdt/id/{tipo}/{ID}``, con ``{tipo}`` igual a ``req``, ``part``
  o ``tc``. Solo depende del identificador, así que no cambia entre ingestas ni si el
  artefacto pasa a otro fichero.
"""

from __future__ import annotations

import re
from dataclasses import KW_ONLY, dataclass
from enum import Enum
from typing import ClassVar

ID_BASE = "https://w3id.org/kdt/id/"


class InvalidIdentifierError(ValueError):
    """El identificador o la URI no siguen la convención."""


class ArtifactKind(Enum):
    """Tipos de artefacto, con el prefijo de su identificador y el segmento de su URI."""

    REQUIREMENT = ("REQ-", "req")
    PART = ("PART-", "part")
    TEST_CASE = ("TC-", "tc")

    def __init__(self, prefix: str, segment: str) -> None:
        self.prefix = prefix
        self.segment = segment


# Tras el prefijo: letras y dígitos, con guiones solo entre ellos (PART-Flight-Ctrl, no PART--).
_SUFFIX = re.compile(r"^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\Z")


def kind_of(artifact_id: str) -> ArtifactKind:
    """Devuelve el tipo de artefacto de un identificador, o lanza ``InvalidIdentifierError``."""
    for kind in ArtifactKind:
        if artifact_id.startswith(kind.prefix) and _SUFFIX.match(
            artifact_id.removeprefix(kind.prefix)
        ):
            return kind
    raise InvalidIdentifierError(
        f"Identificador no válido: {artifact_id!r}. Debe empezar por REQ-, PART- o TC- "
        "seguido de letras y dígitos (p. ej. REQ-001, PART-Battery o TC-07)."
    )


def artifact_uri(artifact_id: str) -> str:
    """Construye la URI estable de un artefacto a partir de su identificador."""
    return f"{ID_BASE}{kind_of(artifact_id).segment}/{artifact_id}"


def id_from_uri(uri: str) -> str:
    """Devuelve el identificador de la URI de un artefacto (la inversa de ``artifact_uri``)."""
    artifact_id = uri.rsplit("/", 1)[-1]
    try:
        valid = artifact_uri(artifact_id) == uri
    except InvalidIdentifierError:
        valid = False
    if not valid:
        raise InvalidIdentifierError(f"URI de artefacto no válida: {uri!r}.")
    return artifact_id


@dataclass(frozen=True)
class SourceLocation:
    """Lugar del fichero fuente del que procede un artefacto o un enlace."""

    file: str
    line: int | None = None

    def __str__(self) -> str:
        return self.file if self.line is None else f"{self.file}:{self.line}"


@dataclass(frozen=True, kw_only=True)
class Artifact:
    """Base de los tres tipos de artefacto: identificador, título y procedencia.

    Los campos se pasan por nombre: ``Requirement(id="REQ-001", title="Autonomía", text=...)``.
    """

    id: str
    title: str
    source: SourceLocation | None = None

    KIND: ClassVar[ArtifactKind]  # lo fija cada subclase

    def __post_init__(self) -> None:
        if kind_of(self.id) is not self.KIND:
            raise InvalidIdentifierError(
                f"{type(self).__name__} necesita un identificador {self.KIND.prefix}…, "
                f"no {self.id!r}."
            )

    @property
    def uri(self) -> str:
        return artifact_uri(self.id)


@dataclass(frozen=True, kw_only=True)
class Requirement(Artifact):
    """Requisito, leído del fichero ReqIF."""

    text: str = ""

    KIND = ArtifactKind.REQUIREMENT


@dataclass(frozen=True, kw_only=True)
class Part(Artifact):
    """Parte del modelo lógico, leída del modelo SysML v2."""

    KIND = ArtifactKind.PART


@dataclass(frozen=True, kw_only=True)
class TestCase(Artifact):
    """Caso de prueba, leído de un escenario Gherkin."""

    __test__ = False  # que pytest no la tome por una clase de pruebas

    KIND = ArtifactKind.TEST_CASE


class LinkKind(Enum):
    """Relaciones de trazabilidad, con el tipo de su origen y de su destino.

    El valor es el nombre local de la propiedad OSLC que la representa en RDF.
    """

    SATISFIED_BY = ("satisfiedBy", ArtifactKind.REQUIREMENT, ArtifactKind.PART)
    VALIDATES_REQUIREMENT = (
        "validatesRequirement",
        ArtifactKind.TEST_CASE,
        ArtifactKind.REQUIREMENT,
    )

    def __init__(self, local_name: str, source: ArtifactKind, target: ArtifactKind) -> None:
        self.local_name = local_name
        self.source_kind = source
        self.target_kind = target


@dataclass(frozen=True)
class Link:
    """Enlace de trazabilidad entre dos artefactos, referenciados por su identificador.

    Va en el sentido de la propiedad OSLC: de un requisito a la parte que lo satisface y de
    una prueba al requisito que valida. Los parsers crean los enlaces explícitos sin saber si
    el destino existe; eso lo comprueba la resolución de enlaces.
    """

    source: str
    kind: LinkKind
    target: str
    _: KW_ONLY
    location: SourceLocation | None = None

    def __post_init__(self) -> None:
        for role, artifact_id, expected in (
            ("origen", self.source, self.kind.source_kind),
            ("destino", self.target, self.kind.target_kind),
        ):
            if kind_of(artifact_id) is not expected:
                raise InvalidIdentifierError(
                    f"El {role} de {self.kind.local_name} debe ser {expected.prefix}…, "
                    f"no {artifact_id!r}."
                )
