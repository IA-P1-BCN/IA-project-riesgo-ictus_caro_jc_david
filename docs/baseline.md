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
| mide las cinco métricas de [ml-rules.md](agents/ml-rules.md) en validación | fijar el umbral elegido como valor por omisión |
| mide igual un modelo de scikit-learn y uno de Keras | interpretar una salida de dos unidades |
| trata el desbalance con `class_weight="balanced"` | sobremuestrear (#30) |
| falla si el ajuste no converge | registrar en MLflow (#27) |
| falla si el CSV no corresponde al manifiesto | guardar el modelo (#20) |

El umbral **por omisión sigue siendo 0.5** y así se mantiene: es una de las cinco métricas
y aparece en cada salida. Elegir un umbral mejor es `task model:threshold` (#17), que lo
devuelve sin cambiar este valor, para que la validación cruzada de #18 siga comparando contra
la misma referencia. En el límite exacto `probabilidad == umbral` se predice positivo, porque
aquí el falso negativo es el error caro.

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

## Umbral elegido (#17, 16/12/2026)

```bash
task model:threshold          # regla vigente, min_precision 0.13
task model:threshold MIN=0.14 # prueba otro mínimo
uv run python -m src.threshold --curve  # la curva entera, 1022 umbrales
```

La regla la acordó el equipo el 15/12: **máximo recall con precisión ≥ 0.13 y, entre empates,
mayor precisión**. El desempate no es un detalle: varios umbrales alcanzan el mismo recall
máximo, y sin él se toma el más bajo, que detecta lo mismo con peor precisión. Con 0.13 la
diferencia es 0.4269 (278 falsos positivos) frente a 0.3975 (294), con los mismos 44 detectados.

| min_precision | umbral publicado | recall | precision | detecta |
|---|---|---|---|---|
| 0.10 | 0.26879 | 0.9200 | 0.1029 | 46/50 |
| 0.12 | 0.3588 | 0.9000 | 0.1216 | 45/50 |
| **0.13** | **0.42687** | **0.8800** | **0.1366** | **44/50** |
| 0.14 | 0.4728 | 0.8400 | 0.1429 | 42/50 |
| 0.15 | 0.59866 | 0.6400 | 0.1517 | 32/50 |

Los umbrales llevan **los decimales mínimos que reproducen sus propias métricas**. Redondear
a cuatro los rompe: 0.4269 detecta 43 en vez de 44, y 0.5987 baja la precisión a 0.1476,
incumpliendo el mínimo de 0.15 que esa misma fila anuncia. El valor completo también se
imprime, y no coincide entre máquinas más allá del quinto decimal.

Frente al 0.5 declarado, el umbral elegido detecta **44 de los 50 pacientes con antecedentes
de ictus en vez de 39**, a
cambio de 40 falsas alarmas más. El salto de 0.14 a 0.15 cuesta diez pacientes por un punto de
precisión, así que 0.13 queda justo antes del precipicio. El índice de Youden da **el mismo
umbral**, lo que descarta que el resultado dependa de la forma concreta de la regla; no es una
validación independiente, porque ambas fórmulas usan los mismos pacientes y las mismas
probabilidades. La validación cruzada de #18 tampoco lo confirmaría desde fuera: mide la
variación interna del propio grupo de entrenamiento. Confirmación externa solo la daría el
grupo `test`, que se mira una sola vez y en #32.

Descartado: **máximo F1** (umbral 0.8134) detecta 16 de 50. Gana 12 puntos de precisión
hundiendo la métrica que `ml-rules.md` declara principal.

**0.13 es provisional y no acredita nada clínico.** Sale de una sola partición con 50
positivos, donde un paciente mueve el recall dos puntos; la variación entre particiones la
mide #18. El valor definitivo y la regla en el README son #31, y dónde se guarda el umbral
es #20. La tabla se reproduce con el comando: no hace falta fiarse de esta captura.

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
