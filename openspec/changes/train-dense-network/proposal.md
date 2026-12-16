# Proposal

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

## Why

La historia #19 pide saber si una red neuronal aporta algo frente al baseline de #15. El
enunciado evalúa la regularización (Dropout, L2, EarlyStopping) y el control del
sobreajuste con curvas de pérdida, y la elección del modelo necesita una tabla que compare
los dos con las mismas métricas y el mismo grupo.

## What Changes

- `src/network.py`: red densa Keras sobre el preprocesado compartido de #13, con Dropout,
  L2, `class_weight` equilibrado, EarlyStopping sobre validación y semillas fijas (#21).
- Curvas de pérdida de entrenamiento y validación en `reports/figures/network_loss.svg`,
  reproducibles y sin pacientes (#22).
- `src/compare.py`: tabla con las cinco métricas de ambos modelos en validación, con el
  umbral 0.5 y con la regla de #17 (#23).
- `task model:network` y `task model:compare`; resultados en `docs/red.md`.

## Capabilities

### New Capabilities

- `network-training`: entrenar y medir la red densa y compararla con el baseline.

### Modified Capabilities

Ninguna. La red reutiliza `compute_metrics` y `load_groups` de `baseline-training` sin
cambiarlos; el paquete del modelo (#20) y MLflow (#27) quedan fuera.

## Impact

Código nuevo en `src/` y tests sintéticos. Sin cambios en el preprocesado, la partición ni
el baseline. El grupo de test no se lee.
