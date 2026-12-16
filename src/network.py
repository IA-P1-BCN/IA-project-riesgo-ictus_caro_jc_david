"""Red densa de Keras: ajusta con entrenamiento, para con validación y mide en validación.

Comparte con el baseline el preprocesado (#13), los grupos (#14) y la función de métricas
(`compute_metrics`), así que sus números son comparables. El grupo de test no interviene,
no registra en MLflow (#27) y no guarda el paquete del modelo (#20).
Contrato propuesto en openspec/changes/train-dense-network/ (se archiva tras el merge).
"""

import argparse
import math
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.baseline import METRICS, THRESHOLD, evaluate, load_groups
from src.preprocess import build_preprocessor
from src.split import DEFAULT_CSV, DEFAULT_MANIFEST, SEED
from src.threshold import _validate_labels

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")  # Sin avisos de arranque de TensorFlow.

import keras  # noqa: E402  (después de silenciar TensorFlow)
import tensorflow as tf  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CURVES = ROOT / "reports" / "figures" / "network_loss.svg"


@dataclass(frozen=True)
class NetworkConfig:
    """Hiperparámetros de la red. Los valores por omisión son la configuración de #21."""

    hidden_units: tuple[int, ...] = (32, 16)
    dropout: float = 0.3
    l2: float = 1e-3
    learning_rate: float = 1e-3
    epochs: int = 300
    batch_size: int = 64
    patience: int = 20
    class_weight: str | None = "balanced"
    bmi_strategy: str = "median"

    def __post_init__(self):
        if not self.hidden_units or any(
            isinstance(units, bool) or not isinstance(units, int) or units < 1
            for units in self.hidden_units
        ):
            raise ValueError("hidden_units: una o más capas con al menos una neurona.")
        for name in ("dropout", "l2", "learning_rate"):
            if not math.isfinite(getattr(self, name)):
                raise ValueError(f"{name}: debe ser un número finito.")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout: entre 0 (incluido) y 1 (excluido).")
        if self.l2 < 0.0:
            raise ValueError("l2: no puede ser negativo.")
        if self.learning_rate <= 0.0:
            raise ValueError("learning_rate: debe ser positivo.")
        for name in ("epochs", "batch_size", "patience"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name}: al menos 1.")
        if self.class_weight not in ("balanced", None):
            raise ValueError("class_weight: 'balanced' o None.")


DEFAULT_CONFIG = NetworkConfig()


def set_seeds(seed: int = SEED) -> None:
    """Fija Python, NumPy y TensorFlow, y obliga a TensorFlow a operar de forma determinista."""
    keras.utils.set_random_seed(seed)
    tf.config.experimental.enable_op_determinism()


def balanced_class_weight(y) -> dict[int, float]:
    """Mismo criterio que class_weight="balanced" de scikit-learn: n / (2 · n_clase)."""
    labels = _validate_labels(y)
    counts = np.bincount(labels, minlength=2)
    if set(np.unique(labels)) != {0, 1}:
        raise ValueError("class_weight necesita ambas clases de stroke en entrenamiento.")
    return {label: float(len(labels) / (2 * counts[label])) for label in (0, 1)}


def build_network(n_features: int, config: NetworkConfig = DEFAULT_CONFIG) -> keras.Model:
    """Crea y compila una red NUEVA: capas densas ReLU con L2 y Dropout, salida sigmoide."""
    regularizer = keras.regularizers.L2(config.l2) if config.l2 else None
    layers = [keras.Input(shape=(n_features,))]
    for units in config.hidden_units:
        layers.append(keras.layers.Dense(units, activation="relu", kernel_regularizer=regularizer))
        if config.dropout:
            layers.append(keras.layers.Dropout(config.dropout, seed=SEED))
    layers.append(keras.layers.Dense(1, activation="sigmoid"))
    model = keras.Sequential(layers, name="red_densa")
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=config.learning_rate),
        loss="binary_crossentropy",
        metrics=[keras.metrics.AUC(name="auc")],
    )
    return model


class NetworkPipeline:
    """Preprocesado ajustado + red ajustada, con la interfaz que espera `evaluate`.

    `predict` recibe los predictores originales y devuelve la probabilidad de stroke=1 en
    una sola columna, como cualquier modelo Keras; `positive_probabilities` ya lo entiende.
    """

    def __init__(self, preprocessor, model: keras.Model, history: dict[str, list[float]]):
        self.preprocessor = preprocessor
        self.model = model
        self.history = history

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        features = self.preprocessor.transform(X)
        return np.asarray(self.model.predict(features, verbose=0), dtype=float)

    @property
    def epochs_trained(self) -> int:
        return len(self.history["loss"])

    @property
    def best_epoch(self) -> int:
        """Época (desde 1) con menor pérdida de validación: los pesos que se conservan."""
        return int(np.argmin(self.history["val_loss"])) + 1


