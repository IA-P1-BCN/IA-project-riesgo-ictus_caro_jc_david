"""Paquete versionado del modelo: escribirlo al entrenar, cargarlo y consultarlo.

Contrato en openspec/specs/model-package/ (#20). Cada versión es una carpeta
`models/<version>/` con `config.json`, `preprocessor.pkl` y `model.pkl` (scikit-learn) o
`model.keras` (Keras). La API y la evaluación usan `load_package` y `predict`; no saben qué
tipo de modelo hay dentro ni reimplementan la transformación.

Seguridad: pickle ejecuta código al restaurarse. Cargar solo paquetes escritos por este
proyecto, desde una ruta de configuración (`MODEL_PACKAGE_DIR`), nunca desde una petición.
"""

import hashlib
import json
import math
import pickle
import subprocess
import warnings
from dataclasses import dataclass
from datetime import date
from importlib.metadata import version as installed_version
from pathlib import Path

import numpy as np
import pandas as pd

from src.baseline import METRICS, positive_probabilities
from src.preprocess import FEATURES

ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = ROOT / "models"
CONFIG = "config.json"
PREPROCESSOR = "preprocessor.pkl"
MODEL_FILES = {"sklearn": "model.pkl", "keras": "model.keras"}
LIBRARIES = {
    "sklearn": ("scikit-learn", "numpy", "pandas"),
    "keras": ("scikit-learn", "numpy", "pandas", "tensorflow", "keras"),
}
BMI_ESTIMATED = "IMC estimado con lo aprendido en entrenamiento"


@dataclass(frozen=True)
class ModelPackage:
    """Paquete ya restaurado y comprobado. Se carga una vez al arrancar el proceso."""

    path: Path
    config: dict
    preprocessor: object
    model: object

    @property
    def version(self) -> str:
        return self.config["version"]

    @property
    def threshold(self) -> float:
        return float(self.config["threshold"])


# --- Escritura -----------------------------------------------------------------------


def partition_identity(manifest: dict) -> dict:
    """Identidad de la partición: hash del CSV, hash de los índices y configuración.

    El hash de los índices es lo único que distingue dos repartos válidos del mismo CSV con
    la misma configuración.
    """
    indices = json.dumps(manifest["indices"], sort_keys=True, separators=(",", ":"))
    return {
        "dataset_sha256": manifest["dataset"]["sha256"],
        "indices_sha256": hashlib.sha256(indices.encode("utf-8")).hexdigest(),
        "config": manifest["config"],
    }


def library_versions(kind: str) -> dict[str, str]:
    return {name: installed_version(name) for name in LIBRARIES[kind]}


