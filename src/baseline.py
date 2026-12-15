"""Baseline de regresión logística: ajusta con entrenamiento y mide en validación.

El grupo de test no interviene en ningún ajuste ni métrica, no registra en MLflow (#27),
no guarda artefactos (#20) y no elige el umbral (#17).
Contrato en openspec/specs/baseline-training/ (propuesta archivada en
openspec/changes/archive/2026-12-15-train-logistic-baseline/).
"""

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline

from src.preprocess import build_preprocessor
from src.split import DEFAULT_CSV, DEFAULT_MANIFEST, SEED, load_split

METRICS = ("recall", "precision", "f1", "roc_auc", "threshold")
THRESHOLD = 0.5
# Acuerdo «Preprocesado (4.1)», revisado el 15/12/2026: docs/agents/acuerdos.md.
BMI_STRATEGY = "median"
CLASS_WEIGHT = "balanced"
MAX_ITER = 1000
TRAINING_GROUPS = ("train", "validation")


def build_baseline(
    bmi_strategy: str = BMI_STRATEGY,
    class_weight: str | None = CLASS_WEIGHT,
    max_iter: int = MAX_ITER,
) -> Pipeline:
    """Crea un Pipeline NUEVO sin ajustar; el preprocesado solo verá lo que reciba fit."""
    return Pipeline(
        [
            ("preprocesado", build_preprocessor(bmi_strategy=bmi_strategy)),
            (
                "clasificador",
                LogisticRegression(
                    class_weight=class_weight,
                    max_iter=max_iter,
                    random_state=SEED,
                ),
            ),
        ]
    )


