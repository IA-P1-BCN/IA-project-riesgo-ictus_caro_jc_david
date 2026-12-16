# Tasks

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

Plan de #30 y #31. Tests con pacientes sintéticos y MLflow temporal; ninguno lee el grupo de test.

## 1. Sobremuestreo (#30)

- [ ] 1.1 Tests en rojo: iguala las clases, es determinista con la semilla, no toca validación.
- [ ] 1.2 `src/imbalance.py`: `oversample` y el catálogo de estrategias.
- [ ] 1.3 Tests en rojo: `train` registra la estrategia y no aplica dos correcciones a la vez.
- [ ] 1.4 `src/train.py` y `task model:train IMBALANCE=…`; valor por omisión, el de hoy.

## 2. Evidencia (#30)

- [ ] 2.1 Seis ejecuciones reales (tres estrategias x dos modelos) y `task mlflow:export`.
- [ ] 2.2 Lectura de los resultados en `docs/experimentos.md`.
- [ ] 2.3 Comprobación en Windows nativo (regla 9).

## 3. Regla de selección (#31)

- [ ] 3.1 Mínimo de precisión definitivo justificado en `design.md`, con la evidencia de 2.1.
- [ ] 3.2 Regla y modelo elegido en el `README.md`, antes de mirar el test.
- [ ] 3.3 `MIN` deja de estar repetido en el `Taskfile.yml`; una sola fuente en `src/threshold.py`.
- [ ] 3.4 Acuerdo «Regla de selección» marcado en `docs/agents/acuerdos.md`.
