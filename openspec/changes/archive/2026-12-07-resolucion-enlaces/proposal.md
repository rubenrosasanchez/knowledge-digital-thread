# Proposal

## Why

Los parsers de SysML v2 (D3) y de Gherkin (D4) crean los enlaces que declaran los artefactos (`satisfy`, `verify` y las etiquetas `@REQ-xxx`), pero cada uno lee un solo formato y no sabe si el otro extremo existe: un `satisfy` puede apuntar a un requisito que no está en el ReqIF y una etiqueta, a un requisito que no existe. Sin una resolución, un identificador mal escrito entraría en el grafo como un nodo sin tipo ni título, o se perdería sin que nadie lo viera, y el defecto de trazabilidad se descubriría tarde. Esta capacidad es la fase A del enlazado (arquitectura 4.4), que deja listos los enlaces explícitos antes de que la IA proponga los implícitos.

Issue: **D6 – Resolución de enlaces explícitos (#28)**. Objetivo específico: **OE4** (enlazado de artefactos y validación). Requisitos del proyecto: **RF-08**, **RF-09**, **RF-10** y **RF-11**.

## What Changes

- Nuevo módulo `src/dt/linking/explicit.py` con `resolve_explicit_links(artifacts, links)`. Recibe los requisitos, las partes y los casos de prueba de los tres formatos, los enlaces de los parsers y, opcionalmente, los identificadores que declara el modelo SysML, y devuelve un `ResolvedLinks` con los enlaces cuyos dos extremos existen y los avisos de lo que no cuadra.
- Un enlace cuyo origen o destino no existe se descarta y produce un `BrokenReference` con el enlace (que lleva el fichero y la línea donde se declaró), el identificador que falta y el extremo al que corresponde. Si faltan los dos, hay un aviso por cada uno. Cada aviso también se registra en el log con nivel `WARNING`.
- Un requisito o una prueba que el modelo SysML declara y no existe en ReqIF ni en Gherkin produce un `BrokenReference` sin lugar de declaración (el modelo SysML no guarda las líneas de sus declaraciones), aunque ningún enlace lo use. Es la comprobación que el ADR-003 reserva a esta resolución. Si un enlace ya avisa de ese identificador, no se repite.
- Un identificador que usan dos artefactos (por ejemplo, el mismo `TC-01` en dos ficheros `.feature`) produce un `DuplicateIdentifier` con el lugar de cada uno y se registra en el log. Cada parser solo ve los de su fichero. Solo se avisa: qué hacer con el repetido lo decide quien llama.
- Un enlace declarado varias veces (por ejemplo la misma verificación en el modelo SysML y en una etiqueta de Gherkin) se conserva una vez, con la procedencia de la primera declaración. Se conserva el orden de entrada.
- `dt.linking` exporta `resolve_explicit_links`, `ResolvedLinks`, `BrokenReference` y `DuplicateIdentifier`.

Fuera de alcance:
- Los enlaces sugeridos por IA (fase B, E3 #32). Esta capacidad no toca los pares sin enlace explícito.
- Descartar o fusionar los artefactos repetidos: solo se avisa.
- Avisar de etiquetas mal escritas (`@req-001`, `@REQ_001`) que el parser de Gherkin ignora.
- Leer los ficheros, mapear a RDF, cargar en Fuseki y el comando `dt ingest`, que orquesta todo lo anterior (D7 #29).
- Decidir si un aviso detiene la ingesta: lo decide quien llama, con la lista de avisos.

## Capabilities

### New Capabilities
- `enlazado-explicito`: resolución de los enlaces que declaran los artefactos, con aviso de las referencias a identificadores que no existen.

### Modified Capabilities

## Impact

- Código nuevo en `src/dt/linking/explicit.py` y exportaciones en `src/dt/linking/__init__.py`; tests en `tests/unit/test_enlaces_explicitos.py`, que construyen sus entradas en el propio test y leen también el caso de estudio de `data/`.
- Depende del mapeo a RDF (D5 #27), de la gramática y el parser de SysML v2 (D3 #25) y del parser de Gherkin (D4 #26).
- No añade dependencias.
