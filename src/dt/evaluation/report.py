"""Presentación de las métricas: texto para leer y estructuras para ``--json``."""

from __future__ import annotations

from dt.evaluation import metrics
from dt.evaluation.runner import Automaticas
from dt.evaluation.session import Sesion


def _n(valor: float | None, decimales: int = 2) -> str:
    """Un número con coma decimal; ``-`` si no hay valor."""
    if valor is None:
        return "-"
    if valor == float("inf"):
        return "inf"
    return f"{valor:.{decimales}f}".replace(".", ",")


def _veredicto(cumple: bool) -> str:
    return "CUMPLE" if cumple else "NO CUMPLE"


# --- M3 ---------------------------------------------------------------------------------------


def texto_m3(auto: Automaticas) -> str:
    lineas = [
        "M3 Corrección de las consultas (precisión y exhaustividad de 0,95 o más; Q6 sin error)"
    ]
    for version in auto.versions:
        lineas.append(f"  {version.version}")
        for q in version.queries:
            etiqueta = f"{q.query} {q.parameter}" if q.parameter else q.query
            fila = (
                f"    {etiqueta:<18} precisión {_n(q.score.precision)}  "
                f"exhaustividad {_n(q.score.recall)}  {'ok' if q.passed else 'FALLA'}"
            )
            lineas.append(fila)
            if q.missing:
                lineas.append(f"      faltan: {', '.join(q.missing)}")
            if q.unexpected:
                lineas.append(f"      sobran: {', '.join(q.unexpected)}")
        errores = ", ".join(
            f"{nombre} {_n(valor, 1)}" for nombre, valor in version.coverage.errors.items()
        )
        estado = "ok" if version.coverage.passed else "FALLA"
        lineas.append(f"    {'Q6':<18} error absoluto: {errores}  {estado}")
    lineas.append(f"  M3: {_veredicto(auto.m3_passed)}")
    return "\n".join(lineas)


def dict_m3(auto: Automaticas) -> dict:
    return {
        "cumple": auto.m3_passed,
        "versiones": {
            version.version: {
                "consultas": [
                    {
                        "consulta": q.query,
                        "parametro": q.parameter,
                        "precision": q.score.precision,
                        "exhaustividad": q.score.recall,
                        "faltan": list(q.missing),
                        "sobran": list(q.unexpected),
                        "cumple": q.passed,
                    }
                    for q in version.queries
                ],
                "q6": {
                    "error_absoluto": version.coverage.errors,
                    "cumple": version.coverage.passed,
                },
            }
            for version in auto.versions
        },
    }


# --- M4 ---------------------------------------------------------------------------------------


def texto_m4(auto: Automaticas) -> str:
    shacl = auto.shacl
    lineas = [
        "M4 Defectos inyectados detectados (100 % y 0 falsos positivos)",
        f"  Detectadas {shacl.detected} de {shacl.expected} ({_n(shacl.detected_percent, 0)} %)",
        f"  Falsos positivos: {len(shacl.false_positives)}",
    ]
    for version, (shape, nodo) in shacl.missing:
        lineas.append(f"    falta ({version}): {shape} {nodo}")
    for version, (shape, nodo) in shacl.false_positives:
        lineas.append(f"    sobra ({version}): {shape} {nodo}")
    lineas.append(f"  M4: {_veredicto(shacl.passed)}")
    return "\n".join(lineas)


def dict_m4(auto: Automaticas) -> dict:
    shacl = auto.shacl
    return {
        "cumple": shacl.passed,
        "esperadas": shacl.expected,
        "detectadas": shacl.detected,
        "porcentaje_detectadas": shacl.detected_percent,
        "faltan": [[version, *item] for version, item in shacl.missing],
        "falsos_positivos": [[version, *item] for version, item in shacl.false_positives],
    }


# --- M5 ---------------------------------------------------------------------------------------


