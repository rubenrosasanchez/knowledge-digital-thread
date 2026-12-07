# validacion-trazabilidad Specification

## Purpose

Permite detectar los huecos de trazabilidad del hilo digital (requisitos sin satisfacer, requisitos sin verificar y pruebas huérfanas) con shapes SHACL y presentarlos en un informe legible que no impide cargar los datos.

## Requirements

### Requirement: Requisitos sin satisfacer
El sistema SHALL señalar con la shape `RequirementSatisfiedShape` cada `oslc_rm:Requirement` que no tiene ningún `oslc_rm:satisfiedBy`, con el mensaje "El requisito no tiene ninguna parte que lo satisfaga.".

#### Scenario: Grafo de ejemplo con un requisito sin satisfacer
- **GIVEN** el grafo de ejemplo, en el que ninguna parte satisface REQ-004
- **WHEN** se valida el grafo
- **THEN** el informe señala con `RequirementSatisfiedShape` exactamente el requisito REQ-004

### Requirement: Requisitos sin verificar
El sistema SHALL señalar con la shape `RequirementVerifiedShape` cada `oslc_rm:Requirement` que no es objeto de ningún `oslc_qm:validatesRequirement`, con el mensaje "Ningún caso de prueba valida el requisito.".

#### Scenario: Grafo de ejemplo con un requisito sin verificar
- **GIVEN** el grafo de ejemplo, en el que ninguna prueba valida REQ-005
- **WHEN** se valida el grafo
- **THEN** el informe señala con `RequirementVerifiedShape` exactamente el requisito REQ-005

### Requirement: Pruebas huérfanas
El sistema SHALL señalar con la shape `TestCaseLinkedShape` cada `oslc_qm:TestCase` que no tiene ningún `oslc_qm:validatesRequirement`, con el mensaje "El caso de prueba no valida ningún requisito.".

#### Scenario: Grafo de ejemplo con una prueba huérfana
- **GIVEN** el grafo de ejemplo, en el que TC-12 no valida ningún requisito
- **WHEN** se valida el grafo
- **THEN** el informe señala con `TestCaseLinkedShape` exactamente la prueba TC-12

### Requirement: Informe no bloqueante
El sistema SHALL devolver las violaciones como un informe con la shape, el identificador del artefacto y el mensaje de cada una, y MUST NOT lanzar una excepción ni modificar el grafo cuando hay violaciones.

#### Scenario: Grafo con huecos
- **GIVEN** un grafo con huecos de trazabilidad
- **WHEN** se valida el grafo
- **THEN** el sistema devuelve una violación por hueco sin lanzar excepción
- **AND** el grafo conserva las mismas tripletas

#### Scenario: Grafo sin huecos
- **GIVEN** un grafo en el que todo requisito está satisfecho y verificado y toda prueba valida un requisito
- **WHEN** se valida el grafo
- **THEN** el informe está vacío

### Requirement: Violaciones del caso de estudio
El sistema SHALL dar sobre el caso de estudio exactamente las violaciones de `data/referencia/violaciones-shacl-esperadas.csv`.

#### Scenario: Caso de estudio con defectos
- **GIVEN** el grafo de la versión con defectos del caso de estudio
- **WHEN** se valida el grafo
- **THEN** el informe contiene exactamente las 8 violaciones esperadas, con su shape, nodo y mensaje

#### Scenario: Caso de estudio sin defectos
- **GIVEN** el grafo de la versión sin defectos del caso de estudio
- **WHEN** se valida el grafo
- **THEN** el informe está vacío
