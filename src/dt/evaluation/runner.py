"""Ejecuta la herramienta sobre el caso de estudio y reúne M3, M4 y M5.

Lee los ficheros fuente con la ingesta real (``dt.core``), los carga en un almacén y pregunta con
las mismas funciones que usan la línea de comandos y la interfaz. Por defecto el almacén es de
memoria; con una URL de Fuseki se usan grafos de prueba que se borran al terminar.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from rdflib import Graph

from dt import core
from dt.evaluation import metrics, reference
from dt.evaluation.reference import DATA, VERSIONES, Violacion
from dt.store.client import FusekiClient


@contextmanager
def almacen(fuseki_url: str | None = None) -> Iterator[core.GraphStore]:
    """Almacén en el que se carga cada versión: de memoria o un Fuseki real."""
    if fuseki_url is None:
        yield core.MemoryStore()
        return
    with FusekiClient(fuseki_url) as client:
        yield client


@dataclass(frozen=True)
class Consultas:
    """M3 de una versión: Q1 a Q5 y Q6, y las violaciones SHACL que sale de la misma ingesta."""

    version: str
    queries: tuple[metrics.QueryScore, ...]
    coverage: metrics.CoverageScore
    violations: frozenset[Violacion]

    @property
    def passed(self) -> bool:
        return all(q.passed for q in self.queries) and self.coverage.passed


def medir_version(
    store: core.GraphStore, version: str, data: Path = DATA, graph_uri: str | None = None
) -> Consultas:
    """Ingiere una versión del caso, ejecuta Q1 a Q6 y valida con SHACL, y compara con lo esperado.

    ``graph_uri`` es el grafo del almacén donde se carga; por defecto, uno propio de la medición,
    para no tocar ``main``.
    """
    graph_uri = graph_uri or f"urn:dt:eval:{uuid.uuid4()}:{version}"
    esperadas = reference.consultas_esperadas(version, data)
    core.ingest(store, [data / version], base=data.parent, graph_uri=graph_uri)
    try:
        queries = []

        q1 = esperadas["Q1"]
        cadena = core.trace(store, q1["parametro"], graph_uri)
        queries.append(
            metrics.query_score(
                version,
                "Q1",
                q1["parametro"],
                [*q1["partes"], *q1["pruebas"]],
                [*cadena.parts, *cadena.test_cases],
            )
        )

        q2 = esperadas["Q2"]
        parte = core.trace(store, q2["parametro"], graph_uri)
        queries.append(
            metrics.query_score(
                version, "Q2", q2["parametro"], q2["requisitos"], parte.requirements
            )
        )

        informe = core.validate(store, graph_uri)
        queries.append(
            metrics.query_score(
                version, "Q3", None, esperadas["Q3"]["requisitos_sin_prueba"], informe.untested
            )
        )

        q4 = esperadas["Q4"]
        parte = core.trace(store, q4["parametro"], graph_uri)
        queries.append(
            metrics.query_score(version, "Q4", q4["parametro"], q4["pruebas"], parte.test_cases)
        )

        for q5 in esperadas["Q5"]:
            afectados = core.impact(store, q5["parametro"], graph_uri).affected
            queries.append(
                metrics.query_score(version, "Q5", q5["parametro"], q5["afectados"], afectados)
            )

        cobertura = informe.coverage
        coverage = metrics.coverage_score(
            version,
            esperadas["Q6"],
            {
                "requisitos": cobertura.requirements,
                "satisfechos": cobertura.satisfied,
                "verificados": cobertura.verified,
                "porcentaje_satisfechos": cobertura.satisfied_percent,
                "porcentaje_verificados": cobertura.verified_percent,
            },
        )
        violations = frozenset((v.shape, v.nodo) for v in informe.violations)
        return Consultas(version, tuple(queries), coverage, violations)
    finally:
        borrar = getattr(store, "delete_graph", None)
        if borrar is not None:
            borrar(graph_uri)


@dataclass(frozen=True)
class Automaticas:
    """M3 y M4 de todas las versiones del caso."""

    versions: tuple[Consultas, ...]
    shacl: metrics.ShaclScore

    @property
    def m3_passed(self) -> bool:
        return all(version.passed for version in self.versions)


def medir_consultas_y_shacl(
    store: core.GraphStore, data: Path = DATA, versions: tuple[str, ...] = VERSIONES
) -> Automaticas:
    """M3 (consultas) y M4 (SHACL) sobre las versiones del caso de estudio."""
    results = tuple(medir_version(store, version, data) for version in versions)
    shacl = metrics.shacl_score(
        {version: reference.violaciones_esperadas(version, data) for version in versions},
        {result.version: set(result.violations) for result in results},
    )
    return Automaticas(results, shacl)


def medir_sugerencias(
    ruta: Path | None = None,
    umbral: float = metrics.DEFAULT_CONFIDENCE_THRESHOLD,
    data: Path = DATA,
) -> metrics.SuggestionScore:
    """M5 sobre ``data/suggestions.ttl`` (o ``ruta``), con el umbral de confianza indicado."""
    ruta = ruta or data / "suggestions.ttl"
    graph = Graph().parse(ruta, format="turtle")
    return metrics.suggestion_score(
        metrics.read_suggestions(graph), reference.enlaces_implicitos(data), umbral
    )
