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
from statistics import median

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
    # Ocultar solo Other no basta: su resultado se reconstruiría por resta.
    gender_rows = [row for row in report["categorical_rates"] if row["variable"] == "gender"]
    assert all(row["positives"] is None for row in gender_rows)
    assert all(row["positive_rate_pct"] is None for row in gender_rows)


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


def _raw_training_rows(executed_eda):
    root, _, _, indices = executed_eda
    with (root / "data/stroke.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    return [rows[index] for index in indices["train"]], rows


def test_bmi_median_matches_known_training_values(executed_eda) -> None:
    root, _, _, _ = executed_eda
    train_rows, all_rows = _raw_training_rows(executed_eda)
    expected = median(float(row["bmi"]) for row in train_rows if row["bmi"])
    contaminated = median(float(row["bmi"]) for row in all_rows if row["bmi"])
    assert expected != contaminated, "El fixture debe detectar contaminación por datos reservados"
    report = json.loads((root / "reports/eda_summary.json").read_text())
    assert report["bmi_median_train"] == pytest.approx(expected)


def test_missing_percentage_matches_training_values(executed_eda) -> None:
    root, _, _, _ = executed_eda
    train_rows, _ = _raw_training_rows(executed_eda)
    missing = sum(row["bmi"] == "" for row in train_rows)
    report = json.loads((root / "reports/eda_summary.json").read_text())
    bmi = next(row for row in report["quality"] if row["columna"] == "bmi")
    assert bmi["nulos"] == missing
    assert bmi["porcentaje_nulos"] == round(100 * missing / len(train_rows), 2)


def test_category_rate_matches_training_values(executed_eda) -> None:
    root, _, _, _ = executed_eda
    train_rows, _ = _raw_training_rows(executed_eda)
    group = [row for row in train_rows if row["smoking_status"] == "Unknown"]
    assert len(group) >= 30
    positives = sum(int(row["stroke"]) for row in group)
    report = json.loads((root / "reports/eda_summary.json").read_text())
    observed = next(
        row
        for row in report["categorical_rates"]
        if row["variable"] == "smoking_status" and row["category"] == "Unknown"
    )
    assert observed["n"] == len(group)
    assert observed["positives"] == positives
    assert observed["positive_rate_pct"] == round(100 * positives / len(group), 2)


def _assert_published_sources_current(notebook_path: Path = NOTEBOOK) -> None:
    """Compara artefactos versionados con fuentes actuales, sin necesitar el CSV real."""
    report = json.loads((ROOT / "reports/eda_summary.json").read_text())
    cells = json.loads(notebook_path.read_text())["cells"]
    sources = [
        {"cell_type": cell["cell_type"], "source": "".join(cell["source"])} for cell in cells
    ]
    digest = hashlib.sha256(
        json.dumps(sources, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()
    assert report["notebook_source_sha256"] == digest, "Regenera reports/: cambió el notebook"
    assert report["uv_lock_sha256"] == hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest()
    for name, recorded in report["figures_sha256"].items():
        assert (
            recorded == hashlib.sha256((ROOT / "reports/figures" / name).read_bytes()).hexdigest()
        )


def test_published_report_matches_current_sources() -> None:
    _assert_published_sources_current()


def test_source_guard_rejects_stale_report(tmp_path: Path) -> None:
    _assert_published_sources_current()  # Confirmar que no falla por preparación previa.
    notebook = json.loads(NOTEBOOK.read_text())
    notebook["cells"][0]["source"].append("\nCambio sintético sin regenerar los resultados.\n")
    changed = tmp_path / "changed.ipynb"
    changed.write_text(json.dumps(notebook))
    with pytest.raises(AssertionError, match="Regenera reports"):
        _assert_published_sources_current(changed)
