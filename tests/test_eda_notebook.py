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

from src.eda import run_notebook
from src.split import create_split, generate_split

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "01_eda.ipynb"
# Decimales con los que el notebook publica `pearson_r`; ver #73.
PEARSON_DECIMALS = 4


def _simulate_windows_text_writes(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    """Traduce a CRLF lo que se escriba en modo texto sin fijar `newline`, como Windows.

    Cubre `Path.write_text`, `builtins.open` e `io.open`, no solo el primero: si alguien
    cambiara `save_figure` a `fig.savefig(path)` o a `path.open("w")`, el defecto de #73
    volvería y una simulación limitada a `write_text` lo dejaría pasar en CI Linux (#85).

    Se acota a `root` para no tocar lo que escriben pytest, uv o la caché de fuentes fuera
    del árbol de la prueba. La traducción la hace TextIO, no un reemplazo del contenido:
    así la prueba falla por la misma causa que la plataforma real.
    """
    write_text = Path.write_text
    real_open = io.open

    def windows_write(self, data, encoding=None, errors=None, newline=None):
        return write_text(
            self,
            data,
            encoding=encoding,
            errors=errors,
            newline="\r\n" if newline is None and _is_inside(self, root) else newline,
        )

    def windows_open(
        file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, *args, **kwargs
    ):
        writing_text = "b" not in mode and any(flag in mode for flag in "wxa+")
        if writing_text and newline is None and _is_inside(file, root):
            newline = "\r\n"
        return real_open(file, mode, buffering, encoding, errors, newline, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", windows_write)
    monkeypatch.setattr("builtins.open", windows_open)
    monkeypatch.setattr("io.open", windows_open)


def _is_inside(candidate, root: Path) -> bool:
    try:
        return Path(candidate).resolve().is_relative_to(root.resolve())
    except (OSError, TypeError, ValueError):
        return False


@pytest.fixture(scope="module")
def executed_eda(tmp_path_factory: pytest.TempPathFactory):
    root = tmp_path_factory.mktemp("synthetic-eda")
    (root / "AGENTS.md").write_text(
        "Fixture sintético; no es un proyecto real.\n", encoding="utf-8"
    )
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
        with csv_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(fields)
            writer.writerows(rows)

    write_csv()
    indices = generate_split(csv_path)["indices"]
    train_positions = set(indices["train"])
    rows[indices["train"][0]][1] = "Other"
    for positions, category in (
        (indices["train"][:7], "Never_worked"),
        (indices["train"][7:36], "Synthetic_29"),
        (indices["train"][36:66], "Synthetic_30"),
    ):
        for position in positions:
            rows[position][fields.index("work_type")] = category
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

    stdout = io.StringIO()
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("EDA_ROOT", str(root))
        patch.setenv("MPLCONFIGDIR", str(root / "matplotlib-cache"))

        def forbidden(*args, **kwargs):
            pytest.fail("El EDA no debe crear ni recalcular las particiones")

        patch.setattr("src.split.generate_split", forbidden)
        patch.setattr("src.split.create_split", forbidden)
        with contextlib.redirect_stdout(stdout):
            namespace = run_notebook(root / "notebooks" / NOTEBOOK.name)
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
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["partition"] == "train"
    assert report["n_samples"] == 600
    assert report["target_counts"] == {"0": 570, "1": 30}
    assert "RESERVED_SENTINEL" not in path.read_text(encoding="utf-8") + stdout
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
    assert (
        report["executor_source_sha256"]
        == hashlib.sha256((ROOT / "src/eda.py").read_bytes()).hexdigest()
    )


def test_rare_group_is_not_reported_as_zero_risk(executed_eda) -> None:
    root, _, _, _ = executed_eda
    report = json.loads((root / "reports/eda_summary.json").read_text(encoding="utf-8"))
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
    report = json.loads((root / "reports/eda_summary.json").read_text(encoding="utf-8"))
    for name in ("eda_target.svg", "eda_missing.svg", "eda_numeric.svg", "eda_categories.svg"):
        path = root / "reports/figures" / name
        assert path.is_file()
        assert "<svg" in path.read_text(encoding="utf-8")
        assert all(line == line.rstrip() for line in path.read_text(encoding="utf-8").splitlines())
        assert "RESERVED_SENTINEL" not in path.read_text(encoding="utf-8")
        assert report["figures_sha256"][name] == hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("artifact", ["figures", "summary"])
def test_eda_exports_identical_bytes_with_crlf_defaults(
    executed_eda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, artifact: str
) -> None:
    original_root, _, _, _ = executed_eda
    for relative in (
        "AGENTS.md",
        "notebooks/01_eda.ipynb",
        "uv.lock",
        "data/stroke.csv",
        "data/splits/manifest.json",
    ):
        dest = tmp_path / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original_root / relative, dest)
    _simulate_windows_text_writes(monkeypatch, tmp_path)
    probe = tmp_path / "newline-probe.txt"
    probe.write_text("first\nsecond\n", encoding="utf-8")
    assert probe.read_bytes() == b"first\r\nsecond\r\n"
    probe.write_text("first\nsecond\n", encoding="utf-8", newline="\n")
    assert probe.read_bytes() == b"first\nsecond\n"
    with open(probe, "w", encoding="utf-8") as handle:
        handle.write("first\nsecond\n")
    assert probe.read_bytes() == b"first\r\nsecond\r\n", (
        "la simulación no cubre open(): un escritor que no use write_text "
        "reintroduciría el defecto sin que esta prueba lo viera"
    )
    monkeypatch.setenv("EDA_ROOT", str(tmp_path))
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "matplotlib-cache"))
    with contextlib.redirect_stdout(io.StringIO()):
        run_notebook(tmp_path / "notebooks/01_eda.ipynb")
    report = json.loads((tmp_path / "reports/eda_summary.json").read_text(encoding="utf-8"))
    paths = (
        [Path("reports/figures") / name for name in report["figures_sha256"]]
        if artifact == "figures"
        else [Path("reports/eda_summary.json")]
    )
    for relative in paths:
        raw = (tmp_path / relative).read_bytes()
        assert b"\r" not in raw, f"CRLF in {relative}"
        assert raw == (original_root / relative).read_bytes()
    for produced in (tmp_path / "reports").rglob("*"):
        if produced.is_file():
            assert b"\r" not in produced.read_bytes(), f"CRLF in {produced.relative_to(tmp_path)}"


