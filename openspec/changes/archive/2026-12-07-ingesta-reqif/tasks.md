# Tasks

## 1. Preparación

- [x] 1.1 Añadir las dependencias `reqif`, `lxml` y `xmlschema` con `uv add` y verificar que `uv sync --locked` funciona
- [x] 1.2 Comprobar que el XSD de ReqIF 1.2 que trae `reqif` valida los dos `requisitos.reqif` del caso de estudio y da la línea de cada error

## 2. Lector de ReqIF

- [x] 2.1 Implementar la lectura de `SPEC-OBJECT` a requisitos del modelo de dominio y verificar con tests los escenarios "Fichero con varios requisitos", "Caso de estudio" y "Requisito sin texto"
- [x] 2.2 Tomar el identificador de `ReqIF.ForeignID` y verificar con tests los escenarios "Reingesta del mismo fichero" e "IDENTIFIER generado por la herramienta"
- [x] 2.3 Registrar el fichero y la línea de cada requisito y verificar con tests los escenarios "Ruta del fichero" y "Línea del SPEC-OBJECT"
- [x] 2.4 Gestionar los errores con `ReqifParseError` y verificar con tests los escenarios "Fichero que no es XML", "Documento que no cumple el esquema de ReqIF 1.2", "Un requisito sin identificador" e "Identificador fuera de la convención o repetido"

## 3. Integración

- [x] 3.1 Verificar que `uv run pytest`, `uv run ruff check src tests`, `uv run ruff format --check src tests` y `uv run --group docs mkdocs build --strict` pasan y que el CI está en verde

## Workflow follow-up

- Archivar el cambio con `openspec archive ingesta-reqif` tras fusionar el PR de D2 (#24).
- Marcar con `@pytest.mark.req("RF-04")` la prueba de errores cuando estén también los parsers de SysML v2 y de Gherkin (D3 #25 y D4 #26).
