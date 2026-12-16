"""Red densa de #21-#23: exclusivamente pacientes sintéticos, sin red ni CSV real.

Configuración pequeña para que cada ajuste tarde poco; el comportamiento que se comprueba
(semillas, pesos de clase, EarlyStopping, aislamiento del test) no depende del tamaño.
"""

from dataclasses import replace
from pathlib import Path

import keras
import numpy as np
import pytest
from sklearn.utils.class_weight import compute_class_weight

from src.baseline import METRICS, load_groups
from src.network import (
    NetworkConfig,
    balanced_class_weight,
    build_network,
    fit_network,
    main,
    plot_loss_curves,
    run_network,
)
from src.split import create_split
from tests.test_baseline import synthetic_patients, write_csv
from tests.test_eda_notebook import _simulate_windows_text_writes

SMALL = NetworkConfig(hidden_units=(16,), learning_rate=0.05, epochs=200, patience=3, batch_size=32)


@pytest.fixture(scope="module")
def dataset(tmp_path_factory) -> tuple[Path, Path]:
    root = tmp_path_factory.mktemp("red")
    csv_path = write_csv(synthetic_patients(), root / "synthetic.csv")
    manifest_path = root / "splits" / "manifest.json"
    create_split(csv_path, manifest_path)
    return csv_path, manifest_path


@pytest.fixture(scope="module")
def fitted(dataset):
    groups = load_groups(*dataset)
    return groups, fit_network(*groups["train"], *groups["validation"], config=SMALL)


# --- Configuración y arquitectura (#21) ---------------------------------------------


@pytest.mark.parametrize(
    "change",
    [
        {"hidden_units": ()},
        {"hidden_units": (0,)},
        {"dropout": 1.0},
        {"l2": -0.1},
        {"learning_rate": 0.0},
        {"epochs": 0},
        {"class_weight": "auto"},
        {"dropout": float("nan")},
        {"l2": float("nan")},
        {"learning_rate": float("nan")},
    ],
)
def test_configuracion_invalida_se_rechaza(change):
    with pytest.raises(ValueError):
        replace(NetworkConfig(), **change)


def test_pesos_de_clase_iguales_a_balanced_de_scikit_learn():
    y = np.array([0] * 95 + [1] * 5)
    expected = compute_class_weight("balanced", classes=np.array([0, 1]), y=y)
    assert balanced_class_weight(y) == pytest.approx({0: expected[0], 1: expected[1]})


@pytest.mark.parametrize("labels", [[0.2, 1.8, 0.4, 1.2], [0, 1, 2], [0, 1, -1], ["0", "1"]])
def test_pesos_de_clase_rechazan_etiquetas_que_no_son_0_o_1(labels):
    with pytest.raises(ValueError, match="0 o 1"):
        balanced_class_weight(labels)


def test_el_ajuste_rechaza_etiquetas_de_validacion_invalidas(fitted):
    groups, _ = fitted
    X_validation, y_validation = groups["validation"]
    with pytest.raises(ValueError, match="0 o 1"):
        fit_network(*groups["train"], X_validation, y_validation + 0.5, config=SMALL)


def test_pesos_de_clase_exigen_ambas_clases():
    with pytest.raises(ValueError, match="ambas clases"):
        balanced_class_weight([0, 0, 0])


def test_la_red_lleva_dropout_l2_y_salida_sigmoide():
    model = build_network(10)
    dense = [layer for layer in model.layers if isinstance(layer, keras.layers.Dense)]
    hidden, output = dense[:-1], dense[-1]
    assert [layer.units for layer in hidden] == list(NetworkConfig().hidden_units)
    assert all(isinstance(layer.kernel_regularizer, keras.regularizers.L2) for layer in hidden)
    assert sum(isinstance(layer, keras.layers.Dropout) for layer in model.layers) == len(hidden)
    assert output.units == 1
    assert output.activation.__name__ == "sigmoid"


# --- Ajuste (#21) ---------------------------------------------------------------------


def test_el_preprocesado_aprende_solo_de_entrenamiento(fitted):
    groups, pipeline = fitted
    X_train = groups["train"][0]
    assert pipeline.preprocessor.bmi_median_ == pytest.approx(X_train["bmi"].dropna().median())


def test_probabilidades_en_una_columna_entre_0_y_1(fitted):
    groups, pipeline = fitted
    probabilities = pipeline.predict(groups["validation"][0])
    assert probabilities.shape == (len(groups["validation"][0]), 1)
    assert ((probabilities >= 0) & (probabilities <= 1)).all()


def test_early_stopping_para_antes_y_conserva_la_mejor_epoca(fitted):
    _, pipeline = fitted
    assert pipeline.epochs_trained < SMALL.epochs
    assert pipeline.best_epoch == int(np.argmin(pipeline.history["val_loss"])) + 1
    assert pipeline.epochs_trained - pipeline.best_epoch == SMALL.patience


def test_el_ajuste_es_reproducible(dataset, fitted):
    groups, first = fitted
    second = fit_network(*groups["train"], *groups["validation"], config=SMALL)
    X = groups["validation"][0]
    np.testing.assert_array_equal(first.predict(X), second.predict(X))


# --- Ejecución y aislamiento del test (#21) -------------------------------------------


def test_run_network_mide_las_cinco_metricas_en_validacion(dataset):
    result, _ = run_network(*dataset, config=SMALL)
    assert set(METRICS) <= set(result)
    assert result["n_train"] == 240
    assert result["n_validation"] == 80


def test_alterar_el_grupo_de_test_no_cambia_las_metricas(dataset, tmp_path):
    csv_path, manifest_path = dataset
    reserved = create_split(csv_path, manifest_path)["indices"]["test"]
    altered = synthetic_patients()
    altered.loc[reserved, "age"] = 19.0
    altered.loc[reserved, "avg_glucose_level"] = 300.0
    altered.loc[reserved, "bmi"] = 99.9
    other_csv = write_csv(altered, tmp_path / "poisoned.csv")
    other_manifest = tmp_path / "splits" / "poisoned.json"
    create_split(other_csv, other_manifest)
    original, _ = run_network(csv_path, manifest_path, config=SMALL)
    poisoned, _ = run_network(other_csv, other_manifest, config=SMALL)
    assert poisoned == original


# --- Curvas de pérdida (#22) ------------------------------------------------------------


def test_curvas_en_svg_reproducible_y_con_lf(fitted, tmp_path, monkeypatch):
    # Simula el modo texto de Windows: sin newline="\n" saldría CRLF también en CI Linux.
    _simulate_windows_text_writes(monkeypatch, tmp_path)
    _, pipeline = fitted
    first = plot_loss_curves(pipeline.history, tmp_path / "a.svg").read_bytes()
    second = plot_loss_curves(pipeline.history, tmp_path / "b.svg").read_bytes()
    assert first == second
    assert first.startswith(b"<?xml") and b"<svg" in first
    assert b"\r" not in first
    assert all(line == line.rstrip() for line in first.decode().splitlines())


def test_el_comando_imprime_metricas_y_escribe_curvas(dataset, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("src.network.DEFAULT_CONFIG", SMALL)
    curves = tmp_path / "curvas.svg"
    args = ["--csv", str(dataset[0]), "--manifest", str(dataset[1]), "--curves", str(curves)]
    assert main(args) == 0
    assert curves.is_file()
    out = capsys.readouterr().out
    assert all(f"{name}:" in out for name in METRICS)
    assert "Test reservado" in out
