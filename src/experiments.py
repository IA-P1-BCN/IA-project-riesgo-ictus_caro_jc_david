"""Exporta las ejecuciones del experimento `ictus` de MLflow a un CSV versionable.

`mlflow.db` es local y no se versiona; este CSV es la evidencia compartida de los
experimentos (#28, #29): nombre, autor, modelo, parámetros que cambian y las cinco métricas
fijas en validación. No contiene pacientes ni rutas locales.

Por eso la escritura mezcla en vez de sobrescribir: cada persona exporta únicamente las
ejecuciones de su propio almacén, y sobrescribir borraría las de los demás sin avisar (#30).
Una ejecución con el mismo `run_id` se actualiza; las que no están en el almacén local se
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
# Columnas añadidas en #30: las filas publicadas antes no las traen.
ADDED = ("run_id", "imbalance", "class_weight")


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


def _same_published_data(old: dict, new: dict) -> bool:
    """¿La fila nueva repite todo lo que publicó la antigua?

    Las columnas de #30 no existían entonces y no se comparan. `package_version` termina en
    el principio del run_id, así que dos ejecuciones con paquete nunca se confunden.
    """
    return all(
        str(old.get(name) or "") == str(new.get(name, "")) for name in COLUMNS if name not in ADDED
    )


def merge_rows(published: list[dict], fresh: list[dict]) -> list[dict]:
    """Actualiza las ejecuciones reexportadas y conserva todas las demás.

    La identidad es `run_id`: MLflow permite repetir `run_name`. Las filas publicadas antes de
    existir esa columna solo se sustituyen si la nueva repite todos sus datos; compartir el
    nombre no basta, y ante la duda se conservan las dos (revisión de David en la #99).
    """
    fresh_ids = {row["run_id"] for row in fresh}
    kept = [row for row in published if not row.get("run_id") or row["run_id"] not in fresh_ids]
    for row in fresh:
        for old in kept:
            if not old.get("run_id") and _same_published_data(old, row):
                kept.remove(old)
                break
    return sorted([*kept, *fresh], key=lambda row: (row["run_name"], row.get("run_id") or ""))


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
    published = published_rows(path)
    print(f"{len(rows)} ejecuciones de este equipo; {len(published)} en {path}")
    pending = sum(not row["run_id"] for row in published)
    if pending:
        print(f"{pending} filas antiguas sin run_id: identidad pendiente, se conservan.")
    for row in rows:
        metrics = " ".join(f"{name}={float(row[name]):.4f}" for name in METRICS if row[name] != "")
        print(f"- {row['run_name']} ({row['model']}, {row['author']}): {metrics}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
