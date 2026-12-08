# explorador-grafo Specification

## Purpose

Permite navegar visualmente el grafo de conocimiento del hilo digital en Streamlit mediante `st-cytoscape`, inspeccionar el detalle y los vecinos de cada artefacto y distinguir los enlaces confirmados de los sugeridos por IA.

## Requirements

### Requirement: Nodos coloreados por tipo de artefacto
El sistema SHALL representar cada artefacto del grafo con un estilo visual diferenciado según su clase (`oslc_rm:Requirement`, `dt:Part` y `oslc_qm:TestCase`), asignando un color y forma propios a cada tipo.

#### Scenario: Carga del grafo de ejemplo
- **GIVEN** el grafo de ejemplo (`tests/fixtures/grafo-ejemplo.ttl`) con requisitos, partes y casos de prueba
- **WHEN** se construyen los elementos y la hoja de estilos del explorador
- **THEN** cada nodo recibe la clase correspondiente a su tipo (`requirement`, `part` o `test_case`) con un color de fondo distinto por tipo

### Requirement: Detalle, vecinos y cadena resaltada al seleccionar un nodo
Cuando una persona seleccione un nodo en el explorador, el sistema SHALL mostrar su identificador, tipo, título y procedencia, listar sus vecinos entrantes y salientes, y resaltar los nodos y aristas de su cadena de trazabilidad.

#### Scenario: Selección de un requisito del grafo de ejemplo
- **GIVEN** el grafo de ejemplo cargado en el explorador
- **WHEN** se selecciona el nodo `REQ-001`
- **THEN** se muestran sus detalles (`REQ-001`, tipo Requisito, título `"Autonomía mínima"`), sus vecinos `PART-Battery` y `TC-07`, y se marcan como resaltados los nodos y aristas de su cadena mientras el resto se atenúa

### Requirement: Distinción visual de los enlaces sugeridos
El sistema SHALL dibujar los enlaces confirmados y las sugerencias aceptadas con línea continua (`solid`), y las sugerencias pendientes (`dt:status = "pending"`) con línea discontinua (`dashed`).

#### Scenario: Grafo con enlaces confirmados y sugerencias pendientes
- **GIVEN** un grafo `main` con enlaces explícitos y un grafo `suggestions` con enlaces en estado `pending` y `accepted`
- **WHEN** se generan los elementos y estilos del explorador
- **THEN** los enlaces explícitos y los aceptados tienen clase `confirmed` con `line-style: solid` y los pendientes tienen clase `suggested` con `line-style: dashed`
