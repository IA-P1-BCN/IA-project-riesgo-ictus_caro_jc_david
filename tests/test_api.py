"""HTTP con dependencias controladas; nunca se lee un dataset de pacientes."""

import copy
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import ROOT, create_app
from src.preprocess import CATEGORIES, FEATURES
from tests.test_api_validation import patient


def result():
    return {
        "version": "synthetic",
        "threshold": 0.4,
        "threshold_provenance": {"default": True},
        "warnings": ["Aviso general"],
        "predictions": [{"class": 1, "probability": 0.7, "warnings": ["IMC estimado"]}],
    }


@pytest.fixture
def harness():
    class Harness:
        loads = []
        calls = []
        package = object()

        def load(self, path):
            self.loads.append(path)
            return self.package

        def predict(self, package, X):
            assert package is self.package
            self.calls.append(X.copy(deep=True))
            return result()

        def app(self, **kwargs):
            return create_app(
                package_dir=Path("invented-package"),
                loader=self.load,
                predictor=kwargs.pop("predictor", self.predict),
                **kwargs,
            )

    return Harness()


def test_load_once_and_one_row_with_exact_fields(harness):
    app = harness.app()
    assert harness.loads == []
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert harness.calls == []
        first = client.post("/predict", json=patient())
        second = client.post("/predict", json=patient())
    assert len(harness.loads) == 1
    assert harness.loads[0] == ROOT / "invented-package"
    assert len(harness.calls) == 2
    assert list(harness.calls[0]) == list(FEATURES)
    assert harness.calls[0].shape == (1, 10)
    assert pd.isna(harness.calls[0].iloc[0]["bmi"])
    assert first.status_code == second.status_code == 200
    assert (
        first.json()
        == second.json()
        == {
            "class": 1,
            "probability": 0.7,
            "version": "synthetic",
            "threshold": 0.4,
            "threshold_provenance": {"default": True},
            "warnings": ["Aviso general"],
            "patient_warnings": ["IMC estimado"],
        }
    )


def test_env_read_only_at_startup_and_absolute_path(monkeypatch, harness, tmp_path):
    app = create_app(loader=harness.load, predictor=harness.predict)
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(tmp_path))
    with TestClient(app) as client:
        monkeypatch.setenv("MODEL_PACKAGE_DIR", "do-not-load")
        assert client.post("/predict", json=patient()).status_code == 200
    assert harness.loads == [tmp_path]


def test_json_declares_utf8_and_preserves_accents(harness):
    value = result()
    value["threshold_provenance"] = {"rule": "máximo recall con precisión mínima"}
    with TestClient(harness.app(predictor=lambda *args: value)) as client:
        health = client.get("/health")
        response = client.post("/predict", json=patient())
    assert health.headers["content-type"] == "application/json; charset=utf-8"
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json; charset=utf-8"
    assert "máximo recall con precisión mínima" in response.content.decode("utf-8")
    assert response.json()["threshold_provenance"] == value["threshold_provenance"]


@pytest.mark.parametrize("status", [422, 503, 500])
def test_error_json_also_declares_utf8(harness, status):
    def broken(*args):
        raise RuntimeError("PRIVATE_MARKER")

    def unavailable(path):
        raise FileNotFoundError("PRIVATE_MARKER")

    app = (
        create_app(package_dir=Path("missing"), loader=unavailable)
        if status == 503
        else harness.app(predictor=broken)
    )
    with TestClient(app) as client:
        response = client.post("/predict", json={} if status == 422 else patient())
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json; charset=utf-8"
    assert "PRIVATE_MARKER" not in response.text


def test_missing_configuration_never_loads_or_predicts(monkeypatch, harness):
    monkeypatch.delenv("MODEL_PACKAGE_DIR", raising=False)
    with TestClient(create_app(loader=harness.load, predictor=harness.predict)) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.post("/predict", json=patient()).status_code == 503
        assert client.post("/predict", json={}).status_code == 422
    assert harness.loads == harness.calls == []


@pytest.mark.parametrize("error", [FileNotFoundError, ValueError, RuntimeError])
def test_load_failure_keeps_health_without_retry_or_leaks(error, caplog):
    loads = []

    def broken(path):
        loads.append(path)
        raise error("PRIVATE_MARKER /private/model.pkl")

    with TestClient(create_app(package_dir=Path("missing"), loader=broken)) as client:
        assert client.get("/health").status_code == 200
        for _ in range(2):
            response = client.post("/predict", json=patient())
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "model_unavailable"
            assert "PRIVATE_MARKER" not in response.text
    assert len(loads) == 1
    assert "PRIVATE_MARKER" not in caplog.text


