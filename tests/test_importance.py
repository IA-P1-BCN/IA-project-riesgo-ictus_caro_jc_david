"""Importancia #46: exclusivamente fixtures y pacientes inventados."""

import hashlib
import json
import os
import pickle
import subprocess
import sys
import warnings
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from src import importance
from src.model_package import partition_identity
from src.preprocess import FEATURES
from src.split import create_split
from tests.test_baseline import synthetic_patients, write_csv


@pytest.fixture
def source(tmp_path):
    frame = synthetic_patients(200, positive_rate=0.15)
    csv = write_csv(frame, tmp_path / "invented patients.csv")
    manifest_path = tmp_path / "manifest.json"
    manifest = create_split(csv, manifest_path)
    package = SimpleNamespace(config={"partition": partition_identity(manifest)})
    return frame, csv, manifest_path, manifest, package


def test_loader_selects_only_validation_without_ids_or_writes(source):
    frame, csv, path, manifest, package = source
    before = (csv.read_bytes(), path.read_bytes())
    X, y, loaded = importance.load_validation(csv, path, package)
    expected = frame.iloc[sorted(manifest["indices"]["validation"])]
    assert list(X) == list(FEATURES)
    assert X["age"].tolist() == expected["age"].tolist()
    assert y.tolist() == expected["stroke"].tolist()
    assert loaded == manifest
    assert (csv.read_bytes(), path.read_bytes()) == before
    assert len(X) == 40


def test_loader_rejects_another_partition_before_parsing(source, monkeypatch):
    _, csv, path, _, package = source
    package.config["partition"] = {"PRIVATE_MARKER": True}
    monkeypatch.setattr(pd, "read_csv", lambda *a, **k: pytest.fail("No debe parsear"))
    with pytest.raises(ValueError) as error:
        importance.load_validation(csv, path, package)
    assert "PRIVATE_MARKER" not in str(error.value)


def test_loader_checks_the_bytes_actually_parsed(source, monkeypatch):
    _, csv, path, _, package = source
    original = importance.load_split

    def changed(*args):
        manifest = original(*args)
        csv.write_bytes(csv.read_bytes() + b"\nPRIVATE_MARKER")
        return manifest

    monkeypatch.setattr(importance, "load_split", changed)
    monkeypatch.setattr(pd, "read_csv", lambda *a, **k: pytest.fail("No debe parsear"))
    with pytest.raises(ValueError) as error:
        importance.load_validation(csv, path, package)
    assert "PRIVATE_MARKER" not in str(error.value)


def test_loader_rejects_missing_csv_safely(source):
    _, csv, path, _, package = source
    csv.unlink()
    with pytest.raises(ValueError):
        importance.load_validation(csv, path, package)


def signal_data():
    X = synthetic_patients(100, positive_rate=0.2).loc[:, list(FEATURES)]
    y = (X["age"] > X["age"].median()).to_numpy(dtype=int)
    return X, y


def probabilities(scores):
    return {"predictions": [{"probability": float(value)} for value in scores]}


def test_core_permutates_original_columns_and_keeps_inputs():
    X, y = signal_data()
    original = X.copy(deep=True)
    seen = []

    def signal(package, frame):
        assert list(frame) == list(FEATURES)
        seen.append(frame.copy(deep=True))
        return probabilities(frame["age"].to_numpy() / 100)

    result = importance.permutation_importance(
        SimpleNamespace(threshold=0.5), X, y, predictor=signal
    )
    assert result["baseline_auc"] == 1
    assert (result["seed"], result["repeats"], result["std_ddof"]) == (42, 5, 0)
    assert (result["n_samples"], result["n_positives"]) == (100, 50)
    assert [row["feature"] for row in result["features"]] == list(FEATURES)
    assert len(seen) == 51
    for i, row in enumerate(result["features"]):
        assert len(row["drops"]) == 5
        assert row["mean"] == pytest.approx(np.mean(row["drops"]))
        assert row["std"] == pytest.approx(np.std(row["drops"], ddof=0))
        if row["feature"] == "age":
            assert row["mean"] > 0.3
        else:
            assert row["mean"] == row["std"] == 0
        for frame in seen[1 + i * 5 : 1 + (i + 1) * 5]:
            for column in FEATURES:
                if column != row["feature"]:
                    pd.testing.assert_series_equal(frame[column], original[column])
                else:
                    assert frame[column].isna().sum() == original[column].isna().sum()
                    assert sorted(frame[column].dropna()) == sorted(original[column].dropna())
    pd.testing.assert_frame_equal(X, original)


