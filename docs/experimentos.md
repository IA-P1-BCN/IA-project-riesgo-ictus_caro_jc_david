# Experimentos en MLflow y paquete del modelo

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.
Historia #24: registro (#27), experimentos del baseline (#28) y de la red (#29).
Contrato del paquete en [openspec/specs/model-package/](../openspec/specs/model-package/spec.md);
el del registro, propuesto en `openspec/changes/track-experiments-mlflow/`.

## Uso

```bash
task model:train MODEL=logreg NAME=logreg-median                  # baseline (#28)
task model:train MODEL=red NAME=red-dropout05 DROPOUT=0.5          # red (#29)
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

**Baseline (#28).** Imputar el IMC por edad no cambia el recall (44 de 50) y gana un
poco de precisión (0.137 → 0.138, 4 falsos positivos menos): la mediana sigue
bastando, como ya concluyó #16.

Elegir el modelo final es de #31, con la regla escrita en el README **antes** de mirar el
test (#32). Desbalance (sobremuestreo frente a umbral) es #30.
