# Design

Autor: Carolay Vasquez (`carovasq`), con asistencia de IA mediante Claude Code.

## Qué sobremuestreo

| Alternativa | Por qué no / sí |
|---|---|
| **Duplicación aleatoria con semilla** (elegida) | Sin dependencias nuevas, determinista y explicable en el informe. Lo que se compara es la *estrategia*, no la variante de algoritmo. |
| SMOTE (`imbalanced-learn`) | Interpola pacientes sintéticos entre vecinos. Añade dependencia y, con variables categóricas codificadas y `bmi` imputado, inventa combinaciones que no son pacientes plausibles. Queda anotado como posible mejora. |
| Submuestreo de la mayoría | Dejaría train en 298 filas de 3.066: para igualar a 149 positivos hay que tirar 2.917 negativos. Se pierde más de lo que se gana. |

## Dónde vive

El sobremuestreo actúa sobre el grupo ya partido, no dentro del `Pipeline` de preprocesado. Un
`Pipeline` de scikit-learn aplica cada paso también al transformar validación y test, y la regla
es que el sobremuestreo no salga de train. Fuera del pipeline esa frontera es explícita y
comprobable con un test; dentro dependería de recordar qué pasos se aplican en `transform`.

## Por qué las estrategias se excluyen entre sí

`class_weight="balanced"` ya multiplica la pérdida de la clase minoritaria por 19,58, la ratio
mayoría/minoría de train (3.066 filas, 149 positivos). Duplicar
además las filas de esa clase aplica la misma corrección dos veces y el modelo acaba prediciendo
positivo casi siempre: recall alto y precisión hundida, que es justo lo que la regla de selección
penaliza. Por eso `oversample` y `threshold` ajustan con `class_weight=None`, y la ejecución
declara en MLflow cuál de las tres usó. `threshold` es el control: nada corrige el desbalance
durante el ajuste y todo el trabajo lo hace el umbral elegido en validación.

## Qué se compara

Tres estrategias por modelo (`logreg` y `red`), seis ejecuciones, todas con la misma partición,
la misma semilla y la misma regla de umbral. La diferencia entre ellas es la única variable.

## Mínimo de precisión definitivo y modelo final (#31)

El acuerdo de #17 dejó el mínimo en 0.13 «provisional, el definitivo lo fija #31». Medido sobre
el modelo elegido, en validación:

| Mínimo exigido | Umbral | recall | precision | Detecta | Falsos positivos |
|---|---|---|---|---|---|
| 0.10 a 0.15 | 0.5137 | 0.9000 | 0.1520 | 45/50 | 251 |
| 0.16 | 0.6177 | 0.6800 | 0.1635 | 34/50 | 174 |
| 0.18 | 0.6904 | 0.5400 | 0.1812 | 27/50 | 122 |
| 0.20 | 0.7559 | 0.3800 | 0.2184 | 19/50 | 68 |

**Se confirma 0.13.** No porque sea especial, sino porque no mueve el punto de operación del
modelo elegido: todo el tramo de 0.10 a 0.15 lleva al mismo umbral, 0.5137. El mínimo solo empieza
a morder en 0.16, donde comprar 1,2 puntos de precisión cuesta 11 pacientes sin detectar.
Confirmar el valor ya acordado mantiene además comparables las 43 ejecuciones ya publicadas.

**Hasta dónde llega esa medida.** La tabla es de `red-optuna`, así que acredita la estabilidad de
*su* umbral, no que siga ganando a las demás candidatas en todo el intervalo: para eso haría falta
la curva de cada una, que no está medida (lo señaló David al revisar la #99). En 0.13, el mínimo
acordado, gana con 45 de 50 y la mayor precisión del grupo que llega a ese recall.

**Modelo final: `red-optuna`.** Aplicando la regla a las 43 ejecuciones gana con 45 de 50 y la
mayor precisión del grupo que llega a ese recall (0.1520 frente a 0.1475 de `red-base`). Se
reprodujo en Windows desde los hiperparámetros publicados y da las cinco métricas idénticas,
umbral incluido, así que la elección no depende de la máquina que la entrenó.

**Lo que la regla no dice, y conviene recordar en el informe:** 45 de 50 cuesta marcar 296 de los
1.022 pacientes de validación, 251 de ellos sanos. Es la consecuencia de priorizar el recall con
un 5 % de positivos, y es una decisión educativa: no acredita validez clínica. La ventaja sobre
`red-base` son unos 9 falsos positivos menos, elegida entre 30 configuraciones y 43 ejecuciones
con 50 positivos: optimista por construcción. El test (#32) dirá cuánto se sostiene.
