"""Baseline de #16: exclusivamente pacientes sintéticos, sin red ni CSV real.

Ningún test lee el grupo de test salvo para comprobar que no influye en el resultado.
"""

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.base import clone
from sklearn.exceptions import NotFittedError

from src.baseline import (
    BMI_STRATEGY,
    METRICS,
    THRESHOLD,
    build_baseline,
    compute_metrics,
    evaluate,
    fit_baseline,
    load_groups,
    main,
    positive_probabilities,
    run_baseline,
)
from src.preprocess import CATEGORIES
from src.split import SEED, create_split

COLUMNS = (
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
)


def synthetic_patients(n: int = 400, positive_rate: float = 0.05) -> pd.DataFrame:
    """Riesgo creciente con edad y glucosa, con solapamiento: ningún separador perfecto."""
    rng = np.random.RandomState(SEED)
    age = rng.uniform(18.0, 85.0, n).round(1)
    glucose = rng.uniform(60.0, 250.0, n).round(2)
    bmi = rng.uniform(16.0, 45.0, n).round(1)
    score = (age - 50) / 20 + (glucose - 120) / 60 + rng.normal(0.0, 1.0, n)
    stroke = np.zeros(n, dtype=int)
    stroke[np.argsort(-score)[: max(3, round(n * positive_rate))]] = 1
    values = {name: list(options) for name, options in CATEGORIES.items()}
    frame = pd.DataFrame(
        {
            "id": [f"SYNTH{index:04d}" for index in range(n)],
            "age": age,
            "hypertension": [index % 2 for index in range(n)],
            "heart_disease": [int(index % 5 == 0) for index in range(n)],
            "avg_glucose_level": glucose,
            "bmi": bmi,
            "stroke": stroke,
            **{
                name: [options[index % len(options)] for index in range(n)]
                for name, options in values.items()
            },
        }
    )
    frame.loc[frame.index % 23 == 0, "bmi"] = np.nan
    return frame.loc[:, list(COLUMNS)]


def write_csv(frame: pd.DataFrame, path: Path) -> Path:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        for row in frame.itertuples(index=False):
            writer.writerow("N/A" if pd.isna(value) else value for value in row)
    return path


@pytest.fixture
def dataset(tmp_path: Path) -> tuple[Path, Path]:
    csv_path = write_csv(synthetic_patients(), tmp_path / "synthetic.csv")
    manifest_path = tmp_path / "splits" / "manifest.json"
    create_split(csv_path, manifest_path)
    return csv_path, manifest_path


@pytest.fixture
def training_frame() -> tuple[pd.DataFrame, np.ndarray]:
    frame = synthetic_patients()
    return frame.drop(columns="stroke"), frame["stroke"].to_numpy()


class FakeModel:
    """Probabilidades dictadas por el test; evita depender del ajuste real."""

    def __init__(self, probabilities):
        self.probabilities = np.asarray(probabilities, dtype=float)

    def predict_proba(self, X):
        return np.column_stack([1.0 - self.probabilities, self.probabilities])


class KerasLikeModel:
    """Solo predict, con la forma (n, 1) float32 de una salida sigmoide de Keras.

    No importa Keras: el contrato que se comprueba es la forma de la salida, no la librería.
    """

    def __init__(self, probabilities):
        self.probabilities = np.asarray(probabilities, dtype=np.float32).reshape(-1, 1)

    def predict(self, X, verbose=0):
        return self.probabilities


# --- 1.1 Evaluación ----------------------------------------------------------------


def test_evaluate_devuelve_exactamente_las_cinco_metricas():
    result = evaluate(FakeModel([0.1, 0.9]), None, [0, 1])
    assert set(result) == set(METRICS)
    assert tuple(METRICS) == ("recall", "precision", "f1", "roc_auc", "threshold")


def test_evaluate_con_separacion_perfecta():
    result = evaluate(FakeModel([0.05, 0.1, 0.9, 0.95]), None, [0, 0, 1, 1])
    assert result["recall"] == 1.0
    assert result["precision"] == 1.0
    assert result["f1"] == 1.0
    assert result["roc_auc"] == 1.0


