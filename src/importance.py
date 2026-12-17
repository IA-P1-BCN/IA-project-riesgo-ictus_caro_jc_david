"""Importancia por permutacion: solo validacion, sin ajustar el paquete ni consultar test."""

import argparse
import hashlib
import io
import json
import os
import platform
import re
import sys
import traceback
import warnings
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from src.baseline import compute_metrics
from src.model_package import (
    CONFIG,
    MODEL_FILES,
    PREPROCESSOR,
    current_commit,
    library_versions,
    load_package,
    partition_identity,
    predict,
)
from src.preprocess import BINARY, CONTINUOUS, FEATURES
from src.split import DEFAULT_CSV, DEFAULT_MANIFEST, SEED, load_split

REPEATS = 5
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_JSON = ROOT / "reports" / "importance_validation.json"
DEFAULT_FIGURE = ROOT / "reports" / "figures" / "importance_validation.svg"


def load_validation(csv_path, manifest_path, package):
    """Lee identidad completa, pero solo entrega validacion a la inferencia."""
    try:
        manifest = load_split(Path(csv_path), Path(manifest_path))
        if partition_identity(manifest) != package.config["partition"]:
            raise ValueError("La particion no corresponde al paquete.")
        raw = Path(csv_path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != manifest["dataset"]["sha256"]:
            raise ValueError("El CSV cambio durante la lectura.")
        frame = pd.read_csv(io.BytesIO(raw), dtype=str)
        selected = frame.iloc[sorted(manifest["indices"]["validation"])]
        X = selected.loc[:, list(FEATURES)].reset_index(drop=True).copy()
        for column in (*CONTINUOUS, *BINARY):
            X[column] = pd.to_numeric(X[column], errors="raise")
        y = selected["stroke"].to_numpy(dtype=int)
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        raise ValueError("Validacion incompatible: revisar CSV, manifiesto y paquete.") from None
    return X, y, manifest


def permutation_importance(package, X, y, *, predictor=None):
    """Cinco mezclas por predictor original; no lee, ajusta ni escribe recursos."""
    if not isinstance(X, pd.DataFrame) or X.empty or list(X.columns) != list(FEATURES):
        raise ValueError("Se requieren los diez predictores originales, ordenados y sin extras.")
    consult = predict if predictor is None else predictor
    original = X.copy(deep=True)

    def auc(frame):
        output = consult(package, frame)
        scores = [row["probability"] for row in output["predictions"]]
        return compute_metrics(y, scores, threshold=package.threshold)["roc_auc"]

    baseline = auc(original.copy(deep=True))
    rng = np.random.default_rng(SEED)
    rows = []
    for column in FEATURES:
        drops = []
        for _ in range(REPEATS):
            permuted = original.copy(deep=True)
            order = rng.permutation(len(original))
            permuted[column] = original[column].iloc[order].to_numpy(copy=True)
            drops.append(float(baseline - auc(permuted)))
        rows.append(
            {
                "feature": column,
                "drops": drops,
                "mean": float(np.mean(drops)),
                "std": float(np.std(drops, ddof=0)),
            }
        )
    return {
        "group": "validation",
        "metric": "roc_auc",
        "baseline_auc": baseline,
        "n_samples": len(original),
        "n_positives": int(np.asarray(y).sum()),
        "seed": SEED,
        "repeats": REPEATS,
        "std_ddof": 0,
        "features": rows,
    }


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _package_hashes(path):
    path = Path(path)
    kind = json.loads((path / CONFIG).read_text(encoding="utf-8"))["model_kind"]
    return {name: _sha(path / name) for name in (CONFIG, PREPROCESSOR, MODEL_FILES[kind])}


def figure_bytes(result):
    """SVG agregado: barras = desviacion entre mezclas, no confianza poblacional."""
    import matplotlib
    from matplotlib.figure import Figure

    rows = sorted(result["features"], key=lambda row: row["mean"])
    with matplotlib.rc_context(
        {"svg.hashsalt": "importance-validation-v1", "svg.fonttype": "none"}
    ):
        figure = Figure(figsize=(10, 7))
        ax = figure.subplots()
        ax.barh(
            [r["feature"] for r in rows],
            [r["mean"] for r in rows],
            xerr=[r["std"] for r in rows],
            capsize=3,
            color="#247a89",
        )
        ax.axvline(0, color="#333333", linewidth=1)
        ax.set_title("Importancia por permutacion - validacion")
        ax.set_xlabel("Perdida de AUC: AUC original - AUC al permutar")
        figure.text(
            0.5,
            0.02,
            "Media y desviacion entre 5 permutaciones; no causalidad ni intervalo de confianza",
            ha="center",
            fontsize=9,
        )
        figure.tight_layout(rect=(0, 0.045, 1, 1))
        buffer = io.BytesIO()
        figure.savefig(
            buffer,
            format="svg",
            metadata={
                "Date": None,
                "Creator": "Proyecto ictus; importancia por permutacion",
            },
        )
    # Matplotlib deja espacios al final de las lineas de geometria; normalizar al generar.
    return b"\n".join(line.rstrip() for line in buffer.getvalue().splitlines()) + b"\n"


def _destinations(output_json, output_figure, package_dir):
    output_json, output_figure = Path(output_json), Path(output_figure)
    if output_json.resolve() == output_figure.resolve():
        raise ValueError("El JSON y el grafico requieren destinos diferentes.")
    for path in (output_json, output_figure):
        if path.exists() or path.is_symlink():
            raise FileExistsError("Ya existe una salida; elija destinos nuevos.")
        if path.resolve().is_relative_to(Path(package_dir).resolve()):
            raise ValueError("Las salidas no pueden escribirse dentro del paquete.")
    return output_json, output_figure


def _write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(data)


def _load_warning_summary(caught, package, commit):
    """Reconoce solo el aviso exacto del cargador para esta pareja de commits."""
    summary = {"commit_mismatch": 0, "other": 0}
    written = package.config.get("commit")
    expected = None
    if (
        isinstance(written, str)
        and isinstance(commit, str)
        and written != commit
        and re.fullmatch(r"[0-9a-f]{40}", written)
        and re.fullmatch(r"[0-9a-f]{40}", commit)
    ):
        expected = (
            f"Paquete escrito con el commit {written[:7]}; código actual "
            f"{commit[:7]}. Se carga igualmente."
        )
    for warning in caught:
        known = warning.category is UserWarning and str(warning.message) == expected
        summary["commit_mismatch" if known else "other"] += 1
    return summary


def run_importance(
    csv_path=DEFAULT_CSV,
    manifest_path=DEFAULT_MANIFEST,
    *,
    package_dir,
    output_json=DEFAULT_JSON,
    output_figure=DEFAULT_FIGURE,
):
    """Orquesta lectura, analisis y escritura de dos salidas NUEVAS, solo agregadas."""
    output_json, output_figure = _destinations(output_json, output_figure, package_dir)
    hashes = _package_hashes(package_dir)
    manifest_hash = _sha(manifest_path)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        package = load_package(Path(package_dir))
    if _package_hashes(package_dir) != hashes:
        raise ValueError("El paquete cambio durante la carga.")
    X, y, manifest = load_validation(csv_path, manifest_path, package)
    if _sha(manifest_path) != manifest_hash:
        raise ValueError("El manifiesto cambio durante la lectura.")
    result = permutation_importance(package, X, y)
    if (
        _package_hashes(package_dir) != hashes
        or _sha(manifest_path) != manifest_hash
        or _sha(csv_path) != manifest["dataset"]["sha256"]
    ):
        raise ValueError("Los recursos cambiaron durante el analisis.")
    commit = current_commit()
    result.update(
        {
            "schema_version": 1,
            "package_version": package.version,
            "threshold": package.threshold,
            "partition": partition_identity(manifest),
            "manifest_sha256": manifest_hash,
            "package_files_sha256": hashes,
            "source_sha256": {
                name: _sha(ROOT / "src" / name)
                for name in (
                    "importance.py",
                    "model_package.py",
                    "preprocess.py",
                    "baseline.py",
                    "split.py",
                )
            },
            "uv_lock_sha256": _sha(ROOT / "uv.lock"),
            "code_commit": commit,
            "code_identity": "Archivos: source_sha256; revision base de Git: code_commit",
            "libraries": {
                **library_versions(package.config["model_kind"]),
                "matplotlib": version("matplotlib"),
            },
            "runtime": {
                "python": platform.python_version(),
                "system": platform.system(),
                "machine": platform.machine(),
            },
            "load_warning_count": len(caught),
            "load_warnings": _load_warning_summary(caught, package, commit),
        }
    )
    svg = figure_bytes(result)
    result["figure_sha256"] = hashlib.sha256(svg).hexdigest()
    serialized = (
        json.dumps(result, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n"
    ).encode("utf-8")
    # Dos ficheros, sin prometer una transaccion: un fallo exige revisar el par completo.
    _write_new(output_figure, svg)
    _write_new(output_json, serialized)
    return result


def _failure(message, error, debug):
    print(message, file=sys.stderr)
    if debug:
        print(
            "Diagnostico --debug: sin mensajes, valores, codigo fuente ni rutas.", file=sys.stderr
        )
        seen = set()
        while error is not None and id(error) not in seen and len(seen) < 5:
            seen.add(id(error))
            kind = next(
                (
                    cls.__name__
                    for cls in (
                        FileNotFoundError,
                        PermissionError,
                        FileExistsError,
                        ValueError,
                        TypeError,
                        KeyError,
                        IndexError,
                        RuntimeError,
                        OSError,
                    )
                    if isinstance(error, cls)
                ),
                "Exception",
            )
            print(f"  {kind}", file=sys.stderr)
            for frame, line in traceback.walk_tb(error.__traceback__):
                module = frame.f_globals.get("__name__", "")
                if module == "__main__" and frame.f_code.co_filename == __file__:
                    module = "src.importance"
                if module.startswith("src."):
                    print(f"    {module}.{frame.f_code.co_name}:{line}", file=sys.stderr)
            error = error.__cause__ if error.__cause__ is not None else error.__context__
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument(
        "--package",
        type=Path,
        default=os.environ.get("MODEL_PACKAGE_DIR"),
        help="Paquete propio confiable; alternativamente MODEL_PACKAGE_DIR",
    )
    parser.add_argument("--output-json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--output-figure", type=Path, default=DEFAULT_FIGURE)
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Diagnostico sanitizado de errores, sin valores ni rutas personales",
    )
    args = parser.parse_args(argv)
    if args.package is None:
        parser.error("Indique --package o MODEL_PACKAGE_DIR; no se busca otro paquete.")
    try:
        result = run_importance(
            args.csv,
            args.manifest,
            package_dir=args.package,
            output_json=args.output_json,
            output_figure=args.output_figure,
        )
    except FileExistsError as error:
        return _failure("No se escribe: una salida ya existe; use rutas nuevas.", error, args.debug)
    except PermissionError as error:
        return _failure(
            "Permiso denegado al leer o escribir; no se cambia ningun permiso.", error, args.debug
        )
    except Exception as error:
        return _failure(
            "No se pudo completar el analisis: revise datos, paquete y destinos. "
            "No se muestran valores privados; compruebe ambas salidas.",
            error,
            args.debug,
        )
    notices = result["load_warnings"]
    if notices["commit_mismatch"]:
        print(
            "Aviso de procedencia: el paquete se creo con otro commit. "
            "No implica por si solo un fallo de carga; contraste sus huellas y procedencia. "
            "No reentrene para eliminar este aviso.",
            file=sys.stderr,
        )
    if notices["other"]:
        print(
            f"Otros avisos de carga: {notices['other']}. "
            "Revise compatibilidad y entorno; sus mensajes no se imprimen por privacidad.",
            file=sys.stderr,
        )
    print(f"Validacion: n={result['n_samples']}; AUC original={result['baseline_auc']:.6f}")
    print("JSON y SVG nuevos creados; no se entrena ni se evalua el test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
