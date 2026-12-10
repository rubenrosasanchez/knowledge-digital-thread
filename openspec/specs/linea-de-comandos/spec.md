# linea-de-comandos Specification

## Purpose

Permite usar el hilo digital desde la terminal y desde el CI: cargar en Fuseki los artefactos del caso de estudio, detectar sus huecos de trazabilidad y responder a las preguntas Q1-Q6 sin escribir código.

## Requirements

### Requirement: Ayuda de cada orden
El sistema SHALL ofrecer el ejecutable `dt` con las órdenes `ingest`, `validate`, `trace`, `impact` y `suggest`, y cada una SHALL mostrar con `--help` su propósito, sus argumentos y sus opciones. Sin orden, `dt` SHALL mostrar la ayuda general.

#### Scenario: Ayuda de una orden
- **WHEN** se ejecuta `dt ingest --help`, `dt validate --help`, `dt trace --help`, `dt impact --help` o `dt suggest --help`
- **THEN** se muestra la ayuda de la orden y termina con el código 0

### Requirement: Ingesta en el grafo main
Cuando se ejecute `dt ingest` con unos ficheros o carpetas, el sistema SHALL leer los ficheros `.reqif`, `.sysml` y `.feature` indicados, o los que haya dentro de las carpetas indicadas salvo en carpetas ocultas. SHALL resolver sus enlaces explícitos y reemplazar el contenido completo del grafo `urn:dt:graph:main` (u otro indicado con `--graph`) con sus artefactos y enlaces.

#### Scenario: Caso de estudio
- **GIVEN** Fuseki en marcha
- **WHEN** se ejecuta `dt ingest data/sin-defectos`
- **THEN** el grafo main contiene exactamente los 28 artefactos y los 29 enlaces explícitos de `data/ground-truth.csv`
- **AND** `dt trace REQ-001` devuelve la respuesta esperada a Q1

#### Scenario: Nueva ingesta tras un cambio
- **GIVEN** el caso de estudio ya cargado
- **WHEN** se quita el `satisfy` de `REQ-004` del modelo y se vuelve a ejecutar `dt ingest`
- **THEN** el grafo main ya no contiene ese enlace y `dt impact PART-Radio` ya no lista `REQ-004`

#### Scenario: Misma entrada, mismo grafo
- **WHEN** se ejecuta dos veces `dt ingest` con los mismos ficheros
- **THEN** los dos grafos main son isomorfos

### Requirement: Procedencia independiente de la máquina
El sistema SHALL guardar como fichero de origen de cada artefacto la ruta del fichero relativa a la carpeta base, con `/` como separador. La carpeta base SHALL ser por defecto la raíz del repositorio, la primera carpeta con `pyproject.toml` o `.git` desde el directorio actual, y SHALL poder indicarse con `--base`. Si un fichero está fuera de la carpeta base, la ingesta SHALL fallar sin cargar nada.

#### Scenario: Ruta absoluta o desde otra carpeta
- **WHEN** se ingiere `data/sin-defectos` con una ruta absoluta desde la raíz del repositorio, desde `data/` o desde `data/sin-defectos/pruebas/`
- **THEN** el fichero de origen de los requisitos es siempre `data/sin-defectos/requisitos.reqif`

#### Scenario: Fichero fuera de la carpeta base
- **WHEN** se ingiere un fichero que está fuera de la raíz del repositorio sin indicar `--base`
- **THEN** la orden termina con el código 1, explica que el fichero está fuera de la carpeta base y el grafo no cambia

### Requirement: Errores de la ingesta
Si un fichero no puede interpretarse o dos artefactos tienen el mismo identificador, el sistema SHALL terminar `dt ingest` con el código 1 y un mensaje con el fichero, la línea y el motivo, y SHALL dejar el grafo como estaba. Un enlace a un identificador que no existe NO SHALL detener la ingesta: el enlace no entra en el grafo y el sistema SHALL avisar por la salida de error.

#### Scenario: Fichero mal formado
- **GIVEN** el caso de estudio ya cargado
- **WHEN** se ingiere una carpeta con un `modelo.sysml` con un error de sintaxis en la línea 3
- **THEN** la orden termina con el código 1 y el mensaje empieza por la ruta del fichero y `:3:`
- **AND** el grafo conserva el caso de estudio

#### Scenario: Identificadores repetidos
- **WHEN** se ejecuta `dt ingest data`, que contiene las dos versiones del caso de estudio
- **THEN** la orden termina con el código 1, lista los identificadores repetidos con el lugar de cada uno y no carga nada

#### Scenario: Referencias rotas
- **WHEN** se ingieren solo las pruebas Gherkin, sin los requisitos
- **THEN** la orden termina con el código 0, avisa de cada etiqueta que apunta a un requisito que no existe y carga los casos de prueba sin esos enlaces

### Requirement: Validación con informe no bloqueante
Cuando se ejecute `dt validate`, el sistema SHALL mostrar los huecos de trazabilidad que detectan las shapes SHACL, la cobertura (Q6) y los requisitos sin prueba (Q3) del grafo main o, si se indican rutas, de esos ficheros sin cargarlos. Los huecos NO SHALL impedir la carga ni hacer fallar la orden, salvo con `--strict`, que SHALL terminar con el código 1 si hay alguno.

#### Scenario: Versión sin defectos
- **WHEN** se ejecuta `dt validate` sobre la versión sin defectos del caso de estudio
- **THEN** no se señala ningún hueco y la orden termina con el código 0, también con `--strict`

#### Scenario: Versión con defectos
- **GIVEN** la versión con defectos cargada
- **WHEN** se ejecuta `dt validate`
- **THEN** se señalan exactamente las 8 violaciones de `data/referencia/violaciones-shacl-esperadas.csv` y la orden termina con el código 0
- **AND** los datos siguen cargados
- **AND** con `--strict` la orden termina con el código 1

#### Scenario: Grafo vacío
- **WHEN** se ejecuta `dt validate` sobre un grafo sin artefactos
- **THEN** la orden termina con el código 1 y pide ejecutar antes `dt ingest`

### Requirement: Consultas Q1-Q6 desde la línea de comandos
El sistema SHALL dar el resultado de cada consulta Q1-Q6 sobre el grafo cargado:
- `dt trace` de un requisito, Q1.
- `dt trace` de una parte, Q2 y Q4.
- `dt impact` de cualquier artefacto, Q5.
- `dt validate`, Q3 y Q6.

Si el artefacto no está en el grafo, la orden SHALL terminar con el código 1. Si el identificador no sigue la convención, o si se pide `trace` de un caso de prueba, SHALL terminar con el código 2.

#### Scenario: Respuestas esperadas del caso de estudio
- **GIVEN** cualquiera de las dos versiones del caso de estudio cargada
- **WHEN** se ejecutan `dt trace`, `dt impact` y `dt validate` con los parámetros de `data/referencia/consultas-esperadas.json`
- **THEN** cada resultado coincide con la respuesta esperada y cada orden termina con el código 0

#### Scenario: Artefacto que no está en el grafo
- **WHEN** se ejecuta `dt trace REQ-999` o `dt impact REQ-999`
- **THEN** la orden termina con el código 1 e indica que `REQ-999` no está en el grafo

#### Scenario: Fuseki no disponible
- **WHEN** se ejecuta cualquier orden que usa Fuseki con `--fuseki` apuntando a una dirección en la que no responde nadie
- **THEN** la orden termina con el código 1 y un mensaje con esa dirección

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
