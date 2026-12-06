# Tasks

## 1. Preparación

- [ ] 1.1 Añadir ficheros ReqIF de ejemplo (válido y con errores) en `tests/fixtures/reqif/` y verificar que son XML bien formado
- [ ] 1.2 Añadir la dependencia de parseo XML seguro con `uv add` y verificar que `uv sync --locked` funciona

## 2. Lector de ReqIF

- [ ] 2.1 Implementar la lectura de `SpecObject` a requisitos del modelo de dominio y verificar con un test el escenario "Fichero con varios requisitos"
- [ ] 2.2 Derivar los identificadores con la convención de D1 y verificar con un test el escenario "Reingesta del mismo fichero"
- [ ] 2.3 Registrar el fichero de procedencia con la ruta en formato POSIX y verificar con un test el escenario "Ruta del fichero"
- [ ] 2.4 Gestionar errores de formato y verificar con tests los escenarios "Un requisito sin identificador" y "Fichero que no es XML"

## 3. Integración

- [ ] 3.1 Verificar que `uv run pytest` y `uv run ruff check src tests` pasan y que el CI está en verde

## Workflow follow-up

- Archivar el cambio con `openspec archive ingesta-reqif` tras fusionar el PR de D2 (#24).
