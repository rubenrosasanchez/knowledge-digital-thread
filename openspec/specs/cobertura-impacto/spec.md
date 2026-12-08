# cobertura-impacto Specification

## Purpose

Permite consultar en Streamlit la cobertura de trazabilidad y los huecos SHACL, analizar el impacto aguas abajo de modificar un artefacto sobre los enlaces confirmados y recargar el grafo activo desde la fuente seleccionada.

## Requirements

### Requirement: Matriz de cobertura y resumen de huecos SHACL
El sistema SHALL calcular los porcentajes de satisfacción y verificación (`Q6`), ejecutar la validación SHACL sobre el grafo activo y mostrar por cada requisito sus partes, casos de prueba y huecos detectados.

#### Scenario: Evaluación de cobertura sobre el grafo de ejemplo
- **GIVEN** el grafo de ejemplo cargado en la pantalla de Cobertura
- **WHEN** se genera el informe de cobertura
- **THEN** se muestran los indicadores `Q6`, el listado de violaciones SHACL y la tabla `Requisito × (Partes, Casos de prueba, Hueco SHACL)`

### Requirement: Análisis de impacto sobre enlaces confirmados
Cuando una persona marque un artefacto como modificado en la pantalla de Impacto, el sistema SHALL calcular los artefactos afectados mediante `Q5` y resaltar únicamente los nodos y enlaces confirmados (`not edge.suggested`) del subgrafo alcanzado.

#### Scenario: Selección de artefacto modificado con sugerencias pendientes en el grafo
- **GIVEN** un grafo con enlaces confirmados y sugerencias pendientes
- **WHEN** se marca un artefacto como modificado
- **THEN** se resaltan el origen, los nodos alcanzados por `Q5` y las aristas confirmadas entre ellos, atenuando el resto del grafo y las sugerencias pendientes

### Requirement: Recarga del grafo desde la fuente seleccionada
El sistema SHALL permitir recargar el grafo desde la fuente activa sin sobrescribir el contenido almacenado en Fuseki.

#### Scenario: Pulsación del botón de recarga en modo Fuseki
- **GIVEN** la fuente activa configurada en `Almacén Fuseki`
- **WHEN** se pulsa el botón `Re-ingerir datos`
- **THEN** se vuelve a leer el grafo desde Fuseki sin invocar `put_graph` y se muestra el recuento actualizado de nodos y enlaces
