# hyperparameter-search Specification

## Purpose

Buscar hiperparámetros de la red en validación con una regla fija y registrar cada prueba en
MLflow, para que la mejor configuración sea una candidata trazable en la selección del modelo.

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

## Requirements

### Requirement: Búsqueda reproducible en validación

El sistema SHALL buscar con Optuna y un muestreador con semilla fija, entrenando cada prueba con
train y puntuándola en validación. SHALL NOT leer el grupo de test.

#### Scenario: Misma búsqueda, mismas pruebas
- **WHEN** se repite la búsqueda con los mismos datos y el mismo número de pruebas
- **THEN** se prueban las mismas configuraciones con las mismas puntuaciones

### Requirement: Puntuación con la regla de selección

El sistema SHALL puntuar cada prueba con la regla de #17: máximo recall con precisión mayor o
igual que el mínimo y, a igual recall, mayor precisión. Una prueba sin umbral que alcance la
precisión mínima SHALL puntuar 0.

#### Scenario: Un paciente más pesa más que la precisión
- **WHEN** una prueba detecta un paciente más que otra con peor precisión
- **THEN** la que detecta más puntúa más

### Requirement: Cada prueba registrada

El sistema SHALL registrar cada prueba como una ejecución anidada del experimento `ictus`, con
etiquetas `author` y `model`, los parámetros, la semilla, la identidad de la partición y las
cinco métricas fijas. La ejecución madre SHALL guardar la mejor prueba, el espacio de búsqueda y
el número de pruebas.

#### Scenario: Auditar la búsqueda
- **WHEN** se abre la ejecución madre en MLflow
- **THEN** se ven todas sus pruebas y cuál fue la mejor, con sus parámetros y métricas

### Requirement: Mejor configuración empaquetable

El sistema SHALL imprimir el comando `task model:train` que entrena y empaqueta la mejor
configuración con los mismos hiperparámetros.

#### Scenario: De la búsqueda al paquete
- **WHEN** termina la búsqueda
- **THEN** el comando impreso reproduce la mejor prueba y escribe su paquete
