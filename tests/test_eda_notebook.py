"""Ejecuta el EDA con datos sintéticos y centinelas en las particiones reservadas."""

import contextlib
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from src.split import create_split, generate_split

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "01_eda.ipynb"


@pytest.fixture(scope="module")
def executed_eda(tmp_path_factory: pytest.TempPathFactory):
    root = tmp_path_factory.mktemp("synthetic-eda")
    (root / "AGENTS.md").write_text("Fixture sintético; no es un proyecto real.\n")
    (root / "notebooks").mkdir()
    shutil.copy2(NOTEBOOK, root / "notebooks" / NOTEBOOK.name)
    shutil.copy2(ROOT / "uv.lock", root / "uv.lock")
    (root / "data").mkdir()
    csv_path = root / "data" / "stroke.csv"
    fields = [
        "id",
        "gender",
        "age",
        "hypertension",
        "heart_disease",
        "ever_married",
        "work_type",
        "Residence_type",
        "avg_glucose_level",
        "bmi",
        "smoking_status",
        "stroke",
    ]
    rows = [
        [
            i,
            "Female" if i % 2 else "Male",
            20 + i % 60,
            int(i % 10 == 0),
            int(i % 20 == 0),
            "Yes" if i % 3 else "No",
            "Private",
            "Urban",
            70 + i % 100,
            "" if i % 7 == 0 else 20 + i % 15,
            "Unknown" if i % 3 == 0 else "never smoked",
            int(i < 50),
        ]
        for i in range(1000)
    ]

    def write_csv():
        with csv_path.open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(fields)
            writer.writerows(rows)

    write_csv()
    indices = generate_split(csv_path)["indices"]
    train_positions = set(indices["train"])
    rows[indices["train"][0]][1] = "Other"
    for i, row in enumerate(rows):
        if i not in train_positions:
            for name in ("age", "avg_glucose_level", "bmi"):
                row[fields.index(name)] = 999999
            for name in (
                "gender",
                "work_type",
                "smoking_status",
                "hypertension",
                "heart_disease",
                "ever_married",
                "Residence_type",
            ):
                row[fields.index(name)] = "RESERVED_SENTINEL"
    write_csv()
    create_split(csv_path, root / "data" / "splits" / "manifest.json")

    namespace = {"__name__": "__main__"}
    stdout = io.StringIO()
    notebook = json.loads(NOTEBOOK.read_text())
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("EDA_ROOT", str(root))
        patch.setenv("MPLCONFIGDIR", str(root / "matplotlib-cache"))

        def forbidden(*args, **kwargs):
            pytest.fail("El EDA no debe crear ni recalcular las particiones")

        patch.setattr("src.split.generate_split", forbidden)
        patch.setattr("src.split.create_split", forbidden)
        with contextlib.redirect_stdout(stdout):
            for cell in notebook["cells"]:
                if cell["cell_type"] == "code":
                    exec(compile("".join(cell["source"]), str(NOTEBOOK), "exec"), namespace)
    return root, namespace, stdout.getvalue(), indices


def test_eda_selects_only_training(executed_eda) -> None:
    _, namespace, _, indices = executed_eda
    train = namespace["train"]
    assert train.index.tolist() == indices["train"]
    assert len(train) == 600
    assert train["age"].max() < 999999
    assert train["avg_glucose_level"].max() < 999999
    assert train["bmi"].max() < 999999
    assert "RESERVED_SENTINEL" not in set(train["work_type"])
    assert set(train["hypertension"]) == {0, 1}
    assert set(train["heart_disease"]) == {0, 1}


def test_eda_summary_contains_only_training_aggregates(executed_eda) -> None:
    root, _, stdout, _ = executed_eda
    path = root / "reports" / "eda_summary.json"
    report = json.loads(path.read_text())
    assert report["partition"] == "train"
    assert report["n_samples"] == 600
    assert report["target_counts"] == {"0": 570, "1": 30}
    assert "RESERVED_SENTINEL" not in path.read_text() + stdout
    assert "id" not in [row["variable"] for row in report["numeric_associations"]]
    assert (
        report["dataset_sha256"]
        == hashlib.sha256((root / "data/stroke.csv").read_bytes()).hexdigest()
    )
    assert (
        report["manifest_sha256"]
        == hashlib.sha256((root / "data/splits/manifest.json").read_bytes()).hexdigest()
    )
    assert report["uv_lock_sha256"] == hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest()


def test_rare_group_is_not_reported_as_zero_risk(executed_eda) -> None:
    root, _, _, _ = executed_eda
    report = json.loads((root / "reports/eda_summary.json").read_text())
    other = next(
        row
        for row in report["categorical_rates"]
        if row["variable"] == "gender" and row["category"] == "Other"
    )
    assert other["n"] == 1
    assert other["positive_rate_pct"] is None


def test_eda_exports_aggregate_figures(executed_eda) -> None:
    root, _, _, _ = executed_eda
    report = json.loads((root / "reports/eda_summary.json").read_text())
    for name in ("eda_target.svg", "eda_missing.svg", "eda_numeric.svg", "eda_categories.svg"):
        path = root / "reports/figures" / name
        assert path.is_file()
        assert "<svg" in path.read_text()
        assert all(line == line.rstrip() for line in path.read_text().splitlines())
        assert "RESERVED_SENTINEL" not in path.read_text()
        assert report["figures_sha256"][name] == hashlib.sha256(path.read_bytes()).hexdigest()


def test_saved_notebook_has_no_individual_outputs() -> None:
    notebook = json.loads(NOTEBOOK.read_text())
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            assert cell["outputs"] == []
            assert cell["execution_count"] is None


def test_task_runs_the_same_notebook_with_synthetic_data(executed_eda) -> None:
    root, _, _, _ = executed_eda
    env = os.environ.copy()
    env["EDA_ROOT"] = str(root)
    env["MPLCONFIGDIR"] = str(root / "matplotlib-cache")
    result = subprocess.run(
        ["task", "eda:run"], cwd=ROOT, env=env, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert "Filas: 600" in result.stdout
    assert "RESERVED_SENTINEL" not in result.stdout
