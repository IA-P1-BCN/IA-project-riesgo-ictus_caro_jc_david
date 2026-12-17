# Experimentos en MLflow y paquete del modelo

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.
Historia #24: registro (#27), experimentos del baseline (#28) y de la red (#29).
Contrato del paquete en [openspec/specs/model-package/](../openspec/specs/model-package/spec.md);
el del registro, en [openspec/specs/experiment-tracking/](../openspec/specs/experiment-tracking/spec.md).

## Uso

```bash
task model:train MODEL=logreg NAME=logreg-median                  # baseline (#28)
task model:train MODEL=red NAME=red-dropout05 DROPOUT=0.5          # red (#29)
task model:tune      # búsqueda con Optuna (#33): 30 pruebas anidadas en MLflow
task mlflow:export   # reports/experimentos.csv: la evidencia que se sube a Git
task mlflow:ui       # interfaz en localhost:5001
```

Nombres `<modelo>-<qué cambia>`. Cada ejecución entrena con `train`, elige el umbral en
validación con la regla de #17 (máximo recall con precisión >= 0.13) y registra en el
experimento `ictus`:

| Qué | Dónde |
|---|---|
| parámetros, semilla, hashes del CSV y de los índices de la partición | `params` |
| las cinco métricas fijas de [ml-rules.md](agents/ml-rules.md), en validación | `metrics` |
| `author` (login de GitHub, `ICTUS_AUTHOR`), `model` (`logreg` o `red`), `package_version` | `tags` |
| el paquete: `config.json`, `preprocessor.pkl` y `model.pkl` o `model.keras` | artefacto `package/` |

El paquete se escribe también en `models/<fecha>-<nombre>-<run>/`, que no se versiona salvo el
modelo final (ver abajo). La API lo
carga con `load_package` y consulta con `predict` (`src/model_package.py`); la ruta llega por
`MODEL_PACKAGE_DIR`, nunca por la petición. `mlflow.db` es local de cada persona: por eso
`reports/experimentos.csv` es la evidencia compartida.

## Resultados en validación (16/12/2026)

`reports/experimentos.csv`, 1022 pacientes, 50 con ictus; umbral elegido por la regla de #17:

