"""Evaluacion final de un paquete elegido: preparacion sin CSV por omision.

No selecciona modelos ni umbrales. El acceso al test requiere autorizacion humana
separada; las pruebas automaticas usan exclusivamente pacientes sinteticos.
"""

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

from src.baseline import compute_metrics
from src.model_package import (
    CONFIG,
    MODEL_FILES,
    PREPROCESSOR,
    load_package,
    partition_identity,
    predict,
)
from src.preprocess import BINARY, CONTINUOUS, FEATURES
from src.split import DEFAULT_CSV, DEFAULT_MANIFEST, load_split

SCORES = ("recall", "precision", "f1", "roc_auc")
ALARM_LIMIT = 0.05
EXPERIMENT = "ictus-final-test"
ROOT = Path(__file__).resolve().parents[1]
GIT_ERROR = "Git: no se acredita la decision o la ficha registrada."


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError("No se puede leer el documento JSON requerido.") from None
    if not isinstance(value, dict):
        raise ValueError("El documento JSON debe ser un objeto.")
    return value


def _git(root: Path, *args: str) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), *args],
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        raise ValueError(GIT_ERROR) from None


def _selection(path: Path) -> tuple[dict, str]:
    data = _json(path)
    required = {
        "schema_version",
        "decision_commit",
        "source_run_id",
        "package_version",
        "package_files_sha256",
        "alarm_metrics",
        "alarm_limit",
        "gap_definition",
        "alarm_comparison",
    }
    if (
        set(data) != required
        or type(data["schema_version"]) is not int
        or data["schema_version"] != 1
    ):
        raise ValueError("ficha: campos o version incompatibles.")
    if (
        data["alarm_metrics"] != list(SCORES)
        or data["alarm_limit"] != ALARM_LIMIT
        or data["gap_definition"] != "train_minus_test"
        or data["alarm_comparison"] != "absolute_strictly_greater"
    ):
        raise ValueError("ficha: politica de alarma incompatible.")
    for key, pattern in (
        ("decision_commit", r"[0-9a-f]{40}"),
        ("source_run_id", r"[0-9a-f]{32}"),
        ("package_version", r"[A-Za-z0-9._-]+"),
    ):
        if not isinstance(data[key], str) or re.fullmatch(pattern, data[key]) is None:
            raise ValueError("ficha: identidad incompleta.")
    hashes = data["package_files_sha256"]
    if not isinstance(hashes, dict) or not all(
        isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) for v in hashes.values()
    ):
        raise ValueError("ficha: huellas invalidas.")
    root = Path(_git(path.parent, "rev-parse", "--show-toplevel"))
    relative = path.resolve().relative_to(root.resolve()).as_posix()
    committed = _git(root, "show", f"HEAD:{relative}")
    if committed != path.read_text(encoding="utf-8").strip():
        raise ValueError("Git: la ficha contiene cambios sin registrar.")
    # Compare exact bytes as well: whitespace is part of the selected evidence.
    try:
        raw = subprocess.check_output(
            ["git", "-C", str(root), "show", f"HEAD:{relative}"], stderr=subprocess.DEVNULL
        )
    except (OSError, subprocess.CalledProcessError):
        raise ValueError(GIT_ERROR) from None
    if raw != path.read_bytes():
        raise ValueError("Git: la ficha contiene cambios sin registrar.")
    commit = _git(root, "log", "-1", "--format=%H", "--", relative)
    _git(root, "merge-base", "--is-ancestor", data["decision_commit"], commit)
    _git(root, "cat-file", "-e", f"{data['decision_commit']}:README.md")
    if commit == data["decision_commit"]:
        raise ValueError("Git: la decision debe preceder a la ficha.")
    return data, commit


def _package_hashes(path: Path) -> dict:
    kind = _json(path / CONFIG).get("model_kind")
    if kind not in MODEL_FILES:
        raise ValueError("Paquete: tipo incompatible.")
    try:
        return {
            name: _sha((path / name).read_bytes())
            for name in (CONFIG, PREPROCESSOR, MODEL_FILES[kind])
        }
    except OSError:
        raise ValueError("Paquete: faltan piezas originales.") from None


def _prepare(selection_path: Path, package_path: Path):
    selection_path, package_path = Path(selection_path), Path(package_path)
    selection, commit = _selection(selection_path)
    hashes = _package_hashes(package_path)
    if hashes != selection["package_files_sha256"]:
        raise ValueError("Paquete: huellas distintas de la seleccion.")
    package = load_package(package_path)
    if package.version != selection["package_version"]:
        raise ValueError("Paquete: version distinta de la seleccion.")
    if _package_hashes(package_path) != hashes:
        raise ValueError("Paquete: cambio durante la carga.")
    evidence = {
        "selection_commit": commit,
        "selection_sha256": _sha(selection_path.read_bytes()),
        "decision_commit": selection["decision_commit"],
        "source_run_id": selection["source_run_id"],
        "package_version": package.version,
        "package_files_sha256": hashes,
    }
    return package, evidence


