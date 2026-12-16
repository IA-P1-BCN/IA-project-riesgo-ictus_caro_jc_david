"""Elige el umbral del baseline sobre validación, sin tocar el valor por omisión.

La regla la acordó el equipo el 15/12/2026: máximo recall de la clase positiva entre los
umbrales cuya precisión alcance un mínimo declarado y, entre empates, mayor precisión.
El mínimo vigente es provisional; su valor definitivo se decide en #31.

No elige nada mirando el grupo de test, no escribe archivos y no cambia `THRESHOLD`: el
umbral elegido se suministra de forma explícita a quien lo quiera aplicar.
Contrato en openspec/specs/baseline-training/.
"""

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import precision_recall_curve

from src.baseline import (
    BMI_STRATEGY,
    CLASS_WEIGHT,
    DEFAULT_CSV,
    DEFAULT_MANIFEST,
    build_baseline,
    compute_metrics,
    fit_baseline,
    load_groups,
    positive_probabilities,
)

# Acuerdo del equipo del 15/12/2026, provisional: el valor definitivo es #31.
# Decisión educativa medida en validación; no acredita validez clínica.
MIN_PRECISION = 0.13
PRECISION_GRID = (0.10, 0.12, 0.13, 0.14, 0.15)


def _validate_min_precision(min_precision: float) -> float:
    if isinstance(min_precision, bool) or not isinstance(min_precision, (int, float)):
        raise ValueError("El mínimo de precisión debe ser un número entre 0 y 1.")
    value = float(min_precision)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError("El mínimo de precisión debe ser un número entre 0 y 1.")
    return value


def choose_threshold(y, probabilities, min_precision: float = MIN_PRECISION) -> dict[str, float]:
    """Devuelve el umbral elegido, el mínimo aplicado y las cinco métricas en ese punto.

    El desempate forma parte de la regla: varios umbrales alcanzan el mismo recall máximo y
    sin él se tomaría el más bajo, que detecta lo mismo con peor precisión.
    """
    floor = _validate_min_precision(min_precision)
    labels = np.asarray(y, dtype=int)
    positives = int(labels.sum())
    if positives == 0:
        raise ValueError("No hay ningún positivo en el grupo: no se puede elegir un umbral.")

    precision, recall, thresholds = precision_recall_curve(labels, probabilities)
    # precision_recall_curve añade un punto final sin umbral asociado.
    precision, recall = precision[:-1], recall[:-1]

    reachable = precision >= floor
    if not reachable.any():
        raise ValueError(
            f"Ningún umbral alcanza una precisión de {floor}: "
            f"la máxima disponible es {precision.max():.4f}."
        )

    best_recall = recall[reachable].max()
    tied = reachable & (recall == best_recall)
    chosen = int(np.argmax(np.where(tied, precision, -1.0)))
    threshold = float(thresholds[chosen])

    return {
        **compute_metrics(labels, probabilities, threshold=threshold),
        "min_precision": floor,
        "n_positives": positives,
    }


def precision_recall_table(
    y, probabilities, grid: tuple[float, ...] = PRECISION_GRID
) -> list[dict[str, float]]:
    """Una fila por mínimo alcanzable de la rejilla; los inalcanzables se omiten sin fallar."""
    rows = []
    for floor in grid:
        try:
            chosen = choose_threshold(y, probabilities, min_precision=floor)
        except ValueError:
            continue
        detected = round(chosen["recall"] * chosen["n_positives"])
        rows.append({**chosen, "detected": detected})
    return rows


def run_threshold(
    csv_path: Path = DEFAULT_CSV,
    manifest_path: Path = DEFAULT_MANIFEST,
    bmi_strategy: str = BMI_STRATEGY,
    class_weight: str | None = CLASS_WEIGHT,
    min_precision: float = MIN_PRECISION,
) -> dict[str, float]:
    """Entrena con `train`, elige el umbral con `validation` y no escribe nada."""
    groups = load_groups(csv_path, manifest_path)
    model = fit_baseline(
        build_baseline(bmi_strategy=bmi_strategy, class_weight=class_weight), *groups["train"]
    )
    features, labels = groups["validation"]
    probabilities = positive_probabilities(model, features)
    return {
        **choose_threshold(labels, probabilities, min_precision=min_precision),
        "n_validation": len(features),
    }


def _print_table(rows: list[dict[str, float]]) -> None:
    print(f"{'min_precision':>13} {'umbral':>8} {'recall':>8} {'precision':>10} {'detecta':>9}")
    for row in rows:
        print(
            f"{row['min_precision']:>13.2f} {row['threshold']:>8.4f} {row['recall']:>8.4f} "
            f"{row['precision']:>10.4f} {row['detected']:>4}/{row['n_positives']:<4}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Elige el umbral del baseline en validación.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--bmi-strategy", default=BMI_STRATEGY)
    parser.add_argument("--min-precision", type=float, default=MIN_PRECISION)
    args = parser.parse_args(argv)

    groups = load_groups(args.csv, args.manifest)
    model = fit_baseline(build_baseline(bmi_strategy=args.bmi_strategy), *groups["train"])
    features, labels = groups["validation"]
    probabilities = positive_probabilities(model, features)

    try:
        chosen = choose_threshold(labels, probabilities, min_precision=args.min_precision)
    except ValueError as error:
        print(f"No se eligió umbral: {error}", file=sys.stderr)
        return 1

    print(
        f"umbral {chosen['threshold']:.4f} con min_precision {chosen['min_precision']:.2f} "
        f"sobre {len(features)} pacientes de validación"
    )
    for metric, value in chosen.items():
        if metric not in ("min_precision", "n_positives"):
            print(f"  {metric}: {value:.4f}")
    print()
    _print_table(precision_recall_table(labels, probabilities))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
