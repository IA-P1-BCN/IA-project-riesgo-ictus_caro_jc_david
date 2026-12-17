# Proposal

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Why

#32 necesita medir una sola vez el modelo elegido, conservar su evidencia en MLflow y
comparar train con test sin volver a elegir el modelo ni su umbral. Ya existen el paquete
y sus funciones de inferencia (#27); faltan el evaluador final y la protección frente a
repeticiones, mientras Caro completa #30/#31.

## What Changes

- Añadir un evaluador que consuma el paquete original identificado en la decisión de #31,
  el CSV verificado y el manifiesto compartido; sin entrenamiento, reajuste ni búsqueda.
- Reutilizar `load_package`, `predict` y `partition_identity` de `src/model_package.py`,
  y `compute_metrics` de `src/baseline.py`. No cambiar sus contratos ni los de entrenamiento.
- Exigir una decisión de selección registrada antes del acceso evaluativo al test,
  confirmación humana explícita y un registro local exclusivo para la reserva del equipo.
- Registrar una ejecución final separada de los experimentos de validación, con procedencia,
  métricas de train/test, diferencias y solo agregados; guardar la evidencia para no repetir
  inferencia al redactar #45 ni al recuperar un fallo del registro.
- Proponer alarma si la diferencia absoluta supera 0,05 en recall, precisión, F1 o AUC-ROC;
  no comparar `threshold` como rendimiento. David eligió esta propuesta y Caro la confirmó
  al aprobar `8ab75fd`; la confirmación no autoriza ejecutar el test real.
- Separar preparación verificable con datos sintéticos de la ejecución final real, que
  seguirá bloqueada hasta cerrar #31 y verificar sus recursos y autorizaciones.

## Capabilities

### New Capabilities

- `final-model-evaluation`: evaluación única del paquete seleccionado, comparación train/test,
  conservación de agregados y recuperación del registro sin volver a evaluar.

### Modified Capabilities

Ninguna. `experiment-tracking` sigue describiendo entrenamientos y validación en `ictus`;
la evaluación final utiliza otro experimento. `model-package` conserva métricas de validación
en su configuración, sin sobrescribirlas con resultados de test.

## Impact

- Implementación prevista: `src/final_evaluation.py`, `tests/test_final_evaluation.py`,
  tarea `model:evaluate-final` en `Taskfile.yml`, guía `docs/evaluacion-final.md` y enlace README.
- Sin dependencias nuevas: MLflow, scikit-learn, pandas y NumPy ya están declaradas.
- Caro entrega la decisión #31; Juan Carlos facilita el paquete original y la procedencia de
  su ejecución. David prepara #32; revisa Caro. No se implementan #30/#31, #45 ni #46 aquí.
- La propuesta por sí sola no autoriza implementar ni evaluar datos reales. La implementación
  local autorizada después se ensaya únicamente con fixtures sintéticos; no se copia ni lee
  el CSV real, carga un paquete real o modifica el MLflow/modelos/tablero del equipo.
- La evaluación real revela información del test que no puede «desverse»: requiere permiso
  específico posterior. La protección local no impide ejecuciones en otro ordenador o almacén.
