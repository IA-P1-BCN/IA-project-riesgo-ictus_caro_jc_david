"""Registro SQLite de predicciones (#40, #41). Solo pacientes inventados y bases temporales."""

import json
import os
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import storage
from api.main import create_app
from src import preprocess
from tests.test_api_validation import patient

ROOT = Path(__file__).resolve().parents[1]
FINAL_PACKAGE = ROOT / "models" / "2026-12-16-red-optuna-4c5e184c"


def fake_result(n=1):
    return {
        "version": "synthetic",
        "threshold": 0.4,
        "threshold_provenance": {"default": True},
        "warnings": [],
        "predictions": [
            {"class": i % 2, "probability": 0.3 + 0.1 * i, "warnings": []} for i in range(n)
        ],
    }


def fake_predict(package, X):
    return fake_result(len(X))


def app_with(db, predictor=fake_predict, loader=lambda path: object()):
    return create_app(
        package_dir=Path("invented-package"), loader=loader, predictor=predictor, predictions_db=db
    )


@pytest.fixture(autouse=True)
def no_env_db(monkeypatch):
    monkeypatch.delenv("PREDICTIONS_DB", raising=False)


def test_save_and_read_round_trip_with_null_bmi(tmp_path):
    db = tmp_path / "nested" / "predictions.db"
    when = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
    row_id = storage.save(
        db, patient(), {"class": 1, "probability": 0.7, "version": "v1", "threshold": 0.5}, now=when
    )
    assert row_id == 1
    [row] = storage.read(db)
    assert row["created_at"] == "2026-12-17T12:00:00+00:00"
    assert row["source"] == "api"
    assert (row["predicted_class"], row["probability"], row["threshold"]) == (1, 0.7, 0.5)
    assert row["model_version"] == "v1"
    assert row["input"] == patient()
    assert list(row["input"]) == list(preprocess.FEATURES)


def test_table_has_the_issue_columns(tmp_path):
    db = tmp_path / "p.db"
    storage.save(db, patient(), {"class": 0, "probability": 0.1, "version": "v", "threshold": 0.5})
    with sqlite3.connect(db) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(predictions)")}
    assert {"input_json", "predicted_class", "probability", "created_at"} <= columns


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"source": "otro"}, "source"),
        ({"extra": True}, "diez predictores"),
    ],
)
def test_save_rejects_bad_source_or_fields(tmp_path, change, message):
    entry = patient()
    source = change.pop("source", "api")
    entry.update(change)
    with pytest.raises(ValueError, match=message):
        storage.save(
            tmp_path / "p.db",
            entry,
            {"class": 0, "probability": 0.1, "version": "v", "threshold": 0.5},
            source=source,
        )
    assert not (tmp_path / "p.db").exists()


def test_database_rejects_out_of_range_values(tmp_path):
    with pytest.raises(sqlite3.IntegrityError):
        storage.save(
            tmp_path / "p.db",
            patient(),
            {"class": 2, "probability": 0.1, "version": "v", "threshold": 0.5},
        )
    with pytest.raises(sqlite3.IntegrityError):
        storage.save(
            tmp_path / "p.db",
            patient(),
            {"class": 0, "probability": 1.5, "version": "v", "threshold": 0.5},
        )


def test_read_missing_database_is_empty_and_last_limits(tmp_path):
    assert storage.read(tmp_path / "missing.db") == []
    db = tmp_path / "p.db"
    for probability in (0.1, 0.2, 0.3):
        storage.save(
            db,
            patient(),
            {"class": 0, "probability": probability, "version": "v", "threshold": 0.5},
        )
    assert [row["probability"] for row in storage.read(db, last=2)] == [0.2, 0.3]


def test_each_predict_call_is_stored_with_its_response(tmp_path):
    db = tmp_path / "p.db"
    with TestClient(app_with(db)) as client:
        first = client.post("/predict", json=patient())
        second = client.post("/predict", json={**patient(), "age": 70, "bmi": 31.5})
    assert first.status_code == second.status_code == 200
    rows = storage.read(db)
    assert len(rows) == 2
    assert rows[1]["input"]["age"] == 70 and rows[1]["input"]["bmi"] == 31.5
    for row, response in zip(rows, (first, second), strict=True):
        body = response.json()
        assert row["source"] == "api"
        assert row["predicted_class"] == body["class"]
        assert row["probability"] == body["probability"]
        assert row["model_version"] == body["version"]
        assert row["threshold"] == body["threshold"]


def test_invalid_and_unavailable_requests_are_not_stored(tmp_path):
    db = tmp_path / "p.db"
    with TestClient(app_with(db)) as client:
        assert client.post("/predict", json={**patient(), "age": "x"}).status_code == 422

    def broken_loader(path):
        raise RuntimeError("sin paquete")

    with TestClient(app_with(db, loader=broken_loader)) as client:
        assert client.post("/predict", json=patient()).status_code == 503
    assert not db.exists()


