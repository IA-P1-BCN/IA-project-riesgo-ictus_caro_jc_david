"""Paquetes propios + pacientes inventados: integración, no evaluación de rendimiento."""

import hashlib
import json
import pickle
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import ROOT, create_app
from src import model_package, preprocess
from src.baseline import build_baseline, fit_baseline, load_groups
from src.model_package import ModelPackage, load_package, predict, write_package
from src.network import NetworkConfig, fit_network
from src.split import SEED, create_split
from tests.test_api_validation import patient
from tests.test_baseline import synthetic_patients, write_csv
from tests.test_model_package import METRICS_OK


@pytest.fixture(scope="module", params=["sklearn", "keras", "final"])
def package_path(request, tmp_path_factory):
    if request.param == "final":
        selection = json.loads((ROOT / "reports/final_selection.json").read_text(encoding="utf-8"))
        return ROOT / "models" / selection["package_version"]
    root = tmp_path_factory.mktemp("api packages with spaces")
    csv = write_csv(synthetic_patients(200, positive_rate=0.15), root / "synthetic.csv")
    manifest_path = root / "manifest.json"
    manifest = create_split(csv, manifest_path)
    groups = load_groups(csv, manifest_path)
    if request.param == "sklearn":
        fitted = fit_baseline(build_baseline(), *groups["train"])
        prep = fitted.named_steps["preprocesado"]
        model = fitted.named_steps["clasificador"]
    else:
        fitted = fit_network(
            *groups["train"],
            *groups["validation"],
            config=NetworkConfig(
                hidden_units=(4,),
                epochs=3,
                patience=2,
            ),
        )
        prep, model = fitted.preprocessor, fitted.model
    return write_package(
        name="synthetic",
        kind=request.param,
        model=model,
        preprocessor=prep,
        threshold=0.4,
        threshold_provenance={"default": True},
        metrics=METRICS_OK,
        metrics_group="validation",
        manifest=manifest,
        seed=SEED,
        models_dir=root / "models",
    )


def hashes(path):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in path.iterdir()}


def test_http_matches_shared_inference_without_fitting_or_datasets(package_path, monkeypatch):
    package = load_package(package_path)
    entry = patient()
    expected = predict(package, pd.DataFrame([entry]))
    original = hashes(package_path)

    def forbidden(*args, **kwargs):
        pytest.fail("Una consulta HTTP no debe ajustar, leer datasets o escribir paquetes")

    monkeypatch.setattr(preprocess.PatientPreprocessor, "fit", forbidden)
    monkeypatch.setattr(type(package.model), "fit", forbidden)
    monkeypatch.setattr(pd, "read_csv", forbidden)
    monkeypatch.setattr(model_package, "write_package", forbidden)
    import mlflow

    from src import threshold

    monkeypatch.setattr(threshold, "choose_threshold", forbidden)
    monkeypatch.setattr(mlflow, "start_run", forbidden)

    app = create_app(package_dir=package_path)
    with TestClient(app) as client:
        state = pickle.dumps(app.state.package.preprocessor)
        model = app.state.package.model
        weights = (
            model.get_weights()
            if hasattr(model, "get_weights")
            else [model.coef_, model.intercept_]
        )
        weights = [value.copy() for value in weights]
        for _ in range(2):
            response = client.post("/predict", json=entry)
            assert response.status_code == 200
            data = response.json()
            assert data["class"] == expected["predictions"][0]["class"]
            assert data["probability"] == pytest.approx(expected["predictions"][0]["probability"])
            assert data["threshold"] == expected["threshold"]
            assert data["version"] == expected["version"]
            assert data["warnings"] == expected["warnings"]
            assert data["patient_warnings"] == expected["predictions"][0]["warnings"]
        assert pickle.dumps(app.state.package.preprocessor) == state
        after = (
            model.get_weights()
            if hasattr(model, "get_weights")
            else [model.coef_, model.intercept_]
        )
        for before, current in zip(weights, after, strict=True):
            np.testing.assert_array_equal(before, current)
    assert hashes(package_path) == original


@pytest.mark.parametrize("defect", ["missing_piece", "bad_json", "incompatible"])
def test_actual_loader_rejects_bad_packages(package_path, tmp_path, defect):
    copy = tmp_path / "damaged package"
    shutil.copytree(package_path, copy)
    config = copy / "config.json"
    if defect == "missing_piece":
        (copy / "preprocessor.pkl").unlink()
    elif defect == "bad_json":
        config.write_text("{", encoding="utf-8", newline="\n")
    else:
        data = json.loads(config.read_text(encoding="utf-8"))
        data["libraries"]["numpy"] = "incompatible-test-version"
        config.write_text(json.dumps(data), encoding="utf-8", newline="\n")
    with TestClient(create_app(package_dir=copy)) as client:
        assert client.get("/health").status_code == 200
        assert client.post("/predict", json=patient()).status_code == 503


class BoundaryModel:
    def predict_proba(self, X):
        return np.full((len(X), 2), 0.5)


def test_http_boundary_and_bmi_warning_use_real_common_predictor():
    frame = synthetic_patients(20).drop(columns=["stroke", "id"])
    prep = preprocess.build_preprocessor().fit(frame)
    package = ModelPackage(
        Path("synthetic"),
        {
            "version": "boundary",
            "threshold": 0.5,
            "threshold_provenance": {"default": True},
            "model_kind": "sklearn",
            "feature_names": list(prep.get_feature_names_out()),
        },
        prep,
        BoundaryModel(),
    )
    with TestClient(create_app(package_dir=Path("synthetic"), loader=lambda p: package)) as client:
        response = client.post("/predict", json=patient())
        assert response.status_code == 200
        assert response.json()["class"] == 1
        assert response.json()["probability"] == response.json()["threshold"] == 0.5
        assert response.json()["patient_warnings"] == [model_package.BMI_ESTIMATED]
        assert (
            client.post("/predict", json={**patient(), "bmi": 25}).json()["patient_warnings"] == []
        )
