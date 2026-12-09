# Reglas de modelado y evaluación

Contexto: solo un 5 % de positivos. Un modelo que diga siempre «no» acierta el 95 % y no sirve.
La métrica principal es el **recall** de la clase positiva, sin hundir la precisión.

## Particiones

- Una sola partición estratificada train / validación / test, con semilla fija (`SEED = 42`),
  hecha una vez y reutilizada por todos los experimentos.
- El preprocesado se ajusta **solo con train** (imputación, escalado, codificación).
- Fijar semillas de `numpy`, `random`, scikit-learn y TensorFlow en cada ejecución.

## Selección

- Modelo, hiperparámetros y **umbral** se eligen con validación (o validación cruzada en train).
- **El test se mira una sola vez**, con el modelo final ya elegido. Si se vuelve a mirar, se dice
  en el informe.
- Diferencia train–test de más de 5 puntos: es una alarma que se explica, no un número que se
  ajusta mirando el test.
- El desbalance se trata con `class_weight`, sobremuestreo (solo en train) o umbral, y se justifica.

## MLflow

Cada ejecución registra **siempre las mismas** métricas, en validación (y en test solo la final):

`recall`, `precision`, `f1`, `roc_auc`, `threshold`

Y además: parámetros, semilla, versión de los datos y el paquete del modelo
(modelo + preprocesado + configuración). Al menos cinco experimentos.

La regla para elegir el modelo final se escribe en el `README.md` antes de mirar el test.

Uso (propuesta; se confirma en [acuerdos](acuerdos.md)): `task mlflow:ui` → `localhost:5001`.
Almacén local en `mlflow.db` y artefactos en `mlruns/`, en la raíz (ignorados por git).

```python
import subprocess, mlflow

raiz = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
mlflow.set_tracking_uri(f"sqlite:///{raiz}/mlflow.db")  # también desde notebooks/
mlflow.set_experiment("ictus")  # lo crea task setup
with mlflow.start_run(run_name="red-dropout03"):  # <modelo>-<qué cambia>
    mlflow.set_tags({"author": "carovasq", "model": "red"})  # login de GitHub; logreg|red|…
```

## Informe

Recall, precisión, F1 y AUC-ROC en test, matriz de confusión, variables más influyentes y la
diferencia train–test.
