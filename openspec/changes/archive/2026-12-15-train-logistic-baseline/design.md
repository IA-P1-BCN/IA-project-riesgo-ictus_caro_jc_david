# Design

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Context

El dataset tiene ~5 % de positivos: un clasificador que siempre diga «no» acierta el 95 %.
`ml-rules.md` fija el recall de la clase positiva como métrica principal, sin hundir la
precisión, y obliga a elegir modelo, hiperparámetros y umbral en validación. Ya existen el
preprocesado clonable de #13 (`PatientPreprocessor`) y el manifiesto 60/20/20 de #14
(`load_split`), que valida el `sha256` del CSV antes de devolver los índices.

Este cambio es el primero que **entrena y mide**, así que decide cosas que luego heredan
#18, #23 y #27. Se escriben aquí para no repetir la discusión en cada tarea.

## Goals / Non-Goals

Goals:

- Un listón reproducible contra el que comparar la red de #19.
- Una sola función de evaluación con las cinco métricas de `ml-rules.md`, reutilizable.
- Garantía comprobable de que el grupo `test` no interviene.

Non-Goals:

- Elegir el umbral (#17), el modelo final (#31) o la regla de selección (#31).
- Registrar en MLflow (#27), empaquetar el modelo (#20) o sobremuestrear (#30).
- Buscar hiperparámetros (#33) ni competir con la red: el baseline debe ser simple.

## Decisions

### Desbalance: `class_weight="balanced"`, no sobremuestreo ni umbral

`ml-rules.md` admite tres tratamientos. Aquí se usa `class_weight="balanced"` porque no
altera los datos, no añade dependencias (`imbalanced-learn` no está en el lockfile) y deja
las otras dos vías libres para compararse contra este listón: el umbral en #17 y el
sobremuestreo en #30. Va como argumento con valor por omisión, no como constante incrustada,
para que #30 pueda pedir `None` y medir la diferencia sin tocar el código.

Se asume el efecto conocido: sube el recall y baja la precisión. Corregirlo es #17, no esto.

### Umbral declarado en 0.5, no optimizado

El umbral es una de las cinco métricas, así que la evaluación lo devuelve siempre, también
cuando nadie lo ha ajustado. Se fija en 0.5 y se declara como constante del módulo. Elegirlo
mirando validación es #17; hacerlo aquí mezclaría dos tareas y dejaría a #17 sin objeto.

En el límite exacto `probabilidad == umbral` se predice positivo. En un problema donde el
falso negativo es el error caro, la frontera cae del lado que no descarta al paciente, y
además coincide con el criterio que #20 fija para la inferencia de la API.

### Imputación del IMC: `median`, por acuerdo del equipo

`PatientPreprocessor` admite `median` y `age_tree`. Se usa `median` porque es lo que fija el
acuerdo «Preprocesado (4.1)» de `docs/agents/acuerdos.md`, cerrado el 15/12/2026 para #16,
#18 y el paquete que consumirá la API. El acuerdo se revisó precisamente sobre la tabla de
este baseline: las dos estrategias dan el mismo recall y el mismo AUC, y `median` sale cinco
diezmilésimas por delante en precisión y siete en F1, así que se eligió la más simple.

La estrategia sigue siendo un argumento con valor por omisión, no una constante incrustada:
`age_tree` queda implementada y accesible para los experimentos de #28-#30 sin tocar código,
y un cambio de acuerdo vuelve a ser un parámetro. El preprocesador se construye pasando la
estrategia de forma explícita, aunque coincida con el valor por defecto, para que la
configuración de cada experimento sea identificable desde fuera.

Que las métricas apenas se muevan no acredita equivalencia estadística entre las dos
imputaciones, solo que con este clasificador la elección no es lo que decide el resultado.

### Un `Pipeline` de scikit-learn, no transformar a mano

El preprocesado y el clasificador van en un `Pipeline`. Ajustar el preprocesado por fuera
invita a ajustarlo con todas las filas y filtrar validación en el modelo. Dentro del
`Pipeline`, `fit` solo ve las filas que se le pasan, el objeto es clonable y #18 puede
pasarlo a `cross_validate` sin reconstruir nada.

### La identidad del CSV se delega en `load_split`

`load_split` ya comprueba el `sha256`, el número de filas, la configuración y los índices,
y avisa si cambia la versión de scikit-learn. El baseline lo llama antes de leer el CSV con
pandas, en lugar de reimplementar la verificación. Si el CSV no corresponde al manifiesto,
falla ahí y no se entrena nada.

### No converger es un error, no una advertencia

Una regresión logística que agota las iteraciones da coeficientes a medio ajustar y métricas
que parecen válidas. `max_iter` se fija en 1000 y la advertencia de convergencia se convierte
en error: es preferible no obtener números a publicarlos sin saber que están mal.

### El grupo `test` no interviene

La carga solo indexa `train` y `validation`, y no devuelve las filas reservadas. El archivo
se lee entero para seleccionar filas por posición, igual que ya hace `load_split` para
comprobar el hash: decir «no se lee» sería falso, y la revisión de #69 lo señaló con razón.
Lo que se garantiza es que esas filas no llegan a ningún ajuste ni a ninguna métrica.

La comprobación es un test que altera las filas del grupo `test` del CSV sintético, regenera
su manifiesto y exige métricas idénticas: una garantía de comportamiento, no una promesa en
un comentario.

### La evaluación no depende de la interfaz del modelo

`evaluate()` llamaba siempre a `predict_proba`, que es de scikit-learn; una red de Keras
expone `predict` y habría dado `AttributeError`. Como esta evaluación se anuncia compartida
para comparar baseline y red, eso la habría roto en #23 justo cuando hiciera falta.

Se separan dos cosas: `positive_probabilities(modelo, X)` obtiene la probabilidad de
`stroke=1` de cualquiera de las dos interfaces, y `compute_metrics(y, probabilidades,
umbral)` calcula las cinco métricas sin recibir modelo alguno, de modo que no puede depender
de su interfaz. `evaluate()` queda como atajo de las dos.

Una salida de dos unidades no se interpreta por cuenta propia y una probabilidad fuera de 0 a
1 es un error, no un número que ajustar: un modelo sin sigmoide daría métricas con aspecto
válido calculadas sobre logits.

## Risks / Trade-offs

- **Precisión baja.** Con `balanced` y umbral 0.5 el baseline marcará muchos falsos
  positivos. Es el listón, no el entregable; #17 y #31 deciden el punto de operación.
- **`age_tree` añade una decisión aprendida.** Aunque se ajusta solo con train, hace el
  baseline menos trivial de explicar. Mitigado porque es un parámetro, no código.
- **Umbral 0.5 sobre un modelo balanceado** no es el umbral que se entregará; las cinco
  métricas lo dicen explícitamente en cada salida para que nadie lo lea como definitivo.
- **El baseline no se guarda.** Cada ejecución reentrena (segundos, con semilla fija). Evita
  inventar un formato de artefacto antes de que #20 lo fije.

## Migration Plan

No hay nada que migrar: el módulo es nuevo y ningún consumidor depende todavía de él. Tras
el merge, `task spec:archive ID=train-logistic-baseline` en una PR pequeña.
