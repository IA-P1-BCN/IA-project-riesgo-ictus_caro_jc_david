# Tasks

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

Plan de #33. Tests con pacientes sintéticos y MLflow temporal; ninguno lee el grupo de test.

## 1. Búsqueda

- [x] 1.1 `src/tune.py`: espacio de búsqueda, puntuación con la regla de #17, ejecuciones anidadas.
- [x] 1.2 `task model:tune` y dependencia `optuna`; huella del EDA regenerada.
- [x] 1.3 Tests: orden de la regla, ejecuciones anidadas, mejor prueba, reproducibilidad, comando.

## 2. Resultados

- [x] 2.1 Búsqueda real de 30 pruebas y mejor configuración empaquetada con `task model:train`.
- [x] 2.2 Resultados en `docs/experimentos.md` y `reports/experimentos.csv`.
