"""Validación cruzada de #18: fixtures sintéticos, sin datos reales ni red."""

import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from test_baseline import synthetic_patients, write_csv

from src import cross_validation as cv
from src.baseline import METRICS, THRESHOLD, build_baseline, evaluate, load_groups
from src.split import create_split


@pytest.fixture
def dataset(tmp_path):
    folder = tmp_path / "datos con espacios"
    folder.mkdir()
    csv = write_csv(synthetic_patients(), folder / "pacientes inventados.csv")
    manifest = folder / "reserva compartida.json"
    create_split(csv, manifest)
    return csv, manifest


@pytest.fixture
def training():
    frame = synthetic_patients(200, positive_rate=0.15)
    return frame.drop(columns="stroke"), frame["stroke"].to_numpy()


def test_run_uses_exact_baseline_train(dataset, monkeypatch):
    expected_x, expected_y = load_groups(*dataset)["train"]
    received = []

    def spy(X, y, threshold):
        pd.testing.assert_frame_equal(X, expected_x)
        np.testing.assert_array_equal(y, expected_y)
        received.append(threshold)
        return {"sentinel": True}

    monkeypatch.setattr(cv, "cross_validate_baseline", spy)
    assert cv.run_cross_validation(*dataset, threshold=0.75) == {"sentinel": True}
    assert received == [0.75]


def test_invalid_csv_identity_fails_before_cv(dataset, monkeypatch):
    csv, manifest = dataset
    csv.write_bytes(csv.read_bytes() + b"\n")

    def forbidden(*args, **kwargs):
        pytest.fail("Una identidad incompatible no debe alcanzar la CV")

    monkeypatch.setattr(cv, "cross_validate_baseline", forbidden)
    with pytest.raises(ValueError, match="manifiesto") as error:
        cv.run_cross_validation(csv, manifest)
    assert "manifiesto" in str(error.value.__cause__)


@pytest.mark.parametrize("labels", [[0.2, 1.8], [0, 2], [0, np.nan], ["0", "1"], [[0], [1]]])
def test_invalid_labels_are_rejected_without_coercion(training, labels):
    X, _ = training
    with pytest.raises(ValueError, match="etiquetas"):
        cv.cross_validate_baseline(X.iloc[:2], labels)


def test_label_length_mismatch_is_rejected(training):
    X, y = training
    with pytest.raises(ValueError, match="longitud"):
        cv.cross_validate_baseline(X, y[:-1])


def test_misaligned_series_is_rejected(training):
    X, y = training
    labels = pd.Series(y, index=X.index[::-1])
    with pytest.raises(ValueError, match="alinead"):
        cv.cross_validate_baseline(X, labels)


def test_five_folds_cover_train_once_and_refit_only_the_other_four(training, monkeypatch):
    X, y = training
    fits, checks, models = [], [], []
    real_fit, real_evaluate = cv.fit_baseline, cv.evaluate

    def fit_spy(model, features, labels):
        fitted = real_fit(model, features, labels)
        models.append(model)
        fits.append(set(features.index))
        prep = fitted.named_steps["preprocesado"]
        assert prep.bmi_median_ == pytest.approx(features["bmi"].median())
        filled = features.loc[:, ["age", "avg_glucose_level", "bmi"]].copy()
        filled["bmi"] = filled["bmi"].fillna(features["bmi"].median())
        np.testing.assert_allclose(prep.scaler_.mean_, filled.mean().to_numpy())
        assert len(set(labels)) == 2
        return fitted

    def evaluate_spy(model, features, labels, threshold):
        checks.append(set(features.index))
        assert len(set(labels)) == 2
        return real_evaluate(model, features, labels, threshold=threshold)

    monkeypatch.setattr(cv, "fit_baseline", fit_spy)
    monkeypatch.setattr(cv, "evaluate", evaluate_spy)
    result = cv.cross_validate_baseline(X, y)
    assert len(result["folds"]) == len(fits) == len(checks) == 5
    assert len({id(model) for model in models}) == 5
    assert sorted(i for group in checks for i in group) == list(X.index)
    for fitting, checking in zip(fits, checks, strict=True):
        assert fitting.isdisjoint(checking)
        assert fitting | checking == set(X.index)
    assert len({model.named_steps["preprocesado"].bmi_median_ for model in models}) > 1


@pytest.mark.parametrize("n_positive", [0, 1, 4, 196, 200])
def test_at_least_five_patients_per_class_before_fit(training, monkeypatch, n_positive):
    X, _ = training
    y = np.zeros(len(X), dtype=int)
    y[:n_positive] = 1

    def forbidden(*args, **kwargs):
        pytest.fail("No debe ajustar si falta soporte para cinco rondas")

    monkeypatch.setattr(cv, "fit_baseline", forbidden)
    with pytest.raises(ValueError, match="cinco"):
        cv.cross_validate_baseline(X, y)


