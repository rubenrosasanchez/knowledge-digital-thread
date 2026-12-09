"""Lectura de los datos de referencia del caso de estudio (``data/``, RF-42)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
"""Raíz del repositorio."""
DATA = RAIZ / "data"
VERSIONES = ("con-defectos", "sin-defectos")

Triple = tuple[str, str, str]
"""Un enlace como (origen, relación, destino): ``("REQ-004", "satisfiedBy", "PART-Radio")``."""
Violacion = tuple[str, str]
"""Una violación SHACL como (shape, nodo)."""


def consultas_esperadas(version: str, data: Path = DATA) -> dict:
    """Respuestas esperadas a Q1 a Q6 de una versión (``consultas-esperadas.json``)."""
    texto = (data / "referencia" / "consultas-esperadas.json").read_text(encoding="utf-8")
    return json.loads(texto)[version]


def violaciones_esperadas(version: str, data: Path = DATA) -> set[Violacion]:
    """Violaciones SHACL esperadas: las 8 de la versión con defectos y ninguna en la otra."""
    if version == "sin-defectos":
        return set()
    ruta = data / "referencia" / "violaciones-shacl-esperadas.csv"
    with ruta.open(encoding="utf-8", newline="") as fichero:
        return {(fila["shape"], fila["nodo"]) for fila in csv.DictReader(fichero)}


def enlaces_implicitos(data: Path = DATA) -> set[Triple]:
    """Los enlaces correctos que la versión con defectos no declara (``ground-truth.csv``)."""
    with (data / "ground-truth.csv").open(encoding="utf-8", newline="") as fichero:
        return {
            (fila["origen"], fila["relacion"], fila["destino"])
            for fila in csv.DictReader(fichero)
            if fila["implicito_con_defectos"] == "si"
        }
