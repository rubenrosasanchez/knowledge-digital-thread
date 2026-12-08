"""Línea de comandos de la evaluación: ``python -m dt.evaluation ORDEN``.

Órdenes:

- ``m3``: corrección de las consultas Q1 a Q6 sobre las dos versiones del caso.
- ``m4``: defectos inyectados detectados por SHACL y falsos positivos.
- ``m5``: precisión de las sugerencias de ``data/suggestions.ttl`` con un umbral de confianza.
- ``todo``: M3, M4 y M5.
- ``hoja``: la hoja de registro vacía de la sesión de medición.
- ``sesion HOJA``: M1 y M2 de una hoja rellena.

Código de salida: 0 si la métrica se cumple, 1 si no, y 2 si la orden está mal escrita o la
hoja es inválida.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from dt.evaluation import metrics, report, runner, session

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Métricas de evaluación M1 a M5 (docs/06-protocolo-evaluacion.md).",
)

FuseKiOpcion = Annotated[
    str | None,
    typer.Option(
        "--fuseki",
        metavar="URL",
        help="Usa este Fuseki en lugar de un almacén en memoria (grafos de prueba, se borran).",
    ),
]
JsonOpcion = Annotated[bool, typer.Option("--json", help="Escribe el resultado como JSON.")]
UmbralOpcion = Annotated[
    float,
    typer.Option(
        "--umbral",
        min=0.0,
        max=1.0,
        help="Confianza mínima de las sugerencias que se cuentan en M5.",
    ),
]
SugerenciasOpcion = Annotated[
    Path | None,
    typer.Option(
        "--sugerencias",
        exists=True,
        dir_okay=False,
        help="Fichero de sugerencias (por defecto data/suggestions.ttl).",
    ),
]


def _salida(texto: str, datos: dict, como_json: bool, cumple: bool) -> None:
    typer.echo(json.dumps(datos, ensure_ascii=False, indent=2) if como_json else texto)
    raise typer.Exit(0 if cumple else 1)


def _automaticas(fuseki: str | None) -> runner.Automaticas:
    with runner.almacen(fuseki) as store:
        return runner.medir_consultas_y_shacl(store)


@app.command()
def m3(fuseki: FuseKiOpcion = None, como_json: JsonOpcion = False) -> None:
    """M3: corrección de las consultas Q1 a Q6 sobre las dos versiones del caso."""
    auto = _automaticas(fuseki)
    _salida(report.texto_m3(auto), report.dict_m3(auto), como_json, auto.m3_passed)


@app.command()
def m4(fuseki: FuseKiOpcion = None, como_json: JsonOpcion = False) -> None:
    """M4: defectos inyectados detectados por SHACL y falsos positivos."""
    auto = _automaticas(fuseki)
    _salida(report.texto_m4(auto), report.dict_m4(auto), como_json, auto.shacl.passed)


@app.command()
def m5(
    umbral: UmbralOpcion = metrics.DEFAULT_CONFIDENCE_THRESHOLD,
    sugerencias: SugerenciasOpcion = None,
    como_json: JsonOpcion = False,
) -> None:
    """M5: precisión de las sugerencias de IA con confianza igual o superior al umbral."""
    resultado = runner.medir_sugerencias(sugerencias, umbral)
    _salida(report.texto_m5(resultado), report.dict_m5(resultado), como_json, resultado.passed)


@app.command()
def todo(
    fuseki: FuseKiOpcion = None,
    umbral: UmbralOpcion = metrics.DEFAULT_CONFIDENCE_THRESHOLD,
    sugerencias: SugerenciasOpcion = None,
    como_json: JsonOpcion = False,
) -> None:
    """M3, M4 y M5 de una vez."""
    auto = _automaticas(fuseki)
    m5_resultado = runner.medir_sugerencias(sugerencias, umbral)
    cumple = auto.m3_passed and auto.shacl.passed and m5_resultado.passed
    texto = "\n\n".join(
        (report.texto_m3(auto), report.texto_m4(auto), report.texto_m5(m5_resultado))
    )
    datos = {
        "cumple": cumple,
        "m3": report.dict_m3(auto),
        "m4": report.dict_m4(auto),
        "m5": report.dict_m5(m5_resultado),
    }
    _salida(texto, datos, como_json, cumple)


@app.command()
def hoja(
    salida: Annotated[
        Path | None, typer.Option("--salida", "-o", help="Escribe la hoja en este fichero.")
    ] = None,
) -> None:
    """La hoja de registro vacía de la sesión de medición, con el reparto del protocolo."""
    contenido = session.plantilla_hoja()
    if salida is None:
        typer.echo(contenido, nl=False)
        return
    salida.write_text(contenido, encoding="utf-8", newline="\n")
    typer.echo(f"Hoja de registro escrita en {salida}.")


@app.command()
def sesion(
    ruta: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="Hoja rellena.")],
    como_json: JsonOpcion = False,
) -> None:
    """M1 y M2 de una hoja de registro rellena."""
    try:
        resultado = session.analizar_hoja(ruta)
    except session.HojaError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(2) from None
    _salida(
        report.texto_sesion(resultado),
        report.dict_sesion(resultado),
        como_json,
        resultado.m1_cumple and resultado.m2_cumple,
    )


if __name__ == "__main__":
    app()