def test_core_constant_has_zero_importance_and_is_reproducible():
    X, y = signal_data()
    package = SimpleNamespace(threshold=0.5)

    def constant(p, x):
        return probabilities(np.full(len(x), 0.5))

    first = importance.permutation_importance(package, X, y, predictor=constant)
    second = importance.permutation_importance(package, X, y, predictor=constant)
    assert first == second
    assert all(row["mean"] == row["std"] == 0 for row in first["features"])


def test_core_keeps_negative_importance():
    X, y = signal_data()
    result = importance.permutation_importance(
        SimpleNamespace(threshold=0.5),
        X,
        y,
        predictor=lambda p, x: probabilities(1 - x["age"].to_numpy() / 100),
    )
    assert result["baseline_auc"] == 0
    assert result["features"][list(FEATURES).index("age")]["mean"] < -0.3


@pytest.mark.parametrize("scores", [[np.nan] * 100, [np.inf] * 100, [2] * 100, [0.5] * 99])
def test_core_rejects_bad_probabilities(scores):
    X, y = signal_data()
    with pytest.raises(ValueError):
        importance.permutation_importance(
            SimpleNamespace(threshold=0.5),
            X,
            y,
            predictor=lambda *a: probabilities(scores),
        )


@pytest.mark.parametrize("defect", ["extra", "missing", "empty"])
def test_core_rejects_bad_columns_before_inference(defect):
    X, y = signal_data()
    if defect == "extra":
        X["id"] = "PRIVATE_MARKER"
    elif defect == "missing":
        X = X.drop(columns=["age"])
    else:
        X = X.iloc[:0]
    with pytest.raises(ValueError):
        importance.permutation_importance(
            SimpleNamespace(threshold=0.5),
            X,
            y,
            predictor=lambda *a: pytest.fail("No debe inferir"),
        )


@pytest.fixture(scope="module", params=["sklearn", "keras"])
def fitted_package(request, tmp_path_factory):
    from src.baseline import load_groups
    from src.model_package import load_package, write_package
    from tests.test_model_package import METRICS_OK, _write

    root = tmp_path_factory.mktemp("importance packages with spaces")
    csv = write_csv(synthetic_patients(200, positive_rate=0.15), root / "synthetic.csv")
    path = root / "manifest.json"
    manifest = create_split(csv, path)
    groups = load_groups(csv, path)
    if request.param == "sklearn":
        package_path, _ = _write((groups, manifest), root / "models")
    else:
        from src.network import NetworkConfig, fit_network

        fitted = fit_network(
            *groups["train"],
            *groups["validation"],
            config=NetworkConfig(
                hidden_units=(4,),
                epochs=2,
                patience=1,
            ),
        )
        package_path = write_package(
            name="synthetic",
            kind="keras",
            model=fitted.model,
            preprocessor=fitted.preprocessor,
            threshold=0.4,
            threshold_provenance={"default": True},
            metrics=METRICS_OK,
            metrics_group="validation",
            manifest=manifest,
            seed=42,
            models_dir=root / "models",
        )
    return csv, path, load_package(package_path)


def file_hashes(path):
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in path.iterdir() if p.is_file()
    }


