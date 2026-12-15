# Proposal

Autor: David Lafuente (`davidlafuentem`), con asistencia de IA mediante OpenCode.

## Why

#18 necesita medir cuánto varían recall y F1 del baseline entre cinco particiones internas
de entrenamiento, sin reutilizar pacientes de comprobación para aprender el preprocesado.
Una única medida en validación no describe esa variación ni sustituye esta comprobación.

## What Changes

- Proponer validación cruzada estratificada de cinco rondas solo sobre el train del
  manifiesto compartido, semilla 42, con preprocesado y clasificador nuevos en cada ronda.
- Usar `median`, elección vigente integrada mediante #68, y reutilizar el constructor,
  ajuste con control de convergencia y evaluación de #16; no copiar la regresión logística.
- Usar el umbral fijo 0,5 del baseline integrado mediante PR #69, sin optimizarlo ni esperar a #17.
  Es el punto de referencia del experimento, no el umbral final de inferencia.
- Informar métricas agregadas por ronda y media/desviación poblacional de recall y F1
  de `stroke=1`, sin publicar pacientes, probabilidades individuales ni modelos.
- Añadir en implementación `src/cross_validation.py`, pruebas sintéticas,
  `task model:cv` y una guía de reproducción enlazada desde README.

## Capabilities

### New Capabilities

- `baseline-cross-validation`: evaluación reproducible del baseline en particiones internas
  de train, con aislamiento del aprendizaje y resumen de variación de métricas.

### Modified Capabilities

Ninguna. No cambia el contrato de preprocesado, partición, baseline o API.

## Impact

- Responsable: David; revisión consumidora: Caro, según #18. No se implementan #16/#17.
- Base actualizada mediante avance directo a `origin/main` en `1229048`, con #67, #68,
  #72 y #69 integradas. La planificación comenzó en `5e550a3`; se conservan sus cambios.
- Dependencia técnica resuelta: #69 integrada como `1229048c456f49cc8e00be24cffbd46acbde107a`;
  revisión final `4f83ab8` aprobada y con CI correcto. `src.baseline` ya ofrece constructor,
  ajuste con convergencia, cálculo de métricas desde probabilidades y adaptador de modelos.
  Comprobación local de la integración: 227 tests correctos y tabla del baseline reproducida
  con ambas imputaciones, sin evaluar test. No se copia ni modifica el código de #16.
- No se añaden dependencias, MLflow, servicios, despliegue o persistencia del modelo.
  CI seguirá ejecutando `task check` con datos sintéticos; la ejecución real será local,
  con CSV verificado, manifiesto compartido y evidencia agregada identificable.
- No se examina validación externa ni test para calcular resultados o elegir parámetros.
  `load_split` seguirá comprobando la identidad e integridad del CSV completo: verificar
  el archivo y sus etiquetas no equivale a entrenar o evaluar sobre las reservas.
