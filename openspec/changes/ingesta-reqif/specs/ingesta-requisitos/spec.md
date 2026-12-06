# Spec Delta

## Purpose

Permite incorporar al hilo digital los requisitos exportados por herramientas de gestión de requisitos en formato ReqIF, conservando su identidad y su procedencia.

## ADDED Requirements

### Requirement: Lectura de requisitos desde ReqIF
El sistema SHALL leer un fichero ReqIF válido y producir un requisito por cada `SpecObject`, con su identificador, título y texto.

#### Scenario: Fichero con varios requisitos
- **GIVEN** un fichero ReqIF con tres `SpecObject` de tipo requisito
- **WHEN** se ingiere el fichero
- **THEN** el sistema devuelve tres requisitos con el identificador, el título y el texto de cada `SpecObject`

### Requirement: Identificadores estables
El sistema SHALL asignar a cada requisito un identificador derivado de su identificador en el fichero ReqIF, de modo que ingerir dos veces el mismo fichero produzca los mismos identificadores.

#### Scenario: Reingesta del mismo fichero
- **WHEN** se ingiere dos veces el mismo fichero ReqIF
- **THEN** los identificadores de los requisitos obtenidos son idénticos en ambas ingestas

### Requirement: Procedencia de los requisitos
El sistema SHALL registrar en cada requisito el fichero del que procede, con la ruta tal como se indicó al ingerirlo y con `/` como separador, de modo que el resultado no dependa de la máquina. Quien invoca el lector indica la ruta relativa al repositorio.

#### Scenario: Ruta del fichero
- **GIVEN** el fichero `data/requisitos.reqif`
- **WHEN** se ingiere el fichero, también en Windows
- **THEN** la procedencia de cada requisito es `data/requisitos.reqif`

### Requirement: Errores de formato localizados
El sistema MUST notificar cada elemento mal formado indicando el fichero y el identificador afectados, y SHALL seguir procesando el resto de requisitos válidos.

#### Scenario: Un requisito sin identificador
- **GIVEN** un fichero ReqIF con dos requisitos válidos y uno sin identificador
- **WHEN** se ingiere el fichero
- **THEN** el sistema devuelve los dos requisitos válidos
- **AND** notifica un error que indica el fichero y la posición del elemento sin identificador

#### Scenario: Fichero que no es XML
- **WHEN** se ingiere un fichero que no es XML bien formado
- **THEN** el sistema MUST rechazarlo con un error que indica el fichero, sin devolver requisitos
