"""Búsqueda de hiperparámetros (#33) con pacientes sintéticos y un MLflow temporal."""

import mlflow
import pytest
from mlflow.tracking import MlflowClient

from src.baseline import METRICS
from src.split import create_split
from src.train import EXPERIMENT
from src.tune import main, rule_score, train_command, tune
from tests.test_baseline import synthetic_patients, write_csv

FAST = {"epochs": 15, "patience": 3, "batch_size": 32}


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    root = tmp_path_factory.mktemp("tune")
    csv_path = write_csv(synthetic_patients(), root / "synthetic.csv")
    manifest_path = root / "splits" / "manifest.json"
    create_split(csv_path, manifest_path)
    previous = mlflow.get_tracking_uri()
    mlflow.set_tracking_uri(f"sqlite:///{(root / 'mlflow.db').as_posix()}")
    mlflow.create_experiment(EXPERIMENT, artifact_location=(root / "mlruns").as_uri())
    yield {"csv": csv_path, "manifest": manifest_path}
    mlflow.set_tracking_uri(previous)


def _tune(store, name, trials=3):
    return tune(
        name,
        n_trials=trials,
        min_precision=0.05,
        base_params=FAST,
        csv_path=store["csv"],
        manifest_path=store["manifest"],
        author="tester",
        log=lambda _: None,
    )


@pytest.fixture(scope="module")
def searched(store):
    return _tune(store, "optuna-prueba")


def test_la_regla_ordena_primero_por_recall_y_luego_por_precision():
    positives = 50
    one_more_patient = rule_score({"recall": 0.92, "precision": 0.05}, positives)
    better_precision = rule_score({"recall": 0.90, "precision": 1.0}, positives)
    assert one_more_patient > better_precision
    assert rule_score({"recall": 0.9, "precision": 0.2}, positives) > rule_score(
        {"recall": 0.9, "precision": 0.1}, positives
    )
    assert rule_score(None, positives) == 0.0


def test_cada_prueba_es_una_ejecucion_anidada_con_las_cinco_metricas(searched):
    client = MlflowClient()
    experiment = client.get_experiment_by_name(EXPERIMENT)
    children = client.search_runs(
        [experiment.experiment_id], f"tags.mlflow.parentRunId = '{searched['run_id']}'"
    )
    assert len(children) == 3
    for child in children:
        assert child.data.tags["author"] == "tester"
        assert child.data.tags["model"] == "red"
        assert set(child.data.metrics) <= set(METRICS)
        assert child.data.params["seed"] == "42"
        assert len(child.data.params["indices_sha256"]) == 64


def test_la_madre_guarda_la_mejor_prueba(searched):
    parent = MlflowClient().get_run(searched["run_id"])
    params = parent.data.params
    assert params["best_trial"] == str(searched["best_trial"])
    assert params["hidden_units"] == searched["params"]["hidden_units"]
    assert params["n_trials"] == "3"
    assert max(searched["scores"]) == searched["scores"][searched["best_trial"]]
    if searched["metrics"] is not None:
        assert set(parent.data.metrics) == set(METRICS)


def test_misma_semilla_mismas_configuraciones(store, searched):
    again = _tune(store, "optuna-repeticion")
    assert again["params"] == searched["params"]
    assert again["scores"] == searched["scores"]


def test_el_comando_reproduce_la_configuracion():
    params = {"hidden_units": "64-32", "dropout": 0.2, "l2": 0.000123, "learning_rate": 0.0031}
    assert train_command(params) == (
        "task model:train MODEL=red NAME=red-optuna HIDDEN=64,32 DROPOUT=0.2 L2=0.000123 LR=0.0031"
    )


def test_sin_pruebas_es_un_error(store, capsys):
    code = main(["--trials", "0", "--csv", str(store["csv"]), "--manifest", str(store["manifest"])])
    assert code == 1
    assert "n_trials" in capsys.readouterr().err
