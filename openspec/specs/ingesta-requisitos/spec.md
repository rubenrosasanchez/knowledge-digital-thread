# ingesta-requisitos Specification

## Purpose

Permite incorporar al hilo digital los requisitos exportados por herramientas de gestión de requisitos en formato ReqIF 1.2, conservando su identidad y el lugar del fichero del que proceden.

## Requirements

### Requirement: Lectura de requisitos desde ReqIF
El sistema SHALL leer un fichero ReqIF 1.2 válido y producir un requisito por cada `SPEC-OBJECT`, con el identificador (`ReqIF.ForeignID`), el título (`ReqIF.Name`) y el texto (`ReqIF.Text`) del fichero.

#### Scenario: Fichero con varios requisitos
- **GIVEN** un fichero ReqIF con tres `SPEC-OBJECT` de tipo requisito
- **WHEN** se ingiere el fichero
- **THEN** el sistema devuelve tres requisitos con el identificador, el título y el texto de cada `SPEC-OBJECT`

#### Scenario: Caso de estudio
- **WHEN** se ingiere el fichero `requisitos.reqif` de cualquiera de las dos versiones del caso de estudio
- **THEN** el sistema devuelve sus 10 requisitos, con los mismos identificadores que `data/ground-truth.csv`

#### Scenario: Requisito sin texto
- **GIVEN** un `SPEC-OBJECT` sin valor para `ReqIF.Text`
- **WHEN** se ingiere el fichero
- **THEN** el requisito se devuelve con el texto vacío

### Requirement: Identificadores estables
El sistema SHALL tomar el identificador de cada requisito del atributo `ReqIF.ForeignID`, y no del `IDENTIFIER` del `SPEC-OBJECT`, de modo que ingerir dos veces el mismo fichero produzca los mismos identificadores.

#### Scenario: Reingesta del mismo fichero
- **WHEN** se ingiere dos veces el mismo fichero ReqIF
- **THEN** los identificadores de los requisitos obtenidos son idénticos en ambas ingestas

#### Scenario: IDENTIFIER generado por la herramienta
- **GIVEN** un `SPEC-OBJECT` con un UUID como `IDENTIFIER` y `REQ-005` como `ReqIF.ForeignID`
- **WHEN** se ingiere el fichero
- **THEN** el requisito obtenido tiene el identificador `REQ-005`

### Requirement: Procedencia de cada requisito
El sistema SHALL registrar en cada requisito el fichero y la línea del `SPEC-OBJECT` del que procede. El fichero se guarda con la ruta tal como se indicó al ingerirlo y con `/` como separador, de modo que el resultado no dependa de la máquina; quien invoca el lector indica la ruta relativa al repositorio.

#### Scenario: Ruta del fichero
- **GIVEN** el fichero `data/sin-defectos/requisitos.reqif`
- **WHEN** se ingiere el fichero con esa ruta relativa, también escrita con `\` como en Windows
- **THEN** la procedencia de cada requisito es `data/sin-defectos/requisitos.reqif`

#### Scenario: Línea del SPEC-OBJECT
- **WHEN** se ingiere un fichero ReqIF
- **THEN** cada requisito indica el fichero y la línea en la que empieza su `SPEC-OBJECT`

### Requirement: Errores de lectura localizados
El sistema MUST rechazar un fichero que no pueda interpretar con un error que indique el fichero, la línea y el motivo, sin devolver requisitos.

#### Scenario: Fichero que no es XML
- **WHEN** se ingiere un fichero que no es XML bien formado
- **THEN** el sistema MUST rechazarlo con un error que indica el fichero, la línea y el motivo

#### Scenario: Documento que no cumple el esquema de ReqIF 1.2
- **GIVEN** un fichero cuya raíz no es `REQ-IF` del espacio de nombres de ReqIF o que incumple su esquema (por ejemplo, un `SPEC-OBJECT` sin `IDENTIFIER`)
- **WHEN** se ingiere el fichero
- **THEN** el sistema MUST rechazarlo con un error que indica el fichero, la línea del elemento que incumple el esquema y el motivo

#### Scenario: Un requisito sin identificador
- **GIVEN** un fichero ReqIF con un `SPEC-OBJECT` sin valor para `ReqIF.ForeignID`
- **WHEN** se ingiere el fichero
- **THEN** el sistema MUST rechazarlo con un error que indica el fichero, la línea de ese `SPEC-OBJECT` y el atributo que falta

#### Scenario: Identificador fuera de la convención o repetido
- **GIVEN** un fichero ReqIF con un `ReqIF.ForeignID` que no empieza por `REQ-` o que ya tiene otro `SPEC-OBJECT`
- **WHEN** se ingiere el fichero
- **THEN** el sistema MUST rechazarlo con un error que indica el fichero, la línea del `SPEC-OBJECT` y el motivo (la convención incumplida o la línea donde se declaró antes)
