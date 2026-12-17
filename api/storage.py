"""Registro de auditoria en SQLite: entrada, prediccion, probabilidad y fecha (#40, #41).

Solo pacientes sinteticos en pruebas y demo (docs/agents/security.md). El fichero vive en
data/, ignorado por Git. Uso: python -m api.storage seed|show --db <ruta>.
"""

import argparse
import json
import os
import random
import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from src.preprocess import CATEGORIES, FEATURES

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = Path("data") / "predictions.db"
SOURCES = ("api", "synthetic")
SCHEMA = """
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('api', 'synthetic')),
    model_version TEXT NOT NULL,
    input_json TEXT NOT NULL,
    predicted_class INTEGER NOT NULL CHECK (predicted_class IN (0, 1)),
    probability REAL NOT NULL CHECK (probability >= 0 AND probability <= 1),
    threshold REAL NOT NULL
)
"""


def resolve(path):
    """Las rutas relativas cuelgan de la raiz del repo, como MODEL_PACKAGE_DIR."""
    path = Path(path)
    return path if path.is_absolute() else ROOT / path


def save(db_path, patient, prediction, *, source="api", now=None):
    """Guarda una fila; prediction lleva class, probability, version y threshold."""
    if source not in SOURCES:
        raise ValueError(f"source: valores permitidos: {', '.join(SOURCES)}.")
    if set(patient) != set(FEATURES):
        raise ValueError("La entrada debe tener exactamente los diez predictores.")
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    created = (now or datetime.now(UTC)).isoformat(timespec="seconds")
    # Orden fijo de FEATURES y solo ASCII: el mismo texto en cualquier sistema.
    entry = json.dumps({name: patient[name] for name in FEATURES}, allow_nan=False)
    row = (
        created,
        source,
        str(prediction["version"]),
        entry,
        int(prediction["class"]),
        float(prediction["probability"]),
        float(prediction["threshold"]),
    )
    with closing(sqlite3.connect(db_path, timeout=5)) as conn, conn:
        conn.execute(SCHEMA)
        cursor = conn.execute(
            "INSERT INTO predictions (created_at, source, model_version, input_json,"
            " predicted_class, probability, threshold) VALUES (?, ?, ?, ?, ?, ?, ?)",
            row,
        )
        return cursor.lastrowid


def read(db_path, last=None):
    """Filas en orden de llegada (las `last` mas recientes); [] si no hay base."""
    db_path = Path(db_path)
    if not db_path.is_file():
        return []
    with closing(sqlite3.connect(db_path, timeout=5)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute(SCHEMA)
        query = "SELECT * FROM predictions ORDER BY id"
        rows = [dict(row) for row in conn.execute(query)]
    for row in rows:
        row["input"] = json.loads(row.pop("input_json"))
    return rows if last is None else rows[-last:]


def synthetic_patients(n, seed=42):
    """Pacientes inventados y validos para la demo; ninguno procede del dataset."""
    rng = random.Random(seed)
    patients = []
    for _ in range(n):
        age = round(rng.uniform(1, 90), 1)
        adult = age >= 18
        patient = {
            "age": age,
            "avg_glucose_level": round(rng.uniform(55, 270), 2),
            "bmi": None if rng.random() < 0.1 else round(rng.uniform(15, 50), 1),
            "hypertension": int(adult and rng.random() < 0.15),
            "heart_disease": int(adult and rng.random() < 0.08),
        }
        for name, values in CATEGORIES.items():
            patient[name] = rng.choice(values)
        if not adult:
            patient["work_type"] = "children"
            patient["ever_married"] = "No"
        elif patient["work_type"] == "children":
            patient["work_type"] = "Private"
        patients.append(patient)
    return patients


def seed(db_path, package, n, *, seed_value=42, predictor=None):
    """Predice n pacientes sinteticos con el paquete y los guarda como 'synthetic'."""
    if predictor is None:
        from src import model_package

        predictor = model_package.predict
    patients = synthetic_patients(n, seed_value)
    if not patients:
        return 0
    result = predictor(package, pd.DataFrame(patients, columns=list(FEATURES)))
    for patient, row in zip(patients, result["predictions"], strict=True):
        save(
            db_path,
            patient,
            {**row, "version": result["version"], "threshold": result["threshold"]},
            source="synthetic",
        )
    return len(patients)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m api.storage", description=__doc__)
    parser.add_argument("command", choices=("seed", "show"))
    parser.add_argument("--db", default=os.environ.get("PREDICTIONS_DB") or str(DEFAULT_DB))
    parser.add_argument("--n", type=int, default=20, help="pacientes sinteticos (seed)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--last", type=int, default=10, help="filas a mostrar (show)")
    parser.add_argument("--package", default=os.environ.get("MODEL_PACKAGE_DIR"))
    args = parser.parse_args(argv)
    db_path = resolve(args.db)
    if args.command == "seed":
        if args.n < 1:
            parser.error("--n debe ser 1 o mas.")
        if not args.package:
            parser.error("--package o MODEL_PACKAGE_DIR es obligatorio para seed.")
        from src import model_package

        package = model_package.load_package(resolve(args.package))
        count = seed(db_path, package, args.n, seed_value=args.seed)
        print(f"Guardadas {count} predicciones sinteticas en {args.db}.")
        return 0
    rows = read(db_path, last=args.last)
    if not rows:
        print("Sin predicciones registradas.")
    for row in rows:
        print(json.dumps(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
