"""Paquete del modelo (#20, #27) con pacientes sintéticos: escritura, carga y consulta."""

import json
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from src.baseline import build_baseline, fit_baseline, load_groups, positive_probabilities
from src.model_package import (
    BMI_ESTIMATED,
    CONFIG,
    ModelPackage,
    load_package,
    predict,
    write_package,
)
from src.network import NetworkConfig, fit_network
from src.split import SEED, create_split, load_split
from tests.test_baseline import synthetic_patients, write_csv

METRICS_OK = {"recall": 0.8, "precision": 0.2, "f1": 0.3, "roc_auc": 0.8, "threshold": 0.4}
SMALL = NetworkConfig(hidden_units=(8,), learning_rate=0.05, epochs=30, patience=3)


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    root = tmp_path_factory.mktemp("paquete")
    csv_path = write_csv(synthetic_patients(), root / "synthetic.csv")
    manifest_path = root / "splits" / "manifest.json"
    create_split(csv_path, manifest_path)
    return load_groups(csv_path, manifest_path), load_split(csv_path, manifest_path)


def _write(data, models_dir: Path, name="logreg", **overrides):
    groups, manifest = data
    pipeline = fit_baseline(build_baseline(), *groups["train"])
    arguments = {
        "name": name,
        "kind": "sklearn",
        "model": pipeline.named_steps["clasificador"],
        "preprocessor": pipeline.named_steps["preprocesado"],
        "threshold": 0.4,
        "threshold_provenance": {"group": "validation", "rule": "regla de prueba"},
        "metrics": METRICS_OK,
        "metrics_group": "validation",
        "manifest": manifest,
        "seed": SEED,
        "models_dir": models_dir,
        **overrides,
    }
    return write_package(**arguments), pipeline


@pytest.fixture(scope="module")
def written(data, tmp_path_factory):
    return _write(data, tmp_path_factory.mktemp("models"))


def _edit_config(path: Path, **changes) -> None:
    config = json.loads((path / CONFIG).read_text(encoding="utf-8"))
    config.update(changes)
    (path / CONFIG).write_text(json.dumps(config), encoding="utf-8", newline="\n")


@pytest.fixture
def copy(written, tmp_path):
    """Copia editable del paquete escrito, para estropearla sin tocar el original."""
    path, _ = written
    target = tmp_path / path.name
    target.mkdir()
    for item in path.iterdir():
        (target / item.name).write_bytes(item.read_bytes())
    return target


# --- Escritura ------------------------------------------------------------------------


def test_paquete_con_tres_piezas_y_configuracion_auditable(written, data):
    path, _ = written
    assert sorted(item.name for item in path.iterdir()) == [
        "config.json",
        "model.pkl",
        "preprocessor.pkl",
    ]
    config = json.loads((path / CONFIG).read_text(encoding="utf-8"))
    for field in ("version", "created", "model_kind", "threshold", "threshold_provenance"):
        assert field in config
    assert config["metrics_group"] == "validation"
    assert config["seed"] == SEED
    assert len(config["feature_names"]) == 22
    partition = config["partition"]
    assert partition["dataset_sha256"] == data[1]["dataset"]["sha256"]
    assert len(partition["indices_sha256"]) == 64
    assert set(config["libraries"]) == {"scikit-learn", "numpy", "pandas"}


def test_el_paquete_no_contiene_pacientes(written):
    path, _ = written
    for item in path.iterdir():
        assert b"SYNTH" not in item.read_bytes(), item.name


def test_una_version_existente_no_se_sobrescribe(data, written):
    path, _ = written
    with pytest.raises(FileExistsError):
        _write(data, path.parent)


def test_otra_particion_tiene_otra_identidad(data, tmp_path):
    groups, manifest = data
    swapped = {**manifest, "indices": {**manifest["indices"]}}
    swapped["indices"]["train"], swapped["indices"]["validation"] = (
        manifest["indices"]["validation"],
        manifest["indices"]["train"],
    )
    first, _ = _write(data, tmp_path, name="a")
    second, _ = _write(data, tmp_path, name="b", manifest=swapped)
    identity = [
        json.loads((path / CONFIG).read_text(encoding="utf-8"))["partition"]
        for path in (first, second)
    ]
    assert identity[0]["dataset_sha256"] == identity[1]["dataset_sha256"]
    assert identity[0]["indices_sha256"] != identity[1]["indices_sha256"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"metrics_group": "test"},
        {"threshold_provenance": {"group": "test", "rule": "r"}},
        {"threshold_provenance": {}},
        {"threshold": float("nan")},
        {"threshold": 1.5},
    ],
)
def test_no_se_escribe_un_paquete_invalido(data, tmp_path, overrides):
    with pytest.raises(ValueError):
        _write(data, tmp_path, **overrides)
    assert not any(tmp_path.iterdir()), "un paquete inválido no deja carpeta"


# --- Carga ------------------------------------------------------------------------------