def test_exactly_five_per_class_is_supported(training):
    X, _ = training
    result = cv.cross_validate_baseline(X.iloc[:10], [0, 1] * 5)
    assert len(result["folds"]) == 5
    assert all(f["n_check"] == 2 for f in result["folds"])


def test_reserved_predictors_do_not_influence_results(dataset, tmp_path):
    csv, manifest = dataset
    indices = create_split(csv, manifest)["indices"]
    frame = synthetic_patients()
    reserved = indices["validation"] + indices["test"]
    frame.loc[reserved, "age"] = 999.0
    frame.loc[reserved, "bmi"] = 123.0
    frame.loc[reserved, "avg_glucose_level"] = 456.0
    other_csv = write_csv(frame, tmp_path / "otra copia.csv")
    other_manifest = tmp_path / "otra reserva.json"
    assert create_split(other_csv, other_manifest)["indices"] == indices
    result = cv.run_cross_validation(csv, manifest)
    assert cv.run_cross_validation(other_csv, other_manifest) == result
    a_x, a_y = load_groups(csv, manifest)["train"]
    b_x, b_y = load_groups(other_csv, other_manifest)["train"]
    pd.testing.assert_frame_equal(a_x, b_x)
    np.testing.assert_array_equal(a_y, b_y)


def test_reproducibility_and_input_immutability(training):
    X, y = training
    original_x, original_y = X.copy(deep=True), y.copy()
    assert cv.cross_validate_baseline(X, y) == cv.cross_validate_baseline(X, y)
    pd.testing.assert_frame_equal(X, original_x)
    np.testing.assert_array_equal(y, original_y)


def test_summary_uses_unrounded_population_std_with_equal_fold_weight(training, monkeypatch):
    recalls = [0.0, 0.2, 0.4, 0.6, 0.8]
    f1s = [0.0, 0.0, 1.0, 1.0, 1.0]
    calls = []

    def controlled(model, X, y, threshold):
        i = len(calls)
        calls.append(threshold)
        return dict(zip(METRICS, (recalls[i], 0.5, f1s[i], 0.5, threshold), strict=True))

    monkeypatch.setattr(cv, "evaluate", controlled)
    # 201 no es divisible por cinco; todos los pliegues deben pesar lo mismo.
    frame = synthetic_patients(201, positive_rate=0.15)
    result = cv.cross_validate_baseline(frame.drop(columns="stroke"), frame["stroke"])
    assert result["summary"]["recall"] == pytest.approx({"mean": 0.4, "std": math.sqrt(0.08)})
    assert result["summary"]["f1"] == pytest.approx({"mean": 0.6, "std": math.sqrt(0.24)})
    assert calls == [THRESHOLD] * 5
    assert {fold["n_check"] for fold in result["folds"]} == {40, 41}
    assert all(set(METRICS) <= fold.keys() for fold in result["folds"])


@pytest.mark.parametrize("threshold", [0.0, THRESHOLD, 0.75, 1.0])
def test_custom_threshold_is_applied_and_declared_everywhere(training, threshold):
    result = cv.cross_validate_baseline(*training, threshold=threshold)
    assert result["config"]["threshold"] == threshold
    assert all(f["threshold"] == threshold for f in result["folds"])
    assert result["config"]["classifier_params"] == build_baseline().named_steps[
        "clasificador"
    ].get_params(deep=False)
    assert result["config"]["bmi_strategy"] == "median"


def test_exact_threshold_boundary_uses_shared_evaluation(training, monkeypatch):
    class ConstantProbability:
        def predict_proba(self, X):
            return np.full((len(X), 2), 0.5)

    def at_boundary(model, X, y, threshold):
        return evaluate(ConstantProbability(), X, y, threshold=threshold)

    monkeypatch.setattr(cv, "evaluate", at_boundary)
    assert cv.cross_validate_baseline(*training)["summary"]["recall"]["mean"] == 1.0
    assert cv.cross_validate_baseline(*training, threshold=0.75)["summary"]["recall"]["mean"] == 0.0


@pytest.mark.parametrize("threshold", [True, np.bool_(False), -0.1, 1.1, np.nan, np.inf, "0.5"])
def test_invalid_threshold_is_rejected_before_fit(training, monkeypatch, threshold):
    def forbidden(*args, **kwargs):
        pytest.fail("El umbral inválido no debe alcanzar fit")

    monkeypatch.setattr(cv, "fit_baseline", forbidden)
    with pytest.raises(ValueError, match="umbral"):
        cv.cross_validate_baseline(*training, threshold=threshold)


def test_real_nonconvergence_is_not_a_valid_partial_result(training, monkeypatch):
    calls = []
    real_fit = cv.fit_baseline

    def spy(model, X, y):
        calls.append(len(X))
        return real_fit(model, X, y)

    monkeypatch.setattr(cv, "build_baseline", lambda: build_baseline(max_iter=1))
    monkeypatch.setattr(cv, "fit_baseline", spy)
    with pytest.raises(ValueError, match="ronda 1") as error:
        cv.cross_validate_baseline(*training)
    assert calls == [160]
    assert "convergencia" in str(error.value.__cause__)


