---
status: "aceptado"
date: 2026-11-26
type: "arquitectura"
tags:
  - "lenguaje"
  - "interfaz"
  - "OE1"
  - "OE2"
  - "RNF-04"
  - "RNF-05"
---

# ADR-005: Arquitectura monolenguaje en Python, con Streamlit y sin API REST

## Contexto y planteamiento del problema

El sistema tiene varias piezas: parsers de ReqIF, SysML v2 y Gherkin, mapeo a RDF, enlazado con IA, validación SHACL, consultas SPARQL, una CLI y una interfaz web. Hay que decidir en qué lenguaje se escriben y cómo se comunican la interfaz y el núcleo.

Hay dos sprints y la entrega es el 10 de diciembre. Todo el sistema debe configurarse, construirse, probarse, documentarse, desplegarse y ejecutarse con un único comando (RNF-04), y las versiones de las dependencias deben estar fijadas (RNF-05). La decisión contribuye a los objetivos OE1 y OE2. El material de partida está en las secciones [4.2](../01-arquitectura.md#42-ingesta-parsers), [4.7](../01-arquitectura.md#47-núcleo-y-cli) y [4.8](../01-arquitectura.md#48-interfaz-de-usuario) de la arquitectura.

¿Usamos un solo lenguaje con la interfaz llamando directamente al núcleo, o separamos backend y frontend con una API?

## Factores de decisión

* Plazo muy corto y equipo pequeño.
* Librerías maduras para los tres formatos de entrada, RDF, SHACL e IA.
* Menos piezas que construir, desplegar y probar, para que `make all` funcione en una máquina limpia (RNF-04).
* Dependencias bloqueadas y construcción reproducible (RNF-05).
* Facilidad para que la IA generativa ayude en el desarrollo.

## Opciones consideradas

* Todo en Python, sin API REST
* Java con Apache Jena
* TypeScript
* API REST con FastAPI y OpenAPI
* Servicio OSLC con Eclipse Lyo
* Frontend en React con TypeScript
* Python con Dash o Gradio

## Resultado de la decisión

Se elige la opción "Todo en Python, sin API REST", porque es la que menos piezas necesita para cumplir el comando único (RNF-04) dentro del plazo y Python es el único ecosistema con librerías maduras para todo el flujo.

Python cubre con librerías maduras todas las piezas del sistema:

| Pieza | Librería |
|---|---|
| Lectura de ReqIF | `reqif` |
| Gramática del subconjunto de SysML v2 | `lark` |
| Lectura de Gherkin | `gherkin-official` (parser oficial de Cucumber) |
| Modelo de dominio | `dataclasses` (librería estándar) |
| RDF y SPARQL en memoria | `rdflib` |
| Validación SHACL | `pyshacl` |
| Cliente de Fuseki: carga (Graph Store Protocol) | `httpx` |
| Cliente de Fuseki: consultas SPARQL | `SPARQLWrapper` |
| Sugerencias con IA | GitHub Copilot SDK |
| Línea de comandos | `typer` |
| Interfaz web y visor del grafo | `streamlit` y `st-cytoscape` |
| Dependencias bloqueadas | `uv` y `uv.lock` |

* El núcleo es el paquete Python `dt`, con una interfaz pública que usan la CLI (Typer) y la interfaz (Streamlit). Streamlit llama directamente al núcleo, sin API intermedia.
* La visualización del grafo se hace con `st-cytoscape` (Cytoscape.js dentro de Streamlit).
* Las dependencias se gestionan con uv, `pyproject.toml` y `uv.lock`, que fija todas las versiones (RNF-05).
* El despliegue se reduce a dos servicios de Docker Compose, `fuseki` y `app`.

Se descarta la opción "Java con Apache Jena", porque, aunque su soporte de RDF es excelente, no hay parsers maduros de ReqIF y Gherkin y el desarrollo sería más lento.

Se descarta la opción "TypeScript", porque su ecosistema RDF es menos maduro.

Se descarta la opción "API REST con FastAPI y OpenAPI", porque añade una capa entera (servidor, serialización y contenedor) que el enunciado no exige. Es muy útil para integrarse con terceros, así que queda como trabajo futuro.

Se descarta la opción "Servicio OSLC con Eclipse Lyo", porque es Java y supone mucho más trabajo.

Se descarta la opción "Frontend en React con TypeScript", porque añade un segundo lenguaje, un *build* de frontend, un contenedor y una API, y no cabe en el plazo.

Se descarta la opción "Python con Dash o Gradio", porque ofrecen menos componentes para visualizar grafos que Streamlit con `st-cytoscape`.

### Consecuencias

* Bueno, porque hay menos código que escribir, probar y desplegar, lo que facilita el comando único.
* Bueno, porque Python tiene librerías maduras para ReqIF, Gherkin, RDF (`rdflib`), SHACL (pySHACL) e IA.
* Bueno, porque la interfaz funcional se obtiene en días y el esfuerzo se concentra en el grafo y la IA.
* Bueno, porque `uv.lock` da instalaciones reproducibles y rápidas en el CI.
* Malo, porque sin API REST otras herramientas no pueden integrarse por HTTP; FastAPI con OpenAPI queda como trabajo futuro.
* Malo, porque Streamlit ofrece menos control visual que un frontend a medida.
* Neutral, porque Python es más lento que Java para RDF, aunque a la escala del caso de estudio no se nota.

### Confirmación

* El CI instala con `uv sync --locked` y falla si `uv.lock` no está al día.
* `make all` (B6) construye, prueba, genera la documentación, despliega y ejecuta en una máquina limpia.
* La revisión de código comprueba que la interfaz importa el paquete `dt` en lugar de llamar a una API.

## Pros y contras de las opciones

### Todo en Python, sin API REST

* Bueno, porque minimiza el número de piezas y de lenguajes.
* Bueno, porque hay librerías maduras para todo el flujo.
* Bueno, porque el despliegue es simple, con dos servicios.
* Malo, porque no hay integración por HTTP con terceros.
* Malo, porque la interfaz es menos personalizable.

### Java con Apache Jena

* Bueno, porque tiene un soporte excelente de RDF.
* Malo, porque no hay parsers maduros de ReqIF y Gherkin.
* Malo, porque el desarrollo es más lento.

### TypeScript

* Bueno, porque permitiría usar el mismo lenguaje en el frontend y el backend.
* Malo, porque su ecosistema RDF es menos maduro.

### API REST con FastAPI y OpenAPI

* Bueno, porque permitiría que otras herramientas se integraran por HTTP.
* Malo, porque añade un servidor, una capa de serialización y un contenedor más.
* Malo, porque el enunciado no lo exige.

### Servicio OSLC con Eclipse Lyo

* Bueno, porque expondría los artefactos con el estándar OSLC.
* Malo, porque es Java.
* Malo, porque supone mucho más trabajo.

### Frontend en React con TypeScript

* Bueno, porque la interfaz es más vistosa y flexible.
* Malo, porque añade un segundo lenguaje, un *build*, un contenedor y una API.
* Malo, porque no cabe en el plazo.

### Python con Dash o Gradio

* Neutral, porque el esfuerzo es comparable al de Streamlit.
* Malo, porque tienen menos componentes para visualizar grafos.

## Más información

* La decisión se tomó en la primera versión de la arquitectura (docs/01-arquitectura.md, 26 de noviembre de 2026) y se formalizó como ADR el 6 de diciembre de 2026.
* Requisitos: RNF-04, RNF-05. Objetivos: OE1, OE2.
* Documentación de Streamlit, `st-cytoscape`, Typer y uv.
* Decisiones relacionadas: ADR-002 (servicio `fuseki`).
