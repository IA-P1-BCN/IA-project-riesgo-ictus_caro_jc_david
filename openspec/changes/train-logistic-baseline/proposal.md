# Proposal

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Why

La historia #15 pide un listón mínimo contra el que juzgar la red de #19: sin él, cualquier
métrica de la red parece buena. El preprocesado (#13) y la reserva estratificada (#14) ya
están, pero nadie ha fijado cómo se entrena y se mide un modelo en este repo. Esa decisión
no puede quedar dentro de un notebook: #18 necesita el mismo clasificador para la validación
cruzada, y #27 necesita la misma función de evaluación para registrar en MLflow. Si cada
tarea la reescribe, las cinco métricas de `ml-rules.md` dejan de ser comparables entre
modelos, que es justo lo que la comparación de #23 da por supuesto.

## What Changes

- Definir el **entrenamiento del baseline** sobre el grupo `train` del manifiesto de #14,
  con el preprocesado ajustado solo con esas filas.
- Tratar el desbalance con `class_weight="balanced"` y dejarlo como parámetro visible,
  no como constante escondida en el código.
- Fijar las **cinco métricas de `ml-rules.md`** (`recall`, `precision`, `f1`, `roc_auc`,
  `threshold`) con esos nombres exactos, calculadas en validación, como única salida de la
  evaluación. Las consumirán #18, #23 y #27 sin recalcularlas a su manera.
- Fijar el **umbral en 0.5** como valor declarado y parte de la salida. Su ajuste es #17.
- Impedir por construcción que el grupo `test` intervenga: no se usa para ajustar ni para
  medir, no se transforma y no se devuelve a quien llama.
- Separar la obtención de probabilidades del cálculo de las métricas, para que la red de #21
  se mida con el mismo código y no solo los modelos de scikit-learn.

## Capabilities

### New Capabilities

- `baseline-training`: ajuste del clasificador lineal con el desbalance tratado y función
  común de evaluación en validación, con umbral declarado y ejecución reproducible.

### Modified Capabilities

Ninguna. `patient-preprocessing` (#12) y `dataset-partition` (#14) se consumen tal cual:
este cambio no altera predictores, catálogo, imputación, fracciones ni manifiesto.

## Impact

- Implementación en **#16** (`src/baseline.py`, `task model:baseline`). Sin dependencias
  nuevas: `scikit-learn` ya está en el lockfile y no hace falta TensorFlow.
- Consumidores: #17 reutiliza el modelo ajustado para la curva precisión-recall; #18 (Juan
  Carlos y David) reutiliza el clasificador para la validación cruzada; #23 compara contra
  estas métricas; #27 envuelve esta misma evaluación al registrar en MLflow.
- Acuerdos: aporta evidencia para «Regla de selección» en `docs/agents/acuerdos.md`, pero
  **no la cierra**: el valor de X se decide en #31.
- Fuera de alcance: el ajuste del umbral (#17), la validación cruzada (#18), la red de
  Keras (#19-#23), el registro en MLflow y el empaquetado del modelo (#20, #27), el
  sobremuestreo (#30), la regla de selección (#31) y la evaluación en test (#32).
- Un baseline no acredita rendimiento ni validez clínica, y no autoriza a mirar el test.
  #15 no se cierra con este cambio: faltan #17 y el archivado de la propuesta.
