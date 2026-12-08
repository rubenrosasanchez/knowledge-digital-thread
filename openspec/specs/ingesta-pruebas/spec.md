# ingesta-pruebas Specification

## Purpose

Permite incorporar al hilo digital los casos de prueba escritos en Gherkin, conservando su identidad, los requisitos que validan según sus etiquetas y el lugar del fichero del que proceden.

## Requirements

### Requirement: Lectura de casos de prueba desde Gherkin
El sistema SHALL leer un fichero `.feature` y producir un caso de prueba por cada escenario o esquema de escenario, con el identificador `TC-…` con el que empieza su nombre y el resto del nombre como título.

#### Scenario: Escenarios etiquetados y sin etiquetar
- **GIVEN** un fichero `.feature` con un escenario `TC-01` etiquetado con `@REQ-001` y un escenario `TC-02` sin etiquetas
- **WHEN** se lee el fichero
- **THEN** el sistema devuelve los casos de prueba `TC-01` y `TC-02` con sus títulos
- **AND** un único enlace de validación, de `TC-01` a `REQ-001`

#### Scenario: Esquema de escenario y regla
- **GIVEN** un fichero con un esquema de escenario con dos filas de ejemplos y un escenario dentro de una regla
- **WHEN** se lee el fichero
- **THEN** el sistema devuelve un caso de prueba por el esquema y otro por el escenario de la regla

### Requirement: Enlaces desde las etiquetas de requisito
El sistema SHALL crear un enlace de validación del caso de prueba al requisito por cada etiqueta `@REQ-…` distinta del escenario, de su regla o de su característica. Las demás etiquetas SHALL ignorarse.

#### Scenario: Etiquetas heredadas
- **GIVEN** una característica etiquetada con `@REQ-100` y un escenario `TC-01` etiquetado con `@REQ-001`
- **WHEN** se lee el fichero
- **THEN** `TC-01` valida `REQ-100` y `REQ-001`

#### Scenario: Otras etiquetas
- **GIVEN** un escenario con las etiquetas `@REQ-002` y `@wip`
- **WHEN** se lee el fichero
- **THEN** solo se crea el enlace al requisito `REQ-002`

#### Scenario: Procedencia
- **WHEN** se lee un fichero indicando su ruta (p. ej. `data/sin-defectos/pruebas/vuelo.feature`)
- **THEN** cada caso de prueba indica esa ruta y la línea de su escenario
- **AND** cada enlace indica esa ruta y la línea de su etiqueta

#### Scenario: Caso de estudio del dron
- **WHEN** se leen los ficheros `.feature` de cada versión del caso de estudio
- **THEN** se obtienen los casos de prueba `TC-01` a `TC-10`
- **AND** los enlaces de validación coinciden con los explícitos de `data/ground-truth.csv` para esa versión

### Requirement: Errores de lectura localizados
El sistema MUST rechazar un fichero que no pueda interpretar con un error que indique el fichero, la línea y el motivo, sin devolver casos de prueba de ese fichero.

#### Scenario: Error de sintaxis
- **WHEN** se lee un fichero `.feature` con una línea que no es Gherkin válido
- **THEN** el sistema lanza un error con el fichero, la línea y el motivo

#### Scenario: Escenario sin identificador
- **GIVEN** un escenario cuyo nombre no empieza por un identificador `TC-…` válido
- **WHEN** se lee el fichero
- **THEN** el sistema lanza un error con el fichero, la línea del escenario y su nombre

#### Scenario: Etiqueta de requisito mal formada
- **GIVEN** un escenario con la etiqueta `@REQ-`
- **WHEN** se lee el fichero
- **THEN** el sistema lanza un error con el fichero, la línea de la etiqueta y la etiqueta

#### Scenario: Identificador repetido
- **GIVEN** dos escenarios con el mismo identificador en el mismo fichero
- **WHEN** se lee el fichero
- **THEN** el sistema lanza un error con la línea del segundo que indica la línea del primero

#### Scenario: Fichero que no está en UTF-8
- **WHEN** se lee un fichero que no está codificado en UTF-8
- **THEN** el sistema lanza un error con el fichero y la línea del primer carácter que no se puede leer
