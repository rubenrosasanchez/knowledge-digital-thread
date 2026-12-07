# enlazado-explicito Specification

## Purpose

Permite fijar los enlaces de trazabilidad que ya declaran los artefactos (`satisfy`, `verify` y las etiquetas de requisito) y avisar de los que apuntan a un identificador inexistente, de lo que declara el modelo SysML y no existe y de los identificadores repetidos, para que el defecto se corrija en el fichero de origen en vez de entrar en el grafo.

## Requirements

### Requirement: Enlaces explícitos con los dos extremos existentes
El sistema SHALL conservar cada enlace explícito cuyo origen y cuyo destino son identificadores de artefactos leídos, sea cual sea el formato de donde sale: `satisfy` y `verify` de SysML v2 y etiquetas de requisito de Gherkin. Un enlace declarado varias veces SHALL conservarse una sola vez, con la procedencia de la primera declaración, y el orden de entrada SHALL mantenerse.

#### Scenario: Enlaces de un modelo y de unas pruebas
- **GIVEN** un modelo SysML v2 con `satisfy autonomia by battery;` y `verify autonomia;` en la prueba `TC-07`, y un escenario `TC-01` de Gherkin etiquetado con `@REQ-001`
- **AND** los requisitos `REQ-001` y `REQ-002`, las partes del modelo y los casos de prueba `TC-01` y `TC-07`
- **WHEN** se resuelven los enlaces
- **THEN** se conservan `REQ-001` satisfecho por `PART-Battery`, `TC-07` valida `REQ-001` y `TC-01` valida `REQ-001`
- **AND** no hay avisos

#### Scenario: Caso de estudio
- **GIVEN** los tres ficheros de la versión sin defectos del caso de estudio, y los de la versión con defectos
- **WHEN** se resuelven los enlaces de cada versión
- **THEN** los enlaces conservados son exactamente los marcados como explícitos para esa versión en `data/ground-truth.csv`: 29 en la versión sin defectos y 20 en la que tiene defectos
- **AND** no hay avisos

#### Scenario: Enlace declarado varias veces
- **GIVEN** que `TC-01` valida `REQ-001` se declara en el modelo y en una etiqueta
- **WHEN** se resuelven los enlaces
- **THEN** se conserva un único enlace, con el fichero y la línea de la primera declaración

### Requirement: Aviso de las referencias rotas
Si un enlace explícito apunta a un identificador que no existe, el sistema SHALL descartar el enlace y registrar un aviso que indique el fichero y la línea donde se declaró, el identificador que falta y el extremo del enlace al que corresponde. El aviso SHALL devolverse a quien llama y registrarse en el log con nivel `WARNING`. Un enlace roto no SHALL impedir conservar los demás.

#### Scenario: Etiqueta de un requisito inexistente
- **GIVEN** un escenario `TC-01` de Gherkin etiquetado con `@REQ-001` y unos requisitos entre los que no está `REQ-001`
- **WHEN** se resuelven los enlaces
- **THEN** no se conserva el enlace
- **AND** hay un aviso con el fichero y la línea de la etiqueta, el identificador `REQ-001` y el extremo «destino»

#### Scenario: Satisfy hacia un requisito inexistente
- **GIVEN** un modelo con `satisfy alcance by radio;` cuyo requisito es `REQ-002`, y unos requisitos entre los que no está `REQ-002`
- **WHEN** se resuelven los enlaces
- **THEN** no se conserva ese enlace y sí los demás
- **AND** hay un aviso con el fichero y la línea del `satisfy`, el identificador `REQ-002` y el extremo «origen»

#### Scenario: Faltan los dos extremos
- **GIVEN** un enlace de `TC-09` a `REQ-009` y ningún artefacto
- **WHEN** se resuelven los enlaces
- **THEN** hay dos avisos: uno por `TC-09` (origen) y otro por `REQ-009` (destino)

#### Scenario: Registro en el log
- **GIVEN** un enlace roto declarado en `pruebas/vuelo.feature`, línea 4
- **WHEN** se resuelven los enlaces
- **THEN** se registra un mensaje de nivel `WARNING` que contiene `pruebas/vuelo.feature:4` y el identificador que falta

### Requirement: Aviso de lo que declara el modelo SysML y no existe
Si el modelo SysML declara un requisito o una prueba que no existe entre los artefactos leídos de ReqIF y de Gherkin, el sistema SHALL registrar un aviso con el identificador, aunque ningún enlace lo use. El aviso SHALL devolverse a quien llama y registrarse en el log con nivel `WARNING`. Si un enlace ya avisa de ese identificador, el aviso de la declaración NO SHALL repetirse.

#### Scenario: Requisito declarado en SysML que no existe en ReqIF
- **GIVEN** un modelo SysML que declara `REQ-001` y `REQ-002`, y unos requisitos entre los que no está `REQ-002`
- **WHEN** se resuelven los enlaces indicando los identificadores declarados por el modelo
- **THEN** hay un aviso por `REQ-002` sin enlace asociado

#### Scenario: Prueba declarada en SysML que nadie enlaza
- **GIVEN** una prueba `TC-09` declarada por el modelo, sin ningún `verify`, y ningún caso de prueba `TC-09` en Gherkin
- **WHEN** se resuelven los enlaces
- **THEN** hay un aviso por `TC-09`

#### Scenario: Identificador ya avisado por un enlace
- **GIVEN** un modelo que declara `REQ-002` y tiene `satisfy alcance by radio;`, y unos requisitos entre los que no está `REQ-002`
- **WHEN** se resuelven los enlaces
- **THEN** hay un único aviso por `REQ-002`, el del `satisfy` con su fichero y su línea

### Requirement: Aviso de identificadores repetidos
Si dos artefactos tienen el mismo identificador, el sistema SHALL devolver un aviso con el identificador y el lugar de los dos artefactos, y registrarlo en el log con nivel `WARNING`. El sistema NO SHALL descartar ningún artefacto: lo decide quien llama.

#### Scenario: Prueba repetida en dos ficheros
- **GIVEN** un caso de prueba `TC-01` en `pruebas/a.feature` línea 3 y otro `TC-01` en `pruebas/b.feature` línea 8
- **WHEN** se resuelven los enlaces
- **THEN** hay un aviso de duplicado con `TC-01` y los dos lugares
- **AND** se registra un mensaje de nivel `WARNING`

#### Scenario: Caso de estudio sin repetidos
- **GIVEN** los tres ficheros de cada versión del caso de estudio
- **WHEN** se resuelven los enlaces indicando los identificadores declarados por el modelo
- **THEN** no hay avisos de referencias rotas ni de duplicados
