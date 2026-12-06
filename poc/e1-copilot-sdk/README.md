# PoC E1: Evaluación de GitHub Copilot SDK (Issue #30)

## Objetivo
Evaluar el funcionamiento de `github-copilot-sdk` (`v1.0.35`) con las credenciales disponibles del equipo para sugerir enlaces de trazabilidad en RDF/Turtle (Flujo E) y validar el mecanismo de respaldo (*fallback*) hacia sugerencias precalculadas (`data/suggestions.ttl`).

## Ejecución
```bash
python3 -m venv /tmp/venv-copilot
/tmp/venv-copilot/bin/pip install github-copilot-sdk
GITHUB_TOKEN="<token>" /tmp/venv-copilot/bin/python poc/e1-copilot-sdk/poc_copilot_sdk.py
```

## Resultado de la evaluación
- **Comportamiento del SDK:** el SDK funciona con una cuenta de estudiante usando la sesión de `gh`. El modelo `gpt-4.1` no está disponible en esa cuenta (error -32603), por lo que no debe fijarse en el código. El 400 con el token personal se debe probablemente al tipo de token: el SDK no admite los clásicos (`ghp_`), solo `gho_`, `ghu_` y `github_pat_` con el permiso "Copilot Requests" ([documentación](https://docs.github.com/en/copilot/how-tos/copilot-sdk/auth/authenticate)).
- **Validación del *fallback*:** Ante el error de autenticación/ejecución o la ausencia del paquete en el entorno, `poc_copilot_sdk.py` captura la excepción sin bloquear la ejecución y devuelve las tripletas RDF precalculadas (`oslc_rm:satisfiedBy`, `oslc_qm:validatedBy`) listas para `data/suggestions.ttl`.
- **Impacto en el plan de trabajo:** Se confirma la viabilidad de la estrategia de contingencia definida en `docs/02-plan-de-trabajo.md` para desbloquear **E3** y **E4** mediante `data/suggestions.ttl` mientras no se disponga de tokens con acceso activo a Copilot.
