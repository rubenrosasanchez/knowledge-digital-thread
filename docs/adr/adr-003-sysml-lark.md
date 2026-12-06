---
status: "aceptado"
date: 2026-11-26
type: "tecnología"
tags:
  - "SysML v2"
  - "parsers"
  - "OE1"
  - "OE3"
  - "RF-02"
  - "RF-04"
---

# ADR-003: Subconjunto de SysML v2 textual con gramática propia en Lark

## Contexto y planteamiento del problema

El modelo lógico del sistema se escribe en SysML v2 con notación textual (`.sysml`), porque es el estándar actual de MBSE y, al ser texto, se versiona en Git. De ese modelo salen las partes (`part`) y los enlaces explícitos entre requisitos y partes (`satisfy`) y entre requisitos y pruebas (`verify`). El objetivo del hilo digital es la trazabilidad, no la simulación ni el análisis del sistema, así que solo necesita unas pocas construcciones del lenguaje.

Hay que decidir cómo se lee ese fichero en Python (RF-02) y cómo se informa de los errores (RF-04), y qué parte de SysML v2 se admite. La decisión contribuye a los objetivos OE1 y OE3. El material de partida está en la [sección 4.2 de la arquitectura](../01-arquitectura.md#42-ingesta-parsers).

¿Qué subconjunto de SysML v2 admitimos y con qué herramienta lo leemos para que el parser sea ligero, fácil de probar y fiel al estándar en lo que cubre?

## Factores de decisión

* Debe funcionar en Python y en el CI, sin Java ni servidores adicionales (ADR-005).
* Los errores deben indicar el fichero, la línea y el motivo (RF-04).
* El subconjunto debe bastar para extraer partes, requisitos referenciados y enlaces de satisfacción y de verificación.
* Todo modelo escrito con este subconjunto debe ser SysML v2 sintácticamente válido, para no inventar un lenguaje propio.
* Debe poder probarse con tests unitarios y con el caso de estudio.

## Opciones consideradas

* Gramática propia con Lark sobre un subconjunto
* SysML v2 Pilot Implementation
* API REST de SysML v2
* Expresiones regulares

## Resultado de la decisión

Se elige la opción "Gramática propia con Lark sobre un subconjunto", porque es una dependencia de Python puro, cabe en el CI, permite errores con línea y deja el alcance documentado y acotado.

**Subconjunto admitido.** La gramática está en `src/dt/ingest/grammar.lark` y el parser en `src/dt/ingest/sysml_parser.py`.

| Construcción | Ejemplo | Qué produce |
|---|---|---|
| `package` | `package Dron { … }` | Agrupa elementos y puede anidarse. No produce nada por sí mismo. |
| `part def` | `part def <'PART-Tipo'> Tipo;` | Una `Part` si lleva nombre corto. Sin nombre corto es solo un tipo y no se traza. |
| `part` | `part <'PART-Battery'> battery;` | Una `Part`, con el nombre corto como identificador y el nombre como título. |
| `requirement` | `requirement <'REQ-001'> autonomia;` | Una referencia al requisito. Su texto vive en el fichero ReqIF, no aquí. |
| `satisfy … by …` | `satisfy autonomia by battery;` | Un enlace `satisfiedBy` del requisito a la parte. |
| `verification` | `verification <'TC-07'> pruebaAutonomia { objective { verify autonomia; } }` | Una referencia a la prueba y, por cada `verify` de su objetivo, un enlace `validatesRequirement` de la prueba al requisito. El escenario completo vive en el fichero Gherkin. |

**Identificadores.** Cada elemento trazable lleva su identificador en el nombre corto de SysML v2 (`<'PART-Battery'>`), que es la convención de `src/dt/model.py`. Una `part`, un `requirement` o una `verification` sin nombre corto es un error, porque no se podría trazar. El prefijo debe corresponder al tipo (`PART-`, `REQ-` y `TC-`).

**Referencias.** En `satisfy` y `verify`, cada extremo es un nombre declarado en el fichero (`battery`, `autonomia`). Los nombres pueden declararse después de usarse. El parser no escribe nunca un nombre corto como referencia, porque en la gramática de SysML v2 la forma `<'ID'>` solo existe en las declaraciones. Que el requisito o la prueba declarados aquí existan de verdad en ReqIF y en Gherkin lo comprueba la resolución de enlaces (RF-11), no el parser.

**`verify`.** Sigue la forma del estándar: la prueba es un caso de verificación (`verification`) y los requisitos que verifica se declaran en su `objective` con `verify`. Un `verify` fuera de un caso de verificación es un error de sintaxis. El caso de verificación aporta el identificador de la prueba y los enlaces, no el objeto `TestCase`, que sale del escenario de Gherkin.

**Validación contra el estándar.** El 6 de diciembre de 2026 se comprobó el subconjunto de dos formas:

* Contra la gramática Xtext oficial del Pilot Implementation (`SysML.xtext`): `part def`, `part`, `requirement`, `satisfy … by …` y `verification` con `objective` y `verify` son válidos, con `subject` opcional.
* Ejecutando el Pilot Implementation (kernel de Jupyter 0.63.1, versión 2026-09.1) sobre un modelo con todas las construcciones del subconjunto y sobre los dos modelos del caso de estudio (`data/sin-defectos/modelo.sysml` y `data/con-defectos/modelo.sysml`), que se leyeron sin errores de sintaxis ni de resolución de nombres. El mismo programa rechazó `verify` fuera de un caso de verificación, la forma antigua `verify … by …`, un nombre corto escrito como referencia (`<'REQ-001'>`) y un nombre sin declarar.

**Limitación: palabras reservadas.** El parser no conoce las palabras reservadas de SysML v2, así que acepta nombres que el estándar rechaza. La ejecución del Pilot Implementation lo mostró con `frame`, que es una palabra reservada y no puede ser el nombre de una parte; por eso la parte `PART-Frame` del caso de estudio se llama `airframe`. Quien escriba un modelo debe evitar las palabras reservadas del lenguaje.

**Referencias por nombre corto.** El Pilot Implementation acepta como referencia un nombre corto escrito como nombre sin restringir (`satisfy 'REQ-001' by battery;`). El subconjunto actual no lo admite, y se podría añadir si hiciera falta referenciar requisitos por su identificador.

**Errores.** Todo fallo (de sintaxis o de significado, como un nombre sin declarar o un identificador con el prefijo equivocado) lanza `SysmlParseError` con el fichero, la línea y el motivo en español (RF-04). El parser se detiene en el primer error.

**Fuera del subconjunto:** cuerpos de partes, tipado (`:`), atributos, puertos, acciones, estados, conectores, restricciones, nombres cualificados y nombres entre comillas simples.

Se descarta la opción "SysML v2 Pilot Implementation", porque está completa pero es Java sobre Eclipse y es demasiado pesada para el CI.

Se descarta la opción "API REST de SysML v2", porque obliga a desplegar otro servidor con su base de datos.

Se descarta la opción "Expresiones regulares", porque son frágiles ante cualquier variación de formato y no dan errores con línea y motivo de forma natural.

### Consecuencias

* Bueno, porque el parser es pequeño, en Python puro y se ejecuta en el CI sin servicios.
* Bueno, porque los errores indican el fichero, la línea y el motivo.
* Bueno, porque el subconjunto está acotado y documentado, y cualquier ampliación es una decisión explícita.
* Malo, porque un modelo que use construcciones fuera del subconjunto no se puede leer.
* Malo, porque hay que mantener una gramática propia si el subconjunto crece.
* Malo, porque el parser no conoce las palabras reservadas de SysML v2 y acepta nombres que el estándar rechaza.
* Malo, porque un caso de verificación aparece dos veces, en el modelo con su nombre corto y en Gherkin con su escenario, y hay que mantener el mismo identificador en ambos.
* Malo, porque el parser se detiene en el primer error y quien escribe el modelo los corrige de uno en uno.

### Confirmación

* Tests unitarios (`tests/unit/test_sysml_parser.py`) con un modelo que contiene todas las construcciones del subconjunto y comprueban las partes y los enlaces obtenidos (RF-02).
* Tests con el caso de estudio, con y sin defectos, que comparan los enlaces `satisfy` con la verdad conocida de `data/ground-truth.csv` (RF-02).
* Tests con ficheros mal formados que comprueban que cada error incluye el fichero, la línea y el motivo (RF-04).

## Pros y contras de las opciones

### Gramática propia con Lark sobre un subconjunto

* Bueno, porque es ligera, en Python puro y fácil de probar.
* Bueno, porque el subconjunto basta para la trazabilidad.
* Bueno, porque permite controlar los mensajes de error.
* Malo, porque no cubre todo el lenguaje.
* Malo, porque la gramática es código propio que mantener.

### SysML v2 Pilot Implementation

* Bueno, porque es la implementación de referencia y cubre el lenguaje completo.
* Malo, porque es Java sobre Eclipse y es demasiado pesada para el CI.
* Malo, porque rompe el principio de un único lenguaje (ADR-005).

### API REST de SysML v2

* Bueno, porque es el mecanismo estándar para acceder a modelos SysML v2.
* Malo, porque exige desplegar otro servidor con su base de datos.
* Malo, porque los modelos del caso de estudio son ficheros de texto y no hacen falta.

### Expresiones regulares

* Bueno, porque no necesitan dependencias.
* Malo, porque son frágiles ante cualquier variación de formato.
* Malo, porque no gestionan bien los bloques anidados ni los comentarios, y los errores no indican línea ni motivo de forma natural.

## Más información

* La decisión se tomó en la primera versión de la arquitectura (docs/01-arquitectura.md, 26 de noviembre de 2026) y se formalizó como ADR el 6 de diciembre de 2026, junto con la gramática.
* Requisitos: RF-02, RF-04. Objetivos: OE1, OE3.
* OMG, *SysML v2 Release* (repositorio `Systems-Modeling/SysML-v2-Release`) y su gramática Xtext en `Systems-Modeling/SysML-v2-Pilot-Implementation` (`SysML.xtext`).
* Lark, *a parsing toolkit for Python*.
