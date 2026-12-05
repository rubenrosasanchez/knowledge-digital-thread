"""
PoC (E1 - Issue #30): Evaluación de GitHub Copilot SDK con cuentas de estudiante.
Caso de uso (Flujo E): Sugerencia de enlaces de trazabilidad (Requirement -> Part / TestCase)
con fallback a sugerencias precalculadas en formato Turtle (data/suggestions.ttl).
"""

import asyncio
import json
import os

PROMPT_ENLACES = """
Eres un ingeniero de sistemas. Analiza estos artefactos del Digital Thread y sugiere
enlaces de trazabilidad en formato Turtle (RDF):
- Requisito: <https://w3id.org/kdt/id/req/REQ-001> ("El dron debe mantener estabilidad con viento lateral de hasta 15 km/h")
- Parte: <https://w3id.org/kdt/id/part/PART-IMU> ("Unidad de medición inercial de 6 ejes")
- Prueba: <https://w3id.org/kdt/id/tc/TC-01> ("Ensayo en túnel de viento a 15 km/h")
Devuelve únicamente las tripletas RDF propuestas.
"""

FALLBACK_SUGGESTIONS_TTL = """@prefix dt: <https://w3id.org/kdt/def#> .
@prefix oslc_rm: <http://open-services.net/ns/rm#> .
@prefix oslc_qm: <http://open-services.net/ns/qm#> .

# Sugerencias precalculadas (fallback cuando Copilot SDK no está disponible)
<https://w3id.org/kdt/id/req/REQ-001>
    oslc_rm:satisfiedBy <https://w3id.org/kdt/id/part/PART-IMU> ;
    oslc_qm:validatedBy <https://w3id.org/kdt/id/tc/TC-01> .
"""


async def probar_copilot_sdk() -> dict:
    try:
        from copilot import CopilotClient, PermissionHandler
    except ImportError as exc:
        return {
            "estado": "fallback_activado",
            "motivo": f"Paquete 'github-copilot-sdk' no instalado en el entorno ({exc}).",
            "fallback_suggestions_ttl": FALLBACK_SUGGESTIONS_TTL,
        }

    client = CopilotClient()
    token = os.getenv("GITHUB_TOKEN")
    try:
        await client.start()
        auth = await client.get_auth_status()
        session = await client.create_session(
            model="gpt-4.1",
            github_token=token,
            on_permission_request=PermissionHandler.approve_all,
        )
        respuesta = await session.send_and_wait(PROMPT_ENLACES)
        await session.disconnect()
        contenido = getattr(getattr(respuesta, "data", respuesta), "content", str(respuesta))
        return {
            "estado": "sdk_ok",
            "auth_status": auth.to_dict() if hasattr(auth, "to_dict") else str(auth),
            "respuesta_sdk": contenido,
        }
    except Exception as exc:
        return {
            "estado": "fallback_activado",
            "motivo": f"Error al autenticar o ejecutar Copilot SDK con cuenta estudiante: {exc}",
            "fallback_suggestions_ttl": FALLBACK_SUGGESTIONS_TTL,
        }
    finally:
        try:
            await client.stop()
        except Exception:
            pass


if __name__ == "__main__":
    resultado = asyncio.run(probar_copilot_sdk())
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
