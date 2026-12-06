---
status: "aceptado"
date: 2026-11-26
type: "patrón"
tags:
  - "enlazado"
  - "IA generativa"
  - "OE1"
  - "OE2"
  - "RF-12"
  - "RF-14"
  - "RF-15"
---

# ADR-004: Enlazado híbrido con enlaces explícitos y sugerencias de IA en un grafo separado

## Contexto y planteamiento del problema

Parte de las relaciones entre artefactos ya está escrita en las fuentes: `satisfy … by …` en SysML v2 y las etiquetas `@REQ-xxx` en Gherkin. Pero en un proyecto real hay artefactos sin enlace (por ejemplo, una prueba sin etiqueta), y esos huecos son los que el hilo digital debe ayudar a cerrar. El enunciado pide usar IA generativa (OpenSpec o GitHub Copilot SDK).

Hay que decidir cómo se proponen enlaces para los artefactos sin enlace explícito (RF-12), dónde se guardan mientras nadie los revisa (RF-14) y qué pasa cuando no hay credenciales del servicio de IA (RF-15). La decisión contribuye a los objetivos OE1 y OE2. El material de partida está en la [sección 4.4 de la arquitectura](../01-arquitectura.md#44-enlazado-de-artefactos).

¿Cómo combinamos los enlaces deterministas con los propuestos por la IA sin comprometer la fiabilidad del grafo validado?

## Factores de decisión

* La IA no debe modificar el grafo validado sin aprobación humana.
* Hay que poder auditar las sugerencias y medir su precisión para la evaluación.
* El Copilot SDK es una herramienta de referencia del enunciado; otras APIs necesitan aprobación del profesor.
* El sistema completo debe funcionar sin credenciales y los tests deben ser deterministas.
* La respuesta del LLM debe poder validarse y probarse.

## Opciones consideradas

* Enlazado híbrido con grafo `suggestions` separado
* IA escribiendo directamente en el grafo `main`
* Otra API de LLM o LLM integrado en el triplestore

## Resultado de la decisión

Se elige la opción "Enlazado híbrido con grafo `suggestions` separado", porque aprovecha la IA para cerrar huecos sin poner en riesgo el grafo validado, permite medir su precisión y funciona sin credenciales.

* **Fase A, enlaces explícitos.** Se resuelven `satisfy … by …` y las etiquetas `@REQ-xxx`. Las referencias a identificadores inexistentes se registran como avisos.
* **Fase B, enlaces sugeridos.** Para los artefactos sin enlace se construyen los pares candidatos (requisito × parte y requisito × prueba) y se envían por lotes al LLM con el GitHub Copilot SDK (RF-12). La respuesta es JSON validado contra un esquema (relación, confianza entre 0 y 1 y justificación); las respuestas mal formadas se descartan y se registran.
* Cada sugerencia se guarda como `dt:SuggestedLink` solo en el grafo `suggestions` con estado `pending` (RF-14). Al aceptarla en la interfaz se copia a `main`.
* Sin credenciales se cargan las sugerencias precalculadas de `data/suggestions.ttl` (RF-15).
* En los tests, la interfaz `LinkSuggester` se sustituye por un doble con respuestas grabadas.

Se descarta la opción "IA escribiendo directamente en el grafo `main`", porque los errores del LLM contaminarían el grafo validado y no se podría medir su precisión por separado.

Se descarta la opción "Otra API de LLM o LLM integrado en el triplestore", porque requiere aprobación previa del profesor y, en el caso de GraphDB, acopla la IA al almacén (ver ADR-002).

### Consecuencias

* Bueno, porque el grafo `main` solo contiene enlaces deterministas o aprobados por una persona.
* Bueno, porque las sugerencias son auditables y su precisión se mide contra `data/ground-truth.csv`.
* Bueno, porque el sistema funciona sin credenciales y los tests no gastan cuota y corren en el CI.
* Bueno, porque se usa una herramienta de IA ya aprobada por el enunciado.
* Malo, porque hay que mantener dos grafos y el flujo de aceptar o rechazar en la interfaz.
* Malo, porque la calidad de las sugerencias depende del modelo y del prompt.
* Malo, porque las sugerencias precalculadas hay que regenerarlas si cambia el caso de estudio.

### Confirmación

* Tests unitarios con el doble de `LinkSuggester` que comprueban que las respuestas mal formadas se descartan (E2).
* Tests que comprueban que una sugerencia nueva solo aparece en `suggestions` con estado `pending` y que solo las aceptadas pasan a `main` (E7).
* Ejecución de `dt suggest` sin credenciales, que debe cargar `data/suggestions.ttl` (E4).
* Scripts de evaluación que calculan la precisión frente a `data/ground-truth.csv` (A13).

## Pros y contras de las opciones

### Enlazado híbrido con grafo `suggestions` separado

* Bueno, porque usa la IA donde aporta valor sin poner en riesgo el grafo validado.
* Bueno, porque es auditable y medible.
* Bueno, porque funciona sin credenciales.
* Malo, porque tiene más piezas: dos grafos, esquema JSON, doble de pruebas y pantalla de revisión.

### IA escribiendo directamente en el grafo `main`

* Bueno, porque el usuario tiene menos pasos.
* Malo, porque los errores del LLM contaminan el grafo validado.
* Malo, porque no se puede medir la precisión de la IA por separado.

### Otra API de LLM o LLM integrado en el triplestore

* Bueno, porque son técnicamente válidas.
* Malo, porque requieren aprobación previa del profesor.
* Malo, porque el LLM integrado en GraphDB acopla la IA al almacén.

## Más información

* La decisión se tomó en la primera versión de la arquitectura (docs/01-arquitectura.md, 26 de noviembre de 2026) y se formalizó como ADR el 6 de diciembre de 2026.
* Requisitos: RF-12, RF-14, RF-15. Objetivos: OE1, OE2.
* GitHub, documentación del *Copilot SDK*.
* *JSON Schema*.
