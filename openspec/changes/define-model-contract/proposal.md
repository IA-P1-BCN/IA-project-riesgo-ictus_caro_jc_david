# Proposal

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Why

El preprocesado común ya tiene contrato (#12) e implementación integrada (#13), y el umbral
del baseline ya se elige con una regla publicada (#17), pero nadie ha fijado qué entrega el
modelado a la API: con qué se carga el modelo, dónde vive ese umbral elegido y qué devuelve
una consulta. Sin ese contrato, #35/#36 tendrían que adivinarlo y #27 podría empaquetar algo
que la API no puede consumir. El contrato debe cerrarse antes de elegir el
modelo final (#24) para que la API no cambie cuando se elija.

## What Changes

- Definir un **paquete versionado** con modelo, preprocesado ajustado y una configuración que
  declara su procedencia completa: umbral y de dónde salió, métricas, nombres de entrada,
  estrategia de IMC, semilla, identidad de la partición, versiones de librerías y el commit que
  lo escribió. Sin registros de pacientes.
- Hacer el paquete **agnóstico al tipo de modelo**: la API consume igual el baseline de
  scikit-learn que la red de Keras, sin cambiar su código al decidirse el final.
- Fijar las entradas de inferencia: los diez predictores del contrato, con `bmi` como único
  ausente admitido. **Confirmar expresamente el reparto**: la API entrega esos diez campos y
  nunca las 22 columnas; la función común las produce con el preprocesado del paquete. Así el
  esquema HTTP de #35 no queda atado al catálogo, y cambiarlo no obliga a tocar la API.
- Fijar la forma del resultado para que #36 programe contra ella: una respuesta por fila, en el
  orden de entrada, y error si el modelo devuelve un número de probabilidades distinto del de
  pacientes.
- Acordar **una sola función de inferencia** compartida: carga una vez, transforma sin
  reajustar y no elige modelo por su cuenta.
- Fijar el umbral como parte inmutable de la versión del modelo, no un parámetro de la
  petición, **aplicando el pre-acuerdo del equipo del 15/12**: el umbral que se aplica vive
  dentro del paquete versionado, junto a **su procedencia**. Esa procedencia distingue el
  umbral elegido en validación según `baseline-training` del 0.5 declarado por omisión, que
  ese contrato conserva para comparar modelos entre sí. Empaquetar el segundo sigue siendo
  legítimo; empaquetarlo sin decir que lo es, no.
- Exigir comprobación de compatibilidad al cargar y fallo explícito: nunca una predicción
  inventada, nunca datos médicos en mensajes ni en logs.

## Capabilities

### New Capabilities

- `model-package`: empaquetado versionado del modelo con su preprocesado y configuración,
  y función común de inferencia con umbral fijo, advertencias y fallos seguros.

### Modified Capabilities

Ninguna. Se consumen tal cual tres capacidades y no se altera ninguna:

- `patient-preprocessing` (#12): no cambia predictores, catálogo, orden de salida ni
  estrategias de IMC, y no regenera la reserva de #14.
- `baseline-training` (#16, #17): la probabilidad de `stroke=1` se obtiene con su función
  común publicada, no con un despacho propio por tipo de modelo. Es una dependencia de
  código, no solo documental: cambiar esa firma rompería el paquete.
- `dataset-partition` (#14): el paquete registra la identidad del manifiesto —hash del CSV y
  configuración— para poder demostrar con qué partición se entrenó. No lo regenera ni lo
  modifica. Esta capacidad tampoco está publicada todavía.

## Impact

- Implementación posterior en **#27** (`src/train.py` escribe el paquete) y en la función
  común de inferencia en `src/`. Sin dependencias nuevas: TensorFlow ya está declarado en
  `pyproject.toml` y fijado en el lockfile, y solo se carga en tiempo de ejecución si el
  modelo final es la red.
- Consumidores: API (#35/#36/#37) y evaluación en test (#32) de David; despliegue (#42/#43)
  y Docker (#38/#39) propios. La API programa contra la firma acordada aquí, sin esperar
  al modelo final.
- Acuerdo que decide en `docs/agents/acuerdos.md`: «Artefacto del modelo» (formato y dónde
  vive el umbral). La segunda mitad llega pre-acordada desde el 15/12 y anotada por #17; el
  formato se decide aquí. **La casilla no se marca con esta propuesta**: la marca la tarea 4.2
  al implementar en #27, cuando el paquete exista de verdad. «Esquema de la API» queda para
  #35, que es su contrato.
- **Dependencias no resueltas:** de las tres capacidades que este contrato consume, solo
  `baseline-training` está publicada en `openspec/specs/`. `patient-preprocessing` y
  `dataset-partition` siguen siendo propuestas de David (`define-preprocessing-contract` y
  `reserve-stratified-test`), mergeadas pero sin archivar, así que `model-package` se apoya
  en dos capacidades que la fuente de verdad aún no contiene. No bloquea escribir esta
  propuesta, pero conviene archivarlas antes que esta.
- Relación con #17: aquella eligió el umbral del baseline sobre validación y publicó la regla
  en `baseline-training`; esta fija **dónde se guarda** el umbral que se elija, sea el del
  baseline o el de la red. El valor provisional de hoy puede cambiar en #31 sin tocar este
  contrato.
- Criterios de aceptación de #20, dónde quedan cubiertos: **entradas** en «Entradas de
  inferencia iguales al contrato de predictores»; **salida** en «Salida con clase, probabilidad
  y advertencias»; **cómo se elige el umbral** en `baseline-training`, que #17 ya archivó con
  la regla «máximo recall con precisión ≥ X, desempate por mayor precisión, solo el grupo
  `validation`», y que aquí se refuerza exigiendo que el paquete declare la procedencia del
  umbral y que la carga rechace el elegido mirando el test. Esta propuesta no reabre esa regla:
  la hace obligatoria de documentar en cada versión entregada.
- Fuera de alcance: el **valor** del umbral y la revisión de la regla (#31), los experimentos
  y su registro en MLflow (#28-#30), la comparación de imputaciones de IMC, la evaluación en
  test, las rutas y el esquema JSON de la API, la base de datos y el despliegue.
- Fijar el contrato no acredita rendimiento del modelo ni validez clínica, y no autoriza a
  mirar el test. #19 no se cierra con estos documentos: además de la implementación (#27) y del
  archivado de esta propuesta, la historia espera a sus otras tres tareas (#21, #22 y #23).
