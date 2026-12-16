"""Umbral de #17: exclusivamente pacientes sintéticos, sin red ni CSV real.

El grupo de test solo aparece para comprobar que no influye en el umbral elegido.
"""

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.baseline import METRICS, THRESHOLD, compute_metrics, evaluate
from src.preprocess import CATEGORIES
from src.split import SEED, create_split
from src.threshold import (
    MIN_PRECISION,
    PRECISION_GRID,
    choose_threshold,
    main,
    precision_recall_points,
    precision_recall_table,
    publishable_threshold,
    run_threshold,
)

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
    """Mismo generador que #16: riesgo creciente con edad y glucosa, con solapamiento."""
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


class FakeModel:
    def __init__(self, probabilities):
        self.probabilities = np.asarray(probabilities, dtype=float)

    def predict_proba(self, X):
        return np.column_stack([1.0 - self.probabilities, self.probabilities])


# --- 1.1 Selección -----------------------------------------------------------------


def test_devuelve_umbral_minimo_aplicado_y_las_cinco_metricas():
    y = [0, 0, 1, 1]
    p = [0.1, 0.4, 0.6, 0.9]
    result = choose_threshold(y, p, min_precision=0.5)
    assert set(result) == set(METRICS) | {
        "published_threshold",
        "min_precision",
        "n_positives",
    }
    assert result["min_precision"] == 0.5
    assert result["n_positives"] == 2


def test_el_umbral_devuelto_reproduce_sus_propias_metricas():
    """Sin esto, la selección podría informar un umbral y unas métricas de otro punto."""
    y = [0, 0, 0, 1, 1, 0, 1, 0]
    p = [0.05, 0.2, 0.3, 0.45, 0.7, 0.75, 0.9, 0.1]
    result = choose_threshold(y, p, min_precision=0.4)
    recomputed = compute_metrics(y, p, threshold=result["threshold"])
    for metric in METRICS:
        assert result[metric] == pytest.approx(recomputed[metric])


def test_entre_empates_de_recall_elige_la_mayor_precision():
    """Requisito del contrato: sin desempate se tomaría el umbral más bajo, peor en precisión.

    Con estas probabilidades, 0.5 y 0.7 capturan los dos positivos; 0.7 descarta un negativo.
    """
    y = [0, 1, 0, 1]
    p = [0.2, 0.55, 0.6, 0.75]
    result = choose_threshold(y, p, min_precision=0.5)
    assert result["recall"] == 1.0
    assert result["threshold"] == pytest.approx(0.55)
    assert result["precision"] == pytest.approx(2 / 3)


def test_minimo_inalcanzable_falla_nombrando_el_minimo():
    with pytest.raises(ValueError, match="0.9"):
        choose_threshold([0, 0, 0, 1], [0.9, 0.9, 0.9, 0.9], min_precision=0.9)


def test_no_devuelve_el_mejor_esfuerzo_cuando_el_minimo_no_se_alcanza():
    with pytest.raises(ValueError):
        choose_threshold([0] * 19 + [1], [0.5] * 20, min_precision=0.5)


def test_minimo_de_precision_fuera_de_rango_se_rechaza():
    for invalid in (-0.1, 1.5, float("nan")):
        with pytest.raises(ValueError, match="mínimo de precisión"):
            choose_threshold([0, 1], [0.2, 0.8], min_precision=invalid)


def test_sin_positivos_se_rechaza_en_lugar_de_inventar_umbral():
    with pytest.raises(ValueError, match="positivo"):
        choose_threshold([0, 0, 0], [0.1, 0.5, 0.9], min_precision=0.1)


def test_probabilidad_igual_al_umbral_cuenta_como_positiva():
    result = choose_threshold([0, 1], [0.3, 0.6], min_precision=0.5)
    assert compute_metrics([0, 1], [0.3, 0.6], threshold=result["threshold"])["recall"] == 1.0


# --- 1.2 El valor por omisión no cambia ---------------------------------------------


def test_elegir_un_umbral_no_cambia_el_predeterminado():
    """Acuerdo del equipo del 15/12 y premisa del spec propuesto de #18."""
    y = [0, 0, 1, 1]
    p = [0.1, 0.4, 0.6, 0.9]
    choose_threshold(y, p, min_precision=0.5)
    assert THRESHOLD == 0.5
    assert evaluate(FakeModel(p), None, y)["threshold"] == 0.5


def test_el_umbral_elegido_no_es_el_predeterminado_en_este_caso():
    """Si coincidieran, el test anterior pasaría por casualidad y no probaría nada."""
    result = choose_threshold([0, 1, 0, 1], [0.2, 0.55, 0.6, 0.75], min_precision=0.5)
    assert result["threshold"] == pytest.approx(0.55)
    assert result["threshold"] != THRESHOLD


# --- 2.1 Curva ----------------------------------------------------------------------


