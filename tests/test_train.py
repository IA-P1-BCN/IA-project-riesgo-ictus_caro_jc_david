"""Registro en MLflow (#27) con pacientes sintéticos y un almacén temporal.

Ningún test escribe en el mlflow.db ni en el models/ del repositorio.
"""

import csv

import mlflow
import pytest
from mlflow.tracking import MlflowClient

from src.baseline import METRICS
from src.model_package import load_package
from src.split import SEED, create_split
from src.train import EXPERIMENT, main, train
from tests.test_baseline import synthetic_patients, write_csv


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    root = tmp_path_factory.mktemp("mlflow")
    csv_path = write_csv(synthetic_patients(), root / "synthetic.csv")
    manifest_path = root / "splits" / "manifest.json"
    create_split(csv_path, manifest_path)
    previous = mlflow.get_tracking_uri()
    mlflow.set_tracking_uri(f"sqlite:///{(root / 'mlflow.db').as_posix()}")
    mlflow.create_experiment(EXPERIMENT, artifact_location=(root / "mlruns").as_uri())
    yield {"csv": csv_path, "manifest": manifest_path, "models": root / "models"}
    mlflow.set_tracking_uri(previous)


@pytest.fixture(scope="module")
def logreg_run(store):
    return train(
        "logreg",
        "logreg-base",
        min_precision=0.05,
        csv_path=store["csv"],
        manifest_path=store["manifest"],
        models_dir=store["models"],
        author="tester",
    )


def test_registra_parametros_semilla_metricas_y_etiquetas(logreg_run):
    run = MlflowClient().get_run(logreg_run["run_id"])
    assert run.info.run_name == "logreg-base"
    assert run.data.tags["author"] == "tester"
    assert run.data.tags["model"] == "logreg"
    assert set(run.data.metrics) == set(METRICS)
    params = run.data.params
    assert params["seed"] == str(SEED)
    assert params["bmi_strategy"] == "median"
    assert len(params["dataset_sha256"]) == 64
    assert len(params["indices_sha256"]) == 64


def test_registra_el_paquete_como_artefacto(logreg_run):
    client = MlflowClient()
    files = {item.path for item in client.list_artifacts(logreg_run["run_id"], "package")}
    assert files == {"package/config.json", "package/model.pkl", "package/preprocessor.pkl"}
    run = client.get_run(logreg_run["run_id"])
    assert run.data.tags["package_version"] == logreg_run["package"].name


def test_el_paquete_escrito_carga_con_el_umbral_elegido_en_validacion(logreg_run):
    package = load_package(logreg_run["package"])
    assert package.threshold == logreg_run["metrics"]["threshold"]
    assert package.config["threshold_provenance"]["group"] == "validation"
    assert package.config["metrics"] == logreg_run["metrics"]


def test_la_red_registra_sus_hiperparametros(store):
    result = train(
        "red",
        "red-mini",
        network_params={"hidden_units": (8,), "learning_rate": 0.05, "epochs": 20},
        min_precision=0.05,
        csv_path=store["csv"],
        manifest_path=store["manifest"],
        models_dir=store["models"],
        author="tester",
    )
    params = MlflowClient().get_run(result["run_id"]).data.params
    assert params["hidden_units"] == "8"
    assert params["dropout"] == "0.3"
    assert int(params["best_epoch"]) <= int(params["epochs_trained"])
    assert (result["package"] / "model.keras").is_file()


def test_hiperparametros_de_red_con_logreg_es_un_error(store, capsys):
    with pytest.raises(SystemExit):
        main(["--model", "logreg", "--run-name", "x", "--dropout", "0.5"])
    assert "solo valen con --model red" in capsys.readouterr().err


def test_exporta_las_ejecuciones_a_csv_sin_pacientes(store, logreg_run, tmp_path):
    from src.experiments import COLUMNS, collect_runs, write_csv

    rows = collect_runs()
    assert "logreg-base" in [row["run_name"] for row in rows]
    path = write_csv(rows, tmp_path / "experimentos.csv")
    content = path.read_bytes()
    assert b"\r" not in content
    assert content.decode("utf-8").splitlines()[0] == ",".join(COLUMNS)
    assert b"SYNTH" not in content


@pytest.fixture(scope="module")
def oversampled_run(store):
    return train(
        "logreg",
        "logreg-oversample",
        imbalance="oversample",
        min_precision=0.05,
        csv_path=store["csv"],
        manifest_path=store["manifest"],
        models_dir=store["models"],
        author="tester",
    )


def test_la_ejecucion_declara_su_estrategia_de_desbalance(logreg_run, oversampled_run):
    client = MlflowClient()
    base = client.get_run(logreg_run["run_id"]).data.params
    oversampled = client.get_run(oversampled_run["run_id"]).data.params
    assert base["imbalance"] == "class_weight"
    assert base["class_weight"] == "balanced"
    assert oversampled["imbalance"] == "oversample"
    assert oversampled["class_weight"] == "None"


def test_el_sobremuestreo_solo_agranda_el_grupo_de_entrenamiento(logreg_run, oversampled_run):
    client = MlflowClient()
    base = client.get_run(logreg_run["run_id"]).data.params
    oversampled = client.get_run(oversampled_run["run_id"]).data.params
    assert oversampled["n_train"] == base["n_train"]
    assert oversampled["n_validation"] == base["n_validation"]
    assert int(oversampled["n_fit_rows"]) > int(base["n_fit_rows"])
    assert int(base["n_fit_rows"]) == int(base["n_train"])


