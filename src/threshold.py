"""Elige el umbral del baseline sobre validación, sin tocar el valor por omisión.

La regla la acordó el equipo el 15/12/2026: máximo recall de la clase positiva entre los
umbrales cuya precisión alcance un mínimo declarado y, entre empates, mayor precisión.
El mínimo quedó fijado en #31: 0.13, el mismo valor provisional de #17. La medida que lo
respalda está en docs/experimentos.md; con el modelo elegido, cualquier mínimo entre 0.10 y
0.15 lleva al mismo umbral, así que la decisión no depende de acertar la cifra exacta.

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
    METRICS,
    build_baseline,
    compute_metrics,
    fit_baseline,
    load_groups,
    positive_probabilities,
)

# Acuerdo del equipo del 15/12/2026, fijado como definitivo en #31 con la medida de #30.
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


def _validate_labels(y) -> np.ndarray:
    """Rechaza etiquetas que no sean 0 o 1 en lugar de truncarlas en silencio.

    `np.asarray(y, dtype=int)` convertiria [0.2, 1.8] en [0, 1] y devolveria metricas con
    apariencia valida. Detectado por David al revisar la #76.
    """
    array = np.asarray(y)
    if array.dtype == bool:
        return array.astype(int)
    if not np.issubdtype(array.dtype, np.number):
        raise ValueError("Las etiquetas deben ser 0 o 1, no texto ni objetos.")
    if not np.all(np.isfinite(array)):
        raise ValueError("Las etiquetas deben ser 0 o 1: hay valores no finitos.")
    if not np.all(array == np.rint(array)):
        raise ValueError("Las etiquetas deben ser 0 o 1, no valores fraccionarios.")
    labels = array.astype(int)
    if not np.all(np.isin(labels, (0, 1))):
        raise ValueError("Las etiquetas deben ser 0 o 1.")
    return labels


def publishable_threshold(threshold: float, y, probabilities) -> float:
    """Menos decimales que reproducen exactamente las metricas del umbral completo.

    Un umbral redondeado a ciegas no sirve para copiarlo: con min_precision 0.15, publicar
    0.5987 en lugar del valor completo baja la precision a 0.1476 e incumple ese mismo
    minimo. Aqui se publica el valor mas corto que conserva recall, precision y F1.
    """
    labels = _validate_labels(y)
    reference = compute_metrics(labels, probabilities, threshold=float(threshold))
    exact = ("recall", "precision", "f1")
    for decimals in range(4, 18):
        candidate = round(float(threshold), decimals)
        if not 0.0 <= candidate <= 1.0:
            continue
        measured = compute_metrics(labels, probabilities, threshold=candidate)
        if all(measured[metric] == reference[metric] for metric in exact):
            return candidate
    return float(threshold)


def choose_threshold(y, probabilities, min_precision: float = MIN_PRECISION) -> dict[str, float]:
    """Devuelve el umbral elegido, el mínimo aplicado y las cinco métricas en ese punto.

    El desempate forma parte de la regla: varios umbrales alcanzan el mismo recall máximo y
    sin él se tomaría el más bajo, que detecta lo mismo con peor precisión.
    """
    floor = _validate_min_precision(min_precision)
    labels = _validate_labels(y)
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
        "published_threshold": publishable_threshold(threshold, labels, probabilities),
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


def precision_recall_points(y, probabilities) -> list[dict[str, float]]:
    """La curva entera: un punto por umbral distinto, sin seleccionar ninguno.

    `precision_recall_table` resume cinco minimos de precision y sirve para decidir, pero no
    es la curva: en validacion hay mas de mil umbrales. Detectado por David al revisar la #76.
    """
    labels = _validate_labels(y)
    precision, recall, thresholds = precision_recall_curve(labels, probabilities)
    return [
        {
            "threshold": float(thresholds[index]),
            "precision": float(precision[index]),
            "recall": float(recall[index]),
        }
        for index in range(len(thresholds))
    ]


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
    print(f"{'min_precision':>13} {'umbral':>12} {'recall':>8} {'precision':>10} {'detecta':>9}")
    for row in rows:
        print(
            f"{row['min_precision']:>13.10g} {row['published_threshold']:>12} "
            f"{row['recall']:>8.4f} {row['precision']:>10.4f} "
            f"{row['detected']:>4}/{row['n_positives']:<4}"
        )


def _print_curve(points: list[dict[str, float]]) -> None:
    print(f"# curva precision-recall en validacion: {len(points)} umbrales")
    print(f"{'umbral':>20} {'precision':>10} {'recall':>8}")
    for point in points:
        print(f"{point['threshold']:>20.17g} {point['precision']:>10.4f} {point['recall']:>8.4f}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Elige el umbral del baseline en validación.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--bmi-strategy", default=BMI_STRATEGY)
    parser.add_argument("--min-precision", type=float, default=MIN_PRECISION)
    parser.add_argument(
        "--curve", action="store_true", help="imprime la curva completa, un punto por umbral"
    )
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
        f"umbral {chosen['published_threshold']} con min_precision "
        f"{chosen['min_precision']:.10g} sobre {len(features)} pacientes de validación"
    )
    print(f"  umbral completo: {chosen['threshold']:.17g}")
    for metric in METRICS:
        # El umbral no se redondea a cuatro decimales: ese valor no reproduce sus metricas.
        formato = ".17g" if metric == "threshold" else ".4f"
        print(f"  {metric}: {chosen[metric]:{formato}}")
    print()
    _print_table(precision_recall_table(labels, probabilities))
    if args.curve:
        print()
        _print_curve(precision_recall_points(labels, probabilities))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
