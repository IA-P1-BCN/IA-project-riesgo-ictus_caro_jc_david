"""Comparativa de #23: baseline frente a red con pacientes sintéticos, sin CSV real."""

from dataclasses import replace
from pathlib import Path

import pytest

import src.compare as compare_module
from src.baseline import METRICS
from src.compare import MODELS, compare_models, to_markdown
from src.network import NetworkConfig
from src.split import create_split
from tests.test_baseline import synthetic_patients, write_csv

SMALL = NetworkConfig(hidden_units=(16,), learning_rate=0.05, epochs=200, patience=3, batch_size=32)


@pytest.fixture(scope="module")
def dataset(tmp_path_factory) -> tuple[Path, Path]:
    root = tmp_path_factory.mktemp("comparativa")
    csv_path = write_csv(synthetic_patients(), root / "synthetic.csv")
    manifest_path = root / "splits" / "manifest.json"
    create_split(csv_path, manifest_path)
    return csv_path, manifest_path


def test_la_comparativa_mide_ambos_modelos_con_los_dos_umbrales(dataset):
    rows = compare_models(*dataset, min_precision=0.05, config=SMALL)
    assert [row["model"] for row in rows] == [MODELS[0], MODELS[0], MODELS[1], MODELS[1]]
    assert all(set(METRICS) <= set(row) for row in rows)
    assert [row["threshold"] for row in rows[::2]] == [0.5, 0.5]
    table = to_markdown(rows)
    assert table.splitlines()[0].startswith("| Modelo | Umbral | recall")
    assert len(table.splitlines()) == 2 + len(rows)


def test_la_comparativa_no_lee_el_grupo_de_test(dataset, tmp_path):
    csv_path, manifest_path = dataset
    reserved = create_split(csv_path, manifest_path)["indices"]["test"]
    altered = synthetic_patients()
    altered.loc[reserved, "age"] = 19.0
    altered.loc[reserved, "avg_glucose_level"] = 300.0
    other_csv = write_csv(altered, tmp_path / "poisoned.csv")
    other_manifest = tmp_path / "splits" / "poisoned.json"
    create_split(other_csv, other_manifest)
    original = compare_models(csv_path, manifest_path, min_precision=0.05, config=SMALL)
    poisoned = compare_models(other_csv, other_manifest, min_precision=0.05, config=SMALL)
    assert poisoned == original


def test_los_dos_modelos_usan_la_misma_imputacion(dataset, monkeypatch):
    used = []
    real = compare_module.build_baseline

    def spy(bmi_strategy, **kwargs):
        used.append(bmi_strategy)
        return real(bmi_strategy=bmi_strategy, **kwargs)

    monkeypatch.setattr(compare_module, "build_baseline", spy)
    config = replace(SMALL, bmi_strategy="age_tree")
    compare_models(*dataset, min_precision=0.05, config=config)
    assert used == ["age_tree"]
