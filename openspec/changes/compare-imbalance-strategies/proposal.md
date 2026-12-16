# Proposal

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Why

Las reglas de modelado dicen que el desbalance «se trata con `class_weight`, sobremuestreo (solo
en train) o umbral, y se justifica», pero hasta ahora las tres no se han comparado: todas las
ejecuciones usan `class_weight="balanced"` y eligen umbral, sin medir cuánto aporta cada pieza.
La #30 pide esa comparación y la #31 escribe en el README la regla con la que se elige el modelo
final, antes de mirar el test. Sin la comparación, la regla se escribiría sin evidencia.

## What Changes

- `src/imbalance.py`: sobremuestreo aleatorio con semilla fija de la clase minoritaria, aplicado
  **solo** al grupo de entrenamiento, hasta igualar las dos clases.
- `src/train.py` y `task model:train`: nueva opción `IMBALANCE=class_weight|oversample|threshold`,
  registrada como parámetro de MLflow en cada ejecución.
- Las tres estrategias se excluyen entre sí: con `oversample` y con `threshold` el clasificador
  se ajusta sin `class_weight`, para no corregir dos veces el mismo sesgo.
- Ejecuciones reales de las tres estrategias en los dos modelos, exportadas a
  `reports/experimentos.csv`, y la lectura en `docs/experimentos.md`.
- La regla de selección y el mínimo de precisión definitivo, en el `README.md` (#31).

## Capabilities

### New Capabilities

- `imbalance-strategy`: declarar y aplicar una única estrategia de desbalance por ejecución,
  con el sobremuestreo confinado al grupo de entrenamiento.

### Modified Capabilities

- `experiment-tracking`: la exportación mezcla por `run_id` con lo ya publicado en vez de
  sobrescribirlo, e incluye la estrategia de desbalance. Las cinco métricas no cambian.

## Impact

Código nuevo en `src/` con tests sintéticos; `src/train.py` gana un parámetro con valor por
omisión igual al comportamiento actual, así que las ejecuciones ya publicadas siguen siendo
reproducibles. Sin dependencias nuevas. El grupo de test no se lee.
