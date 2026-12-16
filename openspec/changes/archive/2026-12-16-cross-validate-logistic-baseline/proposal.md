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
- Reutilizar `load_groups(...)["train"]`, sin cargador paralelo, y comprobar identidad de X/y
  con el baseline. Seleccionar validación externa no implica usarla para ajustar o puntuar.
- Admitir un umbral declarado, 0,5 por defecto desde el baseline de #69, igual en las cinco
  rondas y visible en la salida. #18 no lo optimiza: una selección posterior pertenece a #17.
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
  Aunque MLflow ya está disponible, esta CV no registra ejecuciones ni cuenta entre los
  cinco experimentos mínimos. La ruta de registro es #27 (`src/train.py`, de Caro);
  cinco rondas de CV tampoco equivalen a cinco experimentos independientes.
  CI seguirá ejecutando `task check` con datos sintéticos; la ejecución real será local,
  con CSV verificado, manifiesto compartido y evidencia agregada identificable.
- #18 no ajusta ni puntúa con validación externa o test. El cargador común selecciona train
  y validación y delega integridad en `load_split`; #18 utiliza solo la entrada train.
  Un umbral procedente de #17 puede suministrarse expresamente como otra configuración,
  sin presentar esta CV como evaluación independiente de todo el proceso de selección.
