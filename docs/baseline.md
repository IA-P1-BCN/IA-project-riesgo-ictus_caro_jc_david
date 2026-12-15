# Baseline de regresión logística

El listón mínimo contra el que se juzga la red neuronal de #19. Si la red no lo supera en
validación, la red no aporta nada. Contrato completo en
[la propuesta OpenSpec](../openspec/changes/archive/2026-12-15-train-logistic-baseline/proposal.md);
las decisiones con alternativa, en su
[design.md](../openspec/changes/archive/2026-12-15-train-logistic-baseline/design.md).

## Uso

```sh
task data:fetch        # CSV verificado, si falta
task data:split        # manifiesto compartido, si falta
task model:baseline    # entrena y mide; BMI=median para la otra imputación
```

Reentrena en unos segundos con semilla fija, así que no se guarda el modelo: el formato del
artefacto lo fija #20 y lo escribe #27.

## Qué hace y qué no

| Hace | No hace |
|---|---|
| ajusta preprocesado y clasificador solo con el grupo `train` | usar el grupo `test` para ajustar o medir |
| mide las cinco métricas de [ml-rules.md](agents/ml-rules.md) en validación | ajustar el umbral (#17) |
| mide igual un modelo de scikit-learn y uno de Keras | interpretar una salida de dos unidades |
| trata el desbalance con `class_weight="balanced"` | sobremuestrear (#30) |
| falla si el ajuste no converge | registrar en MLflow (#27) |
| falla si el CSV no corresponde al manifiesto | guardar el modelo (#20) |

El umbral queda **declarado en 0.5**, no elegido: es una de las cinco métricas y por eso
aparece en cada salida. En el límite exacto `probabilidad == umbral` se predice positivo,
porque aquí el falso negativo es el error caro.

## Resultados medidos (15/12/2026)

Sobre `data/stroke.csv` verificado y el manifiesto compartido: 3066 filas de entrenamiento,
1022 de validación, 1022 reservadas sin tocar.

| Imputación del IMC | recall | precision | f1 | roc_auc | threshold |
|---|---|---|---|---|---|
| `median` (acordada, por omisión) | 0.7800 | **0.1408** | **0.2385** | 0.8418 | 0.5 |
| `age_tree` (alternativa) | 0.7800 | 0.1403 | 0.2378 | 0.8418 | 0.5 |

Cómo leerlo: con el umbral sin ajustar, el baseline detecta el 78 % de los casos positivos
de validación, pero solo 14 de cada 100 pacientes que marca lo son. Es el efecto esperado de
`class_weight="balanced"` con umbral 0.5, no un defecto que corregir aquí: el punto de
operación se elige en #17 y la regla de selección en #31. Un AUC de 0.84 dice que el modelo
ordena bien a los pacientes, así que mover el umbral tiene margen real.

**La imputación del IMC apenas cambia el resultado**: las dos estrategias dan el mismo recall
y el mismo AUC, y difieren cinco diezmilésimas en precisión, a favor de `median`. Con este
clasificador, la elección no es la que mueve las métricas.

Sobre esta tabla, el equipo cerró el acuerdo «Preprocesado (4.1)» en **`median`** el
15/12/2026 ([acuerdos.md](agents/acuerdos.md), [motivo y límites](preprocesado.md#estrategia-elegida-para-el-modelado)).
Este módulo usa `median` por omisión en consecuencia, y deja `age_tree` disponible con
`task model:baseline BMI=age_tree`. Las cifras de arriba son la reproducción ejecutable de
esa tabla, que es la confirmación que #68 pedía: mismo CSV verificado, mismo manifiesto
compartido y semilla 42.

Estos números son de **validación**. El test no se ha mirado y se mira una sola vez, en #32.

## Para quien construye encima

- `build_baseline(bmi_strategy, class_weight, max_iter)` devuelve un `Pipeline` clonable sin
  ajustar: #18 puede pasarlo a `cross_validate` tal cual.
- `fit_baseline(modelo, X, y)` ajusta exigiendo convergencia.
- `compute_metrics(y, probabilidades, umbral)` es **la función común**: recibe
  probabilidades y no un modelo, así que mide igual el baseline y la red. #17, #23 y #27 la
  reutilizan para que los números sigan siendo comparables.
- `positive_probabilities(modelo, X)` obtiene la probabilidad de `stroke=1` tanto de
  `predict_proba` (scikit-learn, una columna por clase) como de `predict` (Keras, una sola
  columna). `evaluate(modelo, X, y, umbral)` es el atajo que encadena ambas.
- `load_groups(csv, manifiesto)` entrega solo `train` y `validation`, ya validados.