def test_estrategia_de_desbalance_desconocida_es_un_error(store):
    with pytest.raises(ValueError, match="desconocida"):
        train(
            "logreg",
            "logreg-smote",
            imbalance="smote",
            csv_path=store["csv"],
            manifest_path=store["manifest"],
            models_dir=store["models"],
        )


def _nombres(path):
    with path.open(encoding="utf-8") as file:
        return [row["run_name"] for row in csv.DictReader(file)]


def test_la_evidencia_declara_la_estrategia_de_desbalance(store, oversampled_run):
    from src.experiments import COLUMNS, collect_runs

    assert "imbalance" in COLUMNS
    rows = {row["run_name"]: row for row in collect_runs()}
    assert rows["logreg-oversample"]["imbalance"] == "oversample"
    assert rows["logreg-oversample"]["class_weight"] == "None"


def test_exportar_no_borra_las_ejecuciones_de_otra_maquina(store, logreg_run, tmp_path):
    """mlflow.db es local: cada persona exporta solo sus ejecuciones (#30)."""
    from src.experiments import COLUMNS, collect_runs, write_csv

    path = tmp_path / "experimentos.csv"
    ajena = dict.fromkeys(COLUMNS, "")
    ajena["run_name"] = "red-de-otra-persona"
    ajena["recall"] = "0.9"
    write_csv([ajena], path)

    write_csv(collect_runs(), path)
    nombres = _nombres(path)
    assert "red-de-otra-persona" in nombres
    assert "logreg-base" in nombres


def test_reexportar_actualiza_la_fila_en_vez_de_duplicarla(store, logreg_run, tmp_path):
    from src.experiments import collect_runs, write_csv

    path = tmp_path / "experimentos.csv"
    write_csv(collect_runs(), path)
    write_csv(collect_runs(), path)
    assert _nombres(path).count("logreg-base") == 1


def test_dos_ejecuciones_distintas_con_el_mismo_nombre_se_conservan():
    """MLflow permite repetir run_name; mezclar por nombre perdia una (revision de David)."""
    from src.experiments import merge_rows

    primera = {"run_name": "red-base", "run_id": "aaa", "recall": "0.8"}
    segunda = {"run_name": "red-base", "run_id": "bbb", "recall": "0.9"}
    assert len(merge_rows([], [primera, segunda])) == 2
    assert len(merge_rows([primera], [segunda])) == 2


def test_reexportar_la_misma_ejecucion_la_actualiza_sin_duplicarla():
    from src.experiments import merge_rows

    antes = {"run_name": "red-base", "run_id": "aaa", "recall": "0.8"}
    despues = {"run_name": "red-base", "run_id": "aaa", "recall": "0.9"}
    merged = merge_rows([antes], [despues])
    assert len(merged) == 1
    assert merged[0]["recall"] == "0.9"


def test_una_fila_publicada_sin_run_id_se_conserva():
    """Las 37 filas anteriores a #30 no traen run_id y son evidencia igual."""
    from src.experiments import merge_rows

    antigua = {"run_name": "logreg-median", "run_id": "", "recall": "0.88"}
    nueva = {"run_name": "red-base", "run_id": "aaa", "recall": "0.9"}
    nombres = [row["run_name"] for row in merge_rows([antigua], [nueva])]
    assert nombres == ["logreg-median", "red-base"]


def test_una_fila_antigua_no_se_duplica_al_reexportar_su_ejecucion():
    from src.experiments import merge_rows

    antigua = {"run_name": "logreg-median", "run_id": "", "recall": "0.88"}
    misma = {"run_name": "logreg-median", "run_id": "ccc", "recall": "0.88"}
    merged = merge_rows([antigua], [misma])
    assert len(merged) == 1
    assert merged[0]["run_id"] == "ccc"


def test_la_evidencia_identifica_la_ejecucion(store, logreg_run):
    from src.experiments import COLUMNS, collect_runs

    assert "run_id" in COLUMNS
    rows = {row["run_name"]: row for row in collect_runs()}
    assert rows["logreg-base"]["run_id"] == logreg_run["run_id"]


def test_una_fila_antigua_se_conserva_si_la_nueva_solo_comparte_el_nombre():
    """Compartir nombre no prueba que sea la misma ejecución (segunda revisión de David)."""
    from src.experiments import merge_rows

    antigua = {"run_name": "red-base", "author": "jcxk", "package_version": "red-base-c518359d"}
    otra = {
        "run_name": "red-base",
        "run_id": "ddd",
        "author": "otra",
        "package_version": "red-base-ddd",
    }
    merged = merge_rows([antigua], [otra])
    assert len(merged) == 2
    assert antigua in merged
    assert len(merge_rows(merged, [otra])) == 2


def test_dos_filas_antiguas_con_el_mismo_nombre_se_conservan():
    from src.experiments import merge_rows

    antiguas = [
        {"run_name": "red-base", "recall": "0.8"},
        {"run_name": "red-base", "recall": "0.9"},
    ]
    assert len(merge_rows(antiguas, [])) == 2