def test_saved_notebook_has_no_individual_outputs() -> None:
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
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
    with (root / "data/stroke.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    return [rows[index] for index in indices["train"]], rows


def test_bmi_median_matches_known_training_values(executed_eda) -> None:
    root, _, _, _ = executed_eda
    train_rows, all_rows = _raw_training_rows(executed_eda)
    expected = median(float(row["bmi"]) for row in train_rows if row["bmi"])
    contaminated = median(float(row["bmi"]) for row in all_rows if row["bmi"])
    assert expected != contaminated, "El fixture debe detectar contaminación por datos reservados"
    report = json.loads((root / "reports/eda_summary.json").read_text(encoding="utf-8"))
    assert report["bmi_median_train"] == pytest.approx(expected)


def test_missing_percentage_matches_training_values(executed_eda) -> None:
    root, _, _, _ = executed_eda
    train_rows, _ = _raw_training_rows(executed_eda)
    missing = sum(row["bmi"] == "" for row in train_rows)
    report = json.loads((root / "reports/eda_summary.json").read_text(encoding="utf-8"))
    bmi = next(row for row in report["quality"] if row["columna"] == "bmi")
    assert bmi["nulos"] == missing
    assert bmi["porcentaje_nulos"] == round(100 * missing / len(train_rows), 2)


def test_category_rate_matches_training_values(executed_eda) -> None:
    root, _, _, _ = executed_eda
    train_rows, _ = _raw_training_rows(executed_eda)
    group = [row for row in train_rows if row["smoking_status"] == "Unknown"]
    assert len(group) >= 30
    positives = sum(int(row["stroke"]) for row in group)
    report = json.loads((root / "reports/eda_summary.json").read_text(encoding="utf-8"))
    observed = next(
        row
        for row in report["categorical_rates"]
        if row["variable"] == "smoking_status" and row["category"] == "Unknown"
    )
    assert observed["n"] == len(group)
    assert observed["positives"] == positives
    assert observed["positive_rate_pct"] == round(100 * positives / len(group), 2)


def test_groups_below_30_suppress_all_outcomes_of_the_variable(executed_eda) -> None:
    root, namespace, stdout, _ = executed_eda
    report = json.loads((root / "reports/eda_summary.json").read_text(encoding="utf-8"))
    groups = [row for row in report["categorical_rates"] if row["variable"] == "work_type"]
    assert {row["n"] for row in groups} == {7, 29, 30, 534}
    assert all(row["positives"] is None for row in groups)
    assert all(row["positive_rate_pct"] is None for row in groups)
    assert groups == [
        row for row in namespace["categorical_rates"] if row["variable"] == "work_type"
    ]
    assert len(namespace["train"]) == 600
    # La misma tabla omitida se imprime; no se publica un segundo resumen sin filtrar.
    assert "Never_worked" in stdout
    figure = (root / "reports/figures/eda_categories.svg").read_text(encoding="utf-8")
    assert "alguna categoría tiene menos de 30 pacientes" in figure


def test_work_age_omits_extremes_and_medians_below_30(executed_eda) -> None:
    root, namespace, stdout, _ = executed_eda
    report = json.loads((root / "reports/eda_summary.json").read_text(encoding="utf-8"))
    for row in report["work_age"]:
        assert row.keys() == {"work_type", "n", "median"}
        expected = namespace["train"].loc[
            namespace["train"]["work_type"].eq(row["work_type"]), "age"
        ]
        assert len(expected) == row["n"]
        if row["n"] < 30:
            assert row["median"] is None
        else:
            assert row["median"] == median(expected)
    age_output = stdout.split("Edades por categoría laboral", 1)[1]
    assert "minimum" not in age_output and "maximum" not in age_output


@pytest.mark.parametrize("extra_variable", [False, True])
def test_boundary_30_and_all_categorical_axes_remain_visible(
    executed_eda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, extra_variable: bool
) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure

    original_root, _, _, indices = executed_eda
    for relative in ("AGENTS.md", "notebooks/01_eda.ipynb", "uv.lock"):
        dest = tmp_path / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original_root / relative, dest)
    with (original_root / "data/stroke.csv").open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        rows = list(reader)
    for index in indices["train"]:
        rows[index]["work_type"] = "Private"
    for index in indices["train"][:30]:
        rows[index]["work_type"] = "Boundary_30"
    csv_path = tmp_path / "data/stroke.csv"
    csv_path.parent.mkdir()
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    create_split(csv_path, tmp_path / "data/splits/manifest.json")
    notebook_path = tmp_path / "notebooks/01_eda.ipynb"
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    if extra_variable:
        source = "".join(notebook["cells"][3]["source"])
        source += '\nCATEGORICAL = (*CATEGORICAL, "age")\n'
        notebook["cells"][3]["source"] = source.splitlines(keepends=True)
        source = "".join(notebook["cells"][9]["source"])
        source = source.replace(
            '    "gender": "Género",', '    "age": "Edad sintética",\n    "gender": "Género",'
        )
        notebook["cells"][9]["source"] = source.splitlines(keepends=True)
        notebook_path.write_text(json.dumps(notebook, ensure_ascii=False), encoding="utf-8")
    visible = []
    close = plt.close

    def capture(figure=None):
        if isinstance(figure, Figure) and len(figure.axes) == 8:
            visible.append([axis.get_visible() for axis in figure.axes])
        close(figure)

    monkeypatch.setattr(plt, "close", capture)
    monkeypatch.setenv("EDA_ROOT", str(tmp_path))
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "matplotlib-cache"))
    with contextlib.redirect_stdout(io.StringIO()):
        namespace = run_notebook(notebook_path)
    assert visible == [[True] * (8 if extra_variable else 7) + ([] if extra_variable else [False])]
    report = json.loads((tmp_path / "reports/eda_summary.json").read_text(encoding="utf-8"))
    boundary = next(row for row in report["categorical_rates"] if row["category"] == "Boundary_30")
    positives = sum(int(rows[index]["stroke"]) for index in indices["train"][:30])
    assert boundary["n"] == 30
    assert boundary["positives"] == positives
    assert boundary["positive_rate_pct"] == round(100 * positives / 30, 2)
    assert len(namespace["CATEGORICAL"]) == (8 if extra_variable else 7)


