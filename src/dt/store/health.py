"""Comprobación de que Fuseki está accesible."""

import os

import httpx

DEFAULT_FUSEKI_URL = "http://localhost:3030"


def fuseki_url() -> str:
    """URL base de Fuseki, tomada de la variable de entorno ``FUSEKI_URL``."""
    return os.environ.get("FUSEKI_URL", DEFAULT_FUSEKI_URL).rstrip("/")


def fuseki_is_up(base_url: str, client: httpx.Client | None = None, timeout: float = 2.0) -> bool:
    """Devuelve ``True`` si el endpoint ``/$/ping`` de Fuseki responde con éxito."""
    owns_client = client is None
    client = client or httpx.Client(timeout=timeout)
    try:
        return client.get(f"{base_url.rstrip('/')}/$/ping").is_success
    except httpx.HTTPError:
        return False
    finally:
        if owns_client:
            client.close()
