"""Entrena un modelo, elige su umbral en validación, lo registra en MLflow y lo empaqueta.

Cada ejecución registra en el experimento `ictus` los parámetros, la semilla, la identidad
de la partición, las cinco métricas fijas de ml-rules.md (en validación, con el umbral
elegido por la regla de #17) y el paquete del modelo (#20) como artefacto. El paquete se
escribe además en `models/<version>/`, que no se versiona en Git. El grupo de test no se lee.
"""

import argparse
import getpass
import os
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path

import mlflow

from src.baseline import (
    BMI_STRATEGY,
    CLASS_WEIGHT,
    METRICS,
    build_baseline,
    fit_baseline,
    load_groups,
    positive_probabilities,
)
from src.model_package import MODELS_DIR, partition_identity, write_package
from src.split import DEFAULT_CSV, DEFAULT_MANIFEST, SEED, load_split
from src.threshold import MIN_PRECISION, choose_threshold

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = "ictus"
MODEL_TAGS = {"logreg": "logreg", "red": "red"}
THRESHOLD_RULE = "máximo recall con precisión >= {min_precision}; empate: mayor precisión"


def default_author() -> str:
    """Login de GitHub si está configurado en git; si no, el usuario del sistema."""
    try:
        login = subprocess.check_output(
            ["git", "config", "--get", "github.user"], cwd=ROOT, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        login = ""
    return os.environ.get("ICTUS_AUTHOR") or login or getpass.getuser()


def _fit(model: str, groups: dict, bmi_strategy: str, network_params: dict):
    """Devuelve (modelo para el paquete, preprocesado ajustado, objeto para evaluar, params)."""
    if model == "logreg":
        pipeline = fit_baseline(build_baseline(bmi_strategy=bmi_strategy), *groups["train"])
        classifier = pipeline.named_steps["clasificador"]
        params = {"class_weight": CLASS_WEIGHT, "max_iter": classifier.max_iter}
        return classifier, pipeline.named_steps["preprocesado"], pipeline, "sklearn", params

    from src.network import DEFAULT_CONFIG, fit_network  # TensorFlow solo si hace falta.

    config = replace(DEFAULT_CONFIG, bmi_strategy=bmi_strategy, **network_params)
    pipeline = fit_network(*groups["train"], *groups["validation"], config=config)
    params = {
        **{key: value for key, value in asdict(config).items() if key != "bmi_strategy"},
        "epochs_trained": pipeline.epochs_trained,
        "best_epoch": pipeline.best_epoch,
    }
    params["hidden_units"] = "-".join(str(units) for units in config.hidden_units)
    return pipeline.model, pipeline.preprocessor, pipeline, "keras", params


def train(
    model: str,
    run_name: str,
    *,
    bmi_strategy: str = BMI_STRATEGY,
    network_params: dict | None = None,
    min_precision: float = MIN_PRECISION,
    csv_path: Path = DEFAULT_CSV,
    manifest_path: Path = DEFAULT_MANIFEST,
    models_dir: Path = MODELS_DIR,
    author: str | None = None,
) -> dict:
    """Una ejecución de MLflow completa. Devuelve métricas, parámetros, run_id y paquete."""
    if model not in MODEL_TAGS:
        raise ValueError(f"model: {sorted(MODEL_TAGS)}.")
    manifest = load_split(csv_path, manifest_path)
    groups = load_groups(csv_path, manifest_path)
    package_model, preprocessor, evaluable, kind, params = _fit(
        model, groups, bmi_strategy, network_params or {}
    )
    features, labels = groups["validation"]
    probabilities = positive_probabilities(evaluable, features)
    chosen = choose_threshold(labels, probabilities, min_precision=min_precision)
    metrics = {name: float(chosen[name]) for name in METRICS}
    metrics["threshold"] = float(chosen["published_threshold"])
    rule = THRESHOLD_RULE.format(min_precision=min_precision)
    identity = partition_identity(manifest)
    all_params = {
        "model": model,
        "bmi_strategy": bmi_strategy,
        "seed": SEED,
        "min_precision": min_precision,
        "threshold_rule": rule,
        "dataset_sha256": identity["dataset_sha256"],
        "indices_sha256": identity["indices_sha256"],
        "n_train": len(groups["train"][0]),
        "n_validation": len(features),
        **params,
    }

    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.set_tags({"author": author or default_author(), "model": MODEL_TAGS[model]})
        mlflow.log_params(all_params)
        mlflow.log_metrics(metrics)
        package = write_package(
            name=f"{run_name}-{run.info.run_id[:8]}",
            kind=kind,
            model=package_model,
            preprocessor=preprocessor,
            threshold=metrics["threshold"],
            threshold_provenance={"group": "validation", "rule": rule},
            metrics=metrics,
            metrics_group="validation",
            manifest=manifest,
            seed=SEED,
            params=all_params,
            models_dir=models_dir,
        )
        mlflow.log_artifacts(str(package), artifact_path="package")
        mlflow.set_tag("package_version", package.name)
    return {"run_id": run.info.run_id, "package": package, "metrics": metrics, "params": all_params}


def _network_params(args: argparse.Namespace) -> dict:
    params = {}
    if args.hidden:
        params["hidden_units"] = tuple(int(units) for units in args.hidden.split(","))
    for name in ("dropout", "l2", "learning_rate"):
        if getattr(args, name) is not None:
            params[name] = getattr(args, name)
    return params


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=sorted(MODEL_TAGS), required=True)
    parser.add_argument("--run-name", required=True, help="<modelo>-<qué cambia>, p. ej. red-base")
    parser.add_argument("--bmi-strategy", choices=("median", "age_tree"), default=BMI_STRATEGY)
    parser.add_argument("--hidden", help="Solo red: capas ocultas, p. ej. 64,32")
    parser.add_argument("--dropout", type=float, help="Solo red")
    parser.add_argument("--l2", type=float, help="Solo red")
    parser.add_argument("--learning-rate", type=float, help="Solo red")
    parser.add_argument("--min-precision", type=float, default=MIN_PRECISION)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args(argv)
    network_params = _network_params(args)
    if network_params and args.model != "red":
        parser.error("--hidden, --dropout, --l2 y --learning-rate solo valen con --model red")
    try:
        result = train(
            args.model,
            args.run_name,
            bmi_strategy=args.bmi_strategy,
            network_params=network_params,
            min_precision=args.min_precision,
            csv_path=args.csv,
            manifest_path=args.manifest,
        )
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Ejecución {args.run_name} ({result['run_id']}) en el experimento {EXPERIMENT}")
    for name in METRICS:
        value = result["metrics"][name]
        print(f"{name}: {value}" if name == "threshold" else f"{name}: {value:.4f}")
    package = result["package"]
    print(f"Paquete: {package.relative_to(ROOT) if package.is_relative_to(ROOT) else package}")
    print("Métricas en validación con el umbral de la regla de #17. Test reservado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