def preflight(selection_path: Path, package_path: Path) -> dict:
    """Comprueba la ficha y el paquete propio sin CSV, inferencia ni escrituras."""
    package, evidence = _prepare(selection_path, package_path)
    return {**evidence, "threshold": package.threshold, "authorization": "pending_human_review"}


def _load_final_groups(csv_path: Path, manifest_path: Path, package):
    manifest = load_split(csv_path, manifest_path)
    if partition_identity(manifest) != package.config["partition"]:
        raise ValueError("La particion no corresponde al paquete elegido.")
    raw = Path(csv_path).read_bytes()
    if _sha(raw) != manifest["dataset"]["sha256"]:
        raise ValueError("El CSV cambio durante la lectura; detener la evaluacion.")
    frame = pd.read_csv(io.BytesIO(raw), dtype=str)
    groups = {}
    for name in ("train", "test"):
        selected = frame.iloc[sorted(manifest["indices"][name])]
        X = selected.loc[:, list(FEATURES)].reset_index(drop=True)
        try:
            for column in (*CONTINUOUS, *BINARY):
                X[column] = pd.to_numeric(X[column], errors="raise")
        except ValueError:
            raise ValueError("Predictores numericos invalidos; no se muestran valores.") from None
        groups[name] = (X, selected["stroke"].to_numpy(dtype=int))
    return groups, manifest


def _score_groups(package, groups: dict) -> dict:
    result = {}
    for name in ("train", "test"):
        X, y = groups[name]
        response = predict(package, X)
        rows = response["predictions"]
        if (
            len(rows) != len(y)
            or [row["row"] for row in rows] != list(range(len(y)))
            or response["version"] != package.version
            or response["threshold"] != package.threshold
        ):
            raise ValueError("Respuesta de inferencia incompatible con las filas del grupo.")
        probabilities = np.asarray([row["probability"] for row in rows], dtype=float)
        metrics = compute_metrics(y, probabilities, package.threshold)
        classes = (probabilities >= package.threshold).astype(int)
        if [row["class"] for row in rows] != classes.tolist():
            raise ValueError("Clases de inferencia incompatibles con el umbral del paquete.")
        result[name] = {"metrics": metrics, "n_samples": len(y), "n_positives": int(y.sum())}
        if name == "test":
            result["confusion_matrix"] = {
                "actual_labels": [0, 1],
                "predicted_labels": [0, 1],
                "counts": confusion_matrix(y, classes, labels=[0, 1]).tolist(),
            }
    return result


def _compare_scores(train: dict, test: dict) -> tuple[dict, dict]:
    gaps, alarms = {}, {}
    for name in SCORES:
        gap = Decimal(str(train[name])) - Decimal(str(test[name]))
        gaps[name] = float(gap)
        if abs(gap) > Decimal(str(ALARM_LIMIT)):
            alarms[name] = {
                "gap": float(gap),
                "absolute_gap": float(abs(gap)),
                "direction": "test_lower" if gap > 0 else "test_higher",
            }
    return gaps, alarms