def texto_m5(m5: metrics.SuggestionScore) -> str:
    lineas = [
        f"M5 Precisión de las sugerencias de IA (umbral de confianza {_n(m5.threshold)}, "
        f"precisión mínima {_n(metrics.MIN_SUGGESTION_PRECISION)})",
        f"  Sugerencias: {m5.total}; con confianza de {_n(m5.threshold)} o más: {m5.counted}",
    ]
    if m5.precision is None:
        lineas.append("  Ninguna sugerencia llega al umbral: la métrica no se cumple.")
    else:
        lineas.append(f"  Precisión: {m5.hits} de {m5.counted} = {_n(m5.precision)}")
    lineas.append(f"  Exhaustividad: {m5.hits} de {m5.implicit} implícitos = {_n(m5.recall)}")
    lineas.append(f"  Precisión sin umbral de confianza: {_n(m5.precision_without_threshold)}")
    lineas.append("  Por tipo de relación:")
    for relacion, valor in m5.by_relation.items():
        lineas.append(
            f"    {relacion:<22} contadas {valor.returned}, aciertos {valor.hits} de "
            f"{valor.expected}: precisión {_n(valor.precision)}, exhaustividad {_n(valor.recall)}"
        )
    for origen, relacion, destino in m5.false_positives:
        lineas.append(f"    falso positivo: {origen} {relacion} {destino}")
    for origen, relacion, destino in m5.missing:
        lineas.append(f"    sin encontrar: {origen} {relacion} {destino}")
    lineas.append(f"  M5: {_veredicto(m5.passed)}")
    return "\n".join(lineas)


def dict_m5(m5: metrics.SuggestionScore) -> dict:
    return {
        "cumple": m5.passed,
        "umbral_confianza": m5.threshold,
        "sugerencias": m5.total,
        "contadas": m5.counted,
        "aciertos": m5.hits,
        "implicitos": m5.implicit,
        "precision": m5.precision,
        "exhaustividad": m5.recall,
        "precision_sin_umbral": m5.precision_without_threshold,
        "por_relacion": {
            relacion: {
                "contadas": valor.returned,
                "aciertos": valor.hits,
                "esperadas": valor.expected,
                "precision": valor.precision,
                "exhaustividad": valor.recall,
            }
            for relacion, valor in m5.by_relation.items()
        },
        "falsos_positivos": [list(triple) for triple in m5.false_positives],
        "sin_encontrar": [list(triple) for triple in m5.missing],
    }


# --- M1 y M2 ----------------------------------------------------------------------------------


def texto_sesion(sesion: Sesion) -> str:
    lineas = ["M1 y M2 de la sesión de medición"]
    for condicion in (sesion.herramienta, sesion.manual):
        lineas.append(
            f"  {condicion.nombre:<12} mediana {_n(condicion.mediana_s, 0)} s  "
            f"errores {condicion.errores} de {len(condicion.tiempos)}  "
            f"tope de tiempo: {condicion.topes}"
        )
    lineas.append(
        f"  M1 reducción de la mediana: {_n(100 * sesion.reduccion, 0)} % "
        f"(mínimo 50 %): {_veredicto(sesion.m1_cumple)}"
    )
    lineas.append(
        f"  M2 tasa de error: herramienta {_n(100 * sesion.herramienta.tasa_error, 0)} %, manual "
        f"{_n(100 * sesion.manual.tasa_error, 0)} %: {_veredicto(sesion.m2_cumple)}"
    )
    lineas.append("  Por persona y pregunta:")
    for r in sesion.registros:
        lineas.append(
            f"    {r.persona} {r.pregunta} {r.condicion:<12} {_n(r.tiempo_s, 0):>4} s  "
            f"{'acierto' if r.acierto else 'error'}{'  (tope)' if r.capped else ''}"
        )
    return "\n".join(lineas)


def dict_sesion(sesion: Sesion) -> dict:
    return {
        "m1": {"reduccion": sesion.reduccion, "cumple": sesion.m1_cumple},
        "m2": {"cumple": sesion.m2_cumple},
        "condiciones": {
            c.nombre: {
                "mediana_s": c.mediana_s,
                "errores": c.errores,
                "respuestas": len(c.tiempos),
                "tasa_error": c.tasa_error,
                "topes": c.topes,
            }
            for c in (sesion.herramienta, sesion.manual)
        },
        "registros": [
            {
                "persona": r.persona,
                "pregunta": r.pregunta,
                "condicion": r.condicion,
                "tiempo_s": r.tiempo_s,
                "acierto": r.acierto,
                "tope": r.capped,
            }
            for r in sesion.registros
        ],
    }
