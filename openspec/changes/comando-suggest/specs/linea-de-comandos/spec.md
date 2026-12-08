# Spec Delta

## MODIFIED Requirements

### Requirement: Ayuda de cada orden
El sistema SHALL ofrecer el ejecutable `dt` con las órdenes `ingest`, `validate`, `trace`, `impact` y `suggest`, y cada una SHALL mostrar con `--help` su propósito, sus argumentos y sus opciones. Sin orden, `dt` SHALL mostrar la ayuda general.

#### Scenario: Ayuda de una orden
- **WHEN** se ejecuta `dt ingest --help`, `dt validate --help`, `dt trace --help`, `dt impact --help` o `dt suggest --help`
- **THEN** se muestra la ayuda de la orden y termina con el código 0

## ADDED Requirements

### Requirement: Sugerencias desde la línea de comandos
Cuando se ejecute `dt suggest`, el sistema SHALL reemplazar el grafo `urn:dt:graph:suggestions` con sugerencias de enlaces pendientes de revisión y NO SHALL modificar el grafo `main`. Con un token del Copilot SDK en el entorno, SHALL generarlas en vivo a partir de los ficheros indicados, por defecto `data/con-defectos`. Sin token, o si el SDK no está disponible, SHALL cargar las sugerencias precalculadas. La primera línea de la salida SHALL indicar el modo.

#### Scenario: Sin credenciales
- **GIVEN** un entorno sin `COPILOT_GITHUB_TOKEN`, `GH_TOKEN` ni `GITHUB_TOKEN` y la versión con defectos cargada en main
- **WHEN** se ejecuta `dt suggest`
- **THEN** la primera línea dice «Sugerencias precalculadas, sin credenciales» y nombra `data/suggestions.ttl`
- **AND** el grafo suggestions contiene las sugerencias de `data/suggestions.ttl`, todas con estado `pending`
- **AND** no se llama al servicio de IA, el grafo main no cambia y la orden termina con el código 0

#### Scenario: Con credenciales
- **GIVEN** un `GH_TOKEN` válido, `DT_COPILOT_MODEL` definido y un modelo que propone los 9 enlaces implícitos de `data/ground-truth.csv`
- **WHEN** se ejecuta `dt suggest data/con-defectos`
- **THEN** la primera línea dice «Sugerencias generadas en vivo con el Copilot SDK» con el modelo
- **AND** el grafo suggestions contiene 9 sugerencias `pending` y el grafo main no cambia
- **AND** el token no aparece en la salida

#### Scenario: Copilot SDK no disponible
- **GIVEN** un token en el entorno y un modelo cuyas llamadas fallan todas
- **WHEN** se ejecuta `dt suggest`
- **THEN** la primera línea dice que hay credenciales pero el Copilot SDK no está disponible
- **AND** se avisa del fallo por la salida de error, se cargan las precalculadas y la orden termina con el código 0

#### Scenario: Token clásico
- **GIVEN** un `GITHUB_TOKEN` que empieza por `ghp_`
- **WHEN** se ejecuta `dt suggest`
- **THEN** se avisa por la salida de error de que el token clásico se ignora, sin mostrarlo
- **AND** se cargan las sugerencias precalculadas

#### Scenario: Sin fichero de precalculadas
- **GIVEN** un entorno sin token y un fichero de precalculadas que no existe
- **WHEN** se ejecuta `dt suggest --precalculadas` con ese fichero
- **THEN** la orden termina con el código 1 y el grafo suggestions conserva lo que tenía