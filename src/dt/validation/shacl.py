"""Validación del grafo con las shapes SHACL de trazabilidad.

La validación no es bloqueante (RF-24): las violaciones son hallazgos que se devuelven en un
informe, no errores que impidan cargar los datos.
"""

from dataclasses import dataclass
from pathlib import Path

from pyshacl import validate
from rdflib import RDF, Graph, Namespace
from rdflib.term import Node

SHAPES = Path(__file__).resolve().parents[3] / "shapes" / "trazabilidad.ttl"

DCTERMS = Namespace("http://purl.org/dc/terms/")
SH = Namespace("http://www.w3.org/ns/shacl#")


@dataclass(frozen=True, order=True)
class Violacion:
    """Hueco de trazabilidad detectado por una shape.

    ``shape`` es el nombre de la shape que no se cumple (p. ej. ``RequirementSatisfiedShape``)
    y ``nodo`` el identificador del artefacto (``dcterms:identifier``) o, si no tiene, su URI.
    """

    shape: str
    nodo: str
    mensaje: str


def validar(grafo: Graph, shapes: Path = SHAPES) -> list[Violacion]:
    """Valida ``grafo`` con las shapes de ``shapes`` y devuelve las violaciones ordenadas.

    No modifica el grafo ni lanza excepción cuando hay violaciones: si la lista está vacía,
    el grafo no tiene huecos de trazabilidad.
    """
    grafo_shapes = Graph().parse(shapes, format="turtle")
    _conforma, informe, _texto = validate(grafo, shacl_graph=grafo_shapes, inference="none")
    violaciones = [
        Violacion(
            shape=_nombre_shape(grafo_shapes, informe.value(resultado, SH.sourceShape)),
            nodo=_nombre_nodo(grafo, informe.value(resultado, SH.focusNode)),
            mensaje=str(informe.value(resultado, SH.resultMessage)),
        )
        for resultado in informe.subjects(RDF.type, SH.ValidationResult)
    ]
    return sorted(violaciones)


def _nombre_shape(grafo_shapes: Graph, shape: Node) -> str:
    # El resultado apunta a la propiedad (nodo en blanco); el nombre es el de su NodeShape.
    padre = grafo_shapes.value(predicate=SH.property, object=shape) or shape
    return str(padre).rsplit("#", 1)[-1]


def _nombre_nodo(grafo: Graph, nodo: Node) -> str:
    return str(grafo.value(nodo, DCTERMS.identifier) or nodo)
