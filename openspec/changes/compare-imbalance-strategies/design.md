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
