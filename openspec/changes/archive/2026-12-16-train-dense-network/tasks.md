# Tasks

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

Plan de #19. Tests con pacientes sintéticos; ninguno usa el CSV real ni el grupo de test.

## 1. Red (#21)

- [x] 1.1 `NetworkConfig` validada, `balanced_class_weight` y `build_network` con Dropout,
  L2 y salida sigmoide.
- [x] 1.2 `fit_network`: preprocesado ajustado con `train`, EarlyStopping sobre validación
  ponderada, pesos restaurados y semillas deterministas.
- [x] 1.3 `run_network` y `task model:network`: cinco métricas en validación.
- [x] 1.4 Tests: reproducibilidad, aislamiento del test, parada temprana; dos mutaciones
  (preprocesado ajustado con validación, sin semillas) hacen fallar la suite.

## 2. Curvas (#22)

- [x] 2.1 `plot_loss_curves` escribe un SVG reproducible con LF.
- [x] 2.2 Línea sobre el sobreajuste en `docs/red.md`.

## 3. Comparativa (#23)

- [x] 3.1 `compare_models` y `task model:compare` con umbral 0.5 y regla de #17.
- [x] 3.2 Tabla y conclusión de dos líneas en `docs/red.md`.
