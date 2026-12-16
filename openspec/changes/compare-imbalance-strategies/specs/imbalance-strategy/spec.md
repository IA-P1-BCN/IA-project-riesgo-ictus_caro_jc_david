# Spec Delta

## Purpose

Declarar y aplicar una sola estrategia de desbalance por ejecución, con el sobremuestreo
confinado al grupo de entrenamiento, para que la comparación entre estrategias sea atribuible.

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## ADDED Requirements

### Requirement: Una estrategia declarada por ejecución

El sistema SHALL aceptar exactamente una estrategia de entre `class_weight`, `oversample` y
`threshold`, y SHALL registrarla como parámetro de la ejecución. Una estrategia desconocida
SHALL rechazarse con un error antes de entrenar.

#### Scenario: La estrategia queda registrada
- **WHEN** se entrena con una estrategia de desbalance
- **THEN** la ejecución registra su nombre junto a las cinco métricas

#### Scenario: Estrategia desconocida
- **WHEN** se pide una estrategia que no está en el catálogo
- **THEN** falla con un error que nombra las admitidas, sin entrenar

### Requirement: Sin corrección doble del desbalance

El sistema SHALL aplicar pesos de clase solo con la estrategia `class_weight`. Con `oversample`
y con `threshold` el clasificador SHALL ajustarse sin pesos de clase.

#### Scenario: Sobremuestreo sin pesos
- **WHEN** la estrategia es `oversample`
- **THEN** el ajuste no aplica pesos de clase y la ejecución lo refleja en sus parámetros

### Requirement: Sobremuestreo solo en entrenamiento

El sistema SHALL sobremuestrear únicamente el grupo de entrenamiento, hasta igualar el número de
filas de las dos clases, de forma determinista con la semilla fija. SHALL NOT alterar el grupo de
validación ni leer el de test.

#### Scenario: Validación intacta
- **WHEN** se entrena con `oversample`
- **THEN** el grupo de validación conserva sus filas y su proporción de positivos

#### Scenario: Misma semilla, mismas filas
- **WHEN** se sobremuestrea dos veces el mismo grupo con la misma semilla
- **THEN** se obtienen las mismas filas en el mismo orden
