---
status: "aceptado"
date: 2026-11-26
type: "tecnología"
tags:
  - "almacenamiento"
  - "OE1"
  - "OE2"
  - "RF-19"
  - "RF-20"
  - "RNF-05"
---

# ADR-002: Apache Jena Fuseki como triplestore frente a GraphDB y Oxigraph

## Contexto y planteamiento del problema

Con RDF como modelo de datos (ADR-001), hace falta un triplestore que persista el grafo y lo exponga con protocolos estándar. El sistema necesita dos grafos con nombre, `main` con la trazabilidad validada y `suggestions` con los enlaces propuestos por la IA (RF-19); reemplazar un grafo completo en cada carga conservando el anterior si la carga falla (RF-20), y fijar la versión del triplestore (RNF-05). Además, el sistema se construye y despliega en una máquina limpia con un único comando y se prueba en el CI.

La decisión contribuye a los objetivos OE1 y OE2. El material de partida está en la [sección 4.5 de la arquitectura](../01-arquitectura.md#45-almacenamiento-del-grafo).

¿Qué triplestore usamos?

## Factores de decisión

* Ser un triplestore RDF, como exige el ADR-001.
* Soporte completo de SPARQL 1.1 y del Graph Store Protocol (carga de grafos con nombre por HTTP PUT).
* Licencia abierta y sin limitaciones.
* Arranque rápido y bajo consumo de memoria, para el CI y la máquina de destino.
* Configuración como código e imagen Docker reproducible con versión fijada.
* Documentación y ecosistema amplios.

## Opciones consideradas

* Apache Jena Fuseki (TDB2)
* GraphDB Free
* Oxigraph

## Resultado de la decisión

Se elige la opción "Apache Jena Fuseki (TDB2)", porque es open source, arranca rápido con poca memoria, implementa SPARQL 1.1 y el Graph Store Protocol completos y se configura con un fichero Turtle versionado.

* El dataset se define en `docker/fuseki/config.ttl` (TDB2, con el grafo por defecto como unión de los grafos con nombre) y el servicio `fuseki-init` crea los grafos `<urn:dt:graph:main>` y `<urn:dt:graph:suggestions>` con `init-graphs.rq` (RF-19).
* Los datos se cargan con el Graph Store Protocol (HTTP PUT de Turtle), que reemplaza el grafo entero en una sola operación: si la petición falla, el grafo anterior se mantiene (RF-20).
* La imagen se construye con un Dockerfile propio que descarga la distribución oficial de Apache con versión fijada (RNF-05), y los datos persisten en un volumen Docker.
* No se usa razonador: las relaciones inversas y transitivas se resuelven con *property paths* de SPARQL (`^`, `+`).

Se descarta la opción "GraphDB Free", porque tiene licencia propietaria con limitaciones, consume más memoria y arranca más despacio, y su principal ventaja (el visor) duplica la interfaz que hay que construir igualmente.

Se descarta la opción "Oxigraph", porque no tiene interfaz de administración y su ecosistema y documentación son más reducidos.

Neo4j ya quedó descartado en ADR-001 por no ser RDF.

### Consecuencias

* Bueno, porque la licencia Apache 2.0 no impone restricciones.
* Bueno, porque arranca en segundos y encaja con el CI y con `make all` en una máquina limpia.
* Bueno, porque carga y consultas usan solo estándares.
* Bueno, porque toda la configuración está versionada (Turtle y Dockerfile).
* Malo, porque su interfaz web es básica y la visualización del grafo hay que construirla en la aplicación.
* Malo, porque el endpoint de actualización no tiene autenticación, así que el puerto solo se publica en la máquina local.
* Neutral, porque no incluye versionado del grafo ni diff entre versiones, que quedan fuera de alcance.

### Confirmación

* El servicio `fuseki` de `docker-compose.yml` arranca con la versión fijada y pasa su comprobación de salud.
* El test funcional del cliente (B4) carga un grafo por PUT y lo consulta por SPARQL.
* Los tests funcionales en el CI (B9) se ejecutan contra Fuseki.

## Pros y contras de las opciones

### Apache Jena Fuseki (TDB2)

* Bueno, porque es open source (Apache 2.0).
* Bueno, porque es ligero y rápido de arrancar.
* Bueno, porque implementa SPARQL 1.1 y el Graph Store Protocol completos.
* Bueno, porque se configura en Turtle y se distribuye oficialmente con versión fijada.
* Malo, porque su interfaz de administración es sencilla y no tiene visor de grafos.

### GraphDB Free

* Bueno, porque tiene un visor de grafos y herramientas de administración completas.
* Bueno, porque incluye razonamiento.
* Malo, porque su licencia es propietaria y tiene limitaciones.
* Malo, porque consume más memoria y arranca más despacio, lo que perjudica al CI.
* Neutral, porque su visor no evita construir la interfaz propia.

### Oxigraph

* Bueno, porque es muy rápido y ligero.
* Malo, porque no tiene interfaz de administración.
* Malo, porque su ecosistema y documentación son más reducidos.

## Más información

* La decisión se tomó en la primera versión de la arquitectura (docs/01-arquitectura.md, 26 de noviembre de 2026) y se formalizó como ADR el 6 de diciembre de 2026.
* Requisitos: RF-19, RF-20, RNF-05. Objetivos: OE1, OE2.
* Apache Jena, documentación de *Fuseki* y *TDB2*.
* W3C, *SPARQL 1.1 Query Language* y *SPARQL 1.1 Graph Store HTTP Protocol*.
