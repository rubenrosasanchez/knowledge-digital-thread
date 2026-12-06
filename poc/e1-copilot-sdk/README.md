# PoC E1: Evaluación de GitHub Copilot SDK (Issue #30)

## Objetivo
Evaluar el funcionamiento de `github-copilot-sdk` (`v1.0.35`) con las credenciales disponibles del equipo para sugerir enlaces de trazabilidad pidiendo la respuesta en JSON (Flujo E) y validar el mecanismo de respaldo (*fallback*) hacia sugerencias precalculadas (`data/suggestions.ttl`).

## Ejecución
```bash
GITHUB_TOKEN="<token>" uv run --with github-copilot-sdk poc/e1-copilot-sdk/poc_copilot_sdk.py
```

## Resultado de la evaluación
- **Comportamiento del SDK:** el SDK funciona con una cuenta de estudiante usando la sesión de `gh`. El modelo `gpt-4.1` no está disponible en esa cuenta (error -32603), por lo que no debe fijarse en el código. El 400 con el token personal se debe probablemente al tipo de token: el SDK no admite los clásicos (`ghp_`), solo `gho_`, `ghu_` y `github_pat_` con el permiso "Copilot Requests" ([documentación](https://docs.github.com/en/copilot/how-tos/copilot-sdk/auth/authenticate)).
- **Validación del *fallback*:** Ante el error de autenticación/ejecución o la ausencia del paquete en el entorno, `poc_copilot_sdk.py` captura la excepción sin bloquear la ejecución y devuelve las tripletas RDF precalculadas (`oslc_rm:satisfiedBy`, `oslc_qm:validatesRequirement`) listas para `data/suggestions.ttl`.
- **Impacto en el plan de trabajo:** Se confirma que el SDK funciona con las cuentas de estudiante del equipo (GitHub Copilot Pro activo) para desarrollar **E3** y **E4**; el *fallback* a `data/suggestions.ttl` se mantiene únicamente como respaldo para entornos sin licencia o ejecución *offline*.