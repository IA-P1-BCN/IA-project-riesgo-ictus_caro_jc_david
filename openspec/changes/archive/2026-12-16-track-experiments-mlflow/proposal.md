# Proposal

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

## Why

La historia #24 pide elegir el modelo final con una regla y no a ojo, con al menos cinco
ejecuciones que registren las mismas métricas. El contrato del paquete (#20) ya fija qué se
entrega; falta el comando que entrena, registra en MLflow y escribe ese paquete, y una
evidencia versionable de los experimentos, porque `mlflow.db` es local de cada persona.

## What Changes

- `src/model_package.py`: implementa `openspec/specs/model-package/` (escritura, carga con
  sus comprobaciones y consulta). Sin cambios en esa spec.
- `src/train.py` y `task model:train`: una ejecución de MLflow por entrenamiento, con
  parámetros, semilla, identidad de la partición, las cinco métricas de validación con el
  umbral de la regla de #17, etiquetas `author` y `model`, y el paquete como artefacto (#27).
- `src/experiments.py` y `task mlflow:export`: `reports/experimentos.csv` con una fila por
  ejecución, sin pacientes.
- Cinco ejecuciones reales: dos del baseline (#28) y tres de la red (#29).

## Capabilities

### New Capabilities

- `experiment-tracking`: registrar cada entrenamiento en MLflow y exportar la evidencia.

### Modified Capabilities

Ninguna. `model-package` se implementa tal como está especificada.

## Impact

Código nuevo en `src/`, tests sintéticos con un almacén de MLflow temporal. `models/` pasa a
`.gitignore`. El grupo de test no se lee.
