"""Tabla comparativa baseline frente a red densa, solo con validación.

Los dos modelos se entrenan con el mismo grupo `train`, se miden con la misma función
(`compute_metrics`) sobre el mismo grupo `validation` y se comparan dos veces: con el umbral
por omisión (0.5) y con el umbral que cada uno obtiene al aplicar la regla de #17 (máximo
recall con precisión ≥ 0.13). El grupo de test no interviene.
"""

import argparse
import sys
from pathlib import Path

from src.baseline import (
    BMI_STRATEGY,
    METRICS,
    THRESHOLD,
    build_baseline,
    compute_metrics,
    fit_baseline,
    load_groups,
    positive_probabilities,
)
from src.network import DEFAULT_CONFIG, NetworkConfig, fit_network
from src.split import DEFAULT_CSV, DEFAULT_MANIFEST
from src.threshold import MIN_PRECISION, choose_threshold

MODELS = ("Regresión logística", "Red densa")


def compare_models(
    csv_path: Path = DEFAULT_CSV,
    manifest_path: Path = DEFAULT_MANIFEST,
    min_precision: float = MIN_PRECISION,
    config: NetworkConfig = DEFAULT_CONFIG,
) -> list[dict]:
    """Una fila por modelo y umbral, con las cinco métricas de validación."""
    groups = load_groups(csv_path, manifest_path)
    features, labels = groups["validation"]
    models = {
        MODELS[0]: fit_baseline(build_baseline(bmi_strategy=BMI_STRATEGY), *groups["train"]),
        MODELS[1]: fit_network(*groups["train"], *groups["validation"], config=config),
    }
    rows = []
    for name, model in models.items():
        probabilities = positive_probabilities(model, features)
        chosen = choose_threshold(labels, probabilities, min_precision=min_precision)
        for rule, threshold in (
            ("0.5 por omisión", THRESHOLD),
            (f"regla #17 (precisión ≥ {min_precision})", chosen["published_threshold"]),
        ):
            metrics = compute_metrics(labels, probabilities, threshold=threshold)
            detected = round(metrics["recall"] * int(labels.sum()))
            rows.append(
                {"model": name, "rule": rule, **metrics, "detected": f"{detected}/{labels.sum()}"}
            )
    return rows


def to_markdown(rows: list[dict]) -> str:
    header = "| Modelo | Umbral | " + " | ".join(METRICS) + " | detecta |"
    lines = [header, "|" + "---|" * (len(METRICS) + 3)]
    for row in rows:
        values = " | ".join(
            f"{row[name]:.4f}" if name != "threshold" else f"{row[name]}" for name in METRICS
        )
        lines.append(f"| {row['model']} | {row['rule']} | {values} | {row['detected']} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="CSV original verificado")
    parser.add_argument(
        "--manifest", type=Path, default=DEFAULT_MANIFEST, help="Manifiesto compartido de #14"
    )
    args = parser.parse_args(argv)
    try:
        rows = compare_models(args.csv, args.manifest)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(to_markdown(rows))
    print("\nSolo validación. Test reservado; sin evaluación en test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
