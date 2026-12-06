# Proposal

## Why

Los requisitos son el punto de partida del hilo digital: sin ellos en el grafo no hay nada que trazar hacia los modelos lógicos ni hacia las pruebas. ReqIF es el formato de intercambio estándar (OMG) que exportan las herramientas de gestión de requisitos, por lo que es la primera fuente que hay que ingerir.

Issue: **D2 – Parser de ReqIF (#24)**. Objetivo específico: **OE3** (conectores para las herramientas de origen).

## What Changes

- Nuevo lector de ficheros ReqIF (`.reqif`) que extrae los requisitos (identificador, título, texto y atributos relevantes) a objetos del modelo de dominio (D1).
- Cada requisito recuerda el fichero del que procede, con la ruta en formato POSIX (`data/requisitos.reqif`).
- Los errores de formato se notifican con el fichero y el elemento afectados, sin abortar la lectura de los demás requisitos.

Fuera de alcance:
- `.reqifz` (ReqIF comprimido) y adjuntos XHTML embebidos más allá de su texto plano.
- Escritura o exportación a ReqIF.
- Las relaciones entre requisitos (`SpecRelation`): el modelo de dominio solo tiene los enlaces `satisfiedBy` y `validatesRequirement`, la ontología no tiene una relación entre requisitos y no se pueden añadir más términos `dt:` (RF-05). Tampoco las pide RF-01 ni las contienen los ReqIF del caso de estudio.
- Mapeo a RDF y carga en Fuseki (D5 #27 y B4 #14).

## Capabilities

### New Capabilities
- `ingesta-requisitos`: lectura de requisitos desde ficheros ReqIF hacia el modelo de dominio de la plataforma.

### Modified Capabilities

## Impact

- Código nuevo en `src/dt/ingest/` y tests con ficheros ReqIF de ejemplo en `tests/fixtures/`.
- Depende del modelo de dominio y la convención de identificadores (D1 #23).
- Posible nueva dependencia para el parseo XML seguro (p. ej. `defusedxml`).
