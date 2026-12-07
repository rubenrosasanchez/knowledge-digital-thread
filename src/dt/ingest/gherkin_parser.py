"""Parser de casos de prueba en Gherkin (D4).

Convierte un fichero ``.feature`` en casos de prueba (``TestCase``) y enlaces explícitos
(``Link``) del modelo de dominio. La sintaxis la interpreta ``gherkin-official``, el parser
oficial del proyecto Cucumber, que admite todos los idiomas de Gherkin (``# language: es``).
Este módulo construye los objetos y traduce cualquier error a ``GherkinParseError``, que siempre
lleva el fichero, la línea y el motivo, igual que ``ReqifParseError`` y ``SysmlParseError``.

- Cada escenario o esquema de escenario es un caso de prueba. Su nombre empieza por el
  identificador y sigue con el título: ``Escenario: TC-07 Estabilidad con viento de 40 km/h``.
- Cada etiqueta de requisito (``@REQ-007``) crea ``Link('TC-07', VALIDATES_REQUIREMENT,
  'REQ-007')``. Cuentan las del escenario y las que hereda de su característica y de su regla
  (``Regla``), como en Cucumber. Las demás etiquetas (``@wip``, ``@humo``…) se ignoran.

Los antecedentes (``Antecedentes``) no son casos de prueba. Un esquema de escenario es un solo
caso de prueba, sea cual sea el número de filas de sus ejemplos, y las etiquetas de los bloques
``Ejemplos`` no se tienen en cuenta. Que los requisitos etiquetados existan lo comprueba la
resolución de enlaces (D6), no este parser.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gherkin.errors import CompositeParserException, ParserError, ParserException
from gherkin.parser import Parser
from gherkin.token_scanner import TokenScanner

from dt.model import (
    ArtifactKind,
    InvalidIdentifierError,
    Link,
    LinkKind,
    SourceLocation,
    TestCase,
    kind_of,
)

# Prefijo "(línea:columna): " de los mensajes de gherkin-official; la línea ya va aparte.
_POSITION = re.compile(r"^\(\d+:\d+\): ")
_REQUIREMENT_TAG = "@" + ArtifactKind.REQUIREMENT.prefix

# Un nodo del árbol que devuelve gherkin-official (diccionarios y listas).
Node = dict[str, Any]


class GherkinParseError(ValueError):
    """Un fichero Gherkin no se puede interpretar. Indica el fichero, la línea y el motivo."""

    def __init__(self, file: str, line: int, reason: str) -> None:
        super().__init__(f"{file}:{line}: {reason}")
        self.file = file
        self.line = line
        self.reason = reason


@dataclass(frozen=True)
class GherkinFeature:
    """Lo que declara un fichero ``.feature``: sus casos de prueba y los requisitos que validan."""

    test_cases: tuple[TestCase, ...]
    links: tuple[Link, ...]

    def requirements_of(self, test_case_id: str) -> tuple[str, ...]:
        """Identificadores de los requisitos que valida un caso de prueba, en orden."""
        return tuple(link.target for link in self.links if link.source == test_case_id)


def parse_gherkin_file(path: str | Path) -> GherkinFeature:
    """Lee un fichero ``.feature``; el fichero indicado en la procedencia y los errores es ``path``.

    Como en los otros parsers, quien llama pasa la ruta relativa al repositorio
    (``data/sin-defectos/pruebas/vuelo.feature``) para que el resultado no dependa de la máquina.
    """
    path = Path(path)
    data = path.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        line = data[: error.start].count(b"\n") + 1
        raise GherkinParseError(
            path.as_posix(), line, "El fichero no está codificado en UTF-8."
        ) from error
    return parse_gherkin(text, path.as_posix())


def parse_gherkin(text: str, file: str = "<gherkin>") -> GherkinFeature:
    """Interpreta el texto de un fichero Gherkin o lanza ``GherkinParseError``."""
    try:
        document = Parser().parse(TokenScanner(text))
    except ParserError as error:
        raise _syntax_error(error, file) from error
    feature = document.get("feature")
    if feature is None:  # fichero vacío o solo con comentarios
        return GherkinFeature(test_cases=(), links=())
    return _Builder(file).build(feature)


def _syntax_error(error: ParserError, file: str) -> GherkinParseError:
    """Traduce el primer error de sintaxis de ``gherkin-official``."""
    first = error.errors[0] if isinstance(error, CompositeParserException) else error
    line = first.location["line"] if isinstance(first, ParserException) else 1
    reason = _POSITION.sub("", str(first))
    return GherkinParseError(file, line, f"Error de sintaxis de Gherkin: {reason}")


class _Builder:
    """Construye los casos de prueba y los enlaces de una característica."""

    def __init__(self, file: str) -> None:
        self._file = file
        self._test_cases: list[TestCase] = []
        self._links: list[Link] = []
        self._first_line: dict[str, int] = {}

    def build(self, feature: Node) -> GherkinFeature:
        for scenario, inherited_tags in _scenarios(feature):
            self._add(scenario, inherited_tags)
        return GherkinFeature(test_cases=tuple(self._test_cases), links=tuple(self._links))

    def _add(self, scenario: Node, inherited_tags: list[Node]) -> None:
        line = scenario["location"]["line"]
        test_case = self._test_case(scenario["name"], line)
        if test_case.id in self._first_line:
            raise GherkinParseError(
                self._file,
                line,
                f"El identificador {test_case.id} está repetido: ya aparece en la línea "
                f"{self._first_line[test_case.id]}.",
            )
        self._first_line[test_case.id] = line
        self._test_cases.append(test_case)

        linked: set[str] = set()
        for tag in inherited_tags + scenario["tags"]:
            if tag["name"].startswith(_REQUIREMENT_TAG):
                link = self._link(test_case.id, tag)
                if link.target not in linked:  # la misma etiqueta heredada y propia
                    linked.add(link.target)
                    self._links.append(link)

    def _test_case(self, name: str, line: int) -> TestCase:
        candidate, _, title = name.strip().partition(" ")
        try:
            if kind_of(candidate) is ArtifactKind.TEST_CASE:
                return TestCase(
                    id=candidate,
                    title=title.strip(),
                    source=SourceLocation(self._file, line),
                )
        except InvalidIdentifierError:
            pass
        raise GherkinParseError(
            self._file,
            line,
            f"El nombre del escenario debe empezar por su identificador (TC-…), "
            f"como en 'TC-07 Título': {name!r}.",
        )

    def _link(self, test_case_id: str, tag: Node) -> Link:
        line = tag["location"]["line"]
        try:
            return Link(
                test_case_id,
                LinkKind.VALIDATES_REQUIREMENT,
                tag["name"].removeprefix("@"),
                location=SourceLocation(self._file, line),
            )
        except InvalidIdentifierError as error:
            raise GherkinParseError(
                self._file,
                line,
                f"La etiqueta {tag['name']} no es un identificador de requisito válido "
                "(p. ej. @REQ-001).",
            ) from error


def _scenarios(feature: Node) -> Iterator[tuple[Node, list[Node]]]:
    """Recorre los escenarios de la característica y de sus reglas con las etiquetas heredadas."""
    feature_tags = feature["tags"]
    for child in feature["children"]:
        if "scenario" in child:
            yield child["scenario"], feature_tags
        elif "rule" in child:
            rule = child["rule"]
            for rule_child in rule["children"]:
                if "scenario" in rule_child:
                    yield rule_child["scenario"], feature_tags + rule["tags"]
