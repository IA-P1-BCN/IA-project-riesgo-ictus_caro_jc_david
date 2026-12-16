"""Estrategias de desbalance (#30): sobremuestreo confinado a train y sin corrección doble."""

import numpy as np
import pandas as pd
import pytest

from src.imbalance import STRATEGIES, class_weight_for, oversample

MINORIA = (20, 21, 22)


def _desbalanceado(negativos: int = 20, positivos: int = 3):
    frame = pd.DataFrame({"edad": list(range(negativos + positivos))})
    labels = np.array([0] * negativos + [1] * positivos)
    return frame, labels


def test_el_sobremuestreo_iguala_las_clases():
    features, labels = _desbalanceado()
    resampled_features, resampled_labels = oversample(features, labels)
    assert int((resampled_labels == 1).sum()) == int((resampled_labels == 0).sum()) == 20
    assert len(resampled_features) == len(resampled_labels) == 40


def test_conserva_las_filas_originales_y_solo_duplica_la_minoria():
    features, labels = _desbalanceado()
    resampled_features, _ = oversample(features, labels)
    original = resampled_features.iloc[: len(features)]
    assert original["edad"].tolist() == features["edad"].tolist()
    duplicadas = resampled_features.iloc[len(features) :]
    assert set(duplicadas["edad"]) <= set(MINORIA)


def test_es_determinista_con_la_misma_semilla():
    features, labels = _desbalanceado()
    primera_features, primera_labels = oversample(features, labels)
    segunda_features, segunda_labels = oversample(features, labels)
    pd.testing.assert_frame_equal(primera_features, segunda_features)
    assert (primera_labels == segunda_labels).all()


def test_no_modifica_lo_que_recibe():
    features, labels = _desbalanceado()
    features_antes, labels_antes = features.copy(deep=True), labels.copy()
    oversample(features, labels)
    pd.testing.assert_frame_equal(features, features_antes)
    assert (labels == labels_antes).all()


def test_un_grupo_equilibrado_se_queda_igual():
    features, labels = _desbalanceado(negativos=5, positivos=5)
    resampled_features, resampled_labels = oversample(features, labels)
    pd.testing.assert_frame_equal(resampled_features, features)
    assert (resampled_labels == labels).all()


def test_sin_alguna_de_las_dos_clases_es_un_error():
    features = pd.DataFrame({"edad": [1, 2, 3]})
    with pytest.raises(ValueError):
        oversample(features, np.zeros(3, dtype=int))


def test_solo_class_weight_pesa_las_clases():
    assert class_weight_for("class_weight") == "balanced"
    assert class_weight_for("oversample") is None
    assert class_weight_for("threshold") is None


def test_estrategia_desconocida_falla_nombrando_las_admitidas():
    with pytest.raises(ValueError) as error:
        class_weight_for("smote")
    for name in STRATEGIES:
        assert name in str(error.value)
