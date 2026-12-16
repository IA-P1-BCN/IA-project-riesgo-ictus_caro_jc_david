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

## Resultados

Las ejecuciones del baseline (#28) y de la red (#29) se añaden aquí con sus conclusiones.
