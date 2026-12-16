"""Cinco rondas del baseline solo dentro de train, sin seleccionar modelo o umbral.

No persiste modelos, pacientes o predicciones ni registra experimentos en MLflow.
Contrato: openspec/changes/cross-validate-logistic-baseline/.
"""

import argparse
import json
import math
import sys
from numbers import Real
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from src.baseline import METRICS, THRESHOLD, build_baseline, evaluate, fit_baseline, load_groups
from src.split import DEFAULT_CSV, DEFAULT_MANIFEST, SEED

N_SPLITS = 5


def _validate_inputs(X, y, threshold):
    if isinstance(threshold, (bool, np.bool_)) or not isinstance(threshold, Real):
        raise ValueError("El umbral debe ser un número finito entre 0 y 1.")
    if not math.isfinite(float(threshold)) or not 0 <= threshold <= 1:
        raise ValueError("El umbral debe ser un número finito entre 0 y 1.")
    if not isinstance(X, pd.DataFrame) or X.empty:
        raise ValueError("Los predictores deben ser una tabla no vacía.")
    if isinstance(y, pd.Series) and not y.index.equals(X.index):
        raise ValueError("Las etiquetas deben estar alineadas con los predictores.")
    labels = np.asarray(y)
    if labels.ndim != 1 or labels.dtype.kind not in "biuf":
        raise ValueError("Las etiquetas deben ser un vector numérico de 0 y 1.")
    if len(labels) != len(X):
        raise ValueError("Predictores y etiquetas deben tener la misma longitud.")
    if not np.isfinite(labels).all() or not np.isin(labels, (0, 1)).all():
        raise ValueError("Las etiquetas deben contener solo 0 y 1 finitos.")
    labels = labels.astype(int)
    if min(np.bincount(labels, minlength=2)) < N_SPLITS:
        raise ValueError("Se necesitan al menos cinco pacientes por clase en train.")
    return labels, float(threshold)


def cross_validate_baseline(X_train, y_train, threshold=THRESHOLD):
    """Ajusta cinco Pipelines nuevos y devuelve agregados, nunca modelos o pacientes.

    Un DataFrame y un vector se alinean por posición; una Series debe tener el mismo índice.
    La desviación poblacional describe estas cinco rondas, no un intervalo de confianza.
    """
    labels, threshold = _validate_inputs(X_train, y_train, threshold)
    splitter = StratifiedKFold(n_splits=N_SPLITS, shuffle=True, random_state=SEED)
    folds = []
    config = None
    for number, (fitting, checking) in enumerate(splitter.split(X_train, labels), start=1):
        model = build_baseline()
        if config is None:
            config = {
                "n_splits": N_SPLITS,
                "seed": SEED,
                "bmi_strategy": model.named_steps["preprocesado"].bmi_strategy,
                "threshold": threshold,
                "classifier_params": model.named_steps["clasificador"].get_params(deep=False),
            }
        try:
            fit_baseline(model, X_train.iloc[fitting], labels[fitting])
            metrics = evaluate(model, X_train.iloc[checking], labels[checking], threshold=threshold)
            if set(metrics) != set(METRICS) or not all(
                np.isfinite(value) and 0 <= value <= 1 for value in metrics.values()
            ):
                raise ValueError("Métricas inválidas en una ronda.")
            if metrics["threshold"] != threshold:
                raise ValueError("El umbral evaluado no coincide con el declarado.")
        except (ValueError, TypeError, FloatingPointError) as error:
            raise ValueError(
                f"No se pudo completar la ronda {number}: ajuste o evaluación inválidos."
            ) from error
        folds.append({"fold": number, "n_fit": len(fitting), "n_check": len(checking), **metrics})
    summary = {
        metric: {
            "mean": float(np.mean([fold[metric] for fold in folds])),
            "std": float(np.std([fold[metric] for fold in folds], ddof=0)),
        }
        for metric in ("recall", "f1")
    }
    return {"config": config, "n_train": len(labels), "folds": folds, "summary": summary}


def run_cross_validation(csv_path=DEFAULT_CSV, manifest_path=DEFAULT_MANIFEST, threshold=THRESHOLD):
    """Consume exactamente el train del baseline, sin otro cargador o conversión."""
    try:
        X, y = load_groups(csv_path, manifest_path)["train"]
    except (OSError, ValueError) as error:
        raise ValueError("No se pudieron cargar o validar el CSV y su manifiesto.") from error
    return cross_validate_baseline(X, y, threshold=threshold)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--threshold", type=float, default=THRESHOLD)
    args = parser.parse_args(argv)
    try:
        result = run_cross_validation(args.csv, args.manifest, threshold=args.threshold)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    # Una sola salida tras cinco rondas válidas. ASCII evita depender de cp1252/UTF-8.
    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
