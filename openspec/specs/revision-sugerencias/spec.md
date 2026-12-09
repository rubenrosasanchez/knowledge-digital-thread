# revision-sugerencias Specification

## Purpose

Permite revisar desde la interfaz web en Streamlit las sugerencias de enlaces generadas por IA, aceptarlas para consolidarlas en el grafo `main` o rechazarlas sin alterar los enlaces validados.

## Requirements

### Requirement: Aceptación de sugerencias desde la interfaz
Cuando una persona acepte una sugerencia pendiente en la interfaz, el sistema SHALL cambiar su estado `dt:status` a `accepted` en el grafo `suggestions` y copiar la terna `(subject, predicate, object)` al grafo `main`.

#### Scenario: Aceptar una sugerencia pendiente
- **GIVEN** un grafo `main` y una sugerencia pendiente en `suggestions`
- **WHEN** se pulsa `Aceptar` sobre la sugerencia en la interfaz
- **THEN** su estado en `suggestions` pasa a `accepted`, el enlace aparece en `main` y el explorador lo representa con línea continua

### Requirement: Rechazo de sugerencias desde la interfaz
Cuando una persona rechace una sugerencia pendiente en la interfaz, el sistema SHALL cambiar su estado `dt:status` a `rejected` en el grafo `suggestions` sin modificar el grafo `main`.

#### Scenario: Rechazar una sugerencia pendiente
- **GIVEN** un grafo `main` y una sugerencia pendiente en `suggestions`
- **WHEN** se pulsa `Rechazar` sobre la sugerencia en la interfaz
- **THEN** su estado en `suggestions` pasa a `rejected`, el grafo `main` permanece isomorfo y el enlace deja de mostrarse en el explorador
