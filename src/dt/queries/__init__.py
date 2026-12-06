"""Catálogo de consultas SPARQL de trazabilidad (Q1 a Q6).

Cada consulta vive en un fichero ``.rq`` de este paquete. Los parámetros son variables de la
consulta (``?id``) que se enlazan al ejecutarla, así el mismo texto sirve con rdflib y con Fuseki.
"""

from decimal import Decimal
from importlib.resources import files

from rdflib import Graph, Literal

FICHEROS = {
    "Q1": "q1_cadena_requisito.rq",
    "Q2": "q2_requisitos_de_parte.rq",
    "Q3": "q3_requisitos_sin_prueba.rq",
    "Q4": "q4_pruebas_de_parte.rq",
    "Q5": "q5_impacto.rq",
    "Q6": "q6_cobertura.rq",
}

Valor = str | int | float


def cargar(nombre: str) -> str:
    """Devuelve el texto de la consulta ``nombre`` (de ``Q1`` a ``Q6``)."""
    return files(__package__).joinpath(FICHEROS[nombre]).read_text(encoding="utf-8")


def _simple(valor: Literal) -> Valor:
    python = valor.toPython()
    if isinstance(python, Decimal):
        return float(python)
    return python if isinstance(python, int | float) else str(valor)


def ejecutar(grafo: Graph, nombre: str, **parametros: str) -> list[dict[str, Valor]]:
    """Ejecuta la consulta sobre ``grafo`` y devuelve una lista de filas.

    Los parámetros se enlazan como literales (p. ej. ``id="REQ-001"``). Cada fila es un
    diccionario con las variables que tienen valor; las variables sin valor no aparecen.
    """
    enlaces = {clave: Literal(valor) for clave, valor in parametros.items()}
    resultado = grafo.query(cargar(nombre), initBindings=enlaces)
    return [
        {str(variable): _simple(valor) for variable, valor in fila.asdict().items()}
        for fila in resultado
    ]