def current_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def write_package(
    *,
    name: str,
    kind: str,
    model,
    preprocessor,
    threshold: float,
    threshold_provenance: dict,
    metrics: dict,
    metrics_group: str,
    manifest: dict,
    seed: int,
    params: dict | None = None,
    models_dir: Path = MODELS_DIR,
) -> Path:
    """Escribe una versión nueva y la comprueba cargándola. Nunca sobrescribe otra."""
    if kind not in MODEL_FILES:
        raise ValueError(f"kind: {sorted(MODEL_FILES)}.")
    version = f"{date.today().isoformat()}-{name}"
    path = models_dir / version
    if path.exists():
        raise FileExistsError(f"La versión {version} ya existe: no se sobrescribe.")
    config = {
        "version": version,
        "created": date.today().isoformat(),
        "model_kind": kind,
        "threshold": float(threshold),
        "threshold_provenance": threshold_provenance,
        "metrics": {name_: float(metrics[name_]) for name_ in METRICS},
        "metrics_group": metrics_group,
        "feature_names": [str(column) for column in preprocessor.get_feature_names_out()],
        "bmi_strategy": preprocessor.bmi_strategy_,
        "seed": seed,
        "partition": partition_identity(manifest),
        "libraries": library_versions(kind),
        "commit": current_commit(),
        "params": params or {},
    }
    _check_config(config)
    path.mkdir(parents=True)
    with (path / PREPROCESSOR).open("wb") as file:
        pickle.dump(preprocessor, file)
    if kind == "keras":
        model.save(path / MODEL_FILES[kind])
    else:
        with (path / MODEL_FILES[kind]).open("wb") as file:
            pickle.dump(model, file)
    (path / CONFIG).write_text(
        json.dumps(config, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    load_package(path)  # Un paquete que no carga no se entrega.
    return path


# --- Carga -----------------------------------------------------------------------------


def _check_config(config: dict) -> None:
    required = (
        "version",
        "model_kind",
        "threshold",
        "threshold_provenance",
        "metrics",
        "metrics_group",
        "feature_names",
        "bmi_strategy",
        "seed",
        "partition",
        "libraries",
    )
    missing = [field for field in required if field not in config]
    if missing:
        raise ValueError(f"config.json: faltan campos {missing}.")
    if config["model_kind"] not in MODEL_FILES:
        raise ValueError(f"model_kind: {config['model_kind']!r} no es {sorted(MODEL_FILES)}.")

    threshold = config["threshold"]
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not math.isfinite(threshold)
        or not 0.0 <= threshold <= 1.0
    ):
        raise ValueError("threshold: debe ser un número finito entre 0 y 1.")
    provenance = config["threshold_provenance"]
    if not isinstance(provenance, dict) or not (
        provenance.get("default") is True or (provenance.get("group") and provenance.get("rule"))
    ):
        raise ValueError(
            "threshold_provenance: declara el grupo y la regla con que se eligió el umbral, "
            "o default=true si es el valor por omisión sin ajustar."
        )
    if provenance.get("group") == "test":
        raise ValueError("threshold_provenance: el umbral no se elige con el grupo de test.")

    if config["metrics_group"] == "test":
        raise ValueError("metrics_group: el test se mira una sola vez y no acredita versiones.")
    if set(config["metrics"]) != set(METRICS):
        raise ValueError(f"metrics: deben ser exactamente {list(METRICS)}.")
    partition = config["partition"]
    if not all(partition.get(key) for key in ("dataset_sha256", "indices_sha256", "config")):
        raise ValueError("partition: faltan el hash del CSV, el de los índices o la config.")


def _model_width(kind: str, model) -> int:
    if kind == "keras":
        return int(model.input_shape[-1])
    return int(model.n_features_in_)


def load_package(path: Path) -> ModelPackage:
    """Restaura y comprueba un paquete; falla aquí, no en la primera consulta."""
    path = Path(path)
    config = json.loads((path / CONFIG).read_text(encoding="utf-8"))
    _check_config(config)
    kind = config["model_kind"]

    expected = config["libraries"]
    actual = library_versions(kind)
    if expected != actual:
        raise ValueError(
            f"Versiones de librerías distintas: paquete {expected}, entorno {actual}. "
            "Remedio: volver a escribir el paquete con el entorno actual (task model:train)."
        )
    commit = current_commit()
    if config.get("commit") and commit and config["commit"] != commit:
        warnings.warn(
            f"Paquete escrito con el commit {config['commit'][:7]}; código actual "
            f"{commit[:7]}. Se carga igualmente.",
            UserWarning,
            stacklevel=2,
        )

    with (path / PREPROCESSOR).open("rb") as file:
        preprocessor = pickle.load(file)  # noqa: S301  (paquete propio, ver docstring)
    if kind == "keras":
        import keras  # Solo quien carga una red necesita Keras.

        keras.utils.disable_interactive_logging()  # Sin barras de progreso por consulta.
        model = keras.saving.load_model(path / MODEL_FILES[kind])
    else:
        with (path / MODEL_FILES[kind]).open("rb") as file:
            model = pickle.load(file)  # noqa: S301

    names = [str(column) for column in preprocessor.get_feature_names_out()]
    if names != config["feature_names"]:
        raise ValueError(
            "Las columnas del preprocesado restaurado no son las declaradas en config.json."
        )
    if _model_width(kind, model) != len(names):
        raise ValueError(
            f"El modelo espera {_model_width(kind, model)} columnas y config.json declara "
            f"{len(names)}."
        )
    if preprocessor.bmi_strategy_ != config["bmi_strategy"]:
        raise ValueError(
            f"bmi_strategy: config.json declara {config['bmi_strategy']!r} y el preprocesado "
            f"se ajustó con {preprocessor.bmi_strategy_!r}."
        )
    return ModelPackage(path=path, config=config, preprocessor=preprocessor, model=model)


# --- Consulta --------------------------------------------------------------------------


def predict(package: ModelPackage, X: pd.DataFrame) -> dict:
    """Clase, probabilidad y advertencias por fila, en el orden de X.

    Recibe los diez predictores del dataset (`id` se ignora, `stroke` se rechaza). El umbral
    es siempre el del paquete. Ningún mensaje incluye valores de pacientes.
    """
    if "stroke" in X.columns:
        raise ValueError("stroke no es un predictor: no se acepta en la consulta.")
    missing = [column for column in FEATURES if column not in X.columns]
    if missing:
        raise ValueError(f"Faltan predictores: {missing}.")
    data = X.loc[:, list(FEATURES)]

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        features = package.preprocessor.transform(data)
    batch_warnings = sorted({str(warning.message) for warning in caught})

    probabilities = np.asarray(positive_probabilities(package.model, features), dtype=float)
    if probabilities.shape != (len(data),):
        raise ValueError("El modelo devolvió un número de probabilidades distinto de pacientes.")
    if not np.isfinite(probabilities).all() or (
        (probabilities < 0).any() or (probabilities > 1).any()
    ):
        raise ValueError("El modelo devolvió probabilidades no finitas o fuera de 0 a 1.")

    missing_bmi = features[:, package.config["feature_names"].index("bmi_missing")] == 1
    threshold = package.threshold
    return {
        "version": package.version,
        "model_kind": package.config["model_kind"],
        "threshold": threshold,
        "threshold_provenance": package.config["threshold_provenance"],
        "warnings": batch_warnings,
        "predictions": [
            {
                "row": row,
                "class": int(probability >= threshold),
                "probability": float(probability),
                "warnings": [BMI_ESTIMATED] if missing_bmi[row] else [],
            }
            for row, probability in enumerate(probabilities)
        ],
    }
