# enlazado-sugerido Specification

## Purpose

Permite proponer con IA los enlaces de trazabilidad que no declaran los artefactos, para que una persona los revise, sin que el grafo validado cambie hasta que los acepte.

## Requirements

### Requirement: Sugerencias para los pares sin enlace explícito
El sistema SHALL proponer, con el GitHub Copilot SDK, enlaces `satisfiedBy` entre requisitos y partes y `validatesRequirement` entre pruebas y requisitos para los pares que no tienen enlace explícito. Cada sugerencia SHALL indicar la relación, una confianza en el intervalo [0, 1] y una justificación. Ninguna sugerencia SHALL afectar a un par ya enlazado de forma explícita.

#### Scenario: Sugerencias de los dos tipos
- **GIVEN** los requisitos `REQ-001` y `REQ-002`, las partes `PART-Battery` y `PART-Motors` y la prueba `TC-01`, sin enlaces explícitos
- **AND** un modelo que responde que `PART-Battery` satisface `REQ-001` y que `TC-01` valida `REQ-001`
- **WHEN** se piden las sugerencias
- **THEN** se obtienen esas dos sugerencias, cada una con su confianza y su justificación
- **AND** se ha enviado un lote por requisito

#### Scenario: Par ya enlazado
- **GIVEN** el enlace explícito de `REQ-001` a `PART-Battery`
- **AND** un modelo que sugiere ese mismo enlace y el de `REQ-001` a `PART-Motors`
- **WHEN** se piden las sugerencias
- **THEN** solo se obtiene la de `PART-Motors` y se registra que la otra no es un candidato

### Requirement: Respuestas mal formadas
Si la respuesta de un lote no es JSON o no cumple `SUGGESTION_RESPONSE_SCHEMA`, el sistema SHALL descartar la respuesta entera y registrar el motivo, sin afectar a los demás lotes. Si fallan todas las llamadas al modelo, el sistema SHALL tratarlo como servicio no disponible.

#### Scenario: Un lote fuera de esquema
- **GIVEN** un lote de `REQ-002` cuya respuesta tiene una confianza de 1.5 y un lote de `REQ-001` con una respuesta válida
- **WHEN** se piden las sugerencias
- **THEN** solo entran las sugerencias de `REQ-001`
- **AND** se registra que la respuesta no cumple el esquema

#### Scenario: Respuesta que no es JSON
- **GIVEN** un modelo que responde con texto libre
- **WHEN** se piden las sugerencias
- **THEN** no entra ninguna sugerencia de ese lote y se registra que el JSON es inválido

### Requirement: Sugerencias pendientes en el grafo suggestions
El sistema SHALL guardar cada sugerencia como un `dt:SuggestedLink` con estado `pending` únicamente en el grafo `<urn:dt:graph:suggestions>`. El grafo `main` NO SHALL cambiar al generar ni al publicar las sugerencias.

#### Scenario: Caso de estudio
- **GIVEN** la versión con defectos del caso de estudio y un modelo grabado que propone los 9 enlaces implícitos de `data/ground-truth.csv`
- **WHEN** se generan y se publican las sugerencias
- **THEN** el grafo `suggestions` contiene 9 `dt:SuggestedLink`, todas con estado `pending` y con las dos relaciones
- **AND** el grafo `main` es isomorfo antes y después

### Requirement: Ejecución sin credenciales
Mientras no haya un token válido del Copilot SDK en el entorno, o si el SDK no está disponible, el sistema SHALL cargar las sugerencias precalculadas de `data/suggestions.ttl` sin fallar. Las credenciales SHALL leerse solo del entorno.

#### Scenario: Sin token
- **GIVEN** un entorno sin `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` ni `GITHUB_TOKEN`
- **WHEN** se generan las sugerencias
- **THEN** se cargan las sugerencias precalculadas
- **AND** si no existe `data/suggestions.ttl`, se registra un aviso y no falla

#### Scenario: SDK no disponible
- **GIVEN** un token en el entorno y un Copilot SDK que no arranca o cuyas llamadas fallan todas
- **WHEN** se generan las sugerencias
- **THEN** se cargan las sugerencias precalculadas

#### Scenario: Token clásico
- **GIVEN** un `GITHUB_TOKEN` que empieza por `ghp_`
- **WHEN** se lee la configuración
- **THEN** se considera que no hay credenciales y se registra un aviso que no contiene el token

#### Scenario: Configuración visible sin exponer el token
- **GIVEN** un `GH_TOKEN` válido y ningún `DT_COPILOT_MODEL`
- **WHEN** se lee la configuración
- **THEN** se registra que el token sale de `GH_TOKEN` y que se usa el modelo por defecto del SDK
- **AND** el token no aparece en el log ni en la representación de la configuración