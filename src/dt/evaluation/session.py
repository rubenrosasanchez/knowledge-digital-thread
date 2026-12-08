"""Hoja de registro de la sesión de medición y cálculo de M1 y M2 (``docs/06``).

La hoja tiene una fila por pregunta respondida, con las columnas ``persona``, ``pregunta``,
``condicion``, ``tiempo_s``, ``acierto``, ``respuesta`` y ``observaciones``. ``plantilla_hoja``
da la hoja vacía con el reparto del protocolo y ``analizar_hoja`` calcula M1 y M2 de la rellena.
"""

from __future__ import annotations

import csv
import io
import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

COLUMNAS = ("persona", "pregunta", "condicion", "tiempo_s", "acierto", "respuesta", "observaciones")
CONDICIONES = ("herramienta", "manual")
TOPE_S = 600.0
"""Tiempo máximo por pregunta, en segundos. Superarlo cuenta como error con este tiempo."""
MIN_TIME_REDUCTION = 0.5
"""M1: reducción mínima de la mediana de tiempos con la herramienta frente a la manual."""

REPARTO = (
    ("P1", "PG1", "herramienta"),
    ("P1", "PG2", "herramienta"),
    ("P1", "PG3", "manual"),
    ("P1", "PG4", "manual"),
    ("P2", "PG1", "manual"),
    ("P2", "PG2", "manual"),
    ("P2", "PG3", "herramienta"),
    ("P2", "PG4", "herramienta"),
)
"""Persona, pregunta y condición de cada fila. P1 responde la mitad A con la herramienta y la B a
mano; P2, la A a mano y la B con la herramienta."""


class HojaError(ValueError):
    """La hoja de registro está incompleta o tiene un valor que no se puede interpretar."""


def plantilla_hoja() -> str:
    """La hoja de registro vacía: las filas del reparto, con las columnas de medida sin rellenar."""
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(COLUMNAS)
    for persona, pregunta, condicion in REPARTO:
        escritor.writerow([persona, pregunta, condicion, "", "", "", ""])
    return salida.getvalue()


@dataclass(frozen=True)
class Registro:
    """Una pregunta respondida. El tiempo ya está limitado a ``TOPE_S``."""

    persona: str
    pregunta: str
    condicion: str
    tiempo_s: float
    acierto: bool
    capped: bool
    respuesta: str
    observaciones: str


def _numero(valor: str, fila: int) -> float:
    try:
        return float(valor.strip().replace(",", "."))
    except ValueError:
        raise HojaError(
            f"Fila {fila}: tiempo_s debe ser un número de segundos, no {valor!r}."
        ) from None


def leer_hoja(texto: str) -> list[Registro]:
    """Lee una hoja rellena. Lanza ``HojaError`` si falta algo o no coincide con el reparto."""
    lector = csv.DictReader(io.StringIO(texto))
    if tuple(lector.fieldnames or ()) != COLUMNAS:
        raise HojaError(f"La cabecera debe ser: {','.join(COLUMNAS)}.")

    registros: dict[tuple[str, str], Registro] = {}
    reparto = {(persona, pregunta): condicion for persona, pregunta, condicion in REPARTO}
    for numero, fila in enumerate(lector, start=2):
        clave = (fila["persona"].strip(), fila["pregunta"].strip())
        if clave not in reparto:
            raise HojaError(f"Fila {numero}: {clave[0]} {clave[1]} no está en el reparto.")
        if clave in registros:
            raise HojaError(f"Fila {numero}: {clave[0]} {clave[1]} está repetida.")
        condicion = fila["condicion"].strip()
        if condicion != reparto[clave]:
            raise HojaError(
                f"Fila {numero}: {clave[0]} {clave[1]} se responde con la condición "
                f"{reparto[clave]!r}, no {condicion!r}."
            )
        if not fila["tiempo_s"].strip():
            raise HojaError(f"Fila {numero}: falta tiempo_s de {clave[0]} {clave[1]}.")
        tiempo = _numero(fila["tiempo_s"], numero)
        acierto = fila["acierto"].strip().lower()
        if acierto not in ("si", "no"):
            raise HojaError(f"Fila {numero}: acierto debe ser 'si' o 'no', no {acierto!r}.")
        capped = tiempo >= TOPE_S
        registros[clave] = Registro(
            persona=clave[0],
            pregunta=clave[1],
            condicion=condicion,
            tiempo_s=min(tiempo, TOPE_S),
            # Superar el tope cuenta como error, conteste lo que conteste.
            acierto=acierto == "si" and not capped,
            capped=capped,
            respuesta=fila["respuesta"].strip(),
            observaciones=fila["observaciones"].strip(),
        )

    faltan = [clave for clave in reparto if clave not in registros]
    if faltan:
        listado = ", ".join(f"{persona} {pregunta}" for persona, pregunta in faltan)
        raise HojaError(f"Faltan filas: {listado}.")
    return [registros[(persona, pregunta)] for persona, pregunta, _ in REPARTO]


@dataclass(frozen=True)
class Condicion:
    """Resultados de una condición: sus tiempos, errores y respuestas que llegaron al tope."""

    nombre: str
    tiempos: tuple[float, ...]
    errores: int
    topes: int

    @property
    def mediana_s(self) -> float:
        return statistics.median(self.tiempos)

    @property
    def tasa_error(self) -> float:
        return self.errores / len(self.tiempos)


@dataclass(frozen=True)
class Sesion:
    """M1 y M2 de la sesión, con los registros de los que salen."""

    herramienta: Condicion
    manual: Condicion
    registros: tuple[Registro, ...]

    @property
    def reduccion(self) -> float:
        """M1: (mediana manual - mediana con herramienta) / mediana manual."""
        return (self.manual.mediana_s - self.herramienta.mediana_s) / self.manual.mediana_s

    @property
    def m1_cumple(self) -> bool:
        return self.reduccion >= MIN_TIME_REDUCTION

    @property
    def m2_cumple(self) -> bool:
        """M2: la tasa de error con la herramienta es igual o menor que a mano."""
        return self.herramienta.tasa_error <= self.manual.tasa_error


def analizar(registros: Iterable[Registro]) -> Sesion:
    """Calcula M1 y M2 con las respuestas de cada condición."""
    registros = tuple(registros)
    condiciones = {}
    for nombre in CONDICIONES:
        filas = [r for r in registros if r.condicion == nombre]
        condiciones[nombre] = Condicion(
            nombre=nombre,
            tiempos=tuple(r.tiempo_s for r in filas),
            errores=sum(1 for r in filas if not r.acierto),
            topes=sum(1 for r in filas if r.capped),
        )
    return Sesion(condiciones["herramienta"], condiciones["manual"], registros)


def analizar_hoja(ruta: Path) -> Sesion:
    """Lee la hoja rellena de ``ruta`` y calcula M1 y M2."""
    return analizar(leer_hoja(ruta.read_text(encoding="utf-8")))
