"""Utilidades compartidas por las pruebas de la línea de comandos, unitarias y funcionales."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pytest
from click.testing import Result
from rdflib import Graph
from rdflib.namespace import DCTERMS
from typer.testing import CliRunner

from dt.cli import app
from dt.mapping import OSLC_QM, OSLC_RM
from dt.model import id_from_uri

REPOSITORIO = Path(__file__).resolve().parents[1]
DATA = REPOSITORIO / "data"
VERSIONES = ("sin-defectos", "con-defectos")

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_ID = re.compile(r"\b(?:REQ|PART|TC)-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")
_COBERTURA = re.compile(
    r"(\d+) requisitos?; satisfechos (\d+) \(([\d.]+) %\) y verificados (\d+) \(([\d.]+) %\)"
)


def consultas_esperadas(version: str) -> dict:
    """Respuestas esperadas a Q1-Q6 de una versión del caso de estudio."""
    texto = (DATA / "referencia" / "consultas-esperadas.json").read_text(encoding="utf-8")
    return json.loads(texto)[version]


def huecos_esperados(version: str) -> set[tuple[str, str]]:
    """Violaciones SHACL (shape, nodo) esperadas: las de los defectos en la versión con ellos."""
    if version == "sin-defectos":
        return set()
    ruta = DATA / "referencia" / "violaciones-shacl-esperadas.csv"
    with ruta.open(encoding="utf-8", newline="") as fichero:
        return {(fila["shape"], fila["nodo"]) for fila in csv.DictReader(fichero)}


def enlaces_esperados(version: str) -> set[tuple[str, str, str]]:
    """Enlaces explícitos de una versión según ``ground-truth.csv``."""
    columna = "explicito_sin_defectos" if version == "sin-defectos" else "explicito_con_defectos"
    with (DATA / "ground-truth.csv").open(encoding="utf-8", newline="") as fichero:
        return {
            (fila["origen"], fila["relacion"], fila["destino"])
            for fila in csv.DictReader(fichero)
            if fila[columna] == "si"
        }


def artefactos_esperados() -> set[str]:
    """Los 28 artefactos del caso de estudio, que son los mismos en las dos versiones."""
    return {
        artefacto
        for origen, _relacion, destino in enlaces_esperados("sin-defectos")
        for artefacto in (origen, destino)
    }


def contenido(grafo: Graph) -> tuple[set[str], set[tuple[str, str, str]]]:
    """Identificadores de los artefactos de un grafo y sus enlaces (origen, relación, destino)."""
    artefactos = {str(identificador) for identificador in grafo.objects(None, DCTERMS.identifier)}
    enlaces = {
        (id_from_uri(str(origen)), propiedad.fragment, id_from_uri(str(destino)))
        for propiedad in (OSLC_RM.satisfiedBy, OSLC_QM.validatesRequirement)
        for origen, destino in grafo.subject_objects(propiedad)
    }
    return artefactos, enlaces


class Cli:
    """Ejecuta ``dt`` en el propio proceso y lee lo que escribe."""

    repositorio = REPOSITORIO
    artefactos_esperados = staticmethod(artefactos_esperados)
    enlaces_esperados = staticmethod(enlaces_esperados)
    huecos_esperados = staticmethod(huecos_esperados)
    contenido = staticmethod(contenido)

    def __init__(self) -> None:
        self._runner = CliRunner()

    def __call__(self, *argumentos: object) -> Result:
        return self._runner.invoke(app, [str(argumento) for argumento in argumentos])

    def ayuda(self, *argumentos: object) -> str:
        """Salida de una orden que muestra la ayuda, sin los códigos de estilo de la terminal.

        Typer dibuja la ayuda con Rich, que en GitHub Actions (``GITHUB_ACTIONS``) o con
        ``FORCE_COLOR`` escribe secuencias ANSI aunque la salida no sea una terminal.
        """
        return _ANSI.sub("", self(*argumentos).output)

    def ok(self, *argumentos: object) -> str:
        """Ejecuta la orden, comprueba que termina con 0 y devuelve su salida estándar."""
        resultado = self(*argumentos)
        assert resultado.exit_code == 0, resultado.output
        return resultado.stdout

    @staticmethod
    def ids(salida: str, inicio: str) -> list[str]:
        """Identificadores de la línea que empieza por ``inicio``, tras los dos puntos."""
        linea = next(linea for linea in salida.splitlines() if linea.lstrip().startswith(inicio))
        return _ID.findall(linea.split(":", 1)[1])

    @classmethod
    def afectados(cls, salida: str) -> list[str]:
        """Artefactos afectados que lista ``dt impact``."""
        return sorted(
            artefacto
            for inicio in ("Requisitos:", "Partes:", "Casos de prueba:")
            for artefacto in cls.ids(salida, inicio)
        )

    @staticmethod
    def cobertura(salida: str) -> dict[str, float]:
        """La línea de cobertura (Q6) de ``dt validate``."""
        valores = _COBERTURA.search(salida)
        assert valores is not None, salida
        requisitos, satisfechos, p_satisfechos, verificados, p_verificados = valores.groups()
        return {
            "requisitos": int(requisitos),
            "satisfechos": int(satisfechos),
            "verificados": int(verificados),
            "porcentaje_satisfechos": float(p_satisfechos),
            "porcentaje_verificados": float(p_verificados),
        }

    @staticmethod
    def huecos(salida: str) -> set[tuple[str, str]]:
        """Huecos (shape, nodo) que lista ``dt validate``."""
        lineas = salida.split("Huecos de trazabilidad (SHACL):", 1)[1].splitlines()[1:]
        return {tuple(linea.split()[:2]) for linea in lineas if linea.startswith("  ")}

    def comprobar_consultas(self, version: str, *opciones: object) -> None:
        """Comprueba que trace, impact y validate dan las respuestas esperadas a Q1-Q6.

        La versión ya debe estar cargada en el grafo al que apuntan ``opciones``.
        """
        esperadas = consultas_esperadas(version)

        q1 = self.ok("trace", esperadas["Q1"]["parametro"], *opciones)
        assert self.ids(q1, "Partes que lo satisfacen (Q1)") == esperadas["Q1"]["partes"]
        assert self.ids(q1, "Pruebas que lo validan (Q1)") == esperadas["Q1"]["pruebas"]

        q2 = self.ok("trace", esperadas["Q2"]["parametro"], *opciones)
        assert self.ids(q2, "Requisitos que satisface (Q2)") == esperadas["Q2"]["requisitos"]

        q4 = self.ok("trace", esperadas["Q4"]["parametro"], *opciones)
        assert self.ids(q4, "Pruebas que la verifican") == esperadas["Q4"]["pruebas"]

        for q5 in esperadas["Q5"]:
            assert self.afectados(self.ok("impact", q5["parametro"], *opciones)) == q5["afectados"]

        informe = self.ok("validate", *opciones)
        sin_prueba = esperadas["Q3"]["requisitos_sin_prueba"]
        assert self.ids(informe, "Requisitos sin prueba (Q3)") == sin_prueba
        assert self.cobertura(informe) == esperadas["Q6"]
        assert self.huecos(informe) == huecos_esperados(version)


@pytest.fixture
def dt() -> Cli:
    return Cli()
