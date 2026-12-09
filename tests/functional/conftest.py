"""Fixtures comunes de las pruebas funcionales."""

import os
from collections.abc import Iterator

import pytest

from dt.store.client import FusekiClient
from dt.store.health import fuseki_is_up, fuseki_url

REQUERIR_FUSEKI = "DT_REQUIRE_FUSEKI"
"""Con esta variable de entorno a ``1``, que Fuseki no responda es un fallo, no una omisión.

El CI la define para que una prueba funcional no se salte sin avisar si el servicio no arranca.
Valen ``1``, ``true``, ``yes`` y ``on``; cualquier otro valor, como ``0``, equivale a no definirla.
"""


def _fuseki_obligatorio() -> bool:
    return os.environ.get(REQUERIR_FUSEKI, "").strip().lower() in {"1", "true", "yes", "on"}


@pytest.fixture
def fuseki() -> Iterator[FusekiClient]:
    """Cliente de un Fuseki real; sin él las pruebas se saltan salvo con ``DT_REQUIRE_FUSEKI=1``."""
    if not fuseki_is_up(fuseki_url()):
        mensaje = f"Fuseki no responde en {fuseki_url()}"
        if _fuseki_obligatorio():
            pytest.fail(mensaje)
        pytest.skip(mensaje)
    with FusekiClient() as client:
        yield client