def test_nonfinite_metric_stops_at_failing_round(training, monkeypatch):
    calls = []
    real_evaluate = cv.evaluate

    def poisoned(model, X, y, threshold):
        calls.append(1)
        result = real_evaluate(model, X, y, threshold)
        if len(calls) == 3:
            result["recall"] = np.nan
        return result

    monkeypatch.setattr(cv, "evaluate", poisoned)
    with pytest.raises(ValueError, match="ronda 3"):
        cv.cross_validate_baseline(*training)
    assert len(calls) == 3


def test_input_errors_do_not_expose_patient_values(training):
    X, y = training
    invalid = X.copy()
    invalid.loc[0, "gender"] = "PRIVATE_MARKER_NOT_FOR_OUTPUT"
    with pytest.raises(ValueError, match="ronda") as error:
        cv.cross_validate_baseline(invalid, y)
    assert "PRIVATE_MARKER_NOT_FOR_OUTPUT" not in str(error.value)


@pytest.mark.parametrize("features", [None, [], pd.DataFrame()])
def test_invalid_predictor_container_is_rejected(features):
    with pytest.raises(ValueError, match="tabla"):
        cv.cross_validate_baseline(features, [0, 1])


def file_identity(path):
    stat = path.stat()
    return hashlib.sha256(path.read_bytes()).hexdigest(), stat.st_mtime_ns


def run_cli(csv, manifest, threshold="0.5"):
    return subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "src.cross_validation",
            "--csv",
            str(csv),
            "--manifest",
            str(manifest),
            "--threshold",
            threshold,
        ],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
        capture_output=True,
        check=False,
    )


def test_cli_is_reproducible_ascii_safe_and_does_not_write_artifacts(dataset, tmp_path):
    before_files = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    before_identity = [file_identity(p) for p in dataset]
    first = run_cli(*dataset, threshold="0.135")
    second = run_cli(*dataset, threshold="0.135")
    assert first.returncode == second.returncode == 0, first.stderr
    assert first.stdout == second.stdout
    assert first.stdout.isascii()
    result = json.loads(first.stdout)
    assert result["n_train"] == 240
    assert len(result["folds"]) == 5
    assert result["config"]["threshold"] == 0.135
    assert all(f["threshold"] == 0.135 for f in result["folds"])
    assert "SYNTH" not in first.stdout
    assert "probabilities" not in first.stdout
    assert before_files == sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    assert before_identity == [file_identity(p) for p in dataset]


def test_cli_error_has_no_prediction_traceback_or_raw_patient_data(dataset):
    csv, manifest = dataset
    frame = synthetic_patients()
    indices = create_split(csv, manifest)["indices"]
    frame.loc[indices["train"], "gender"] = "PRIVATE_MARKER_NOT_FOR_OUTPUT"
    write_csv(frame, csv)
    # Actualizar identidad de fixture sin tocar ningún manifiesto real o borrar archivos.
    fixture_manifest = json.loads(manifest.read_text())
    fixture_manifest["dataset"]["sha256"] = hashlib.sha256(csv.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(fixture_manifest), encoding="utf-8")
    result = run_cli(csv, manifest)
    assert result.returncode == 1
    assert not result.stdout
    assert "Error" in result.stderr
    assert "ronda 1" in result.stderr
    assert "Traceback" not in result.stderr
    assert "PRIVATE_MARKER_NOT_FOR_OUTPUT" not in result.stderr


def test_cli_missing_file_is_setup_error_without_traceback(tmp_path):
    result = run_cli(tmp_path / "missing.csv", tmp_path / "missing.json")
    assert result.returncode == 1
    assert not result.stdout
    assert "Traceback" not in result.stderr
    assert "cargar o validar" in result.stderr


def test_task_routes_paths_and_threshold_without_shell_interpretation(dataset, tmp_path):
    # Ejecuta la misma CLI sin pedir a uv que cree otro entorno en subprocess.
    env = {**os.environ, "UV_PROJECT_ENVIRONMENT": sys.prefix, "UV_NO_SYNC": "1"}
    result = subprocess.run(
        ["task", "model:cv", f"CSV={dataset[0]}", f"MANIFEST={dataset[1]}", "THRESHOLD=0"],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["config"]["threshold"] == 0.0
    marker = tmp_path / "must-not-be-created"
    malicious = f"0.5; touch {marker}"
    result = subprocess.run(
        [
            "task",
            "model:cv",
            f"CSV={dataset[0]}",
            f"MANIFEST={dataset[1]}",
            f"THRESHOLD={malicious}",
        ],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    assert result.returncode != 0
    assert not marker.exists()
