# Proposal

## Why

Los parsers, la resolución de enlaces, el mapeo a RDF, el cliente de Fuseki, la validación SHACL y las consultas Q1-Q6 ya existen, pero solo como funciones de Python sueltas: para cargar el caso de estudio o preguntar por la cadena de un requisito hay que escribir un script. La línea de comandos los encadena para que una persona y el CI puedan ingerir, validar y consultar desde la terminal. Además, es la base del recorrido de extremo a extremo y de los tests funcionales (arquitectura 4.7 y 4.9.3).

Issue: **D7 – CLI con Typer (#29)**. Objetivo específico: **OE4**. Requisitos del proyecto: **RF-31** (orden ingest) y **RF-32** (consultas Q1-Q6 desde la línea de comandos). Sus pruebas verifican también **RF-24** (informe no bloqueante), **RF-41** (`dt validate` sobre las dos versiones del caso de estudio) y **RNF-02** (grafos isomorfos).

## What Changes

- Nuevo módulo `src/dt/core.py` con las operaciones de la herramienta, que usan la CLI y, más adelante, la interfaz (re-ingesta de E6) sin API intermedia (ADR-005):
  - `read_sources` lee los ficheros con los parsers de D2, D3 y D4, resuelve los enlaces explícitos con D6 y construye el grafo con D5.
  - `ingest` reemplaza con ese grafo un grafo con nombre del almacén.
  - `validate`, `trace` e `impact` validan y consultan el almacén.
  - `MemoryStore` es un almacén en memoria con la interfaz del cliente de Fuseki, para validar ficheros sin Fuseki y para las pruebas.
- Nuevo módulo `src/dt/cli.py` con la aplicación de Typer y el ejecutable `dt` (`[project.scripts]` en `pyproject.toml`). Tiene cuatro órdenes, cada una con su ayuda (`--help`):
  - `dt ingest RUTAS…`: recibe ficheros `.reqif`, `.sysml` y `.feature` o carpetas, y reemplaza el grafo `main`. Un fichero mal formado o un identificador repetido detienen la ingesta sin cargar nada. Las referencias rotas se avisan, pero no la detienen.
  - `dt validate [RUTAS…]`: muestra los huecos de trazabilidad (SHACL), la cobertura (Q6) y los requisitos sin prueba (Q3). Sin rutas, del grafo `main`; con rutas, de esos ficheros, sin Fuseki. Los huecos no son errores salvo con `--strict`.
  - `dt trace ID`: de un requisito, la cadena Q1; de una parte, Q2 y Q4.
  - `dt impact ID`: los artefactos afectados por un cambio (Q5).
- Las consultas de `dt.queries` se ejecutan en Fuseki por SPARQL. El parámetro `?id` se fija con un bloque `VALUES` al final de la consulta, así el mismo texto `.rq` sirve en Fuseki y en `rdflib`.
- Procedencia, según la revisión de D2 (comentario en #29): cada fichero se guarda con su ruta relativa a la raíz del repositorio y con `/`, se indique como se indique. La raíz es la primera carpeta con `pyproject.toml` o `.git` desde el directorio actual, y se puede cambiar con `--base`. Un fichero fuera de la carpeta base es un error. Así el grafo no depende de la máquina ni del directorio desde el que se ejecuta `dt`.
- Opciones comunes: `--fuseki` (por defecto la variable `FUSEKI_URL`) y `--graph`, para trabajar en otro grafo con nombre que no sea `urn:dt:graph:main`, como hacen los tests funcionales.
- Códigos de salida:
  - 0 si la orden se completa, aunque haya avisos o huecos.
  - 1 si no se puede completar.
  - 2 si la orden está mal escrita.

Fuera de alcance:
- `dt suggest` y la carga del grafo `suggestions` (E4 #33). La ingesta no toca ese grafo.
- `Makefile` y `make all` (B6 #16), y ejecutar los tests funcionales en el CI (B9 #44).
- Una orden para consultar desde un caso de prueba: no tiene consulta de cadena propia. Lo que alcanza se obtiene con `dt impact`.
- Salida en JSON u otros formatos para máquinas.
- Incluir `data/` y `shapes/` en la imagen de la aplicación, para usar `dt` dentro del contenedor (B8 #43).

## Capabilities

### New Capabilities
- `linea-de-comandos`: órdenes `ingest`, `validate`, `trace` e `impact` de la herramienta `dt`.

### Modified Capabilities

## Impact

- Código nuevo en `src/dt/core.py` y `src/dt/cli.py`, y el ejecutable `dt` en `pyproject.toml`. No añade dependencias: Typer ya estaba declarado.
- Tests:
  - Unitarios con almacén en memoria: `tests/unit/test_cli.py` y `tests/unit/test_core.py`.
  - Funcionales contra Fuseki: `tests/functional/test_cli_fuseki.py`, que usan grafos propios y los borran.
  - Utilidades compartidas: `tests/conftest.py`.
- Depende de D2 (#24), D3 (#25), D4 (#26), D5 (#27), D6 (#28), B4 (#14), C4 (#21) y C5 (#22).
