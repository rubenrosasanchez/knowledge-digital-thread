# Proposal

## Why

La E3 dejó lista la generación de sugerencias (`generate_suggestions`), su publicación en el grafo `suggestions` (`publish_suggestions`) y el respaldo `data/suggestions.ttl`, pero solo se pueden usar desde Python. Falta una orden de la CLI que funcione con y sin credenciales de Copilot y que deje claro de dónde salen las sugerencias, como exige RF-15.

Issue: **E4 – Comando `dt suggest` (#33)**. Objetivo específico: **OE4**. Requisitos del proyecto: **RF-15** y **RF-14**, con **RF-12**, **RNF-03** y **RNF-06** en sus pruebas.

## What Changes

- Nueva orden `dt suggest [RUTAS…]` en `src/dt/cli.py`, con `--precalculadas`, `--base` y `--fuseki`. Siempre escribe en `urn:dt:graph:suggestions` y nunca en `main`.
- La primera línea de la salida indica el modo, como pide la revisión de la issue (#33):
  - Con token en `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` o `GITHUB_TOKEN`: genera las sugerencias en vivo a partir de los ficheros indicados, por defecto `data/con-defectos`.
  - Sin token: carga `data/suggestions.ttl` y lo indica («Sugerencias precalculadas, sin credenciales»).
  - Con token, pero con el SDK no disponible: carga las precalculadas y lo indica.
- Los avisos del log de `dt` (token clásico ignorado, llamada al modelo fallida) se muestran por la salida de error. El token nunca se muestra.
- Nueva operación `core.suggest`, cuyo resultado incluye el texto del modo (`Suggestions.notice`) para que la interfaz pueda mostrar el mismo aviso (ADR-005).
- Si falta el fichero de precalculadas, la orden termina con el código 1 sin tocar el grafo `suggestions`.
- `docker/app.Dockerfile` copia `data/` en la imagen y `docker-compose.yml` pasa `COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN` y `DT_COPILOT_MODEL` al servicio `app`, porque dentro del contenedor no hay sesión de `gh`.
- `README.md`: cómo conseguir y configurar el token y errores típicos (token clásico rechazado y modelo no disponible).

Fuera de alcance:
- Mostrar el aviso en la interfaz y aceptar o rechazar sugerencias (E7 #36).
- Conservar el estado de sugerencias ya revisadas: la orden reemplaza el grafo `suggestions` entero.
- Pruebas funcionales de `dt suggest` contra Fuseki.

## Capabilities

### New Capabilities

### Modified Capabilities
- `linea-de-comandos`: nueva orden `suggest`, que publica sugerencias de enlaces en el grafo `suggestions` con y sin credenciales.

## Impact

- Código en `src/dt/cli.py` y `src/dt/core.py`; tests en `tests/unit/test_cli.py`, sin servicio de IA ni Fuseki (RNF-06).
- `docker/app.Dockerfile`, `docker-compose.yml` y `README.md`.
- Depende de E3 (#32) y de D7 (#29). No añade dependencias.