def fit_baseline(model: Pipeline, X: pd.DataFrame, y) -> Pipeline:
    """Ajusta exigiendo convergencia: un ajuste incompleto no produce métricas."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        try:
            return model.fit(X, y)
        except ConvergenceWarning as error:
            raise ValueError(
                "El ajuste no alcanzó la convergencia; aumentar max_iter "
                "antes de interpretar cualquier métrica."
            ) from error


def positive_probabilities(model, X) -> np.ndarray:
    """Probabilidad de stroke=1, sea cual sea la interfaz del modelo.

    scikit-learn expone predict_proba con una columna por clase; Keras expone predict con
    una sola columna de salida sigmoide. Cada modelo obtiene aquí sus probabilidades y el
    cálculo de métricas no necesita saber cuál es.
    """
    if hasattr(model, "predict_proba"):
        raw = np.asarray(model.predict_proba(X), dtype=float)
        if raw.ndim != 2 or raw.shape[1] != 2:
            raise ValueError(
                "predict_proba debe devolver una columna por clase; "
                f"devolvió una forma {raw.shape}."
            )
        return raw[:, 1]
    if hasattr(model, "predict"):
        raw = np.asarray(model.predict(X), dtype=float)
        if raw.ndim == 2 and raw.shape[1] == 1:
            raw = raw[:, 0]
        if raw.ndim != 1:
            raise ValueError(
                "predict debe devolver una sola columna de probabilidades de stroke=1; "
                f"devolvió una forma {raw.shape}. Una salida de dos unidades no se "
                "interpreta por cuenta propia."
            )
        return raw
    raise ValueError("El modelo no expone predict_proba ni predict.")


def compute_metrics(y, probabilities, threshold: float = THRESHOLD) -> dict[str, float]:
    """Las cinco métricas de docs/agents/ml-rules.md, a partir de probabilidades ya obtenidas.

    Función común a baseline y red: no recibe un modelo, así que no puede depender de su
    interfaz y los números siguen siendo comparables entre modelos.
    """
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        raise ValueError("El umbral debe ser un número entre 0 y 1.")
    if not 0.0 <= float(threshold) <= 1.0:
        raise ValueError("El umbral debe ser un número entre 0 y 1.")
    labels = np.asarray(y)
    if set(np.unique(labels)) != {0, 1}:
        raise ValueError("La evaluación requiere ambas clases de stroke en el grupo.")
    scores = np.asarray(probabilities, dtype=float)
    if scores.shape != labels.shape:
        raise ValueError("Hay una probabilidad por paciente: las longitudes deben coincidir.")
    if not np.isfinite(scores).all() or scores.min() < 0.0 or scores.max() > 1.0:
        raise ValueError(
            "Las probabilidades deben ser finitas y estar entre 0 y 1: una salida sin "
            "sigmoide daría métricas sin sentido en lugar de un error."
        )
    predicted = scores >= float(threshold)
    return {
        "recall": float(recall_score(labels, predicted, zero_division=0)),
        "precision": float(precision_score(labels, predicted, zero_division=0)),
        "f1": float(f1_score(labels, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(labels, scores)),
        "threshold": float(threshold),
    }


def evaluate(model, X, y, threshold: float = THRESHOLD) -> dict[str, float]:
    """Atajo: obtiene las probabilidades del modelo y calcula las cinco métricas."""
    return compute_metrics(y, positive_probabilities(model, X), threshold=threshold)


def load_groups(
    csv_path: Path = DEFAULT_CSV, manifest_path: Path = DEFAULT_MANIFEST
) -> dict[str, tuple[pd.DataFrame, np.ndarray]]:
    """Entrega entrenamiento y validación; las filas del grupo de test no se devuelven.

    El archivo se lee entero para seleccionar filas por posición, como ya hace load_split
    para comprobar su hash: lo que no ocurre es que el grupo de test llegue a un ajuste
    o a una métrica.

    Delega en load_split la identidad del CSV: hash, filas, configuración e índices.
    Ordena las posiciones para no depender de cómo las listara el manifiesto.
    """
    indices = load_split(csv_path, manifest_path)["indices"]
    frame = pd.read_csv(csv_path)
    if "stroke" not in frame.columns:
        raise ValueError("El CSV debe incluir stroke.")
    predictors = frame.drop(columns="stroke")
    labels = frame["stroke"].to_numpy(dtype=int)
    return {
        name: (
            predictors.iloc[sorted(indices[name])].reset_index(drop=True),
            labels[sorted(indices[name])],
        )
        for name in TRAINING_GROUPS
    }


def run_baseline(
    csv_path: Path = DEFAULT_CSV,
    manifest_path: Path = DEFAULT_MANIFEST,
    bmi_strategy: str = BMI_STRATEGY,
    class_weight: str | None = CLASS_WEIGHT,
    threshold: float = THRESHOLD,
) -> dict[str, float]:
    """Entrena y mide en validación sin escribir nada. Devuelve métricas, no el modelo."""
    groups = load_groups(csv_path, manifest_path)
    model = fit_baseline(
        build_baseline(bmi_strategy=bmi_strategy, class_weight=class_weight), *groups["train"]
    )
    metrics = evaluate(model, *groups["validation"], threshold=threshold)
    return {
        **metrics,
        "n_train": len(groups["train"][0]),
        "n_validation": len(groups["validation"][0]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="CSV original verificado")
    parser.add_argument(
        "--manifest", type=Path, default=DEFAULT_MANIFEST, help="Manifiesto compartido de #14"
    )
    parser.add_argument(
        "--bmi-strategy", default=BMI_STRATEGY, choices=("median", "age_tree"), help="Imputa bmi"
    )
    args = parser.parse_args(argv)
    try:
        result = run_baseline(args.csv, args.manifest, bmi_strategy=args.bmi_strategy)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(
        f"Regresión logística (class_weight={CLASS_WEIGHT}, bmi={args.bmi_strategy}, seed={SEED})"
    )
    print(f"Entrenamiento: {result['n_train']} filas | Validación: {result['n_validation']} filas")
    for name in METRICS:
        print(f"{name}: {result[name]:.4f}")
    print("Umbral sin ajustar (#17). Test reservado; sin evaluación en test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