def fit_network(
    X_train: pd.DataFrame,
    y_train,
    X_validation: pd.DataFrame,
    y_validation,
    config: NetworkConfig = DEFAULT_CONFIG,
) -> NetworkPipeline:
    """Ajusta preprocesado y red con entrenamiento; validación solo decide cuándo parar.

    Los pesos de clase se calculan con entrenamiento y se aplican también a la pérdida de
    validación: así las dos curvas miden lo mismo y EarlyStopping no premia ignorar la clase
    minoritaria. Al parar se restauran los pesos de la mejor época de validación.
    """
    set_seeds(SEED)
    # Sin truncar etiquetas: [0.2, 1.8] no puede convertirse en [0, 1] en silencio (#76).
    y_train = _validate_labels(y_train)
    y_validation = _validate_labels(y_validation)
    preprocessor = build_preprocessor(bmi_strategy=config.bmi_strategy).fit(X_train)
    train_features = preprocessor.transform(X_train)
    validation_features = preprocessor.transform(X_validation)

    weights = balanced_class_weight(y_train) if config.class_weight == "balanced" else None
    validation_weights = (
        np.asarray([weights[label] for label in y_validation], dtype=np.float32)
        if weights
        else None
    )
    validation_data = (
        (validation_features, y_validation, validation_weights)
        if weights
        else (validation_features, y_validation)
    )

    model = build_network(train_features.shape[1], config)
    history = model.fit(
        train_features,
        y_train,
        validation_data=validation_data,
        epochs=config.epochs,
        batch_size=config.batch_size,
        class_weight=weights,
        shuffle=True,
        verbose=0,
        callbacks=[
            keras.callbacks.EarlyStopping(
                monitor="val_loss", patience=config.patience, restore_best_weights=True
            )
        ],
    )
    curves = {name: [float(value) for value in values] for name, values in history.history.items()}
    return NetworkPipeline(preprocessor, model, curves)


def run_network(
    csv_path: Path = DEFAULT_CSV,
    manifest_path: Path = DEFAULT_MANIFEST,
    config: NetworkConfig = DEFAULT_CONFIG,
    threshold: float = THRESHOLD,
) -> tuple[dict, NetworkPipeline]:
    """Entrena y mide en validación sin escribir nada. Devuelve métricas y el modelo."""
    groups = load_groups(csv_path, manifest_path)
    pipeline = fit_network(*groups["train"], *groups["validation"], config=config)
    metrics = evaluate(pipeline, *groups["validation"], threshold=threshold)
    return (
        {
            **metrics,
            "n_train": len(groups["train"][0]),
            "n_validation": len(groups["validation"][0]),
            "epochs_trained": pipeline.epochs_trained,
            "best_epoch": pipeline.best_epoch,
        },
        pipeline,
    )


def plot_loss_curves(history: dict[str, list[float]], path: Path = DEFAULT_CURVES) -> Path:
    """Dibuja la pérdida de entrenamiento y validación por época en un SVG reproducible."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["svg.hashsalt"] = "ictus-network-loss"
    epochs = np.arange(1, len(history["loss"]) + 1)
    best = int(np.argmin(history["val_loss"])) + 1
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(epochs, history["loss"], label="Entrenamiento")
    ax.plot(epochs, history["val_loss"], label="Validación")
    ax.axvline(best, color="grey", linestyle="--", label=f"Mejor época ({best}), pesos restaurados")
    ax.set(xlabel="Época", ylabel="Pérdida (entropía cruzada ponderada + L2)")
    ax.set_title("Red densa · pérdida por época")
    ax.legend()
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    from io import StringIO

    buffer = StringIO()
    fig.savefig(buffer, format="svg", metadata={"Date": None})
    plt.close(fig)
    svg = "\n".join(line.rstrip() for line in buffer.getvalue().splitlines()) + "\n"
    path.write_text(svg, encoding="utf-8", newline="\n")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="CSV original verificado")
    parser.add_argument(
        "--manifest", type=Path, default=DEFAULT_MANIFEST, help="Manifiesto compartido de #14"
    )
    parser.add_argument(
        "--curves", type=Path, default=None, help="Escribe las curvas de pérdida en este SVG"
    )
    args = parser.parse_args(argv)
    config = DEFAULT_CONFIG
    try:
        result, pipeline = run_network(args.csv, args.manifest, config)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Red densa ({asdict(config)}, seed={SEED})")
    print(f"Entrenamiento: {result['n_train']} filas | Validación: {result['n_validation']} filas")
    print(f"Épocas: {result['epochs_trained']} | mejor época: {result['best_epoch']}")
    for name in METRICS:
        print(f"{name}: {result[name]:.4f}")
    if args.curves:
        print(f"Curvas: {plot_loss_curves(pipeline.history, args.curves)}")
    print("Umbral sin ajustar. Test reservado; sin evaluación en test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