def test_la_tabla_cubre_la_rejilla_declarada():
    y = [0, 0, 0, 1, 1, 0, 1, 0]
    p = [0.05, 0.2, 0.3, 0.45, 0.7, 0.75, 0.9, 0.1]
    table = precision_recall_table(y, p)
    assert [row["min_precision"] for row in table] == list(PRECISION_GRID)


def test_la_tabla_omite_los_minimos_inalcanzables_sin_fallar():
    y = [0] * 19 + [1]
    p = [0.5] * 20
    table = precision_recall_table(y, p, grid=(0.05, 0.95))
    assert [row["min_precision"] for row in table] == [0.05]


def test_cada_fila_de_la_tabla_coincide_con_elegir_ese_minimo():
    y = [0, 0, 0, 1, 1, 0, 1, 0]
    p = [0.05, 0.2, 0.3, 0.45, 0.7, 0.75, 0.9, 0.1]
    for row in precision_recall_table(y, p, grid=(0.3, 0.5)):
        chosen = choose_threshold(y, p, min_precision=row["min_precision"])
        assert row["threshold"] == pytest.approx(chosen["threshold"])
        assert row["recall"] == pytest.approx(chosen["recall"])


def test_la_tabla_cuenta_los_positivos_detectados():
    y = [0, 1, 1, 1]
    p = [0.1, 0.6, 0.7, 0.8]
    row = precision_recall_table(y, p, grid=(0.5,))[0]
    assert row["detected"] == 3
    assert row["n_positives"] == 3


# --- 3.1 Datos y ejecución ----------------------------------------------------------


def test_run_threshold_elige_solo_con_validacion(dataset):
    csv_path, manifest_path = dataset
    result = run_threshold(csv_path, manifest_path)
    assert set(METRICS) <= set(result)
    assert result["min_precision"] == MIN_PRECISION
    assert 0.0 <= result["threshold"] <= 1.0


def test_dos_ejecuciones_dan_el_mismo_umbral(dataset):
    csv_path, manifest_path = dataset
    first = run_threshold(csv_path, manifest_path)
    second = run_threshold(csv_path, manifest_path)
    assert first == second


def test_alterar_el_grupo_de_test_no_cambia_el_umbral(dataset, tmp_path):
    """Mismo patron que #16: se envenenan las filas reservadas y el umbral no se mueve."""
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
    ), "los indices deben coincidir para que la comparacion tenga sentido"
    assert run_threshold(other_csv, other_manifest) == run_threshold(csv_path, manifest_path)


def test_no_escribe_archivos(dataset, tmp_path):
    csv_path, manifest_path = dataset
    before = sorted(path.name for path in tmp_path.rglob("*"))
    run_threshold(csv_path, manifest_path)
    assert sorted(path.name for path in tmp_path.rglob("*")) == before


# --- 4 Comando ----------------------------------------------------------------------


def test_main_imprime_umbral_minimo_y_tabla(dataset, capsys):
    csv_path, manifest_path = dataset
    code = main(["--csv", str(csv_path), "--manifest", str(manifest_path)])
    salida = capsys.readouterr().out
    assert code == 0
    assert "umbral" in salida.lower()
    assert "0.13" in salida or "min_precision" in salida.lower()


def test_main_repite_la_misma_salida(dataset, capsys):
    csv_path, manifest_path = dataset
    argv = ["--csv", str(csv_path), "--manifest", str(manifest_path)]
    main(argv)
    first = capsys.readouterr().out
    main(argv)
    assert capsys.readouterr().out == first


def test_main_falla_sin_imprimir_metricas_si_el_minimo_es_inalcanzable(dataset, capsys):
    csv_path, manifest_path = dataset
    code = main(
        ["--csv", str(csv_path), "--manifest", str(manifest_path), "--min-precision", "0.99"]
    )
    assert code == 1
    assert "roc_auc" not in capsys.readouterr().out


# --- Revisión de David en la #76 -----------------------------------------------------


def test_el_umbral_publicado_reproduce_sus_propias_metricas():
    """Lo pidió David: aplicar el valor publicado debe dar lo que la tabla anuncia.

    Redondear a ciegas pierde pacientes. Con probabilidades que caen justo por debajo de un
    corte a cuatro decimales, 0.4269 deja fuera a quien el umbral completo incluía.
    """
    y = [0, 1, 0, 1, 0, 1]
    p = [0.1, 0.42687126994, 0.2, 0.9, 0.3, 0.5]
    chosen = choose_threshold(y, p, min_precision=0.4)
    measured = compute_metrics(y, p, threshold=chosen["published_threshold"])
    for metric in ("recall", "precision", "f1"):
        assert measured[metric] == chosen[metric]


def test_cada_fila_publicada_reproduce_sus_metricas():
    y = [0, 0, 0, 1, 1, 0, 1, 0, 1, 0]
    p = [0.05, 0.2, 0.30001, 0.300014, 0.70002, 0.75, 0.90003, 0.1, 0.42687127, 0.5]
    for row in precision_recall_table(y, p, grid=(0.3, 0.4, 0.5)):
        measured = compute_metrics(y, p, threshold=row["published_threshold"])
        for metric in ("recall", "precision", "f1"):
            assert measured[metric] == row[metric], row["min_precision"]