def test_real_inference_keeps_weights_preprocessor_and_resources(fitted_package, monkeypatch):
    import mlflow

    from src import model_package, preprocess, threshold

    csv, manifest_path, package = fitted_package
    X, y, _ = importance.load_validation(csv, manifest_path, package)
    files = file_hashes(package.path)
    manifest_bytes = manifest_path.read_bytes()
    prep = pickle.dumps(package.preprocessor)
    model = package.model
    weights = (
        model.get_weights() if hasattr(model, "get_weights") else [model.coef_, model.intercept_]
    )
    before = [w.copy() for w in weights]

    def forbidden(*args, **kwargs):
        pytest.fail("Explicar un paquete no debe aprender, leer CSV ni registrar MLflow")

    monkeypatch.setattr(type(model), "fit", forbidden)
    monkeypatch.setattr(preprocess.PatientPreprocessor, "fit", forbidden)
    monkeypatch.setattr(model_package, "write_package", forbidden)
    monkeypatch.setattr(threshold, "choose_threshold", forbidden)
    monkeypatch.setattr(mlflow, "start_run", forbidden)
    monkeypatch.setattr(pd, "read_csv", forbidden)
    first = importance.permutation_importance(package, X, y)
    second = importance.permutation_importance(package, X, y)
    assert first["baseline_auc"] == pytest.approx(second["baseline_auc"], abs=1e-12)
    for a, b in zip(first["features"], second["features"], strict=True):
        np.testing.assert_allclose(a["drops"], b["drops"], rtol=0, atol=1e-12)
    after = (
        model.get_weights() if hasattr(model, "get_weights") else [model.coef_, model.intercept_]
    )
    for a, b in zip(before, after, strict=True):
        np.testing.assert_array_equal(a, b)
    assert pickle.dumps(package.preprocessor) == prep
    assert file_hashes(package.path) == files
    assert manifest_path.read_bytes() == manifest_bytes


def test_published_artifacts_are_aggregate_traceable_and_read_only(fitted_package, tmp_path):
    csv, manifest, package = fitted_package
    output = tmp_path / "reports with spaces" / "importance.json"
    figure = tmp_path / "reports with spaces" / "importance.svg"
    before = file_hashes(package.path)
    result = importance.run_importance(
        csv, manifest, package_dir=package.path, output_json=output, output_figure=figure
    )
    assert json.loads(output.read_text(encoding="utf-8")) == result
    assert result["package_version"] == package.version
    assert result["partition"] == package.config["partition"]
    assert result["group"] == "validation"
    assert result["figure_sha256"] == hashlib.sha256(figure.read_bytes()).hexdigest()
    assert result["manifest_sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()
    assert result["package_files_sha256"] == before
    assert set(result["source_sha256"]) >= {"importance.py", "model_package.py", "preprocess.py"}
    serialized = output.read_text(encoding="utf-8")
    assert str(tmp_path) not in serialized
    assert "SYNTH" not in serialized
    assert "probability" not in serialized
    assert "predictions" not in serialized
    assert b"\r" not in output.read_bytes() + figure.read_bytes()
    svg = figure.read_text(encoding="utf-8")
    assert all(line.rstrip() == line for line in svg.splitlines())
    for column in FEATURES:
        assert column in svg
    assert "validacion" in svg.lower()
    assert "AUC" in svg and "causalidad" in svg
    assert file_hashes(package.path) == before


@pytest.mark.parametrize("existing", ["json", "svg", "same"])
def test_outputs_are_never_overwritten_before_loading(tmp_path, monkeypatch, existing):
    output, figure = tmp_path / "result.json", tmp_path / "figure.svg"
    if existing == "same":
        figure = output
    else:
        (output if existing == "json" else figure).write_bytes(b"KEEP")
    monkeypatch.setattr(importance, "load_package", lambda *a: pytest.fail("No debe cargar"))
    with pytest.raises((ValueError, FileExistsError)):
        importance.run_importance(
            tmp_path / "missing.csv",
            tmp_path / "manifest.json",
            package_dir=tmp_path / "package",
            output_json=output,
            output_figure=figure,
        )
    if existing != "same":
        assert (output if existing == "json" else figure).read_bytes() == b"KEEP"


def test_invalid_probability_produces_no_artifacts(fitted_package, monkeypatch, tmp_path):
    csv, path, package = fitted_package
    output, figure = tmp_path / "result.json", tmp_path / "figure.svg"
    monkeypatch.setattr(importance, "predict", lambda p, x: probabilities([np.nan] * len(x)))
    with pytest.raises(ValueError):
        importance.run_importance(
            csv, path, package_dir=package.path, output_json=output, output_figure=figure
        )
    assert not output.exists() and not figure.exists()


def test_cli_reads_package_env_and_writes_only_explicit_new_outputs(
    fitted_package, tmp_path, monkeypatch, capsys
):
    csv, manifest, package = fitted_package
    output, figure = tmp_path / "aggregate.json", tmp_path / "aggregate.svg"
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(package.path))
    assert (
        importance.main(
            [
                "--csv",
                str(csv),
                "--manifest",
                str(manifest),
                "--output-json",
                str(output),
                "--output-figure",
                str(figure),
            ]
        )
        == 0
    )
    printed = capsys.readouterr()
    assert "AUC" in printed.out
    assert str(tmp_path) not in printed.out + printed.err
    (printed.out + printed.err).encode("cp1252")
    assert json.loads(output.read_text(encoding="utf-8"))["n_samples"] == 40


