"""Estrategias para tratar el desbalance, una sola por ejecución (#30).

Las reglas de modelado admiten tres: pesar las clases, sobremuestrear la minoría solo en
entrenamiento, o no corregir nada durante el ajuste y dejar que el trabajo lo haga el umbral
elegido en validación. Se excluyen entre sí a propósito: `class_weight="balanced"` ya multiplica
la pérdida de la clase minoritaria por la ratio mayoría/minoría (19,58 en train), así que
duplicar además sus filas aplica dos veces la misma corrección.

El sobremuestreo vive aquí y no dentro del `Pipeline` de preprocesado porque un paso del pipeline
se aplicaría también al transformar validación y test. Fuera de él, la frontera es explícita.

Contrato en openspec/specs/imbalance-strategy/.
"""

import numpy as np
import pandas as pd

from src.baseline import CLASS_WEIGHT
from src.split import SEED

STRATEGIES = ("class_weight", "oversample", "threshold")
DEFAULT_STRATEGY = "class_weight"


def validate_strategy(strategy: str) -> str:
    if strategy not in STRATEGIES:
        raise ValueError(f"Estrategia de desbalance desconocida: {sorted(STRATEGIES)}.")
    return strategy


def class_weight_for(strategy: str) -> str | None:
    """Pesos de clase solo con `class_weight`; con las otras dos, ninguno."""
    return CLASS_WEIGHT if validate_strategy(strategy) == "class_weight" else None


def oversample(features: pd.DataFrame, labels, seed: int = SEED) -> tuple[pd.DataFrame, np.ndarray]:
    """Duplica filas de la clase minoritaria hasta igualar las dos, sin tocar la entrada.

    Las duplicadas se añaden al final y no se baraja: la red ya baraja en cada época
    (`shuffle=True` en src/network.py) y la regresión logística no depende del orden, así que
    barajar aquí solo añadiría una fuente de variación que habría que fijar aparte.

    Devuelve copias. Un grupo ya equilibrado se devuelve tal cual.
    """
    y = np.asarray(labels)
    if len(features) != len(y):
        raise ValueError("Las filas y las etiquetas no miden lo mismo.")
    positives = int((y == 1).sum())
    negatives = int((y == 0).sum())
    if positives == 0 or negatives == 0:
        raise ValueError("El sobremuestreo necesita las dos clases en el grupo.")

    minority = 1 if positives < negatives else 0
    missing = abs(negatives - positives)
    if missing == 0:
        return features.copy(deep=True), y.copy()

    candidates = np.flatnonzero(y == minority)
    drawn = np.random.default_rng(seed).choice(candidates, size=missing, replace=True)
    positions = np.concatenate([np.arange(len(y)), drawn])
    resampled = features.iloc[positions].reset_index(drop=True)
    return resampled, y[positions]
