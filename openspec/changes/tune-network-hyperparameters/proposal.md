# Proposal

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

## Why

La competencia principal del enunciado es optimizar parámetros de IA, y pide un ajuste de
hiperparámetros «Optuna, KerasTuner o una búsqueda propia registrada en MLflow». Hasta ahora la
red tiene tres configuraciones elegidas a mano (#29). La #33 pide una búsqueda en validación con
cada prueba registrada, cuyo mejor resultado sea una candidata más para la regla (#31).

## What Changes

- `src/tune.py` y `task model:tune`: búsqueda con Optuna (TPE, semilla fija) de capas, Dropout,
  L2 y tasa de aprendizaje de la red, puntuada con la regla de #17 en validación.
- Cada prueba, una ejecución anidada de MLflow con las cinco métricas; la madre, la mejor.
- Nueva dependencia `optuna`.

## Capabilities

### New Capabilities

- `hyperparameter-search`: buscar hiperparámetros de la red en validación y registrar cada prueba.

### Modified Capabilities

Ninguna: cada prueba cumple `experiment-tracking` salvo el paquete, que se escribe después solo
para la mejor con `task model:train`.

## Impact

Código nuevo en `src/`, tests sintéticos con MLflow temporal. `uv.lock` cambia, así que se
regenera la huella del EDA. El grupo de test no se lee.
