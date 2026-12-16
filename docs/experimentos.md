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

El paquete se escribe también en `models/<fecha>-<nombre>-<run>/` (no se versiona). La API lo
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

Elegir el modelo final es de #31, con la regla escrita en el README **antes** de mirar el
test (#32). Desbalance (sobremuestreo frente a umbral) es #30.