def test_cli_without_package_is_usage_error(monkeypatch, capsys):
    monkeypatch.delenv("MODEL_PACKAGE_DIR", raising=False)
    with pytest.raises(SystemExit) as error:
        importance.main([])
    assert error.value.code == 2
    assert "--package" in capsys.readouterr().err


@pytest.mark.parametrize("error", [ValueError, PermissionError, FileExistsError, RuntimeError])
def test_cli_errors_never_print_paths_values_or_tracebacks(monkeypatch, capsys, error):
    def broken(*args, **kwargs):
        raise error("PRIVATE_MARKER /private/patient.json")

    monkeypatch.setattr(importance, "run_importance", broken)
    assert importance.main(["--package", "invented"]) == 1
    printed = capsys.readouterr()
    assert "PRIVATE_MARKER" not in printed.out + printed.err
    assert "Traceback" not in printed.err
    (printed.out + printed.err).encode("cp1252")


@pytest.mark.parametrize("error", [ValueError, PermissionError, FileExistsError, RuntimeError])
def test_debug_diagnostics_exclude_private_exception_messages_and_context(
    monkeypatch, capsys, error
):
    def broken(*args, **kwargs):
        try:
            raise KeyError("PRIVATE_CONTEXT /private/patient.json")
        except KeyError as cause:
            raise error("PRIVATE_MARKER /private/model.pkl") from cause

    monkeypatch.setattr(importance, "run_importance", broken)
    assert importance.main(["--package", "invented", "--debug"]) == 1
    output = capsys.readouterr()
    assert "Diagnostico" in output.err
    assert "src.importance.main:" in output.err
    assert "KeyError" in output.err and error.__name__ in output.err
    assert "PRIVATE" not in output.out + output.err
    assert "/private/" not in output.err
    assert "raise error" not in output.err
    (output.out + output.err).encode("cp1252")


def test_debug_does_not_change_success_or_outputs(fitted_package, tmp_path, capsys):
    csv, manifest, package = fitted_package
    output, figure = tmp_path / "debug.json", tmp_path / "debug.svg"
    assert (
        importance.main(
            [
                "--csv",
                str(csv),
                "--manifest",
                str(manifest),
                "--package",
                str(package.path),
                "--output-json",
                str(output),
                "--output-figure",
                str(figure),
                "--debug",
            ]
        )
        == 0
    )
    assert "Diagnostico" not in capsys.readouterr().err
    assert json.loads(output.read_text(encoding="utf-8"))["n_samples"] == 40


def test_debug_real_module_identifies_missing_package_without_printing_its_path(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.importance",
            "--package",
            str(tmp_path / "PRIVATE_MARKER"),
            "--output-json",
            str(tmp_path / "new.json"),
            "--output-figure",
            str(tmp_path / "new.svg"),
            "--debug",
        ],
        cwd=importance.ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "FileNotFoundError" in result.stderr
    assert "src.importance._package_hashes:" in result.stderr
    assert "PRIVATE_MARKER" not in result.stderr
    assert str(tmp_path) not in result.stderr
    assert not (tmp_path / "new.json").exists()