| Ejecución | Cambia | recall | precision | f1 | roc_auc | threshold |
|---|---|---|---|---|---|---|
| logreg-median | baseline, IMC por mediana | 0.8800 | 0.1366 | 0.2366 | 0.8418 | 0.4268687 |
| logreg-age-tree | IMC por tramos de edad | 0.8800 | 0.1384 | 0.2391 | 0.8418 | 0.4303 |
| red-base | 32-16, Dropout 0.3, L2 1e-3 | 0.9000 | 0.1475 | 0.2535 | 0.8376 | 0.5181 |
| red-dropout05 | Dropout 0.5 | 0.9000 | 0.1385 | 0.2400 | 0.8356 | 0.505 |
| red-64-32 | capas 64-32 | 0.8400 | 0.1300 | 0.2252 | 0.8311 | 0.49585 |
| **red-optuna** | mejor de Optuna (#33): 32, Dropout 0.5 | **0.9000** | **0.1520** | 0.2601 | 0.8454 | 0.5137 |

**Baseline (#28).** Imputar el IMC por edad no cambia el recall (44 de 50) y gana un
poco de precisión (0.137 → 0.138, 4 falsos positivos menos): la mediana sigue
bastando, como ya concluyó #16.

**Red (#29).** La configuración de #21 es la mejor de las tres. Más Dropout no detecta a
nadie más y pierde precisión; una red mayor sobreajusta antes (mejor época 11 frente a 21) y
detecta 3 pacientes menos. Con 50 positivos, un paciente mueve el recall dos puntos.

## Búsqueda de hiperparámetros con Optuna (#33)

`task model:tune` prueba 30 configuraciones de la red (TPE, semilla 42): capas {16, 32, 32-16,
64-32}, Dropout 0.0-0.5, L2 1e-5-1e-2 y tasa de aprendizaje 1e-4-1e-2. Cada prueba se puntúa
con la misma regla de #17: primero recall; a igual recall, precisión. Las 30 son ejecuciones
anidadas de `optuna-red` en MLflow y filas `optuna-red-0NN` del CSV. Repetida, da lo mismo.

La mejor, la prueba 17 (una capa de 32, Dropout 0.5, L2 7.3e-5, tasa 7.2e-3), se empaqueta como
`red-optuna`. Detecta los mismos 45 de 50 pacientes que `red-base`, con unos 9 falsos positivos
menos (precisión 0.1475 → 0.1520) y mejor AUC (0.8376 → 0.8454). 20 de las 30 pruebas llegan a
recall 0.90 y ninguna lo supera: el techo lo pone el dato, no la configuración. Las redes de dos
capas anchas (64-32) quedan peor, como ya mostró `red-64-32`.

Cautela: elegir entre 30 configuraciones con solo 50 positivos de validación da una cifra
optimista. La ganancia es de precisión, pequeña; el test (#32) dirá si se mantiene.

## Estrategias de desbalance (#30)

Las reglas de modelado admiten tres formas de tratar el 5 % de positivos, y hasta aquí todas las
ejecuciones usaban la primera sin medir las otras. `task model:train IMBALANCE=…` las hace
explícitas y excluyentes: `class_weight` pesa las clases, `oversample` duplica filas de la
minoría **solo en train** (3.066 filas pasan a 5.834, validación intacta) y `threshold` no corrige
nada durante el ajuste y deja todo el trabajo al umbral. Combinar las dos primeras corregiría dos
veces el mismo sesgo, así que con `oversample` y `threshold` el clasificador se ajusta sin pesos.

| Ejecución | Estrategia | recall | precision | roc_auc | threshold | Detecta |
|---|---|---|---|---|---|---|
| logreg-class-weight | `class_weight` | 0.8800 | 0.1366 | 0.8418 | 0.42687 | 44/50 |
| logreg-oversample | `oversample` | 0.8800 | 0.1371 | 0.8421 | 0.417597 | 44/50 |
| logreg-threshold | `threshold` | 0.8200 | 0.1380 | 0.8464 | 0.04588 | 41/50 |
| **red-class-weight** | `class_weight` | **0.9000** | **0.1475** | 0.8376 | 0.5181 | **45/50** |
| red-oversample | `oversample` | 0.7800 | 0.1393 | 0.8225 | 0.35269 | 39/50 |
| red-threshold | `threshold` | 0.9000 | 0.1364 | 0.8397 | 0.0404 | 45/50 |

**Pesar y duplicar son la misma cosa en el baseline.** 44 de 50 con las dos, y 0.1366 frente a
0.1371 de precisión. Es lo esperado: `class_weight="balanced"` multiplica la pérdida de la
minoría por la ratio mayoría/minoría (19,58), y duplicar sus filas hasta igualar aplica esa misma
proporción de forma discreta. Duplicar no aporta nada que pesar no haga ya, y añade 2.768 filas.

**Sin corregir durante el ajuste, el umbral baja a 0.046 y 0.040.** El modelo comprime las
probabilidades cerca de cero y el umbral tiene que ir a buscarlas. Aun así detecta 41 de 50
(baseline) y 45 de 50 (red): el umbral solo ya hace la mayor parte del trabajo.

**El AUC no decide.** `threshold` tiene el mejor roc_auc en los dos modelos (0.8464 y 0.8397) y no
es la mejor opción en el punto elegido. El AUC puntúa el orden completo; la decisión usa un punto
de ese orden. Por eso la regla es recall con precisión mínima, y no AUC.

**La red con `oversample` es la peor (39/50), pero la comparación no es limpia.** `fit_network`
aplica los pesos de clase también a la pérdida de validación, así que con `class_weight` el
EarlyStopping vigila un `val_loss` donde la minoría cuenta 19,58 veces más, y con las otras dos
vigila uno sin pesar, dominado por los 972 negativos de validación. Parte de la diferencia es del
criterio de parada, no del sobremuestreo. Queda anotado como límite, no como conclusión.

**Decisión: se mantiene `class_weight`.** En el baseline empata con el sobremuestreo y gana al
umbral solo; en la red es la mejor medida. `red-class-weight` reproduce `red-base` en las cinco
métricas, lo que confirma que hacer la estrategia explícita no cambió el comportamiento anterior.

`logreg-class-weight` y `logreg-median` son la misma configuración y coinciden en recall,
precisión, F1 y AUC, pero publican umbrales distintos: 0.42687 y 0.4268687. El valor sin redondear
en Windows es 0.4268713, unas 2,6e-6 por encima del publicado desde el otro equipo: los dos ajustes
no son idénticos, aunque ordenan igual a los pacientes. La causa no está medida. No cambia a quién
detecta el modelo en validación.

## Evidencia compartida y su límite

`mlflow.db` es local. Cada persona exporta solo sus ejecuciones, de modo que `task mlflow:export`
**mezcla** con lo que ya hay en `reports/experimentos.csv` en vez de sobrescribirlo: una ejecución
con el mismo `run_id` se actualiza y las de otras máquinas se conservan. Las 37 filas anteriores a
esa columna solo se sustituyen si la nueva repite todos sus datos; si no, quedan las dos. Antes sobrescribía, y
exportar desde un equipo borraba las 37 filas de los demás sin avisar (detectado al hacer #30).
El acuerdo de evidencia sigue sin cerrar en [acuerdos](agents/acuerdos.md).

Elegir el modelo final es de #31, con la regla escrita en el README **antes** de mirar el
test (#32).

## Modelo final versionado

El paquete elegido en #31, `models/2026-12-16-red-optuna-4c5e184c/`, es el único que está en Git:
lo necesitan la evaluación en test (#32) y el despliegue (#38), y `mlflow.db` es local de cada
persona. Lleva pesos y agregados del preprocesado (medianas, medias, escalas y categorías),
ningún paciente; el CSV sigue sin redistribuirse.

Su entrenamiento es la ejecución `red-optuna` con run id **`4c5e184c6a2143b8a59748a8ba095a84`**
(experimento `ictus`, autor `jcxk`). Vive en el `mlflow.db` local de Juan Carlos, así que en
otra máquina solo se cita: el paquete guarda solo su prefijo, en el nombre de la versión (#101).
No es el id de la evaluación en test (#32), que será otra ejecución. Un test comprueba que el
paquete carga y que no cambia:

| Fichero | sha256 |
|---|---|
| `config.json` | `f3b705052bfa875ae2642bdb3f37ea4d4ef01445c88e9696f0dde27a146cbe16` |
| `model.keras` | `8effaebce081106a3d4b748e9cfaf4c1949734fe286347540e4ce7b98a056db6` |
| `preprocessor.pkl` | `f203ba68c1e5109c47d88c120cb0ca0ca03cc8c82ee6dd84a117f29490448031` |
