"""Busca hiperparámetros de la red con Optuna, en validación, y registra cada prueba en MLflow.

Cada prueba entrena la red con train y se puntúa con la regla de #17 en validación: máximo
recall con precisión >= MIN_PRECISION y, a igual recall, mayor precisión. Cada prueba es una
ejecución anidada de MLflow con las cinco métricas fijas; la ejecución madre guarda la mejor
configuración. El grupo de test no se lee. La mejor configuración se empaqueta después con
`task model:train`, cuyo comando exacto se imprime al final.
"""

import argparse
import sys
from dataclasses import asdict, replace
from pathlib import Path

import mlflow
import optuna

from src.baseline import BMI_STRATEGY, METRICS, load_groups, positive_probabilities
from src.model_package import partition_identity
from src.split import DEFAULT_CSV, DEFAULT_MANIFEST, SEED, load_split
from src.threshold import MIN_PRECISION, choose_threshold
from src.train import EXPERIMENT, THRESHOLD_RULE, default_author

DEFAULT_TRIALS = 30
HIDDEN_CHOICES = ("16", "32", "32-16", "64-32")
SEARCH_SPACE = (
    "hidden_units en {16, 32, 32-16, 64-32}; dropout 0.0-0.5 (paso 0.1); "
    "l2 1e-5-1e-2 (log); learning_rate 1e-4-1e-2 (log)"
)


def rule_score(metrics: dict | None, positives: int) -> float:
    """Ordena como la regla de #17: primero recall; a igual recall, precisión.

    Un paciente más detectado sube el recall 1/positives; la precisión se divide entre
    positives + 1, así que nunca pesa tanto como un paciente. Sin umbral que alcance la
    precisión mínima, la prueba vale 0.
    """
    if metrics is None:
        return 0.0
    return metrics["recall"] + metrics["precision"] / (positives + 1)


def suggest(trial: optuna.Trial) -> dict:
    hidden = trial.suggest_categorical("hidden_units", HIDDEN_CHOICES)
    return {
        "hidden_units": tuple(int(units) for units in hidden.split("-")),
        "dropout": round(
            trial.suggest_float("dropout", 0.0, 0.5, step=0.1), 1
        ),  # 0.30000000000000004
        "l2": trial.suggest_float("l2", 1e-5, 1e-2, log=True),
        "learning_rate": trial.suggest_float("learning_rate", 1e-4, 1e-2, log=True),
    }


def _evaluate(groups: dict, config, min_precision: float) -> tuple[dict | None, dict]:
    """Entrena y devuelve (métricas con la regla o None, parámetros del modelo)."""
    from src.network import fit_network  # TensorFlow solo si hace falta.

    pipeline = fit_network(*groups["train"], *groups["validation"], config=config)
    params = {key: value for key, value in asdict(config).items() if key != "bmi_strategy"}
    params["hidden_units"] = "-".join(str(units) for units in config.hidden_units)
    params.update(epochs_trained=pipeline.epochs_trained, best_epoch=pipeline.best_epoch)
    features, labels = groups["validation"]
    try:
        chosen = choose_threshold(labels, positive_probabilities(pipeline, features), min_precision)
    except ValueError:
        return None, params
    metrics = {name: float(chosen[name]) for name in METRICS}
    metrics["threshold"] = float(chosen["published_threshold"])
    return metrics, params


def tune(
    run_name: str = "optuna-red",
    *,
    n_trials: int = DEFAULT_TRIALS,
    min_precision: float = MIN_PRECISION,
    base_params: dict | None = None,
    csv_path: Path = DEFAULT_CSV,
    manifest_path: Path = DEFAULT_MANIFEST,
    author: str | None = None,
    log=print,
) -> dict:
    """Ejecuta la búsqueda. Devuelve run_id de la madre, mejor configuración y métricas."""
    if n_trials < 1:
        raise ValueError("n_trials debe ser >= 1.")
    from src.network import DEFAULT_CONFIG

    manifest = load_split(csv_path, manifest_path)
    groups = load_groups(csv_path, manifest_path)
    positives = int(groups["validation"][1].sum())
    base = replace(DEFAULT_CONFIG, bmi_strategy=BMI_STRATEGY, **(base_params or {}))
    identity = partition_identity(manifest)
    rule = THRESHOLD_RULE.format(min_precision=min_precision)
    common = {
        "model": "red",
        "bmi_strategy": BMI_STRATEGY,
        "seed": SEED,
        "min_precision": min_precision,
        "threshold_rule": rule,
        "dataset_sha256": identity["dataset_sha256"],
        "indices_sha256": identity["indices_sha256"],
        "n_train": len(groups["train"][0]),
        "n_validation": len(groups["validation"][0]),
    }
    tags = {"author": author or default_author(), "model": "red"}
    results: dict[int, tuple[dict | None, dict]] = {}

    def objective(trial: optuna.Trial) -> float:
        config = replace(base, **suggest(trial))
        name = f"{run_name}-{trial.number:03d}"
        with mlflow.start_run(run_name=name, nested=True):
            mlflow.set_tags({**tags, "search": run_name})
            metrics, params = _evaluate(groups, config, min_precision)
            mlflow.log_params({**common, **params})
            if metrics is not None:
                mlflow.log_metrics(metrics)
        results[trial.number] = (metrics, params)
        score = rule_score(metrics, positives)
        summary = (
            "sin umbral válido"
            if metrics is None
            else (f"recall={metrics['recall']:.4f} precision={metrics['precision']:.4f}")
        )
        log(
            f"- {name} {params['hidden_units']} dropout={params['dropout']} "
            f"l2={params['l2']:.2e} lr={params['learning_rate']:.2e}: {summary}"
        )
        return score

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED))
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=run_name) as parent:
        mlflow.set_tags({**tags, "search": "optuna"})
        study.optimize(objective, n_trials=n_trials)
        best_metrics, best_params = results[study.best_trial.number]
        mlflow.log_params(
            {
                **common,
                **best_params,
                "n_trials": n_trials,
                "sampler": f"TPE seed={SEED}",
                "search_space": SEARCH_SPACE,
                "best_trial": study.best_trial.number,
            }
        )
        if best_metrics is not None:
            mlflow.log_metrics(best_metrics)
    return {
        "run_id": parent.info.run_id,
        "best_trial": study.best_trial.number,
        "params": best_params,
        "metrics": best_metrics,
        "scores": [trial.value for trial in study.trials],
    }


def train_command(params: dict, name: str = "red-optuna") -> str:
    hidden = params["hidden_units"].replace("-", ",")
    return (
        f"task model:train MODEL=red NAME={name} HIDDEN={hidden} DROPOUT={params['dropout']} "
        f"L2={params['l2']} LR={params['learning_rate']}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-name", default="optuna-red")
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--min-precision", type=float, default=MIN_PRECISION)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args(argv)
    try:
        result = tune(
            args.run_name,
            n_trials=args.trials,
            min_precision=args.min_precision,
            csv_path=args.csv,
            manifest_path=args.manifest,
        )
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Mejor prueba: {args.run_name}-{result['best_trial']:03d} ({result['run_id']})")
    if result["metrics"] is None:
        print("Ninguna prueba alcanzó la precisión mínima.")
        return 1
    for name in METRICS:
        print(f"{name}: {result['metrics'][name]:.4f}")
    print("Para empaquetarla:")
    print(train_command(result["params"]))
    print("Métricas en validación con la regla de #17. Test reservado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
