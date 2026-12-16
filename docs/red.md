# Red densa Keras

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.
Historia #19: red (#21), curvas de pérdida (#22) y comparativa con el baseline (#23).
Contrato propuesto en [openspec/changes/train-dense-network/](../openspec/changes/train-dense-network/proposal.md); se archiva tras el merge.

## Uso

```bash
task model:network   # entrena, mide en validación y escribe reports/figures/network_loss.svg
task model:compare   # tabla baseline frente a red, con umbral 0.5 y con la regla de #17
```

Requieren `data/stroke.csv` (`task data:fetch`) y el manifiesto de #14. Ninguno lee el
grupo de test, guarda el modelo ni registra en MLflow: eso es #27.

## Qué hace

| Decisión | Valor | Por qué |
|---|---|---|
| Entradas | el preprocesado compartido de #13, ajustado solo con `train` | mismas 22 columnas que el baseline |
| Capas | 32 → 16, ReLU, salida sigmoide de 1 unidad | dataset pequeño (3066 filas): una red mayor solo memoriza |
| Regularización | Dropout 0.3 tras cada capa oculta y L2 1e-3 en sus pesos | criterio de evaluación «regularización» |
| Desbalance | `class_weight` equilibrado, n / (2 · n_clase), igual que el baseline | sin él la red predice siempre «sin ictus» |
| Parada | EarlyStopping sobre la pérdida de validación, paciencia 20, restaura la mejor época | validación decide cuándo parar; test no interviene |
| Pérdida de validación | ponderada con los mismos pesos de clase | si no, las dos curvas medirían cosas distintas |
| Reproducibilidad | semilla 42 y `enable_op_determinism` | dos ejecuciones dan las mismas métricas |
| Métricas | `compute_metrics` del baseline | los números son comparables por construcción |

## Curvas de pérdida (#22)

![Pérdida de entrenamiento y validación por época](../reports/figures/network_loss.svg)

Hay **sobreajuste a partir de la época 21**: la pérdida de entrenamiento sigue bajando
(0.493 → 0.457) mientras la de validación sube (0.504 → 0.517). EarlyStopping para en la
41 y **restaura los pesos de la época 21**, donde la distancia entre curvas es pequeña
(0.493 frente a 0.504); Dropout y L2 la mantienen así hasta ese punto.

## Comparativa en validación (#23, 16/12/2026)

`task model:compare`, 1022 pacientes de validación, 50 con ictus:

| Modelo | Umbral | recall | precision | f1 | roc_auc | threshold | detecta |
|---|---|---|---|---|---|---|---|
| Regresión logística | 0.5 por omisión | 0.7800 | 0.1408 | 0.2385 | 0.8418 | 0.5 | 39/50 |
| Regresión logística | regla #17 (precisión >= 0.13) | 0.8800 | 0.1366 | 0.2366 | 0.8418 | 0.4268687 | 44/50 |
| Red densa | 0.5 por omisión | 0.9000 | 0.1442 | 0.2486 | 0.8376 | 0.5 | 45/50 |
| Red densa | regla #17 (precisión >= 0.13) | 0.9000 | 0.1475 | 0.2535 | 0.8376 | 0.5181 | 45/50 |

**Conclusión.** Con la misma regla de umbral, la red detecta un paciente más (45 frente a 44
de 50) con algo más de precisión, pero ordena igual que el baseline (AUC 0.838 frente a
0.842): la diferencia es de un paciente y no basta para afirmar que la red sea mejor.

## Límites

- La red usa validación para parar y la comparativa para medir; el baseline no la usa para
  ajustar. Eso favorece ligeramente a la red: la elección final es de #31, antes del test.
- Con 50 positivos, un paciente mueve el recall dos puntos.
- Las métricas pueden variar en otra máquina en los últimos decimales (orden de operaciones
  de la CPU), igual que en `docs/baseline.md`.
- Sin evaluación en test: una sola vez, del modelo elegido (#32).
