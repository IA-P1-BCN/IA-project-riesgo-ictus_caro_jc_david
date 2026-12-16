# Tasks

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

Plan de #24. Tests con pacientes sintéticos y MLflow temporal; ninguno lee el grupo de test.

## 1. Paquete (#27)

- [x] 1.1 `write_package`, `load_package` y `predict` según `model-package`: comprobaciones de
  umbral y procedencia, métricas no de test, columnas, ancho, IMC, librerías y commit.
- [x] 1.2 Tests: paquete sin pacientes, sin sobrescritura, identidad de partición, carga que
  falla con cada incoherencia, misma probabilidad que la evaluación y red Keras.

## 2. Registro (#27)

- [x] 2.1 `train` y `task model:train`: parámetros, semilla, hashes, cinco métricas, etiquetas
  y paquete como artefacto.
- [x] 2.2 `task mlflow:export` → `reports/experimentos.csv`.

## 3. Experimentos (#28, #29)

- [x] 3.1 Baseline: `logreg-median`, `logreg-age-tree`.
- [x] 3.2 Red: `red-base`, `red-dropout05`, `red-64-32`.
- [x] 3.3 Resultados y conclusiones en `docs/experimentos.md`.