def test_evaluate_sin_positivos_predichos_no_falla():
    result = evaluate(FakeModel([0.1, 0.2, 0.3]), None, [0, 1, 1])
    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
    assert result["f1"] == 0.0


def test_evaluate_predice_positivo_en_el_limite_exacto():
    model = FakeModel([THRESHOLD, THRESHOLD, 0.1])
    assert evaluate(model, None, [1, 1, 0], threshold=THRESHOLD)["recall"] == 1.0


def test_evaluate_devuelve_el_umbral_aplicado():
    result = evaluate(FakeModel([0.6, 0.2]), None, [1, 0], threshold=0.75)
    assert result["threshold"] == 0.75
    assert result["recall"] == 0.0


def test_evaluate_rechaza_un_umbral_fuera_de_rango():
    for threshold in (-0.1, 1.5):
        with pytest.raises(ValueError, match="umbral"):
            evaluate(FakeModel([0.6, 0.2]), None, [1, 0], threshold=threshold)


def test_evaluate_exige_ambas_clases():
    with pytest.raises(ValueError, match="ambas clases"):
        evaluate(FakeModel([0.6, 0.7]), None, [1, 1])


# --- 2.1 y 2.2 Clasificador --------------------------------------------------------


def test_build_baseline_no_viene_ajustado(training_frame):
    with pytest.raises(NotFittedError):
        build_baseline().predict_proba(training_frame[0])


def test_build_baseline_expone_sus_parametros():
    assert BMI_STRATEGY == "median", "acuerdo «Preprocesado (4.1)» de docs/agents/acuerdos.md"
    params = build_baseline().get_params()
    assert params["clasificador__class_weight"] == "balanced"
    assert params["clasificador__random_state"] == SEED
    assert params["preprocesado__bmi_strategy"] == BMI_STRATEGY


def test_build_baseline_es_clonable():
    original = build_baseline(bmi_strategy="age_tree", class_weight=None)
    copy = clone(original)
    assert copy.get_params()["preprocesado__bmi_strategy"] == "age_tree"
    assert copy.get_params()["clasificador__class_weight"] is None


def test_el_preprocesado_se_ajusta_dentro_del_pipeline(training_frame):
    X, y = training_frame
    model = fit_baseline(build_baseline(bmi_strategy="median"), X.iloc[:200], y[:200])
    assert model.named_steps["preprocesado"].bmi_median_ == pytest.approx(
        float(np.median(X.iloc[:200]["bmi"].dropna()))
    )


def test_el_equilibrado_mejora_el_recall(training_frame):
    X, y = training_frame
    scores = {}
    for weight in ("balanced", None):
        model = fit_baseline(build_baseline(bmi_strategy="median", class_weight=weight), X, y)
        scores[weight] = evaluate(model, X, y)["recall"]
    assert scores["balanced"] > scores[None]


def test_sin_convergencia_es_un_error(training_frame):
    X, y = training_frame
    with pytest.raises(ValueError, match="convergencia"):
        fit_baseline(build_baseline(bmi_strategy="median", max_iter=1), X, y)


# --- 3.1 Datos ---------------------------------------------------------------------


def test_load_groups_respeta_los_tamanos_del_manifiesto(dataset):
    groups = load_groups(*dataset)
    assert len(groups["train"][0]) == 240
    assert len(groups["validation"][0]) == 80


def test_load_groups_no_entrega_el_grupo_de_test(dataset):
    assert set(load_groups(*dataset)) == {"train", "validation"}


def test_load_groups_separa_el_resultado_de_los_predictores(dataset):
    (X, y), _ = load_groups(*dataset)["train"], None
    assert "stroke" not in X.columns
    assert set(np.unique(y)) == {0, 1}


def test_un_csv_que_no_corresponde_al_manifiesto_se_rechaza(dataset, tmp_path):
    csv_path, manifest_path = dataset
    altered = synthetic_patients()
    altered.loc[0, "age"] = 44.4
    other = write_csv(altered, tmp_path / "altered.csv")
    with pytest.raises(ValueError, match="manifiesto"):
        load_groups(other, manifest_path)


# --- 3.2 Ejecución -----------------------------------------------------------------


