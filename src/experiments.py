"""Exporta las ejecuciones del experimento `ictus` de MLflow a un CSV versionable.

`mlflow.db` es local y no se versiona; este CSV es la evidencia compartida de los
experimentos (#28, #29): nombre, autor, modelo, parámetros que cambian y las cinco métricas
fijas en validación. No contiene pacientes ni rutas locales.
"""

import argparse
import csv
import sys
from pathlib import Path

import mlflow

from src.baseline import METRICS
from src.train import EXPERIMENT

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "reports" / "experimentos.csv"
PARAMS = ("bmi_strategy", "hidden_units", "dropout", "l2", "learning_rate", "best_epoch")
COLUMNS = ("run_name", "author", "model", *PARAMS, *METRICS, "package_version")


def collect_runs(experiment: str = EXPERIMENT) -> list[dict]:
    """Una fila por ejecución terminada, ordenadas por nombre."""
    found = mlflow.get_experiment_by_name(experiment)
    if found is None:
        raise ValueError(f"No existe el experimento {experiment!r}: ejecutar task mlflow:init.")
    runs = mlflow.search_runs(
        experiment_ids=[found.experiment_id],
        filter_string="attributes.status = 'FINISHED'",
        output_format="list",
    )
    rows = []
    for run in runs:
        row = {
            "run_name": run.info.run_name,
            "author": run.data.tags.get("author", ""),
            "model": run.data.tags.get("model", ""),
            "package_version": run.data.tags.get("package_version", ""),
        }
        row.update({name: run.data.params.get(name, "") for name in PARAMS})
        row.update({name: run.data.metrics.get(name, "") for name in METRICS})
        rows.append(row)
    return sorted(rows, key=lambda row: row["run_name"])


def write_csv(rows: list[dict], path: Path = DEFAULT_OUTPUT) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in COLUMNS})
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    try:
        rows = collect_runs()
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    path = write_csv(rows, args.output)
    print(f"{len(rows)} ejecuciones exportadas a {path}")
    for row in rows:
        metrics = " ".join(f"{name}={float(row[name]):.4f}" for name in METRICS if row[name] != "")
        print(f"- {row['run_name']} ({row['model']}, {row['author']}): {metrics}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
