---
status: "aceptado"
date: 2026-11-26
type: "tecnología"
tags:
  - "modelo de datos"
  - "OE1"
  - "OE2"
  - "RF-05"
  - "RF-06"
  - "RNF-01"
---

# ADR-001: RDF como modelo de datos frente a property graph

## Contexto y planteamiento del problema

El hilo digital tiene que relacionar en un único grafo de conocimiento tres tipos de artefactos que vienen de formatos distintos: requisitos (ReqIF), partes del modelo lógico (SysML v2) y casos de prueba (Gherkin). Sobre ese grafo se valida la trazabilidad, se hacen consultas de trazabilidad e impacto y se guardan los enlaces sugeridos por la IA.

La decisión condiciona la ontología (RF-05), la traducción de los objetos de dominio a datos del grafo (RF-06) y la reutilización de vocabularios estándar de trazabilidad como OSLC y Dublin Core (RNF-01). Contribuye a los objetivos OE1 (análisis de tecnologías) y OE2 (modelo de datos del grafo). El material de partida está en la [sección 4.3 de la arquitectura](../01-arquitectura.md#43-modelo-semántico-ontología-y-mapeo-a-rdf).

¿Qué modelo de datos usamos para el grafo de trazabilidad?

## Factores de decisión

* El enunciado pide un sistema definido en términos de estándares y cita RDF.
* OSLC ya define las relaciones de trazabilidad del ciclo de vida (`oslc_rm:satisfiedBy`, `oslc_qm:validatesRequirement`) y RNF-01 exige reutilizarlas.
* RF-05 pide una ontología OWL 2 para requisitos, partes, pruebas y sus relaciones.
* Los huecos de trazabilidad deben detectarse con reglas declarativas y estándar.
* El modelo no debe atarnos a un producto de almacenamiento concreto.
* Hay dos sprints, así que hacen falta librerías maduras en Python.

## Opciones consideradas

* RDF 1.1 con OWL 2, OSLC y Dublin Core
* Property graph (Neo4j)

## Resultado de la decisión

Se elige la opción "RDF 1.1 con OWL 2, OSLC y Dublin Core", porque es la única que cumple a la vez el requisito de basarse en estándares, permite reutilizar los vocabularios OSLC (RNF-01) y ofrece ontologías (RF-05), validación (SHACL) y consulta (SPARQL) estándar.

* Los artefactos se describen con OSLC Core, RM, QM y AM y con Dublin Core (`dcterms:identifier`, `dcterms:title`, `dcterms:description`).
* Lo que OSLC no cubre se define en una ontología propia `dt:` mínima (como mucho seis términos), en OWL 2 y Turtle, en `ontology/dt.ttl`.
* Cada artefacto tiene una URI estable con el patrón `https://w3id.org/kdt/id/{tipo}/{ID}`, de modo que el mapeo a tripletas (RF-06) da siempre el mismo resultado entre ingestas.
* En Python se trabaja con `rdflib`.

Se descarta la opción "Property graph (Neo4j)", porque no está estandarizado, no ofrece ontologías ni validación estándar y no permite reutilizar OSLC, con lo que no cumpliría RNF-01.

### Consecuencias

* Bueno, porque el grafo es interoperable: usa las mismas relaciones de trazabilidad que las herramientas OSLC reales.
* Bueno, porque validación (SHACL) y consulta (SPARQL) son también estándares W3C.
* Bueno, porque el modelo es independiente del almacén: sirve cualquier triplestore con SPARQL 1.1 (ver ADR-002).
* Bueno, porque Turtle es texto y la ontología y los grafos de ejemplo se versionan y revisan en Git.
* Malo, porque RDF tiene más curva de aprendizaje que un property graph.
* Malo, porque las relaciones con atributos (como la confianza de un enlace sugerido) obligan a modelar el enlace como recurso (`dt:SuggestedLink`).
* Neutral, porque se renuncia a una ontología OWL completa con axiomas y razonamiento, que queda fuera de alcance.

### Confirmación

* `tests/fixtures/grafo-ejemplo.ttl` y `ontology/dt.ttl` cargan con `rdflib` en los tests unitarios (C1).
* Los tests del mapeo (D5) comprueban que las URIs son estables y que se usan los términos OSLC y Dublin Core.
* El test `test_la_ontologia_anade_como_maximo_seis_terminos_propios` comprueba que `dt:` no pasa de seis términos.

## Pros y contras de las opciones

### RDF 1.1 con OWL 2, OSLC y Dublin Core

* Bueno, porque es un estándar W3C citado en el enunciado.
* Bueno, porque permite reutilizar OSLC y Dublin Core sin inventar semántica.
* Bueno, porque tiene ontologías (OWL), validación (SHACL) y consultas (SPARQL) estándar.
* Bueno, porque no depende de un producto de almacenamiento.
* Malo, porque es más verboso y tiene más curva de aprendizaje.
* Malo, porque las propiedades sobre aristas requieren modelar el enlace como nodo.

### Property graph (Neo4j)

* Bueno, porque el modelo es intuitivo y admite propiedades sobre las aristas.
* Bueno, porque Cypher es expresivo y tiene buenas herramientas de visualización.
* Malo, porque no está estandarizado y el modelo queda atado al producto.
* Malo, porque no hay ontologías ni validación estándar equivalentes a OWL y SHACL.
* Malo, porque no permite reutilizar OSLC (RNF-01).

## Más información

* La decisión se tomó en la primera versión de la arquitectura (docs/01-arquitectura.md, 26 de noviembre de 2026) y se formalizó como ADR el 6 de diciembre de 2026.
* Requisitos: RF-05, RF-06, RNF-01. Objetivos: OE1, OE2.
* W3C, *RDF 1.1 Concepts and Abstract Syntax* y *OWL 2 Web Ontology Language*.
* OASIS OSLC, especificaciones *Requirements Management*, *Quality Management* y *Architecture Management*.
* DCMI, *Dublin Core Metadata Terms*.