def test_storage_failure_returns_500_without_prediction(tmp_path):
    db = tmp_path / "a-directory.db"
    db.mkdir()
    with TestClient(app_with(db)) as client:
        response = client.post("/predict", json=patient())
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "probability" not in response.text


def test_without_configuration_nothing_is_persisted(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with TestClient(app_with(None)) as client:
        assert client.post("/predict", json=patient()).status_code == 200
        assert client.app.state.predictions_db is None
    assert list(tmp_path.iterdir()) == []


def test_env_variable_enables_storage_with_relative_path_from_root(monkeypatch, tmp_path):
    monkeypatch.setenv("PREDICTIONS_DB", str(tmp_path / "env.db"))
    with TestClient(app_with(None)) as client:
        assert client.post("/predict", json=patient()).status_code == 200
    assert len(storage.read(tmp_path / "env.db")) == 1
    assert storage.resolve("data/predictions.db") == ROOT / "data" / "predictions.db"


def test_synthetic_patients_are_valid_and_reproducible():
    first = storage.synthetic_patients(200, seed=7)
    assert first == storage.synthetic_patients(200, seed=7)
    assert first != storage.synthetic_patients(200, seed=8)
    assert any(p["bmi"] is None for p in first)
    for p in first:
        assert list(p) == list(preprocess.FEATURES)
        for name, value in p.items():
            preprocess.validate_predictor_value(name, value)
        if p["age"] < 18:
            assert p["work_type"] == "children" and p["ever_married"] == "No"
            assert p["hypertension"] == p["heart_disease"] == 0


def test_seed_stores_synthetic_rows_in_one_prediction_call(tmp_path):
    calls = []

    def predictor(package, X):
        calls.append(X)
        return fake_predict(package, X)

    db = tmp_path / "p.db"
    assert storage.seed(db, object(), 5, predictor=predictor) == 5
    assert len(calls) == 1 and list(calls[0]) == list(preprocess.FEATURES)
    rows = storage.read(db)
    assert [row["source"] for row in rows] == ["synthetic"] * 5
    assert [row["input"] for row in rows] == storage.synthetic_patients(5)


def test_gitignore_keeps_the_default_database_out_of_git():
    result = subprocess.run(
        ["git", "check-ignore", "-q", str(storage.DEFAULT_DB.as_posix())], cwd=ROOT, check=False
    )
    assert result.returncode == 0


@pytest.mark.skipif(not FINAL_PACKAGE.is_dir(), reason="paquete final no disponible")
def test_cli_seed_and_show_with_final_package_on_cp1252_console(tmp_path):
    db = tmp_path / "con espacios" / "p.db"
    env = {
        **os.environ,
        "PYTHONIOENCODING": "cp1252:strict",
        "MODEL_PACKAGE_DIR": str(FINAL_PACKAGE),
    }
    env.pop("PREDICTIONS_DB", None)
    run = [sys.executable, "-m", "api.storage"]
    seeded = subprocess.run(
        [*run, "seed", "--db", str(db), "--n", "4"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="cp1252",
        check=False,
    )
    assert seeded.returncode == 0, seeded.stderr[-500:]
    assert "Guardadas 4" in seeded.stdout
    shown = subprocess.run(
        [*run, "show", "--db", str(db), "--last", "2"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="cp1252",
        check=False,
    )
    assert shown.returncode == 0, shown.stderr[-500:]
    rows = [json.loads(line) for line in shown.stdout.splitlines()]
    assert len(rows) == 2
    for row in rows:
        assert row["source"] == "synthetic"
        assert row["model_version"] == "2026-12-16-red-optuna-4c5e184c"
        assert row["threshold"] == pytest.approx(0.5137)
        assert row["predicted_class"] == int(row["probability"] >= row["threshold"])


def test_cli_show_without_database_and_seed_without_package(tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("PREDICTIONS_DB", "MODEL_PACKAGE_DIR")}
    env["PYTHONIOENCODING"] = "cp1252:strict"
    shown = subprocess.run(
        [sys.executable, "-m", "api.storage", "show", "--db", str(tmp_path / "none.db")],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="cp1252",
        check=False,
    )
    assert shown.returncode == 0 and "Sin predicciones" in shown.stdout
    seeded = subprocess.run(
        [sys.executable, "-m", "api.storage", "seed", "--db", str(tmp_path / "x.db")],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="cp1252",
        check=False,
    )
    assert seeded.returncode == 2 and "MODEL_PACKAGE_DIR" in seeded.stderr
    assert not (tmp_path / "x.db").exists()
