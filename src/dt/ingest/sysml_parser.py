"""Parser del subconjunto de SysML v2 textual (ADR-003).

Convierte un fichero ``.sysml`` en partes (``Part``), referencias a requisitos y a pruebas, y
enlaces explícitos (``Link``) del modelo de dominio. La sintaxis la define ``grammar.lark``; este
módulo valida el significado (nombres declarados, identificadores con el prefijo correcto) y
traduce cualquier error a ``SysmlParseError``, que siempre lleva el fichero, la línea y el motivo.

Cada construcción del subconjunto es una forma válida de SysML v2. Los enlaces salen de dos:

- ``satisfy r by p`` crea ``Link(r, SATISFIED_BY, p)``.
- ``verification <'TC-xx'> t { objective { verify r; } }`` crea
  ``Link('TC-xx', VALIDATES_REQUIREMENT, r)`` por cada ``verify``: va de la prueba al requisito,
  igual que ``oslc_qm:validatesRequirement``.

Las referencias de ``satisfy`` y ``verify`` son nombres declarados en el fichero (``battery``). Un
requisito o un caso de verificación se declara con su nombre corto, aunque su contenido viva en
otro fichero: el texto del requisito, en ReqIF, y el escenario de la prueba, en Gherkin. Que existan
de verdad en esos ficheros lo comprueba la resolución de enlaces, no este parser.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from lark import Lark, Token, Tree
from lark.exceptions import UnexpectedCharacters, UnexpectedEOF, UnexpectedInput, UnexpectedToken

from dt.model import (
    ArtifactKind,
    InvalidIdentifierError,
    Link,
    LinkKind,
    Part,
    SourceLocation,
    kind_of,
)

_GRAMMAR = Path(__file__).with_name("grammar.lark")

_PARSER = Lark(
    _GRAMMAR.read_text(encoding="utf-8"),
    parser="lalr",
    propagate_positions=True,
    maybe_placeholders=False,
)

# Cómo se nombra cada terminal de la gramática en los mensajes de error.
_LEGIBLE = {
    "PACKAGE": "`package`",
    "PART": "`part`",
    "DEF": "`def`",
    "REQUIREMENT": "`requirement`",
    "SATISFY": "`satisfy`",
    "VERIFICATION": "`verification`",
    "OBJECTIVE": "`objective`",
    "VERIFY": "`verify`",
    "BY": "`by`",
    "SEMICOLON": "`;`",
    "LBRACE": "`{`",
    "RBRACE": "`}`",
    "NAME": "un nombre",
    "SHORT_NAME": "un nombre corto (<'ID'>)",
    "$END": "el final del fichero",
}

# Tipo de artefacto que declara cada construcción.
_KIND_OF_NODE = {
    "part": ArtifactKind.PART,
    "part_def": ArtifactKind.PART,
    "requirement": ArtifactKind.REQUIREMENT,
    "verification": ArtifactKind.TEST_CASE,
}
_ARTICLE = {
    ArtifactKind.REQUIREMENT: "un requisito",
    ArtifactKind.PART: "una parte",
    ArtifactKind.TEST_CASE: "un caso de verificación",
}


class SysmlParseError(ValueError):
    """Un fichero SysML v2 no se puede interpretar. Indica el fichero, la línea y el motivo."""

    def __init__(self, file: str, line: int, reason: str) -> None:
        super().__init__(f"{file}:{line}: {reason}")
        self.file = file
        self.line = line
        self.reason = reason


@dataclass(frozen=True)
class SysmlModel:
    """Lo que declara un fichero SysML v2: partes, requisitos y pruebas referenciados y enlaces.

    Los identificadores de requisito y de caso de verificación son referencias: el requisito y
    la prueba completos salen de ReqIF y de Gherkin.
    """

    parts: tuple[Part, ...]
    requirement_ids: tuple[str, ...]
    test_case_ids: tuple[str, ...]
    links: tuple[Link, ...]


def parse_sysml_file(path: str | Path) -> SysmlModel:
    """Lee un fichero ``.sysml``; el fichero indicado en los errores es ``path``."""
    path = Path(path)
    return parse_sysml(path.read_text(encoding="utf-8"), path.as_posix())


def parse_sysml(text: str, file: str = "<sysml>") -> SysmlModel:
    """Interpreta el texto de un modelo SysML v2 o lanza ``SysmlParseError``."""
    try:
        tree = _PARSER.parse(text)
    except UnexpectedInput as error:
        raise SysmlParseError(file, _error_line(error, text), _syntax_reason(error)) from error
    return _Builder(file).build(tree)


def _error_line(error: UnexpectedInput, text: str) -> int:
    if isinstance(error, UnexpectedEOF):
        return text.count("\n") + 1  # el final del fichero no tiene posición propia
    return error.line


def _syntax_reason(error: UnexpectedInput) -> str:
    if isinstance(error, UnexpectedToken):
        found = _LEGIBLE["$END"] if error.token.type == "$END" else f"`{error.token}`"
        return f"Se encontró {found} y se esperaba {_describe(error.expected)}."
    if isinstance(error, UnexpectedCharacters):
        return f"Carácter inesperado {error.char!r}; se esperaba {_describe(error.allowed)}."
    return (
        "El fichero termina antes de tiempo: falta cerrar un bloque `{ }` o una sentencia con `;`."
    )


def _describe(terminals: set[str] | None) -> str:
    names = sorted(_LEGIBLE.get(name, name) for name in terminals or ())
    return " o ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + " o " + names[-1]


class _Builder:
    """Recorre el árbol sintáctico y construye el modelo, comprobando su significado."""

    def __init__(self, file: str) -> None:
        self._file = file
        self._ids_by_name: dict[str, str | None] = {}
        self._line_by_name: dict[str, int] = {}
        self._line_by_id: dict[str, int] = {}
        self._parts: list[Part] = []
        self._ids: dict[ArtifactKind, list[str]] = {
            ArtifactKind.REQUIREMENT: [],
            ArtifactKind.TEST_CASE: [],
        }
        # Cada relación con el identificador de la prueba que la contiene (solo los `verify`).
        self._relations: list[tuple[Tree, str | None]] = []

    def build(self, tree: Tree) -> SysmlModel:
        self._collect(tree)
        links = tuple(self._link(node, test_id) for node, test_id in self._relations)
        return SysmlModel(
            tuple(self._parts),
            tuple(self._ids[ArtifactKind.REQUIREMENT]),
            tuple(self._ids[ArtifactKind.TEST_CASE]),
            links,
        )

    def _fail(self, node: Tree | Token, reason: str) -> SysmlParseError:
        line = node.meta.line if isinstance(node, Tree) else node.line
        return SysmlParseError(self._file, line, reason)

    # Primera pasada: declaraciones. Se separa de las relaciones para permitir referencias
    # a elementos declarados más abajo en el fichero.
    def _collect(self, node: Tree) -> None:
        for child in node.children:
            if not isinstance(child, Tree):
                continue  # el nombre del paquete
            if child.data == "package":
                self._collect(child)
            elif child.data == "satisfy":
                self._relations.append((child, None))
            else:
                artifact_id = self._declare(child)
                if child.data == "verification":
                    self._relations.extend((verify, artifact_id) for verify in _verifies(child))

    def _declare(self, node: Tree) -> str | None:
        tokens = [child for child in node.children if isinstance(child, Token)]
        short = next((t for t in tokens if t.type == "SHORT_NAME"), None)
        name = next(t for t in tokens if t.type == "NAME")
        artifact_id = None if short is None else _unquote(short)
        if artifact_id is None and node.data != "part_def":
            raise self._fail(
                node, f"«{name}» necesita un nombre corto (<'ID'>) para poder trazarse."
            )
        if name.value in self._ids_by_name:
            first = self._line_by_name[name.value]
            raise self._fail(name, f"El nombre «{name}» ya está declarado en la línea {first}.")
        self._ids_by_name[name.value] = artifact_id
        self._line_by_name[name.value] = name.line
        if artifact_id is not None:
            self._register_id(node, name, artifact_id)
        return artifact_id

    def _register_id(self, node: Tree, name: Token, artifact_id: str) -> None:
        expected = _KIND_OF_NODE[node.data]
        try:
            kind = kind_of(artifact_id)
        except InvalidIdentifierError as error:
            raise self._fail(node, str(error)) from error
        if kind is not expected:
            raise self._fail(
                node,
                f"«{name}» es {_ARTICLE[expected]} y su identificador debe "
                f"empezar por {expected.prefix}, no {artifact_id!r}.",
            )
        if artifact_id in self._line_by_id:
            first = self._line_by_id[artifact_id]
            raise self._fail(
                node, f"El identificador {artifact_id} ya está declarado en la línea {first}."
            )
        self._line_by_id[artifact_id] = node.meta.line
        if expected is ArtifactKind.PART:
            source = SourceLocation(self._file, name.line)
            self._parts.append(Part(id=artifact_id, title=name.value, source=source))
        else:
            self._ids[expected].append(artifact_id)

    # Segunda pasada: relaciones.
    def _link(self, node: Tree, test_id: str | None) -> Link:
        if node.data == "satisfy":
            kind = LinkKind.SATISFIED_BY
            source, target = (self._resolve(ref) for ref in node.children)
        else:  # `verify r;` dentro de la prueba `test_id`: va de la prueba al requisito
            kind = LinkKind.VALIDATES_REQUIREMENT
            source, target = test_id, self._resolve(node.children[0])
        try:
            return Link(source, kind, target, location=SourceLocation(self._file, node.meta.line))
        except InvalidIdentifierError as error:
            raise self._fail(node, str(error)) from error

    def _resolve(self, reference: Token) -> str:
        if reference.value not in self._ids_by_name:
            raise self._fail(reference, f"El nombre «{reference}» no está declarado en el fichero.")
        artifact_id = self._ids_by_name[reference.value]
        if artifact_id is None:
            raise self._fail(
                reference, f"«{reference}» no tiene nombre corto, así que no se puede trazar."
            )
        return artifact_id


def _verifies(verification: Tree) -> list[Tree]:
    """Las sentencias ``verify`` del objetivo de un caso de verificación."""
    objectives = [child for child in verification.children if isinstance(child, Tree)]
    return [verify for objective in objectives for verify in objective.children]


def _unquote(short_name: Token) -> str:
    """Devuelve el identificador de un nombre corto: ``<'PART-Battery'>`` → ``PART-Battery``."""
    return short_name.value[2:-2]
