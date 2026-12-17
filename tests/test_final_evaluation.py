"""Evaluacion final: exclusivamente fixtures sinteticos y almacenes temporales."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from src import final_evaluation as final
from src.baseline import build_baseline, fit_baseline, load_groups
from src.model_package import write_package
from src.split import create_split, load_split
from tests.test_baseline import synthetic_patients, write_csv


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def commit(root, message):
    git(root, "add", "README.md", "selection.json")
    git(
        root,
        "-c",
        "user.name=Synthetic fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "core.hooksPath=/dev/null",
        "commit",
        "-m",
        message,
    )
    return git(root, "rev-parse", "HEAD")


@pytest.fixture(scope="module")
def selected(tmp_path_factory):
    root = tmp_path_factory.mktemp("final synthetic with spaces")
    csv = write_csv(synthetic_patients(), root / "synthetic.csv")
    manifest_path = root / "manifest.json"
    create_split(csv, manifest_path)
    manifest = load_split(csv, manifest_path)
    groups = load_groups(csv, manifest_path)
    fitted = fit_baseline(build_baseline(), *groups["train"])
    package = write_package(
        name="synthetic",
        kind="sklearn",
        model=fitted.named_steps["clasificador"],
        preprocessor=fitted.named_steps["preprocesado"],
        threshold=0.4,
        threshold_provenance={"group": "validation", "rule": "synthetic rule"},
        metrics={"recall": 0.8, "precision": 0.2, "f1": 0.3, "roc_auc": 0.8, "threshold": 0.4},
        metrics_group="validation",
        manifest=manifest,
        seed=42,
        models_dir=root / "models",
    )
    git(root, "init", "--quiet")
    git(root, "config", "core.autocrlf", "false")
    (root / "README.md").write_text("Synthetic selection rule, not a team decision.\n")
    (root / "selection.json").write_text("{}\n")
    decision = commit(root, "fixture decision")
    selection = {
        "schema_version": 1,
        "decision_commit": decision,
        "source_run_id": "a" * 32,
        "package_version": package.name,
        "package_files_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in package.iterdir()
        },
        "alarm_metrics": ["recall", "precision", "f1", "roc_auc"],
        "alarm_limit": 0.05,
        "gap_definition": "train_minus_test",
        "alarm_comparison": "absolute_strictly_greater",
    }
    (root / "selection.json").write_text(json.dumps(selection))
    commit(root, "fixture selection")
    return {
        "root": root,
        "csv": csv,
        "manifest": manifest_path,
        "package": package,
        "selection": root / "selection.json",
        "data": selection,
    }


def test_preflight_has_no_data_or_tracking_effects(selected, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("preflight must not use CSV, inference or MLflow")

    monkeypatch.setattr(final, "load_split", forbidden)
    monkeypatch.setattr(final, "predict", forbidden)
    result = final.preflight(selected["selection"], selected["package"])
    assert result["package_version"] == selected["data"]["package_version"]
    assert result["threshold"] == 0.4
    assert result["authorization"] == "pending_human_review"


def test_uncommitted_selection_is_rejected(selected, tmp_path):
    import shutil

    root = tmp_path / "copy"
    shutil.copytree(selected["root"], root)
    selection = root / "selection.json"
    selection.write_text(selection.read_text() + "\n")
    with pytest.raises(ValueError, match="Git"):
        final.preflight(selection, selected["package"])


@pytest.mark.parametrize("error_type", [OSError, subprocess.CalledProcessError])
def test_binary_git_show_failure_is_sanitized(selected, monkeypatch, capfd, error_type):
    original = subprocess.check_output
    binary_calls = []

    def fail_binary_show(command, **kwargs):
        if "show" in command and not kwargs.get("text"):
            binary_calls.append(kwargs)
            if error_type is OSError:
                raise OSError("private Git details")
            raise subprocess.CalledProcessError(128, command, stderr=b"private Git details")
        return original(command, **kwargs)

    def forbidden(*args, **kwargs):
        pytest.fail("Git failure must stop before model loading, CSV or inference")

    monkeypatch.setattr(final.subprocess, "check_output", fail_binary_show)
    for name in ("load_package", "load_split", "predict"):
        monkeypatch.setattr(final, name, forbidden)
    with pytest.raises(ValueError, match="Git: no se acredita") as caught:
        final.preflight(selected["selection"], selected["package"])
    assert len(binary_calls) == 1
    assert binary_calls[0]["stderr"] == subprocess.DEVNULL
    assert caught.value.__cause__ is None
    assert caught.value.__suppress_context__
    output = capfd.readouterr()
    assert "private Git details" not in output.out + output.err + str(caught.value)


def test_binary_git_show_keeps_exact_byte_comparison(selected, monkeypatch):
    original = subprocess.check_output
    reached = []

    def extra_newline(command, **kwargs):
        raw = original(command, **kwargs)
        if "show" in command and not kwargs.get("text"):
            reached.append(True)
            return raw + b"\n"
        return raw

    monkeypatch.setattr(final.subprocess, "check_output", extra_newline)
    monkeypatch.setattr(final, "load_package", lambda *a: pytest.fail("must reject before load"))
    with pytest.raises(ValueError, match="cambios sin registrar"):
        final.preflight(selected["selection"], selected["package"])
    assert reached == [True]


@pytest.mark.parametrize(
    "field,value", [("decision_commit", "0" * 40), ("source_run_id", ""), ("alarm_limit", 0.1)]
)
def test_invalid_selection_rejected(selected, tmp_path, field, value):
    import shutil

    root = tmp_path / "copy"
    shutil.copytree(selected["root"], root)
    data = {**selected["data"], field: value}
    (root / "selection.json").write_text(json.dumps(data))
    commit(root, "invalid synthetic selection")
    with pytest.raises(ValueError):
        final.preflight(root / "selection.json", selected["package"])


def test_missing_field_rejected(selected, tmp_path):
    import shutil

    root = tmp_path / "copy"
    shutil.copytree(selected["root"], root)
    data = dict(selected["data"])
    del data["package_files_sha256"]
    (root / "selection.json").write_text(json.dumps(data))
    commit(root, "missing synthetic field")
    with pytest.raises(ValueError, match="ficha"):
        final.preflight(root / "selection.json", selected["package"])


def test_hash_checked_before_deserialization(selected, tmp_path, monkeypatch):
    import shutil

    package = tmp_path / selected["package"].name
    shutil.copytree(selected["package"], package)
    with (package / "model.pkl").open("ab") as file:
        file.write(b"changed")
    monkeypatch.setattr(final, "load_package", lambda *a: pytest.fail("untrusted bytes loaded"))
    with pytest.raises(ValueError, match="huellas"):
        final.preflight(selected["selection"], package)


def renew_selection(root, package):
    data = json.loads((root / "selection.json").read_text())
    data["package_version"] = package.name
    data["package_files_sha256"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in package.iterdir()
    }
    (root / "selection.json").write_text(json.dumps(data))
    commit(root, "updated synthetic package")


@pytest.fixture(scope="module")
def keras_selected(selected, tmp_path_factory):
    from src.network import NetworkConfig, fit_network

    root = tmp_path_factory.mktemp("keras synthetic") / "fixture"
    shutil.copytree(selected["root"], root)
    csv, manifest = root / "synthetic.csv", root / "manifest.json"
    groups = load_groups(csv, manifest)
    model = fit_network(
        *groups["train"],
        *groups["validation"],
        config=NetworkConfig(hidden_units=(4,), epochs=3, patience=2),
    )
    package = write_package(
        name="keras-synthetic",
        kind="keras",
        model=model.model,
        preprocessor=model.preprocessor,
        threshold=0.4,
        threshold_provenance={"group": "validation", "rule": "synthetic"},
        metrics={"recall": 0.8, "precision": 0.2, "f1": 0.3, "roc_auc": 0.8, "threshold": 0.4},
        metrics_group="validation",
        manifest=load_split(csv, manifest),
        seed=42,
        models_dir=root / "models",
    )
    renew_selection(root, package)
    return {
        "root": root,
        "csv": csv,
        "manifest": manifest,
        "package": package,
        "selection": root / "selection.json",
    }


@pytest.mark.parametrize("fixture_name", ["selected", "keras_selected"])
def test_preflight_loads_once_without_predict_or_fit(request, fixture_name, monkeypatch):
    from src.preprocess import PatientPreprocessor

    case = request.getfixturevalue(fixture_name)
    before = set(case["root"].rglob("*"))
    original = final.load_package
    calls = []

    def load(path):
        calls.append(path)
        return original(path)

    def forbidden(*args, **kwargs):
        pytest.fail("preflight must not fit or predict")

    monkeypatch.setattr(final, "load_package", load)
    monkeypatch.setattr(final, "predict", forbidden)
    monkeypatch.setattr(PatientPreprocessor, "fit", forbidden)
    assert final.preflight(case["selection"], case["package"])["threshold"] == 0.4
    assert len(calls) == 1
    assert set(case["root"].rglob("*")) == before


def test_incompatible_environment_rejected(selected, tmp_path):
    root = tmp_path / "fixture"
    shutil.copytree(selected["root"], root)
    package = root / "models" / selected["package"].name
    config = json.loads((package / "config.json").read_text())
    config["libraries"]["numpy"] = "0.0.0"
    (package / "config.json").write_text(json.dumps(config))
    renew_selection(root, package)
    with pytest.raises(ValueError, match="Versiones"):
        final.preflight(root / "selection.json", package)


def test_final_groups_match_original_indices(selected):
    package = final.load_package(selected["package"])
    groups, manifest = final._load_final_groups(selected["csv"], selected["manifest"], package)
    import pandas as pd

    raw = pd.read_csv(selected["csv"])
    assert set(groups) == {"train", "test"}
    for name in groups:
        X, y = groups[name]
        positions = sorted(manifest["indices"][name])
        assert X["age"].astype(float).tolist() == raw.iloc[positions]["age"].tolist()
        assert y.tolist() == raw.iloc[positions]["stroke"].tolist()
        assert "id" not in X and "stroke" not in X


def test_changed_csv_rejected(selected, tmp_path):
    csv = tmp_path / "changed.csv"
    csv.write_bytes(selected["csv"].read_bytes() + b"\n")
    with pytest.raises(ValueError, match="hash"):
        final._load_final_groups(csv, selected["manifest"], final.load_package(selected["package"]))


def test_changed_partition_rejected(selected, tmp_path):
    manifest = json.loads(selected["manifest"].read_text())
    import pandas as pd

    labels = pd.read_csv(selected["csv"])["stroke"]
    train, validation = manifest["indices"]["train"], manifest["indices"]["validation"]
    i, j = next(i for i in train if labels[i] == 0), next(i for i in validation if labels[i] == 0)
    train[train.index(i)], validation[validation.index(j)] = j, i
    changed = tmp_path / "changed.json"
    changed.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="particion"):
        final._load_final_groups(selected["csv"], changed, final.load_package(selected["package"]))


def test_csv_changed_between_validation_and_selection(selected, monkeypatch):
    package = final.load_package(selected["package"])
    read = Path.read_bytes
    reads = []

    def changing(path):
        raw = read(path)
        if path == selected["csv"]:
            reads.append(path)
            return raw if len(reads) == 1 else raw + b"\n"
        return raw

    monkeypatch.setattr(Path, "read_bytes", changing)
    with pytest.raises(ValueError, match="lectura"):
        final._load_final_groups(selected["csv"], selected["manifest"], package)
    assert len(reads) == 2


def test_validation_predictors_are_not_interpreted(selected, tmp_path):
    from dataclasses import replace

    import pandas as pd

    from src.model_package import partition_identity

    frame = pd.read_csv(selected["csv"])
    manifest = json.loads(selected["manifest"].read_text())
    frame["age"] = frame["age"].astype(object)
    frame.loc[manifest["indices"]["validation"], "age"] = "RESERVED_SENTINEL"
    csv = write_csv(frame, tmp_path / "synthetic.csv")
    path = tmp_path / "manifest.json"
    create_split(csv, path)
    manifest = load_split(csv, path)
    package = final.load_package(selected["package"])
    package = replace(package, config={**package.config, "partition": partition_identity(manifest)})
    groups, _ = final._load_final_groups(csv, path, package)
    assert all("RESERVED_SENTINEL" not in X.to_string() for X, _ in groups.values())


@pytest.mark.parametrize("fixture_name", ["selected", "keras_selected"])
def test_score_groups_reuses_package_and_common_metrics(request, fixture_name, monkeypatch):
    import pickle

    import numpy as np

    from src.baseline import compute_metrics
    from src.preprocess import PatientPreprocessor

    case = request.getfixturevalue(fixture_name)
    package = final.load_package(case["package"])
    groups, _ = final._load_final_groups(case["csv"], case["manifest"], package)
    expected = {}
    for group, (X, y) in groups.items():
        response = final.predict(package, X)
        probabilities = np.array([row["probability"] for row in response["predictions"]])
        expected[group] = compute_metrics(y, probabilities, package.threshold)
    before = pickle.dumps(package.preprocessor)

    def forbidden(*args, **kwargs):
        pytest.fail("evaluation must never fit, tune or write a package")

    for target in (
        "src.baseline.fit_baseline",
        "src.train.train",
        "src.network.fit_network",
        "src.threshold.choose_threshold",
        "src.model_package.write_package",
    ):
        monkeypatch.setattr(target, forbidden)
    monkeypatch.setattr(PatientPreprocessor, "fit", forbidden)
    original = final.predict
    calls = []

    def predict(package_, X):
        calls.append(len(X))
        return original(package_, X)

    monkeypatch.setattr(final, "predict", predict)
    result = final._score_groups(package, groups)
    assert calls == [len(groups["train"][0]), len(groups["test"][0])]
    for group in groups:
        assert result[group]["metrics"] == expected[group]
        assert result[group]["n_samples"] == len(groups[group][0])
    assert pickle.dumps(package.preprocessor) == before


@pytest.mark.parametrize("damage", ["count", "order", "class"])
def test_bad_prediction_response_is_rejected(selected, monkeypatch, damage):
    package = final.load_package(selected["package"])
    groups, _ = final._load_final_groups(selected["csv"], selected["manifest"], package)
    original = final.predict

    def broken(package_, X):
        result = original(package_, X)
        if damage == "count":
            result["predictions"].pop()
        elif damage == "order":
            result["predictions"] = result["predictions"][::-1]
        else:
            result["predictions"][0]["class"] = 1 - result["predictions"][0]["class"]
        return result

    monkeypatch.setattr(final, "predict", broken)
    with pytest.raises(ValueError, match="inferencia"):
        final._score_groups(package, groups)


def test_boundary_threshold_and_confusion_axes(selected, monkeypatch):
    import numpy as np
    import pandas as pd

    package = final.load_package(selected["package"])
    probabilities = [0.4, 0.1, 0.8, 0.3]
    y = np.array([0, 0, 1, 1])
    X = pd.DataFrame({"synthetic": range(4)})

    def fixed(package_, X):
        return {
            "version": package.version,
            "threshold": 0.4,
            "predictions": [
                {"row": i, "class": int(p >= 0.4), "probability": p}
                for i, p in enumerate(probabilities)
            ],
        }

    monkeypatch.setattr(final, "predict", fixed)
    result = final._score_groups(package, {"train": (X, y), "test": (X, y)})
    assert result["test"]["metrics"] == {
        "recall": 0.5,
        "precision": 0.5,
        "f1": 0.5,
        "roc_auc": 0.75,
        "threshold": 0.4,
    }
    assert result["confusion_matrix"] == {
        "actual_labels": [0, 1],
        "predicted_labels": [0, 1],
        "counts": [[1, 1], [1, 1]],
    }


@pytest.mark.parametrize(
    "test_value,alarm",
    [(0.85, False), (0.8499999999999999, True), (0.8500000000000001, False), (0.96, True)],
)
def test_alarm_decimal_boundary_and_direction(test_value, alarm):
    train = {m: 0.9 for m in final.SCORES} | {"threshold": 0.4}
    test = {m: test_value for m in final.SCORES} | {"threshold": 0.4}
    gaps, alarms = final._compare_scores(train, test)
    assert set(gaps) == set(final.SCORES)
    assert bool(alarms) is alarm
    if alarm:
        assert set(alarms) == set(final.SCORES)
        assert alarms["recall"]["direction"] == (
            "test_higher" if test_value > 0.9 else "test_lower"
        )
    if test_value == 0.85:
        assert gaps["recall"] == 0.05


def evaluation_args(case, tmp_path):
    return {
        "csv_path": case["csv"],
        "manifest_path": case["manifest"],
        "state_dir": tmp_path / "state",
        "tracking_uri": f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}",
        "confirm_test": True,
    }


def test_confirmation_required_before_any_read(selected, tmp_path, monkeypatch):
    monkeypatch.setattr(final, "_prepare", lambda *a: pytest.fail("must reject before loading"))
    kwargs = evaluation_args(selected, tmp_path) | {"confirm_test": False}
    with pytest.raises(ValueError, match="confirmacion"):
        final.evaluate_final(selected["selection"], **kwargs)
    assert not list(tmp_path.iterdir())


def test_second_attempt_is_blocked_even_for_another_package(selected, tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    kwargs = evaluation_args(selected, tmp_path)
    final.evaluate_final(selected["selection"], **kwargs)
    monkeypatch.setattr(final, "predict", lambda *a: pytest.fail("duplicate inference"))
    # Different source run/name with the same partition must not enable another attempt.
    root = tmp_path / "alternative"
    shutil.copytree(selected["root"], root)
    package = root / "models" / selected["package"].name
    config = json.loads((package / "config.json").read_text())
    config["version"] = "alternative-model"
    (package / "config.json").write_text(json.dumps(config))
    package = package.rename(package.parent / "alternative-model")
    renew_selection(root, package)
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(package))
    with pytest.raises(ValueError, match="reserva"):
        final.evaluate_final(root / "selection.json", **kwargs)


def evaluate_worker(case, kwargs, marker, queue):
    """Spawn-safe worker: records reaching actual synthetic test inference."""
    import os

    os.environ["MODEL_PACKAGE_DIR"] = str(case["package"])
    original = final.predict

    def spy(package, X):
        if len(X) == 80:
            with Path(marker).open("ab") as file:
                file.write(b"test inference\n")
        return original(package, X)

    final.predict = spy
    try:
        final.evaluate_final(case["selection"], **kwargs)
        queue.put("success")
    except ValueError as error:
        queue.put(str(error))


def test_two_processes_only_one_reaches_test_inference(selected, tmp_path):
    import multiprocessing

    ctx = multiprocessing.get_context("spawn")
    queue = ctx.Queue()
    kwargs = evaluation_args(selected, tmp_path)
    marker = tmp_path / "inference.txt"
    processes = [
        ctx.Process(target=evaluate_worker, args=(selected, kwargs, marker, queue))
        for _ in range(2)
    ]
    for process in processes:
        process.start()
    for process in processes:
        process.join(timeout=60)
        assert process.exitcode == 0
    outcomes = [queue.get(timeout=5) for _ in processes]
    assert outcomes.count("success") == 1, outcomes
    assert sum("reserva" in outcome for outcome in outcomes) == 1
    assert marker.read_bytes() == b"test inference\n"


def test_aggregation_failure_preserves_consumed_reservation(selected, tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    original = final.predict
    reached = []

    def fail_on_test(package, X):
        if len(X) == 80:
            reached.append(True)
            raise RuntimeError("synthetic inference failure")
        return original(package, X)

    monkeypatch.setattr(final, "predict", fail_on_test)
    kwargs = evaluation_args(selected, tmp_path)
    with pytest.raises(ValueError, match="incierto"):
        final.evaluate_final(selected["selection"], **kwargs)
    assert reached == [True]
    monkeypatch.setattr(final, "predict", lambda *a: pytest.fail("must not retry"))
    with pytest.raises(ValueError, match="reserva"):
        final.evaluate_final(selected["selection"], **kwargs)


def test_saved_result_contains_only_aggregates_and_provenance(selected, tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    originals = {
        p: p.read_bytes()
        for p in (selected["csv"], selected["manifest"], *selected["package"].iterdir())
    }
    final.evaluate_final(selected["selection"], **evaluation_args(selected, tmp_path))
    result_path = next((tmp_path / "state").glob("*/result.json"))
    raw = result_path.read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n")
    assert b"SYNTH" not in raw and str(tmp_path).encode() not in raw
    data = json.loads(raw)
    assert data["test"]["n_samples"] == 80
    assert data["train"]["n_samples"] == 240
    assert "predictions" not in data and "probabilities" not in data
    assert all(p.read_bytes() == content for p, content in originals.items())


@pytest.mark.parametrize("after", [False, True])
def test_result_write_failure_never_enables_repeat(selected, tmp_path, monkeypatch, after):
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    original = final._atomic_json

    def broken(path, data):
        if path.name == "result.json":
            if after:
                original(path, data)
            raise OSError("private filesystem details")
        original(path, data)

    monkeypatch.setattr(final, "_atomic_json", broken)
    kwargs = evaluation_args(selected, tmp_path)
    with pytest.raises(ValueError, match="incierto") as caught:
        final.evaluate_final(selected["selection"], **kwargs)
    assert "private filesystem" not in str(caught.value)
    monkeypatch.setattr(final, "predict", lambda *a: pytest.fail("must not retry"))
    with pytest.raises(ValueError, match="reserva"):
        final.evaluate_final(selected["selection"], **kwargs)


def test_corrupt_receipt_blocks_new_inference(selected, tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    kwargs = evaluation_args(selected, tmp_path)
    final.evaluate_final(selected["selection"], **kwargs)
    receipt = next((tmp_path / "state").glob("*/receipt.json"))
    receipt.write_text("corrupt")
    monkeypatch.setattr(final, "predict", lambda *a: pytest.fail("must not retry"))
    with pytest.raises(ValueError, match="reserva"):
        final.evaluate_final(selected["selection"], **kwargs)


def test_final_mlflow_run_and_validation_export_are_separate(selected, tmp_path, monkeypatch):
    import mlflow
    from mlflow.tracking import MlflowClient

    from src.experiments import collect_runs

    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    kwargs = evaluation_args(selected, tmp_path)
    final.evaluate_final(selected["selection"], **kwargs)
    client = MlflowClient(tracking_uri=kwargs["tracking_uri"])
    experiment = client.get_experiment_by_name(final.EXPERIMENT)
    assert experiment is not None
    runs = client.search_runs([experiment.experiment_id])
    assert len(runs) == 1
    run = runs[0]
    assert run.info.status == "FINISHED"
    assert run.data.tags["evaluation_group"] == "test"
    assert run.data.tags["source_run_id"] == "a" * 32
    expected_metrics = set(final.SCORES) | {"threshold"}
    expected_metrics |= {f"{prefix}_{m}" for prefix in ("train", "gap") for m in final.SCORES}
    assert set(run.data.metrics) == expected_metrics
    assert {a.path for a in client.list_artifacts(run.info.run_id)} == {"result.json"}
    assert "evaluator_commit" in run.data.params
    assert "indices_sha256" in run.data.params
    previous = mlflow.get_tracking_uri()
    try:
        mlflow.set_tracking_uri(kwargs["tracking_uri"])
        validation_id = mlflow.create_experiment(
            "ictus", artifact_location=(tmp_path / "validation-artifacts").as_uri()
        )
        with mlflow.start_run(experiment_id=validation_id, run_name="synthetic-validation"):
            mlflow.log_metrics({m: 0.1 for m in (*final.SCORES, "threshold")})
        rows = collect_runs()
        assert [row["run_name"] for row in rows] == ["synthetic-validation"]
    finally:
        mlflow.set_tracking_uri(previous)


def test_publication_retry_uses_same_run_without_inference(selected, tmp_path, monkeypatch):
    from mlflow.tracking import MlflowClient

    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    kwargs = evaluation_args(selected, tmp_path)
    original = MlflowClient.log_metric

    def broken(*args, **kwargs):
        raise RuntimeError("synthetic tracking failure")

    monkeypatch.setattr(MlflowClient, "log_metric", broken)
    with pytest.raises(ValueError, match="registro"):
        final.evaluate_final(selected["selection"], **kwargs)
    state = next((tmp_path / "state").glob("*/receipt.json")).parent
    receipt = json.loads((state / "receipt.json").read_text())
    assert receipt["run_id"]
    monkeypatch.setattr(MlflowClient, "log_metric", original)
    monkeypatch.setattr(final, "predict", lambda *a: pytest.fail("retry inference"))
    monkeypatch.setattr(final, "load_package", lambda *a: pytest.fail("retry model load"))
    monkeypatch.setattr(final, "load_split", lambda *a: pytest.fail("retry CSV read"))
    final.publish_saved_result(state, tracking_uri=kwargs["tracking_uri"])
    client = MlflowClient(tracking_uri=kwargs["tracking_uri"])
    exp = client.get_experiment_by_name(final.EXPERIMENT)
    runs = client.search_runs([exp.experiment_id])
    assert len(runs) == 1 and runs[0].info.run_id == receipt["run_id"]
    assert runs[0].info.status == "FINISHED"
    final.publish_saved_result(state, tracking_uri=kwargs["tracking_uri"])
    assert len(client.get_metric_history(receipt["run_id"], "recall")) == 1


def test_failure_between_run_creation_and_receipt_does_not_create_another(
    selected, tmp_path, monkeypatch
):
    from mlflow.tracking import MlflowClient

    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    kwargs = evaluation_args(selected, tmp_path)
    original = final._atomic_json

    def fail_saving_id(path, data):
        if path.name == "receipt.json" and data.get("run_id"):
            raise OSError("synthetic crash before saving run id")
        original(path, data)

    monkeypatch.setattr(final, "_atomic_json", fail_saving_id)
    with pytest.raises(ValueError, match="registro"):
        final.evaluate_final(selected["selection"], **kwargs)
    state = next((tmp_path / "state").glob("*/receipt.json")).parent
    monkeypatch.setattr(final, "_atomic_json", original)
    with pytest.raises(ValueError, match="incierto"):
        final.publish_saved_result(state, tracking_uri=kwargs["tracking_uri"])
    client = MlflowClient(tracking_uri=kwargs["tracking_uri"])
    exp = client.get_experiment_by_name(final.EXPERIMENT)
    assert len(client.search_runs([exp.experiment_id])) == 1


def test_conflicting_recorded_metric_is_not_overwritten(selected, tmp_path, monkeypatch):
    from mlflow.tracking import MlflowClient

    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    kwargs = evaluation_args(selected, tmp_path)
    final.evaluate_final(selected["selection"], **kwargs)
    state = next((tmp_path / "state").glob("*/receipt.json")).parent
    receipt = json.loads((state / "receipt.json").read_text())
    client = MlflowClient(tracking_uri=kwargs["tracking_uri"])
    run = client.get_run(receipt["run_id"])
    conflicting = 1 - run.data.metrics["recall"]
    client.log_metric(run.info.run_id, "recall", conflicting)
    with pytest.raises(ValueError, match="registro"):
        final.publish_saved_result(state, tracking_uri=kwargs["tracking_uri"])
    assert client.get_run(run.info.run_id).data.metrics["recall"] == conflicting


def test_altered_result_or_tracking_destination_rejected(selected, tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    kwargs = evaluation_args(selected, tmp_path)
    final.evaluate_final(selected["selection"], **kwargs)
    state = next((tmp_path / "state").glob("*/receipt.json")).parent
    with pytest.raises(ValueError, match="almacen"):
        final.publish_saved_result(state, tracking_uri="sqlite:///must-not-create.db")
    result = state / "result.json"
    result.write_bytes(result.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="evidencia"):
        final.publish_saved_result(state, tracking_uri=kwargs["tracking_uri"])


def cli_env(case, tmp_path):
    import os

    return {
        **os.environ,
        "MODEL_PACKAGE_DIR": str(case["package"]),
        "MLFLOW_TRACKING_URI": f"sqlite:///{(tmp_path / 'unused.db').as_posix()}",
        "PYTHONIOENCODING": "cp1252:strict",
        "MLFLOW_DISABLE_AGENT_HINT": "1",
    }


def test_cli_default_preflight_never_reads_missing_csv(selected, tmp_path):
    import sys

    response = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.final_evaluation",
            "--selection",
            str(selected["selection"]),
            "--csv",
            str(tmp_path / "must not exist.csv"),
        ],
        env=cli_env(selected, tmp_path),
        capture_output=True,
        check=False,
    )
    assert response.returncode == 0, response.stderr
    assert json.loads(response.stdout)["authorization"] == "pending_human_review"
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("args", [[], ["evaluate"], ["evaluate", "--confirm-test"], ["publish"]])
def test_cli_incomplete_arguments_do_not_write(selected, tmp_path, args):
    import sys

    result = subprocess.run(
        [sys.executable, "-m", "src.final_evaluation", *args],
        capture_output=True,
        env=cli_env(selected, tmp_path),
        check=False,
    )
    assert result.returncode != 0
    assert not list(tmp_path.iterdir())


def test_cli_evaluate_without_confirmation_is_blocked(selected, tmp_path):
    import sys

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.final_evaluation",
            "evaluate",
            "--selection",
            str(selected["selection"]),
            "--csv",
            str(tmp_path / "missing.csv"),
            "--state-dir",
            str(tmp_path / "state"),
            "--tracking-uri",
            f"sqlite:///{(tmp_path / 'unused.db').as_posix()}",
        ],
        env=cli_env(selected, tmp_path),
        capture_output=True,
        check=False,
    )
    assert result.returncode == 1
    assert not list(tmp_path.iterdir())


def test_task_preflight_is_same_entry_point(selected, tmp_path):
    result = subprocess.run(
        [
            "task",
            "model:evaluate-final",
            f"SELECTION={selected['selection']}",
            f"CSV={tmp_path / 'not opened.csv'}",
        ],
        env=cli_env(selected, tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["threshold"] == 0.4
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("fixture_name", ["selected", "keras_selected"])
def test_complete_cli_synthetic_evaluation_and_recovery(request, fixture_name, tmp_path):
    import sys

    case = request.getfixturevalue(fixture_name)
    kwargs = evaluation_args(case, tmp_path)
    args = [
        sys.executable,
        "-m",
        "src.final_evaluation",
        "evaluate",
        "--selection",
        str(case["selection"]),
        "--csv",
        str(case["csv"]),
        "--manifest",
        str(case["manifest"]),
        "--state-dir",
        str(kwargs["state_dir"]),
        "--tracking-uri",
        kwargs["tracking_uri"],
        "--confirm-test",
    ]
    env = cli_env(case, tmp_path)
    result = subprocess.run(args, env=env, capture_output=True, check=False)
    assert result.returncode == 0, result.stderr
    response = json.loads(result.stdout)
    assert response["status"] == "finished"
    assert response["result"]["test"]["metrics"]["threshold"] == 0.4
    assert response["result"]["test"]["n_samples"] == 80
    state = next(kwargs["state_dir"].glob("*/receipt.json")).parent
    # Recovery does not need a model or data path at all, even in a fresh process.
    env["MODEL_PACKAGE_DIR"] = str(tmp_path / "absent-model")
    recovery = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.final_evaluation",
            "publish",
            "--state",
            str(state),
            "--tracking-uri",
            kwargs["tracking_uri"],
        ],
        env=env,
        capture_output=True,
        check=False,
    )
    assert recovery.returncode == 0, recovery.stderr
    assert json.loads(recovery.stdout)["run_id"] == response["run_id"]


def test_finished_receipt_without_run_id_cannot_create_duplicate(selected, tmp_path, monkeypatch):
    from mlflow.tracking import MlflowClient

    monkeypatch.setenv("MODEL_PACKAGE_DIR", str(selected["package"]))
    kwargs = evaluation_args(selected, tmp_path)
    final.evaluate_final(selected["selection"], **kwargs)
    state = next(kwargs["state_dir"].glob("*/receipt.json")).parent
    receipt = json.loads((state / "receipt.json").read_text())
    receipt["run_id"] = None
    (state / "receipt.json").write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="incierto"):
        final.publish_saved_result(state, tracking_uri=kwargs["tracking_uri"])
    client = MlflowClient(tracking_uri=kwargs["tracking_uri"])
    exp = client.get_experiment_by_name(final.EXPERIMENT)
    assert len(client.search_runs([exp.experiment_id])) == 1


def test_final_selection_matches_published_package_and_decision():
    import re

    selection = json.loads(
        (final.ROOT / "reports/final_selection.json").read_text(encoding="utf-8")
    )
    package = final.ROOT / "models" / selection["package_version"]
    config = json.loads((package / "config.json").read_text(encoding="utf-8"))
    assert selection["package_version"] == config["version"]
    assert selection["package_files_sha256"] == final._package_hashes(package)
    assert re.fullmatch(r"[0-9a-f]{32}", selection["source_run_id"])
    assert selection["package_version"].endswith(selection["source_run_id"][:8])
    source = (final.ROOT / "docs/experimentos.md").read_text(encoding="utf-8")
    assert selection["source_run_id"] in source
    assert selection["alarm_metrics"] == list(final.SCORES)
    assert selection["alarm_limit"] == final.ALARM_LIMIT
    git(final.ROOT, "merge-base", "--is-ancestor", selection["decision_commit"], "HEAD")
    readme = git(final.ROOT, "show", f"{selection['decision_commit']}:README.md")
    assert "red-optuna" in readme