@pytest.mark.parametrize(
    "column,value",
    [
        ("age", "PRIVATE_MARKER"),
        ("age", -1),
        ("age", True),
        ("age", None),
        ("avg_glucose_level", 0),
        ("bmi", 0),
        ("hypertension", 2),
        ("hypertension", False),
        ("heart_disease", "0"),
        ("gender", "PRIVATE_MARKER"),
    ],
)
def test_invalid_values_do_not_reach_predictor(harness, caplog, column, value):
    with TestClient(harness.app()) as client:
        response = client.post("/predict", json={**patient(), column: value})
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == [column]
    assert harness.calls == []
    assert "PRIVATE_MARKER" not in response.text + caplog.text


@pytest.mark.parametrize("field", FEATURES)
def test_missing_fields_are_named(harness, field):
    entry = patient()
    entry.pop(field)
    with TestClient(harness.app()) as client:
        response = client.post("/predict", json=entry)
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == [field]
    assert harness.calls == []


@pytest.mark.parametrize("field", ["id", "stroke", "threshold", "model_path", "PRIVATE_KEY"])
def test_unknown_fields_are_sanitized(harness, field, caplog):
    with TestClient(harness.app()) as client:
        response = client.post("/predict", json={**patient(), field: "PRIVATE_MARKER"})
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == ["$"]
    assert "PRIVATE" not in response.text + caplog.text
    assert harness.calls == []


@pytest.mark.parametrize("body", ['{"PRIVATE_MARKER":', "[]", "null", '"PRIVATE_MARKER"'])
def test_bad_json_root_is_safe(harness, body):
    with TestClient(harness.app()) as client:
        response = client.post(
            "/predict", content=body, headers={"Content-Type": "application/json"}
        )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == ["$"]
    assert "PRIVATE_MARKER" not in response.text


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity", "1e9999"])
def test_nonfinite_json_bmi_is_not_null(harness, token):
    import json

    body = json.dumps(patient()).replace('"bmi": null', '"bmi": ' + token)
    with TestClient(harness.app()) as client:
        response = client.post(
            "/predict", content=body, headers={"Content-Type": "application/json"}
        )
    assert response.status_code == 422
    assert harness.calls == []


def test_inference_exception_is_safe(harness, caplog):
    def broken(*args):
        raise RuntimeError("PRIVATE_MARKER /private/patient.json")

    with TestClient(harness.app(predictor=broken)) as client:
        response = client.post("/predict", json=patient())
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert response.json()["error"]["fields"] == []
    assert "PRIVATE_MARKER" not in response.text + caplog.text


@pytest.mark.parametrize("defect", ["empty", "many", "nan", "boolean", "missing", "text"])
def test_bad_output_fails_without_partial_prediction(harness, defect):
    value = copy.deepcopy(result())
    if defect == "empty":
        value["predictions"] = []
    elif defect == "many":
        value["predictions"] *= 2
    elif defect == "nan":
        value["predictions"][0]["probability"] = float("nan")
    elif defect == "boolean":
        value["predictions"][0]["class"] = True
    elif defect == "missing":
        value.pop("threshold")
    else:
        value["predictions"][0]["probability"] = "0.7"
    with TestClient(harness.app(predictor=lambda *args: value)) as client:
        response = client.post("/predict", json=patient())
    assert response.status_code == 500
    assert "probability" not in response.json()


@pytest.mark.parametrize("column,values", list(CATEGORIES.items()))
def test_every_valid_category_reaches_predictor(harness, column, values):
    with TestClient(harness.app()) as client:
        for value in values:
            assert client.post("/predict", json={**patient(), column: value}).status_code == 200
            assert harness.calls[-1].iloc[0][column] == value


def test_requests_are_serialized(harness):
    mutex = threading.Lock()
    active = 0
    maximum = 0

    def slow(*args):
        nonlocal active, maximum
        with mutex:
            active += 1
            maximum = max(maximum, active)
        time.sleep(0.03)
        with mutex:
            active -= 1
        return result()

    with TestClient(harness.app(predictor=slow)) as client, ThreadPoolExecutor(4) as executor:
        futures = [executor.submit(client.post, "/predict", json=patient()) for _ in range(4)]
        assert all(f.result().status_code == 200 for f in futures)
    assert maximum == 1


def test_health_remains_responsive_during_inference(harness):
    entered, release = threading.Event(), threading.Event()

    def blocked(*args):
        entered.set()
        assert release.wait(5), "El test debe liberar su predictor"
        return result()

    with TestClient(harness.app(predictor=blocked)) as client, ThreadPoolExecutor(2) as executor:
        future = executor.submit(client.post, "/predict", json=patient())
        try:
            assert entered.wait(2)
            health = executor.submit(client.get, "/health")
            assert health.result(timeout=2).status_code == 200
        finally:
            release.set()
        assert future.result(timeout=2).status_code == 200


def test_unexpected_error_is_sanitized_without_traceback(harness, caplog):
    app = harness.app()

    @app.get("/test-only-crash")
    def crash():
        raise RuntimeError("PRIVATE_MARKER /private/patient.json")

    with TestClient(app) as client:
        response = client.get("/test-only-crash")
    assert response.status_code == 500
    assert "PRIVATE_MARKER" not in response.text + caplog.text
    assert "Traceback" not in caplog.text