def test_el_umbral_publicado_respeta_el_minimo_de_precision():
    """El caso que David encontró: el valor publicado incumplía su propio mínimo."""
    y = [0, 1, 0, 1, 0, 0, 1, 0]
    p = [0.59866023, 0.598660231, 0.2, 0.9, 0.1, 0.3, 0.7, 0.4]
    chosen = choose_threshold(y, p, min_precision=0.5)
    measured = compute_metrics(y, p, threshold=chosen["published_threshold"])
    assert measured["precision"] >= 0.5


def test_publishable_threshold_usa_los_decimales_minimos():
    y = [0, 1, 1]
    p = [0.1, 0.8, 0.9]
    assert publishable_threshold(0.8, y, p) == 0.8


def test_etiquetas_fraccionarias_se_rechazan():
    """np.asarray(y, dtype=int) convertía [0.2, 1.8] en [0, 1] sin avisar."""
    with pytest.raises(ValueError, match="fraccionarios"):
        choose_threshold([0.2, 1.8, 0.4, 1.6], [0.1, 0.9, 0.2, 0.8], min_precision=0.5)


def test_etiquetas_fuera_de_cero_y_uno_se_rechazan():
    with pytest.raises(ValueError, match="0 o 1"):
        choose_threshold([0, 2, 1], [0.1, 0.9, 0.5], min_precision=0.1)


def test_etiquetas_no_finitas_se_rechazan():
    with pytest.raises(ValueError, match="no finitos"):
        choose_threshold([0, float("nan"), 1], [0.1, 0.5, 0.9], min_precision=0.1)


def test_etiquetas_booleanas_se_aceptan():
    """True y False son 0 y 1 sin ambigüedad: se admiten, no se rechazan por tipo."""
    result = choose_threshold([False, True, True], [0.1, 0.8, 0.9], min_precision=0.5)
    assert result["n_positives"] == 2


def test_la_curva_completa_tiene_un_punto_por_umbral():
    """La tabla resume cinco mínimos; la curva es otra cosa y #17 pide la curva."""
    y = [0, 0, 1, 0, 1, 1, 0, 1]
    p = [0.05, 0.2, 0.35, 0.4, 0.6, 0.75, 0.8, 0.95]
    points = precision_recall_points(y, p)
    assert len(points) == len(set(p))
    assert len(points) > len(precision_recall_table(y, p))


def test_la_curva_completa_coincide_con_las_metricas_en_cada_punto():
    y = [0, 0, 1, 0, 1, 1, 0, 1]
    p = [0.05, 0.2, 0.35, 0.4, 0.6, 0.75, 0.8, 0.95]
    for point in precision_recall_points(y, p):
        measured = compute_metrics(y, p, threshold=point["threshold"])
        assert measured["recall"] == pytest.approx(point["recall"])
        assert measured["precision"] == pytest.approx(point["precision"])


def test_la_curva_no_selecciona_ningun_umbral():
    y = [0, 1, 0, 1]
    p = [0.2, 0.55, 0.6, 0.75]
    assert "min_precision" not in precision_recall_points(y, p)[0]


def test_main_con_curve_imprime_la_curva_entera(dataset, capsys):
    csv_path, manifest_path = dataset
    argv = ["--csv", str(csv_path), "--manifest", str(manifest_path)]
    assert main(argv + ["--curve"]) == 0
    con_curva = capsys.readouterr().out
    assert main(argv) == 0
    sin_curva = capsys.readouterr().out
    assert "curva precision-recall" in con_curva
    assert len(con_curva.splitlines()) > len(sin_curva.splitlines()) + 50


def test_main_imprime_el_umbral_completo(dataset, capsys):
    """El umbral de la cabecera debe poder copiarse; el redondeo a cuatro no sirve."""
    csv_path, manifest_path = dataset
    main(["--csv", str(csv_path), "--manifest", str(manifest_path)])
    assert "umbral completo:" in capsys.readouterr().out


def test_main_anuncia_el_minimo_sin_perder_decimales(dataset, capsys):
    """Con --min-precision 0.135 se aplicaba 0.135 pero se anunciaba 0.14.

    La salida parecia incumplir su propia condicion: precision obtenida 0.1366 frente a un
    minimo anunciado de 0.14. Detectado por David al revisar la #76.
    """
    csv_path, manifest_path = dataset
    main(["--csv", str(csv_path), "--manifest", str(manifest_path), "--min-precision", "0.135"])
    salida = capsys.readouterr().out
    assert "0.135" in salida
    assert "min_precision 0.14 " not in salida


def test_el_minimo_anunciado_no_supera_al_aplicado(dataset, capsys):
    """Ningun minimo impreso puede ser mayor que el que de verdad se aplico."""
    csv_path, manifest_path = dataset
    for value in ("0.135", "0.1234", "0.2"):
        main(["--csv", str(csv_path), "--manifest", str(manifest_path), "--min-precision", value])
        assert value in capsys.readouterr().out, value
