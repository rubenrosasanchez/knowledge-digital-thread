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
- **Comportamiento del SDK:** El cliente `CopilotClient` inicia correctamente el canal JSON-RPC y verifica el estado de sesión, pero la creación/ejecución de la sesión falla con `JSON-RPC Error -32603: Execution failed: 400 Bad Request` al emplear un Personal Access Token estándar sin suscripción activa de Copilot Pro vinculada al token.
- **Validación del *fallback*:** Ante el error de autenticación/ejecución o la ausencia del paquete en el entorno, `poc_copilot_sdk.py` captura la excepción sin bloquear la ejecución y devuelve las tripletas RDF precalculadas (`oslc_rm:satisfiedBy`, `oslc_qm:validatedBy`) listas para `data/suggestions.ttl`.
- **Impacto en el plan de trabajo:** Se confirma la viabilidad de la estrategia de contingencia definida en `docs/02-plan-de-trabajo.md` para desbloquear **E3** y **E4** mediante `data/suggestions.ttl` mientras no se disponga de tokens con acceso activo a Copilot.
