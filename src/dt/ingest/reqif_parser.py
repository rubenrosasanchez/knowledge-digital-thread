"""Parser de ficheros ReqIF 1.2.

Convierte un fichero ``.reqif`` en requisitos (``Requirement``) del modelo de dominio. Cada
``SPEC-OBJECT`` es un requisito y sus campos salen de tres atributos de texto
(``ATTRIBUTE-VALUE-STRING``), que se reconocen por el nombre (``LONG-NAME``) de su definición,
como propone la guía de implementación de ReqIF:

- ``ReqIF.ForeignID``: el identificador (``REQ-001``), que debe seguir la convención de
  ``dt.model``. No se usa el ``IDENTIFIER`` del ``SPEC-OBJECT``: en las exportaciones de las
  herramientas suele ser un UUID que no significa nada para quien lee el requisito.
- ``ReqIF.Name``: el título. Es obligatorio.
- ``ReqIF.Text``: la descripción. Si falta, queda vacía.

La lectura tiene tres pasos, y cualquier error se traduce a ``ReqifParseError``, que siempre
lleva el fichero, la línea y el motivo:

1. El texto debe ser XML bien formado y su raíz, ``REQ-IF`` en el espacio de nombres de ReqIF.
2. El documento debe cumplir el esquema oficial de ReqIF 1.2, el XSD que trae la librería
   ``reqif``. Así la librería nunca recibe un documento que no sepa leer, y el error de esquema
   señala la línea del elemento que lo incumple.
3. La librería ``reqif`` interpreta el documento y este módulo construye los requisitos: cada
   ``SPEC-OBJECT`` debe tener identificador y título, y los identificadores no se repiten.

Quedan fuera los ``.reqifz``, los valores que no son de texto (XHTML, enumeraciones…) en los tres
atributos anteriores y las ``SPEC-RELATION``, que no tienen tipo de enlace en el modelo.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import reqif
import xmlschema
from lxml import etree
from reqif.models.reqif_spec_object import ReqIFSpecObject, SpecObjectAttribute
from reqif.models.reqif_spec_object_type import ReqIFSpecObjectType
from reqif.models.reqif_types import SpecObjectAttributeType
from reqif.parser import ReqIFParser
from reqif.reqif_bundle import ReqIFBundle

from dt.model import InvalidIdentifierError, Requirement, SourceLocation

# Espacio de nombres del esquema de ReqIF; es el mismo en las versiones 1.0.1, 1.1 y 1.2.
REQIF_NAMESPACE = "http://www.omg.org/spec/ReqIF/20110401/reqif.xsd"

FOREIGN_ID = "ReqIF.ForeignID"
NAME = "ReqIF.Name"
TEXT = "ReqIF.Text"

_SCHEMA = Path(reqif.__file__).parent / "reqif_schema" / "reqif.xsd"

# Sin DTD, sin entidades y sin red: el fichero puede venir de cualquier herramienta.
_XML_PARSER = etree.XMLParser(load_dtd=False, no_network=True, resolve_entities=False)

# Lo que sobra en los mensajes: la posición que añade lxml (ya va en la línea del error) y el
# espacio de nombres de los elementos que nombra el validador del esquema.
_LXML_POSITION = re.compile(r", line \d+, column \d+$")
_QUALIFIER = re.compile(r"\{[^}]*\}|\bREQIF:")


class ReqifParseError(ValueError):
    """Un fichero ReqIF no se puede interpretar. Indica el fichero, la línea y el motivo."""

    def __init__(self, file: str, line: int, reason: str) -> None:
        super().__init__(f"{file}:{line}: {reason}")
        self.file = file
        self.line = line
        self.reason = reason


def parse_reqif_file(path: str | Path) -> tuple[Requirement, ...]:
    """Lee un fichero ``.reqif``.

    El fichero de la procedencia de cada requisito y de los errores es ``path`` en formato POSIX
    (con ``/``), tal como se indica: quien llama pasa la ruta relativa al repositorio
    (``data/sin-defectos/requisitos.reqif``) para que el resultado no dependa de la máquina.
    """
    path = Path(path)
    data = path.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        line = data[: error.start].count(b"\n") + 1
        raise ReqifParseError(
            path.as_posix(), line, "El fichero no está codificado en UTF-8."
        ) from error
    return parse_reqif(text, path.as_posix())


def parse_reqif(text: str, file: str = "<reqif>") -> tuple[Requirement, ...]:
    """Interpreta el texto de un documento ReqIF 1.2 o lanza ``ReqifParseError``."""
    tree = _parse_xml(text, file)
    _validate_schema(tree, file)
    return _Builder(file).build(ReqIFParser.parse_from_string(text))


def _parse_xml(text: str, file: str) -> etree._ElementTree:
    try:
        root = etree.fromstring(text.encode("utf-8"), _XML_PARSER)
    except etree.XMLSyntaxError as error:
        reason = _LXML_POSITION.sub("", error.msg)
        raise ReqifParseError(file, error.lineno, f"No es XML bien formado: {reason}.") from error
    if root.tag != f"{{{REQIF_NAMESPACE}}}REQ-IF":
        raise ReqifParseError(
            file,
            root.sourceline,
            f"La raíz debe ser <REQ-IF> en el espacio de nombres de ReqIF ({REQIF_NAMESPACE}), "
            f"no {root.tag}.",
        )
    return etree.ElementTree(root)


@cache
def _schema() -> xmlschema.XMLSchema:
    # allow="local": el esquema y sus módulos XHTML están en la librería; nada se descarga.
    return xmlschema.XMLSchema(str(_SCHEMA), allow="local")


def _validate_schema(tree: etree._ElementTree, file: str) -> None:
    error = next(_schema().iter_errors(tree), None)
    if error is None:
        return
    root = tree.getroot()
    element = error.elem if error.elem is not None else root
    reason = _QUALIFIER.sub("", error.reason or error.message)
    raise ReqifParseError(
        file,
        error.sourceline or root.sourceline,
        f"No cumple el esquema de ReqIF 1.2 en <{etree.QName(element).localname}>: {reason}",
    )


class _Builder:
    """Construye los requisitos de un documento ReqIF ya validado contra el esquema."""

    def __init__(self, file: str) -> None:
        self._file = file
        self._line_by_id: dict[str, int] = {}

    def build(self, bundle: ReqIFBundle) -> tuple[Requirement, ...]:
        # El esquema exige CORE-CONTENT y REQ-IF-CONTENT; lo que hay dentro es opcional.
        content = bundle.core_content.req_if_content
        # Nombre (LONG-NAME) de cada definición de atributo, por su identificador.
        names = {
            definition.identifier: definition.long_name
            for spec_type in content.spec_types or ()
            if isinstance(spec_type, ReqIFSpecObjectType)
            for definition in spec_type.attribute_definitions or ()
        }
        return tuple(self._requirement(obj, names) for obj in content.spec_objects or ())

    def _requirement(self, spec_object: ReqIFSpecObject, names: dict[str, str]) -> Requirement:
        line = spec_object.xml_node.sourceline
        values = {names.get(value.definition_ref): value for value in spec_object.attributes}

        artifact_id = self._value(spec_object, values.get(FOREIGN_ID), FOREIGN_ID, line)
        title = self._value(spec_object, values.get(NAME), NAME, line)
        text = "" if TEXT not in values else self._value(spec_object, values[TEXT], TEXT, line)
        if not title.strip():
            raise self._fail(line, f"El requisito {artifact_id} tiene el título ({NAME}) vacío.")
        try:
            requirement = Requirement(
                id=artifact_id,
                title=title,
                text=text,
                source=SourceLocation(self._file, line),
            )
        except InvalidIdentifierError as error:
            raise self._fail(line, f"{FOREIGN_ID} no sigue la convención: {error}") from error
        if artifact_id in self._line_by_id:
            first = self._line_by_id[artifact_id]
            raise self._fail(
                line, f"El identificador {artifact_id} ya está declarado en la línea {first}."
            )
        self._line_by_id[artifact_id] = line
        return requirement

    def _value(
        self,
        spec_object: ReqIFSpecObject,
        attribute: SpecObjectAttribute | None,
        name: str,
        line: int,
    ) -> str:
        if attribute is None:
            raise self._fail(
                line, f"El SPEC-OBJECT {spec_object.identifier} no tiene valor para {name}."
            )
        if attribute.attribute_type is not SpecObjectAttributeType.STRING:
            raise self._fail(
                attribute.xml_node.sourceline,
                f"{name} debe ser un valor de texto (ATTRIBUTE-VALUE-STRING), "
                f"no {etree.QName(attribute.xml_node).localname}.",
            )
        return attribute.value

    def _fail(self, line: int, reason: str) -> ReqifParseError:
        return ReqifParseError(self._file, line, reason)
