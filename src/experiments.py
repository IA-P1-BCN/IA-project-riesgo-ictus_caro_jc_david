"""Exporta las ejecuciones del experimento `ictus` de MLflow a un CSV versionable.

`mlflow.db` es local y no se versiona; este CSV es la evidencia compartida de los
experimentos (#28, #29): nombre, autor, modelo, parámetros que cambian y las cinco métricas
fijas en validación. No contiene pacientes ni rutas locales.

Por eso la escritura mezcla en vez de sobrescribir: cada persona exporta únicamente las
ejecuciones de su propio almacén, y sobrescribir borraría las de los demás sin avisar (#30).
Una ejecución con el mismo nombre se actualiza; las que no están en el almacén local se
conservan tal cual.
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
PARAMS = (
    "bmi_strategy",
    "imbalance",
    "class_weight",
    "hidden_units",
    "dropout",
    "l2",
    "learning_rate",
    "best_epoch",
)
COLUMNS = ("run_name", "run_id", "author", "model", *PARAMS, *METRICS, "package_version")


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
            "run_id": run.info.run_id,
            "author": run.data.tags.get("author", ""),
            "model": run.data.tags.get("model", ""),
            "package_version": run.data.tags.get("package_version", ""),
        }
        row.update({name: run.data.params.get(name, "") for name in PARAMS})
        row.update({name: run.data.metrics.get(name, "") for name in METRICS})
        rows.append(row)
    return sorted(rows, key=lambda row: row["run_name"])


def published_rows(path: Path = DEFAULT_OUTPUT) -> list[dict]:
    """Lo que ya hay en el CSV, incluidas las ejecuciones de otras máquinas."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _key(row: dict) -> str:
    """La identidad de una ejecución es su run_id; el nombre no, porque MLflow lo repite."""
    return row.get("run_id") or f"nombre:{row['run_name']}"


def merge_rows(published: list[dict], fresh: list[dict]) -> list[dict]:
    """Las recién exportadas mandan sobre la misma ejecución; las demás se conservan.

    Mezclar por nombre perdía ejecuciones: MLflow permite dos distintas con el mismo
    `run_name` y quedaba una sola fila (lo encontró David al revisar la #99). La clave es
    `run_id`. Las filas publicadas antes de que existiera esa columna se identifican por
    nombre, y si su ejecución vuelve a exportarse la fila se actualiza en vez de duplicarse.
    """
    merged = {_key(row): row for row in published}
    for row in fresh:
        merged.pop(f"nombre:{row['run_name']}", None)
        merged[_key(row)] = row
    return sorted(merged.values(), key=lambda row: (row["run_name"], row.get("run_id", "")))


def write_csv(rows: list[dict], path: Path = DEFAULT_OUTPUT) -> Path:
    """Mezcla con lo ya publicado y reescribe el CSV entero, ordenado por nombre."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = merge_rows(published_rows(path), rows)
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
    total = len(published_rows(path))
    print(f"{len(rows)} ejecuciones de este equipo; {total} en {path}")
    for row in rows:
        metrics = " ".join(f"{name}={float(row[name]):.4f}" for name in METRICS if row[name] != "")
        print(f"- {row['run_name']} ({row['model']}, {row['author']}): {metrics}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
