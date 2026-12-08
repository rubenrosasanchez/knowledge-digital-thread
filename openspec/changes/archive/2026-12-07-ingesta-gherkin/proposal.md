# Proposal

## Why

Los casos de prueba cierran la cadena de trazabilidad requisito → parte → prueba. En el caso de estudio están escritos en Gherkin, y sus etiquetas `@REQ-xxx` son la fuente principal de los enlaces explícitos entre pruebas y requisitos. Sin un parser de Gherkin no hay pruebas en el grafo ni forma de detectar requisitos sin verificar o pruebas huérfanas.

Issue: **D4 – Parser de Gherkin (#26)**. Objetivo específico: **OE3** (conectores para las herramientas de origen). Requisitos del proyecto: **RF-03** (lectura de las pruebas) y **RF-04** (errores de lectura informativos).

## What Changes

- Nuevo parser de ficheros Gherkin (`.feature`) en `src/dt/ingest/gherkin_parser.py`, basado en `gherkin-official`, el parser oficial de Cucumber (la librería elegida en la arquitectura, sección 4.2). Produce un `TestCase` del modelo de dominio (D1) por cada escenario o esquema de escenario, con el identificador y el título que lleva su nombre (`Escenario: TC-07 Estabilidad con viento de 40 km/h`).
- Cada etiqueta `@REQ-xxx` del escenario, o heredada de su característica o de su regla, crea un `Link` `VALIDATES_REQUIREMENT` de la prueba al requisito. Las demás etiquetas se ignoran.
- Cada caso de prueba y cada enlace registran su procedencia: el fichero, con la ruta en formato POSIX tal como la indica quien invoca el parser, y la línea del escenario o de la etiqueta. Es lo que hacen los parsers de ReqIF (D2) y SysML v2 (D3).
- Cualquier error lanza `GherkinParseError` con el fichero, la línea y el motivo, igual que `ReqifParseError` y `SysmlParseError`: error de sintaxis, idioma desconocido, escenario sin identificador `TC-…` válido, etiqueta `@REQ-` mal formada, identificador repetido en el fichero y fichero que no está en UTF-8.
- Con este parser ya hay un fichero mal formado de cada formato, así que las pruebas de errores de los tres parsers se marcan con `RF-04`.

Fuera de alcance:
- Comprobar que los requisitos etiquetados existen y avisar de las referencias rotas: lo hace la resolución de enlaces (D6 #28, RF-11).
- Detectar identificadores repetidos entre ficheros distintos: el parser lee un fichero cada vez.
- Pasos, tablas, docstrings y filas de `Ejemplos`: un esquema de escenario es un solo caso de prueba, y las etiquetas de los bloques `Ejemplos` no se tienen en cuenta.
- Seguir leyendo tras el primer error: el fichero se rechaza entero, como en los otros parsers.
- Ejecutar las pruebas o leer sus resultados (JUnit XML).
- Mapeo a RDF y carga en Fuseki (D5 #27 y B4 #14), y el comando `dt ingest` (D7 #29).

## Capabilities

### New Capabilities
- `ingesta-pruebas`: lectura de casos de prueba Gherkin y de sus etiquetas de requisito hacia el modelo de dominio de la plataforma.

### Modified Capabilities

## Impact

- Código nuevo en `src/dt/ingest/gherkin_parser.py`, tests en `tests/unit/test_gherkin_parser.py`, que construyen sus ficheros `.feature` en el propio test y leen también el caso de estudio de `data/`.
- Marcador `RF-04` en las pruebas de errores de `tests/unit/test_reqif_parser.py` y `tests/unit/test_sysml_parser.py`.
- Depende del modelo de dominio y la convención de identificadores (D1 #23).
- Nueva dependencia `gherkin-official`.