@pytest.mark.parametrize("mode", ["none", "known", "unknown", "mixed", "lookalike"])
def test_load_warnings_are_classified_without_disclosing_messages(
    fitted_package,
    tmp_path,
    monkeypatch,
    capsys,
    mode,
):
    csv, manifest, package = fitted_package
    written, current = "a" * 40, "b" * 40
    config = {**package.config, "commit": written}
    wrapped = SimpleNamespace(
        config=config,
        version=package.version,
        threshold=package.threshold,
    )
    known = (
        f"Paquete escrito con el commit {written[:7]}; código actual "
        f"{current[:7]}. Se carga igualmente."
    )

    def load(path):
        if mode in {"known", "mixed"}:
            warnings.warn(known, UserWarning, stacklevel=2)
        if mode in {"unknown", "mixed"}:
            warnings.warn("PRIVATE_MARKER /private/model.pkl", RuntimeWarning, stacklevel=2)
        if mode == "lookalike":
            warnings.warn(known, RuntimeWarning, stacklevel=2)
        return wrapped

    monkeypatch.setattr(importance, "load_package", load)
    monkeypatch.setattr(importance, "current_commit", lambda: current)
    # El núcleo ya se prueba con el paquete real; aquí se aísla presentación/procedencia.
    monkeypatch.setattr(
        importance,
        "permutation_importance",
        lambda *a: {
            "baseline_auc": 0.5,
            "n_samples": 40,
            "features": [{"feature": name, "mean": 0.0, "std": 0.0} for name in FEATURES],
        },
    )
    output, figure = tmp_path / "warnings.json", tmp_path / "warnings.svg"
    assert (
        importance.main(
            [
                "--csv",
                str(csv),
                "--manifest",
                str(manifest),
                "--package",
                str(package.path),
                "--output-json",
                str(output),
                "--output-figure",
                str(figure),
            ]
        )
        == 0
    )
    printed = capsys.readouterr()
    result = json.loads(output.read_text(encoding="utf-8"))
    expected = {
        "commit_mismatch": int(mode in {"known", "mixed"}),
        "other": int(mode in {"unknown", "mixed", "lookalike"}),
    }
    assert result["load_warnings"] == expected
    assert result["load_warning_count"] == sum(expected.values())
    assert ("Aviso de procedencia" in printed.err) == bool(expected["commit_mismatch"])
    assert ("Otros avisos de carga" in printed.err) == bool(expected["other"])
    assert "PRIVATE_MARKER" not in output.read_text(encoding="utf-8") + printed.err
    assert "/private/" not in printed.err
    printed.err.encode("cp1252")


def test_cli_help_in_subprocess_does_not_read_data_or_import_tensorflow():
    code = (
        "import sys; from src.importance import main; "
        "assert 'tensorflow' not in sys.modules; main(['--help'])"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=importance.ROOT,
        check=False,
    )
    assert result.returncode == 0
    assert "--output-json" in result.stdout


@pytest.mark.skipif(
    os.name == "nt" or getattr(os, "geteuid", lambda: 0)() == 0,
    reason="Permisos POSIX requieren usuario sin privilegios",
)
def test_writer_reaches_actual_posix_permission_failure(tmp_path):
    folder = tmp_path / "read-only"
    folder.mkdir()
    folder.chmod(0o500)
    output = folder / "own-new.json"
    try:
        assert not os.access(folder, os.W_OK)
        with pytest.raises(PermissionError):
            importance._write_new(output, b"{}\n")
        assert not output.exists()
    finally:
        folder.chmod(0o700)


def test_task_runs_synthetic_analysis_with_paths_containing_spaces(fitted_package, tmp_path):
    csv, manifest, package = fitted_package
    output = tmp_path / "aggregate with spaces.json"
    figure = tmp_path / "figure with spaces.svg"
    result = subprocess.run(
        [
            "task",
            "model:importance",
            f"CSV={csv}",
            f"MANIFEST={manifest}",
            f"MODEL_PACKAGE_DIR={package.path}",
            f"OUTPUT_JSON={output}",
            f"OUTPUT_FIGURE={figure}",
        ],
        cwd=importance.ROOT,
        env={**os.environ, "UV_PROJECT_ENVIRONMENT": sys.prefix, "UV_NO_SYNC": "1"},
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")
    assert json.loads(output.read_text(encoding="utf-8"))["n_samples"] == 40
    assert figure.is_file()


def test_resources_changed_during_analysis_are_rejected(fitted_package, tmp_path, monkeypatch):
    csv, path, package = fitted_package
    copied = tmp_path / "own.csv"
    copied.write_bytes(csv.read_bytes())
    output, figure = tmp_path / "result.json", tmp_path / "figure.svg"
    original = importance.permutation_importance

    def altered(*args, **kwargs):
        result = original(*args, **kwargs)
        copied.write_bytes(copied.read_bytes() + b"\n")
        return result

    monkeypatch.setattr(importance, "permutation_importance", altered)
    with pytest.raises(ValueError, match="cambiaron durante"):
        importance.run_importance(
            copied, path, package_dir=package.path, output_json=output, output_figure=figure
        )
    assert not output.exists() and not figure.exists()
