# network-training Specification

## Purpose

Entrenar una red densa regularizada con el mismo preprocesado, grupos y métricas que el
baseline, documentar su sobreajuste y compararla con él en validación.

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

## Requirements

### Requirement: Red densa regularizada y reproducible

El sistema SHALL entrenar una red densa con Dropout tras cada capa oculta, regularización L2
en sus pesos, salida sigmoide de una unidad y pesos de clase equilibrados calculados con el
grupo `train`. SHALL fijar las semillas y operar de forma determinista.

#### Scenario: Dos ejecuciones iguales
- **WHEN** se entrena dos veces con los mismos datos y configuración
- **THEN** las probabilidades y las métricas de validación son idénticas

#### Scenario: Pesos de clase como el baseline
- **WHEN** se calculan los pesos de clase de un grupo de entrenamiento
- **THEN** coinciden con `class_weight="balanced"` de scikit-learn

### Requirement: Validación solo para parar y medir

El sistema SHALL ajustar el preprocesado y la red solo con `train`. SHALL usar `validation`
para EarlyStopping sobre la pérdida ponderada con los mismos pesos de clase, restaurando la
mejor época, y para las métricas. SHALL NOT leer el grupo de test.

#### Scenario: Parada temprana
- **WHEN** la pérdida de validación no mejora durante la paciencia configurada
- **THEN** el entrenamiento se detiene y conserva los pesos de la época con menor pérdida

#### Scenario: El test no influye
- **WHEN** se alteran las filas del grupo de test y se vuelve a entrenar
- **THEN** las métricas de validación no cambian

### Requirement: Mismas métricas que el baseline

El sistema SHALL medir la red con la función común `compute_metrics`, de modo que sus cinco
métricas sean comparables con las del baseline.

#### Scenario: Comparativa en validación
- **WHEN** se ejecuta la comparativa
- **THEN** la tabla muestra las cinco métricas de ambos modelos con el umbral 0.5 y con el
  umbral de la regla de #17, sobre el mismo grupo de validación

### Requirement: Curvas de pérdida reproducibles

El sistema SHALL dibujar la pérdida de entrenamiento y de validación por época, marcando la
época restaurada, en un SVG con finales de línea LF que no cambia entre ejecuciones.

#### Scenario: Mismo historial, mismo archivo
- **WHEN** se dibuja dos veces el mismo historial
- **THEN** los dos SVG son idénticos byte a byte y no contienen `\r`