def _atomic_json(path: Path, data: dict) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            delete=False,
        ) as file:
            temporary = Path(file.name)
            json.dump(data, file, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _reserve(state_dir: Path, identity: dict, tracking_uri: str) -> Path:
    key = _sha(f"{identity['dataset_sha256']}:{identity['indices_sha256']}".encode("ascii"))
    state_dir = Path(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    state = state_dir / key
    try:
        state.mkdir()  # Exclusive across processes on the designated local filesystem.
    except FileExistsError:
        raise ValueError("La reserva ya tiene un intento; revisar evidencia, no repetir.") from None
    _atomic_json(
        state / "receipt.json",
        {
            "schema_version": 1,
            "status": "reserved",
            "run_id": None,
            "tracking_uri_sha256": _sha(tracking_uri.encode("utf-8")),
        },
    )
    return state


def evaluate_final(
    selection_path: Path,
    *,
    csv_path: Path,
    manifest_path: Path,
    state_dir: Path,
    tracking_uri: str,
    confirm_test: bool = False,
) -> dict:
    """Consume una reserva; usar solo tras la decision y autorizacion humanas.

    Los tests llaman esta misma funcion con CSV/modelos y MLflow sinteticos aislados.
    Cambiar de registro no restaura la independencia de un test ya consultado.
    """
    if confirm_test is not True:
        raise ValueError("Se requiere confirmacion explicita antes de acceder al test.")
    if not tracking_uri or not os.environ.get("MODEL_PACKAGE_DIR"):
        raise ValueError("Se requieren almacen explicito y MODEL_PACKAGE_DIR.")
    package_path = Path(os.environ["MODEL_PACKAGE_DIR"])
    package, evidence = _prepare(selection_path, package_path)
    groups, manifest = _load_final_groups(csv_path, manifest_path, package)
    identity = partition_identity(manifest)
    state = _reserve(state_dir, identity, tracking_uri)
    try:
        scores = _score_groups(package, groups)
        if _package_hashes(package_path) != evidence["package_files_sha256"]:
            raise ValueError("El paquete cambio durante la evaluacion.")
        gap, alarms = _compare_scores(scores["train"]["metrics"], scores["test"]["metrics"])
        result = {
            "schema_version": 1,
            **evidence,
            **scores,
            "partition": identity,
            "model_kind": package.config["model_kind"],
            "libraries": package.config["libraries"],
            "evaluator_commit": _git(ROOT, "rev-parse", "HEAD"),
            "evaluator_sources_sha256": {
                name: _sha((ROOT / "src" / name).read_bytes())
                for name in (
                    "final_evaluation.py",
                    "model_package.py",
                    "baseline.py",
                    "preprocess.py",
                    "split.py",
                )
            },
            "gap": gap,
            "alarms": alarms,
            "alarm_limit": ALARM_LIMIT,
        }
        _atomic_json(state / "result.json", result)
        receipt = _json(state / "receipt.json")
        receipt.update(
            status="aggregated", result_sha256=_sha((state / "result.json").read_bytes())
        )
        _atomic_json(state / "receipt.json", receipt)
    except Exception:
        # Do not log library exceptions containing patient values or local paths.
        raise ValueError("Intento incierto: conservar la reserva y revisar sin repetir.") from None
    return publish_saved_result(state, tracking_uri=tracking_uri)


@contextmanager
def _publication_lock(state: Path):
    lock = state / ".publishing"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("El registro esta ocupado o incierto; requiere revision humana.") from None
    try:
        yield
    finally:
        lock.rmdir()


def _metrics_to_log(result: dict) -> dict:
    metrics = dict(result["test"]["metrics"])
    for name in SCORES:
        metrics[f"train_{name}"] = result["train"]["metrics"][name]
        metrics[f"gap_{name}"] = result["gap"][name]
    return metrics


def _record_result(client, run_id: str, state: Path, result: dict, receipt: dict) -> None:
    run = client.get_run(run_id)
    if (
        run.data.tags.get("evaluation_id") != state.name
        or run.data.tags.get("result_sha256") != receipt["result_sha256"]
    ):
        raise ValueError("El registro no corresponde a esta evidencia.")
    parameters = {
        "decision_commit": result["decision_commit"],
        "selection_commit": result["selection_commit"],
        "selection_sha256": result["selection_sha256"],
        "evaluator_commit": result["evaluator_commit"],
        "dataset_sha256": result["partition"]["dataset_sha256"],
        "indices_sha256": result["partition"]["indices_sha256"],
        **{f"package_sha256_{k}": v for k, v in result["package_files_sha256"].items()},
    }
    metrics = _metrics_to_log(result)
    # Validate everything already present before writing any additional value.
    if set(run.data.metrics) - set(metrics) or set(run.data.params) - set(parameters):
        raise ValueError("El registro contiene campos ajenos a la evaluacion.")
    for name, value in parameters.items():
        if name in run.data.params and run.data.params[name] != str(value):
            raise ValueError("El registro contiene parametros discordantes.")
    for name, value in metrics.items():
        history = client.get_metric_history(run_id, name)
        if any(metric.value != value for metric in history):
            raise ValueError("El registro contiene metricas discordantes.")
    for name, value in parameters.items():
        if name not in run.data.params:
            client.log_param(run_id, name, value)
    for name, value in metrics.items():
        if name not in run.data.metrics:
            client.log_metric(run_id, name, value)
    artifacts = client.list_artifacts(run_id)
    if any(item.path != "result.json" or item.is_dir for item in artifacts):
        raise ValueError("El registro contiene artefactos inesperados.")
    if artifacts:
        with tempfile.TemporaryDirectory() as temporary:
            downloaded = client.download_artifacts(run_id, "result.json", temporary)
            if _sha(Path(downloaded).read_bytes()) != receipt["result_sha256"]:
                raise ValueError("El registro contiene otro resultado agregado.")
    else:
        client.log_artifact(run_id, str(state / "result.json"))
    client.set_terminated(run_id, status="FINISHED")


def publish_saved_result(state_path: Path, *, tracking_uri: str) -> dict:
    """Completa el mismo registro desde agregados; nunca abre CSV ni carga modelos."""
    from mlflow.tracking import MlflowClient

    state = Path(state_path).resolve()
    with _publication_lock(state):
        receipt = _json(state / "receipt.json")
        if receipt.get("tracking_uri_sha256") != _sha(tracking_uri.encode("utf-8")):
            raise ValueError("El almacen no es el designado para esta evaluacion.")
        result_path = state / "result.json"
        if not result_path.is_file() or receipt.get("result_sha256") != _sha(
            result_path.read_bytes()
        ):
            raise ValueError("Falta evidencia agregada integra; no repetir la evaluacion.")
        run_id = receipt.get("run_id")
        valid_id = isinstance(run_id, str) and re.fullmatch(r"[0-9a-f]{32}", run_id) is not None
        if (
            set(receipt)
            != {"schema_version", "status", "run_id", "tracking_uri_sha256", "result_sha256"}
            or type(receipt.get("schema_version")) is not int
            or receipt["schema_version"] != 1
            or receipt.get("status") not in {"aggregated", "publishing", "finished"}
            or (receipt["status"] in {"publishing", "finished"} and not valid_id)
            or (receipt["status"] == "aggregated" and run_id is not None)
        ):
            raise ValueError("Registro incierto: conciliar manualmente sin crear otra ejecucion.")
        result = _json(result_path)
        try:
            client = MlflowClient(tracking_uri=tracking_uri)
            experiment = client.get_experiment_by_name(EXPERIMENT)
            if experiment is None:
                # Local tests must not use a default artifact directory in the real checkout.
                location = (
                    (state.parent / "artifacts").as_uri()
                    if tracking_uri.startswith(("sqlite:", "file:"))
                    else None
                )
                client.create_experiment(EXPERIMENT, artifact_location=location)
                experiment = client.get_experiment_by_name(EXPERIMENT)
            if not receipt.get("run_id"):
                receipt["status"] = "publishing"
                _atomic_json(state / "receipt.json", receipt)
                run = client.create_run(
                    experiment.experiment_id,
                    tags={
                        "mlflow.runName": f"final-{state.name[:12]}",
                        "evaluation_id": state.name,
                        "evaluation_group": "test",
                        "result_sha256": receipt["result_sha256"],
                        "author": os.environ.get("ICTUS_AUTHOR", "unconfirmed"),
                        "model": result["model_kind"],
                        "package_version": result["package_version"],
                        "source_run_id": result["source_run_id"],
                    },
                )
                receipt["run_id"] = run.info.run_id
                _atomic_json(state / "receipt.json", receipt)
            _record_result(client, receipt["run_id"], state, result, receipt)
            receipt["status"] = "finished"
            _atomic_json(state / "receipt.json", receipt)
        except Exception:
            raise ValueError(
                "Fallo de registro: conservar evidencia y recuperar sin evaluar."
            ) from None
    return {"run_id": receipt["run_id"], "status": "finished", "result": result}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", nargs="?", choices=("preflight", "evaluate", "publish"), default="preflight"
    )
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--tracking-uri")
    parser.add_argument("--confirm-test", action="store_true")
    args = parser.parse_args(argv)
    if args.mode != "publish" and args.selection is None:
        parser.error("--selection es obligatorio; no se ha abierto ningun CSV.")
    if args.mode == "evaluate" and (args.state_dir is None or not args.tracking_uri):
        parser.error("--state-dir y --tracking-uri son obligatorios.")
    if args.mode == "publish" and (args.state is None or not args.tracking_uri):
        parser.error("--state y --tracking-uri son obligatorios.")
    try:
        if args.mode == "preflight":
            path = os.environ.get("MODEL_PACKAGE_DIR")
            if not path:
                raise ValueError("Falta MODEL_PACKAGE_DIR.")
            result = preflight(args.selection, Path(path))
        elif args.mode == "evaluate":
            result = evaluate_final(
                args.selection,
                csv_path=args.csv,
                manifest_path=args.manifest,
                state_dir=args.state_dir,
                tracking_uri=args.tracking_uri,
                confirm_test=args.confirm_test,
            )
        else:
            result = publish_saved_result(args.state, tracking_uri=args.tracking_uri)
    except Exception:
        # Library errors can contain received values or credentials. Never echo them.
        print(
            "Error: operacion incompleta. Conservar evidencia y revisar la guia de #32.",
            file=sys.stderr,
        )
        return 1
    print(json.dumps(result, ensure_ascii=True, allow_nan=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