def _assert_published_sources_current(notebook_path: Path = NOTEBOOK) -> None:
    """Compara artefactos versionados con fuentes actuales, sin necesitar el CSV real."""
    report = json.loads((ROOT / "reports/eda_summary.json").read_text(encoding="utf-8"))
    cells = json.loads(notebook_path.read_text(encoding="utf-8"))["cells"]
    sources = [
        {"cell_type": cell["cell_type"], "source": "".join(cell["source"])} for cell in cells
    ]
    digest = hashlib.sha256(
        json.dumps(sources, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()
    assert report["notebook_source_sha256"] == digest, "Regenera reports/: cambió el notebook"
    assert (
        report["executor_source_sha256"]
        == hashlib.sha256((ROOT / "src/eda.py").read_bytes()).hexdigest()
    ), "Regenera reports/: cambió el ejecutor"
    assert (
        report["manifest_sha256"]
        == hashlib.sha256((ROOT / "data/splits/manifest.json").read_bytes()).hexdigest()
    ), "El informe no corresponde al manifiesto compartido"
    assert report["uv_lock_sha256"] == hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest()
    for name, recorded in report["figures_sha256"].items():
        assert (
            recorded == hashlib.sha256((ROOT / "reports/figures" / name).read_bytes()).hexdigest()
        )


def test_published_report_matches_current_sources() -> None:
    _assert_published_sources_current()


def test_source_guard_rejects_stale_report(tmp_path: Path) -> None:
    _assert_published_sources_current()  # Confirmar que no falla por preparación previa.
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    notebook["cells"][0]["source"].append("\nCambio sintético sin regenerar los resultados.\n")
    changed = tmp_path / "changed.ipynb"
    changed.write_text(json.dumps(notebook), encoding="utf-8")
    with pytest.raises(AssertionError, match="Regenera reports"):
        _assert_published_sources_current(changed)


def test_source_guard_rejects_changed_executor(monkeypatch: pytest.MonkeyPatch) -> None:
    _assert_published_sources_current()
    read_bytes = Path.read_bytes
    executor = ROOT / "src/eda.py"

    def changed_source(self):
        raw = read_bytes(self)
        return raw + b"\n# Synthetic executor change\n" if self == executor else raw

    monkeypatch.setattr(Path, "read_bytes", changed_source)
    with pytest.raises(AssertionError, match="Regenera reports.*ejecutor"):
        _assert_published_sources_current()


def _simulate_cp1252_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    read_text = Path.read_text
    write_text = Path.write_text

    def read(self, encoding=None, errors=None):
        return read_text(self, encoding=encoding or "cp1252", errors=errors)

    def write(self, data, encoding=None, errors=None, newline=None):
        return write_text(self, data, encoding=encoding or "cp1252", errors=errors, newline=newline)

    monkeypatch.setattr(Path, "read_text", read)
    monkeypatch.setattr(Path, "write_text", write)


def test_source_guard_uses_utf8_with_cp1252_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    _assert_published_sources_current()  # La preparación no debe ser la causa del fallo.
    raw = NOTEBOOK.read_bytes()
    assert raw.decode("utf-8") != raw.decode("cp1252")
    _simulate_cp1252_defaults(monkeypatch)
    _assert_published_sources_current()


def test_eda_exports_utf8_with_cp1252_defaults(
    executed_eda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original_root, _, _, _ = executed_eda
    for relative in ("AGENTS.md", "notebooks/01_eda.ipynb", "uv.lock"):
        dest = tmp_path / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original_root / relative, dest)
    csv_path = tmp_path / "data/stroke.csv"
    csv_path.parent.mkdir()
    label = "Privaté — niño"
    csv_path.write_text(
        (original_root / "data/stroke.csv").read_text(encoding="utf-8").replace("Private", label),
        encoding="utf-8",
    )
    create_split(csv_path, tmp_path / "data/splits/manifest.json")
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    sources = [{"cell_type": c["cell_type"], "source": "".join(c["source"])} for c in cells]
    expected_hash = hashlib.sha256(
        json.dumps(sources, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    monkeypatch.setenv("EDA_ROOT", str(tmp_path))
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "matplotlib-cache"))
    _simulate_cp1252_defaults(monkeypatch)
    with contextlib.redirect_stdout(io.StringIO()):
        run_notebook(tmp_path / "notebooks/01_eda.ipynb")
    report = json.loads((tmp_path / "reports/eda_summary.json").read_text(encoding="utf-8"))
    assert report["notebook_source_sha256"] == expected_hash
    assert label in {row["category"] for row in report["categorical_rates"]}
    figure = (tmp_path / "reports/figures/eda_categories.svg").read_text(encoding="utf-8")
    assert "PrivatÃ" not in figure
    assert "Género" in figure


def test_summary_rounds_pearson_r_across_platforms(executed_eda) -> None:
    """`pearson_r` se publica redondeado: sin eso, el resumen no es reproducible (#73).

    La correlación sale de una reducción de sumas, cuyo orden depende de la
    implementación de BLAS, así que dos plataformas obtienen valores que difieren
    en 1-2 ULP para los mismos datos. Medido el 16/12/2026 con el CSV compartido:
    `age` dio 0.24253882020253717 en macOS arm64 y 0.24253882020253714 en Windows
    x86-64. Como `reports/` está versionado, esa diferencia ensucia el repositorio
    sin que haya cambiado ningún dato.

    El resto de valores del resumen no necesita este trato: los conteos son
    enteros, los porcentajes ya se redondean a dos decimales y las medianas son
    selección y suma exacta, sin reducción, idénticas en cualquier plataforma.
    """
    root, _, _, _ = executed_eda
    report = json.loads((root / "reports/eda_summary.json").read_text(encoding="utf-8"))
    associations = report["numeric_associations"]
    assert associations, "el resumen no trae correlaciones que comprobar"
    for entry in associations:
        value = entry["pearson_r"]
        if value is None:
            continue
        assert value == round(value, PEARSON_DECIMALS), (
            f"{entry['variable']}: {value!r} conserva más de {PEARSON_DECIMALS} decimales, "
            "así que dos plataformas pueden escribir bytes distintos para el mismo cálculo"
        )


def test_source_fingerprints_ignore_line_endings(
    executed_eda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Las huellas de las fuentes no cambian porque un fichero llegue con CRLF (#85).

    `notebook_source_sha256` ya era insensible: se calcula sobre las celdas ya
    interpretadas. `executor_source_sha256` y `uv_lock_sha256` se calculaban sobre
    bytes, así que un árbol donde `src/eda.py` o `uv.lock` llegaran con CRLF —  un
    clon con `core.autocrlf=true`, una exportación que no aplica `.gitattributes`, un
    editor de Windows que reescribe saltos— fallaba con «Regenera reports/: cambió el
    ejecutor» sin que hubiera cambiado ninguna fuente, y el mensaje mandaba a
    regenerar el informe en vez de a arreglar los finales de línea.

    La spec `training-eda` ya exige que la huella de las fuentes sea independiente de
    la codificación del sistema; esto extiende el mismo criterio a los saltos de línea.

    Solo se simula `uv.lock`: `executor_source_sha256` hashea el módulo importado, no
    una copia, así que no se puede reescribir sin tocar el fichero del repositorio. La
    corrección aplica el mismo tratamiento a los dos.
    """
    original_root, _, _, _ = executed_eda
    for relative in ("AGENTS.md", "notebooks/01_eda.ipynb", "data/stroke.csv"):
        dest = tmp_path / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original_root / relative, dest)
    (tmp_path / "data/splits").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(
        original_root / "data/splits/manifest.json", tmp_path / "data/splits/manifest.json"
    )
    lockfile_text = (original_root / "uv.lock").read_text(encoding="utf-8")
    expected = hashlib.sha256(lockfile_text.encode("utf-8")).hexdigest()
    (tmp_path / "uv.lock").write_bytes(lockfile_text.replace("\n", "\r\n").encode("utf-8"))
    monkeypatch.setenv("EDA_ROOT", str(tmp_path))
    with contextlib.redirect_stdout(io.StringIO()):
        run_notebook(tmp_path / "notebooks/01_eda.ipynb")
    report = json.loads((tmp_path / "reports/eda_summary.json").read_text(encoding="utf-8"))
    assert report["uv_lock_sha256"] == expected, (
        "la huella del lockfile cambió solo por los finales de línea: el control de "
        "procedencia pedirá regenerar reports/ sin que ninguna fuente haya cambiado"
    )


def test_report_attests_the_notebook_actually_executed(
    executed_eda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """La huella acredita el notebook ejecutado, no una ruta fija del repositorio (#86).

    `notebook_source_sha256` es la garantía de procedencia del informe: es lo que
    permite afirmar, semanas después, con qué código se generaron los agregados
    publicados. Si puede señalar a un fichero distinto del que corrió, no acredita nada.

    La copia se modifica en una celda de texto, no de código: entra en la huella, que
    cubre todas las celdas, y no altera lo que se ejecuta. Así la prueba aísla la
    procedencia de cualquier cambio de comportamiento.
    """
    original_root, _, _, _ = executed_eda
    for relative in ("AGENTS.md", "uv.lock", "data/stroke.csv", "data/splits/manifest.json"):
        dest = tmp_path / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original_root / relative, dest)
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    markdown = next(c for c in notebook["cells"] if c["cell_type"] == "markdown")
    markdown["source"].append("\n\nNota añadida solo para esta prueba de procedencia.\n")
    copy = tmp_path / "copia-modificada.ipynb"
    copy.write_text(json.dumps(notebook, ensure_ascii=False), encoding="utf-8")
    sources = [
        {"cell_type": cell["cell_type"], "source": "".join(cell["source"])}
        for cell in notebook["cells"]
    ]
    expected = hashlib.sha256(
        json.dumps(sources, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()
    repository_digest = json.loads(
        (original_root / "reports/eda_summary.json").read_text(encoding="utf-8")
    )["notebook_source_sha256"]
    assert expected != repository_digest, "la copia debe diferir, o la prueba no comprueba nada"
    monkeypatch.setenv("EDA_ROOT", str(tmp_path))
    with contextlib.redirect_stdout(io.StringIO()):
        run_notebook(copy)
    report = json.loads((tmp_path / "reports/eda_summary.json").read_text(encoding="utf-8"))
    assert report["notebook_source_sha256"] == expected, (
        "el informe declara la huella de otro notebook: atribuye sus agregados a un "
        "fichero que no los produjo"
    )


def test_summary_cell_falls_back_to_the_repository_notebook() -> None:
    """Sin la variable inyectada, la celda recurre al notebook del repositorio (#86).

    Es el camino de Jupyter, que `docs/eda.md` documenta: las celdas se ejecutan en
    orden sin el ejecutor compartido, así que nadie inyecta nada y la celda debe
    seguir funcionando en lugar de fallar por una clave ausente.
    """
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    lines = [line for cell in cells for line in cell["source"] if "__notebook_path__" in line]
    assert len(lines) == 1, "se espera una sola lectura de la variable inyectada"
    namespace: dict[str, object] = {"Path": Path, "ROOT": ROOT}
    exec(lines[0].strip(), namespace)
    assert namespace["notebook_path"] == ROOT / "notebooks/01_eda.ipynb"
