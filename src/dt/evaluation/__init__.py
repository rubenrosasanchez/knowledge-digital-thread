"""Scripts de evaluación (A13, RF-43): métricas M1 a M5 de ``docs/06-protocolo-evaluacion.md``.

- ``reference``: lectura de los datos de referencia de ``data/``.
- ``metrics``: cálculo de M3 (consultas), M4 (SHACL) y M5 (sugerencias de IA), sin servicios.
- ``session``: hoja de registro de la sesión de medición y cálculo de M1 y M2.
- ``runner``: ejecuta la herramienta sobre el caso de estudio y reúne las métricas.

Se usan con ``python -m dt.evaluation``.
"""