def test_umbral_por_omision_declarado_es_valido(data, tmp_path):
    path, _ = _write(data, tmp_path, threshold=0.5, threshold_provenance={"default": True})
    assert load_package(path).threshold == 0.5


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"threshold": None}, "threshold"),
        ({"threshold": 2.0}, "threshold"),
        ({"threshold_provenance": {"group": "validation"}}, "threshold_provenance"),
        ({"threshold_provenance": {"group": "test", "rule": "r"}}, "test"),
        ({"metrics_group": "test"}, "test"),
        ({"feature_names": ["a"] * 22}, "columnas"),
        ({"bmi_strategy": "age_tree"}, "bmi_strategy"),
        ({"libraries": {"scikit-learn": "0.0", "numpy": "0.0", "pandas": "0.0"}}, "Remedio"),
    ],
)
def test_la_carga_falla_con_un_paquete_incoherente(copy, changes, message):
    _edit_config(copy, **changes)
    with pytest.raises(ValueError, match=message):
        load_package(copy)


def test_sin_umbral_no_se_usa_el_predeterminado(copy):
    config = json.loads((copy / CONFIG).read_text(encoding="utf-8"))
    del config["threshold"]
    (copy / CONFIG).write_text(json.dumps(config), encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="threshold"):
        load_package(copy)


def test_otro_commit_avisa_y_carga(copy):
    _edit_config(copy, commit="0" * 40)
    with pytest.warns(UserWarning, match="commit 0000000"):
        assert load_package(copy).version


# --- Consulta ---------------------------------------------------------------------------


def test_misma_probabilidad_que_la_evaluacion_y_mismo_orden(written, data):
    path, pipeline = written
    X = data[0]["validation"][0]
    result = predict(load_package(path), X)
    assert [row["row"] for row in result["predictions"]] == list(range(len(X)))
    np.testing.assert_allclose(
        [row["probability"] for row in result["predictions"]],
        positive_probabilities(pipeline, X),
    )
    assert result["threshold"] == 0.4
    assert result["version"] == path.name


def test_id_se_ignora_y_stroke_se_rechaza(written, data):
    package = load_package(written[0])
    X = data[0]["validation"][0].head(3)
    assert "id" in X.columns
    assert len(predict(package, X)["predictions"]) == 3
    with pytest.raises(ValueError, match="stroke"):
        predict(package, X.assign(stroke=0))


def test_aviso_de_imc_estimado_solo_en_quien_no_lo_trae(written, data):
    X = data[0]["validation"][0].head(3).assign(bmi=[np.nan, 25.0, np.nan])
    rows = predict(load_package(written[0]), X)["predictions"]
    assert [row["warnings"] for row in rows] == [[BMI_ESTIMATED], [], [BMI_ESTIMATED]]


def test_probabilidad_igual_al_umbral_es_clase_positiva(written, data):
    package = load_package(written[0])
    X = data[0]["validation"][0].head(1)
    probability = predict(package, X)["predictions"][0]["probability"]
    exact = replace(package, config={**package.config, "threshold": probability})
    assert predict(exact, X)["predictions"][0]["class"] == 1


def test_avisos_del_lote_sin_valores_de_pacientes(written, data):
    package = load_package(written[0])
    X = data[0]["validation"][0].head(2)
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # predict los captura: no deben escapar
        result = predict(package, X)
    assert all("SYNTH" not in text for text in result["warnings"])


def test_paquete_de_red_keras(data, tmp_path):
    groups, manifest = data
    pipeline = fit_network(*groups["train"], *groups["validation"], config=SMALL)
    path = write_package(
        name="red",
        kind="keras",
        model=pipeline.model,
        preprocessor=pipeline.preprocessor,
        threshold=0.5,
        threshold_provenance={"default": True},
        metrics=METRICS_OK,
        metrics_group="validation",
        manifest=manifest,
        seed=SEED,
        models_dir=tmp_path,
    )
    package = load_package(path)
    assert isinstance(package, ModelPackage)
    assert (path / "model.keras").is_file()
    X = groups["validation"][0]
    np.testing.assert_allclose(
        [row["probability"] for row in predict(package, X)["predictions"]],
        pipeline.predict(X)[:, 0],
        rtol=1e-5,
    )


# --- Modelo final versionado (#31, #32) ---------------------------------------------------

FINAL = Path(__file__).resolve().parents[1] / "models" / "2026-12-16-red-optuna-4c5e184c"
FINAL_SHA256 = {
    "config.json": "f3b705052bfa875ae2642bdb3f37ea4d4ef01445c88e9696f0dde27a146cbe16",
    "model.keras": "8effaebce081106a3d4b748e9cfaf4c1949734fe286347540e4ce7b98a056db6",
    "preprocessor.pkl": "f203ba68c1e5109c47d88c120cb0ca0ca03cc8c82ee6dd84a117f29490448031",
}


def test_el_modelo_final_versionado_no_cambia_y_carga():
    import hashlib

    actual = {item.name: hashlib.sha256(item.read_bytes()).hexdigest() for item in FINAL.iterdir()}
    assert actual == FINAL_SHA256, "el paquete final cambió: #32 evaluaría otro modelo"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # aviso de commit: esperado
        package = load_package(FINAL)
    assert package.threshold == 0.5137
    assert package.config["threshold_provenance"]["group"] == "validation"
