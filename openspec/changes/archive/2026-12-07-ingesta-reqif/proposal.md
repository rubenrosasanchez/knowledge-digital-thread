# Proposal

## Why

Los requisitos son el punto de partida del hilo digital: sin ellos en el grafo no hay nada que trazar hacia los modelos lógicos ni hacia las pruebas. ReqIF es el formato de intercambio estándar (OMG) que exportan las herramientas de gestión de requisitos, por lo que es la primera fuente que hay que ingerir.

Issue: **D2 – Parser de ReqIF (#24)**. Objetivo específico: **OE3** (conectores para las herramientas de origen). Requisitos del proyecto: **RF-01** (lectura de requisitos) y **RF-04** (errores de lectura informativos).

## What Changes

- Nuevo lector de ficheros ReqIF 1.2 (`.reqif`) en `src/dt/ingest/reqif_parser.py` que produce un `Requirement` del modelo de dominio (D1) por cada `SPEC-OBJECT`.
- Los campos salen de tres atributos de texto, reconocidos por el nombre de su definición: `ReqIF.ForeignID` (identificador, con la convención de D1), `ReqIF.Name` (título, obligatorio) y `ReqIF.Text` (descripción, opcional). Es la convención que ya sigue el caso de estudio (`data/README.md`).
- Cada requisito registra su procedencia: el fichero, con la ruta en formato POSIX tal como la indica quien invoca el lector (`data/sin-defectos/requisitos.reqif`), y la línea de su `SPEC-OBJECT`. Es lo que hace el parser de SysML v2 (D3) y lo que el mapeo a RDF (D5) guarda en `dt:sourceFile`, así que el grafo no depende de la máquina.
- Antes de leerlo, el documento se valida contra el esquema oficial de ReqIF 1.2 (el XSD que trae la librería `reqif`).
- Cualquier error lanza `ReqifParseError` con el fichero, la línea y el motivo, igual que `SysmlParseError` en D3: XML mal formado, raíz o espacio de nombres incorrectos, incumplimiento del esquema, falta del identificador o del título, identificador fuera de la convención o repetido y valores que no son de texto.

Fuera de alcance:
- Las `SPEC-RELATION`: el modelo de dominio no tiene un tipo de enlace entre requisitos y el caso de estudio no las usa.
- `.reqifz` (ReqIF comprimido) y valores XHTML, de enumeración u otros tipos en los tres atributos anteriores.
- Distinguir requisitos de otros `SPEC-OBJECT` (títulos de capítulo, notas): todos se leen como requisitos.
- Seguir leyendo tras el primer error: el fichero se rechaza entero, como en el parser de SysML v2.
- Escritura o exportación a ReqIF.
- Mapeo a RDF y carga en Fuseki (D5 #27 y B4 #14), y el comando `dt ingest` (D7 #29).

## Capabilities

### New Capabilities
- `ingesta-requisitos`: lectura de requisitos desde ficheros ReqIF 1.2 hacia el modelo de dominio de la plataforma.

### Modified Capabilities

## Impact

- Código nuevo en `src/dt/ingest/` y tests en `tests/unit/test_reqif_parser.py`, que construyen sus documentos ReqIF en el propio test y leen también el caso de estudio de `data/`.
- Depende del modelo de dominio y la convención de identificadores (D1 #23).
- Nuevas dependencias: `reqif` (la librería elegida en la arquitectura, sección 4.2) y `lxml` y `xmlschema`, que la librería ya usa y que el parser importa para el XML y el esquema.