def test_run_baseline_es_reproducible(dataset):
    assert run_baseline(*dataset) == run_baseline(*dataset)


def test_run_baseline_informa_de_las_filas_usadas(dataset):
    result = run_baseline(*dataset)
    assert set(METRICS) <= set(result)
    assert result["n_train"] == 240
    assert result["n_validation"] == 80


def test_alterar_el_grupo_de_test_no_cambia_las_metricas(dataset, tmp_path):
    csv_path, manifest_path = dataset
    reserved = create_split(csv_path, manifest_path)["indices"]["test"]
    altered = synthetic_patients()
    altered.loc[reserved, "age"] = 19.0
    altered.loc[reserved, "avg_glucose_level"] = 300.0
    altered.loc[reserved, "bmi"] = 99.9
    altered.loc[reserved, "smoking_status"] = "smokes"
    other_csv = write_csv(altered, tmp_path / "poisoned.csv")
    other_manifest = tmp_path / "splits" / "poisoned.json"
    assert (
        create_split(other_csv, other_manifest)["indices"]
        == create_split(csv_path, manifest_path)["indices"]
    ), "los índices deben coincidir para que la comparación tenga sentido"
    assert run_baseline(other_csv, other_manifest) == run_baseline(csv_path, manifest_path)


def test_run_baseline_no_escribe_archivos(dataset, tmp_path):
    before = sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*"))
    run_baseline(*dataset)
    assert sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*")) == before


def test_el_comando_imprime_las_cinco_metricas(dataset, capsys):
    csv_path, manifest_path = dataset
    assert main(["--csv", str(csv_path), "--manifest", str(manifest_path)]) == 0
    output = capsys.readouterr().out
    for name in METRICS:
        assert name in output
    assert "240" in output and "80" in output


def test_el_comando_devuelve_1_ante_un_error(tmp_path, capsys):
    code = main(["--csv", str(tmp_path / "ausente.csv"), "--manifest", str(tmp_path / "m.json")])
    assert code == 1
    assert capsys.readouterr().err.strip().startswith("Error:")


# --- Evaluación compartida entre modelos (revisión de David en #69) ------------------


def test_evaluate_acepta_la_salida_de_keras():
    """Mismas métricas con predict_proba de dos columnas y con predict de una."""
    scores = [0.1, 0.9, 0.4, 0.6]
    labels = [0, 1, 0, 1]
    assert evaluate(KerasLikeModel(scores), None, labels) == pytest.approx(
        evaluate(FakeModel(scores), None, labels)
    )


def test_compute_metrics_no_necesita_un_modelo():
    """La función común recibe probabilidades, así que no depende de ninguna interfaz."""
    result = compute_metrics([0, 1, 0, 1], [0.1, 0.9, 0.4, 0.6])
    assert set(result) == set(METRICS)
    assert result["recall"] == 1.0


def test_positive_probabilities_unifica_las_dos_interfaces():
    scores = [0.2, 0.8, 0.5]
    desde_sklearn = positive_probabilities(FakeModel(scores), None)
    desde_keras = positive_probabilities(KerasLikeModel(scores), None)
    assert desde_sklearn == pytest.approx(desde_keras, abs=1e-7)


def test_un_modelo_sin_interfaz_de_probabilidad_falla():
    with pytest.raises(ValueError, match="predict_proba ni predict"):
        positive_probabilities(object(), None)


def test_una_salida_de_dos_unidades_no_se_interpreta_sola():
    class DosUnidades:
        def predict(self, X):
            return np.array([[0.7, 0.3], [0.2, 0.8]])

    with pytest.raises(ValueError, match="una sola columna"):
        positive_probabilities(DosUnidades(), None)


def test_compute_metrics_rechaza_salidas_sin_sigmoide():
    """Logits en lugar de probabilidades: error explícito, no métricas sin sentido."""
    with pytest.raises(ValueError, match="entre 0 y 1"):
        compute_metrics([0, 1, 0], [-2.5, 3.1, 0.4])


def test_compute_metrics_exige_una_probabilidad_por_paciente():
    with pytest.raises(ValueError, match="longitudes"):
        compute_metrics([0, 1, 0], [0.1, 0.9])
