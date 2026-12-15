"""Contrato de #13: exclusivamente datos sintéticos, sin red ni CSV real."""

import copy
import pickle
import warnings
from statistics import fmean, median, pstdev

import numpy as np
import pandas as pd
import pytest
from sklearn.base import clone
from sklearn.exceptions import NotFittedError
from sklearn.model_selection import KFold

from src.preprocess import CATEGORIES, build_preprocessor
from src.split import create_split, load_split


def patients(n=4):
    """Fixture independiente del catálogo de producción para detectar discrepancias."""
    categories = {
        "gender": ["Female", "Male", "Other"],
        "ever_married": ["No", "Yes"],
        "work_type": ["Govt_job", "Never_worked", "Private", "Self-employed", "children"],
        "Residence_type": ["Rural", "Urban"],
        "smoking_status": ["Unknown", "formerly smoked", "never smoked", "smokes"],
    }
    return pd.DataFrame(
        {
            "age": [10.0 + i % 70 for i in range(n)],
            "avg_glucose_level": [90.0 + i % 20 for i in range(n)],
            "bmi": [20.0 + i % 10 for i in range(n)],
            "hypertension": [i % 2 for i in range(n)],
            "heart_disease": [0] * n,
            **{
                name: [values[i % len(values)] for i in range(n)]
                for name, values in categories.items()
            },
        }
    )


def raw_continuous(preprocessor, output):
    return preprocessor.scaler_.inverse_transform(output[:, :3])


@pytest.mark.parametrize("problem", ["stroke", "extra", "missing", "duplicate", "empty", "list"])
def test_schema_error_is_specific(problem):
    x = patients()
    if problem == "stroke":
        x["stroke"] = 0
        reason = "stroke"
    elif problem == "extra":
        x["unrelated"] = 0
        reason = "adicionales"
    elif problem == "missing":
        x = x.drop(columns="gender")
        reason = "gender"
    elif problem == "duplicate":
        x = pd.concat([x, x[["age"]]], axis=1)
        reason = "duplicad"
    elif problem == "empty":
        x = x.iloc[:0]
        reason = "vacía"
    else:
        x = x.to_numpy()
        reason = "DataFrame"
    with pytest.raises(ValueError, match=reason):
        build_preprocessor().fit(x)


@pytest.mark.parametrize(
    "column", ["age", "avg_glucose_level", "bmi", "hypertension", "heart_disease"]
)
@pytest.mark.parametrize("value", [True, "20", np.inf, -np.inf, -1, [], complex(1, 2)])
def test_invalid_numeric_does_not_expose_patient(column, value):
    x = patients().astype({column: object})
    x["id"] = "SYNTHETIC_PRIVATE_ID"
    x.at[0, column] = value
    with pytest.raises(ValueError, match=column) as error:
        build_preprocessor().fit(x)
    assert "SYNTHETIC_PRIVATE_ID" not in str(error.value)


@pytest.mark.parametrize(
    "column",
    [
        "age",
        "avg_glucose_level",
        "hypertension",
        "heart_disease",
        *patients().select_dtypes("str").columns,
    ],
)
def test_missing_outside_bmi_rejected(column):
    x = patients().astype({column: object})
    x.at[0, column] = None
    with pytest.raises(ValueError, match=column):
        build_preprocessor().fit(x)


@pytest.mark.parametrize(
    "column,value",
    [("bmi", 0), ("avg_glucose_level", 0), ("hypertension", 2), ("heart_disease", 0.5)],
)
def test_numeric_domain(column, value):
    x = patients().astype({column: object})
    x.at[0, column] = value
    with pytest.raises(ValueError, match=column):
        build_preprocessor().fit(x)


def test_catalogue_and_output_are_independent_of_observed_values():
    x = patients(60)
    p = build_preprocessor().fit(x)
    result = p.transform(x)
    expected_names = [
        "age",
        "avg_glucose_level",
        "bmi",
        "hypertension",
        "heart_disease",
        "bmi_missing",
    ]
    for column in ["gender", "ever_married", "work_type", "Residence_type", "smoking_status"]:
        allowed = sorted(x[column].unique())
        assert list(CATEGORIES[column]) == allowed
        expected_names.extend(f"{column}__{value}" for value in allowed)
    assert list(p.get_feature_names_out()) == expected_names
    assert result.shape == (60, 22)
    assert result.dtype == np.float32
    assert np.isfinite(result).all()
    for i, row in x.iterrows():
        for column in CATEGORIES:
            for value in CATEGORIES[column]:
                assert result[i, expected_names.index(f"{column}__{value}")] == (
                    row[column] == value
                )


@pytest.mark.parametrize(
    "column,value",
    [
        ("work_type", "Govt_jov"),
        ("Residence_type", "urban"),
        ("gender", "Male "),
        ("smoking_status", ""),
        ("gender", ["Female"]),
    ],
)
def test_category_outside_catalogue(column, value):
    x = patients().astype({column: object})
    x.at[0, column] = value
    with pytest.raises(ValueError, match=column):
        build_preprocessor().fit(x)


def test_allowed_but_unseen_warns_once_per_column_and_call():
    x = patients(60)
    x["gender"] = "Female"
    p = build_preprocessor().fit(x)
    before = pickle.dumps(p)
    future = x.iloc[:3].copy()
    future["gender"] = ["Other", "Male", "Other"]
    for _ in range(2):
        with pytest.warns(UserWarning, match="gender.*no observadas") as captured:
            result = p.transform(future)
        assert len(captured) == 1
        assert result[0, list(p.get_feature_names_out()).index("gender__Other")] == 1
        assert pickle.dumps(p) == before


@pytest.mark.parametrize("strategy", ["median", "age_tree"])
@pytest.mark.parametrize("missing", [None, np.nan, pd.NA])
def test_median_indicator_and_scaling_independent_oracle(missing, strategy):
    x = patients().astype({"bmi": object})
    x["bmi"] = [20, 30, 40, missing]
    x["id"] = ["discarded"] * 4
    before = x.copy(deep=True)
    p = build_preprocessor(strategy).fit(x)
    output = p.transform(x)
    expected = x[["age", "avg_glucose_level"]].to_numpy().tolist()
    for i, imputed in enumerate([20, 30, 40, 30]):
        expected[i].append(imputed)
    for j in range(3):
        values = [row[j] for row in expected]
        mean, scale = fmean(values), pstdev(values) or 1
        np.testing.assert_allclose(output[:, j], [(v - mean) / scale for v in values], atol=1e-6)
    np.testing.assert_array_equal(output[:, 3:5], x[["hypertension", "heart_disease"]])
    np.testing.assert_array_equal(output[:, 5], [0, 0, 0, 1])
    pd.testing.assert_frame_equal(x, before)
    np.testing.assert_array_equal(p.transform(x[x.columns[::-1]]), output)


def test_future_missing_constant_scaling_and_overflow():
    x = patients(60)
    x[["age", "bmi", "avg_glucose_level"]] = [30.0, 25.0, 100.0]
    p = build_preprocessor().fit(x)
    future = x.iloc[:1].copy()
    future["bmi"] = np.nan
    future["age"] = 35.0
    result = p.transform(future)
    np.testing.assert_array_equal(result[0, :3], [5, 0, 0])
    assert result[0, 5] == 1
    future["age"] = 1e100
    with pytest.raises(ValueError, match="float32"):
        p.transform(future)


def test_all_missing_fails_and_bad_strategy_is_explicit():
    x = patients()
    x["bmi"] = np.nan
    with pytest.raises(ValueError, match="bmi.*conocido"):
        build_preprocessor().fit(x)
    with pytest.raises(ValueError, match="bmi_strategy"):
        build_preprocessor("typo").fit(patients())


@pytest.mark.parametrize("strategy", ["median", "age_tree"])
def test_sklearn_interface_and_trusted_roundtrip(tmp_path, strategy):
    x = age_bands() if strategy == "age_tree" else patients(60)
    x["id"] = "SYNTHETIC_ID_NOT_TO_PERSIST"
    p = build_preprocessor(strategy)
    with pytest.raises(NotFittedError):
        p.transform(x)
    with pytest.raises(NotFittedError):
        p.get_feature_names_out()
    output = p.fit_transform(x, np.arange(len(x)))
    before = pickle.dumps(p)
    assert b"SYNTHETIC_ID_NOT_TO_PERSIST" not in before
    duplicate = clone(p)
    with pytest.raises(NotFittedError):
        duplicate.transform(x)
    np.testing.assert_array_equal(duplicate.fit_transform(x), output)
    file = tmp_path / "own-trusted-preprocessor.pkl"
    file.write_bytes(before)
    restored = pickle.loads(file.read_bytes())
    np.testing.assert_array_equal(restored.transform(x), output)
    assert pickle.dumps(p) == before
    assert not any(isinstance(v, pd.DataFrame) for v in vars(p).values())


@pytest.mark.parametrize("strategy", ["median", "age_tree"])
def test_shared_synthetic_reserve_is_selected_before_fit(tmp_path, strategy):
    frame = patients(300)
    frame["stroke"] = [int(i % 10 == 0) for i in range(len(frame))]
    csv = tmp_path / "synthetic.csv"
    dest = tmp_path / "split.json"
    frame.to_csv(csv, index=False)
    create_split(csv, dest)
    manifest = load_split(csv, dest)
    before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in (csv, dest)]
    train = manifest["indices"]["train"]
    reserved = manifest["indices"]["validation"] + manifest["indices"]["test"]
    original = frame.drop(columns="stroke")
    p = build_preprocessor(strategy).fit(original.iloc[train])
    changed = original.copy()
    changed.loc[reserved, ["age", "bmi"]] = [999999.0, 100000.0]
    assert median(changed["bmi"]) != median(changed.iloc[train]["bmi"])
    other = build_preprocessor(strategy).fit(changed.iloc[train])
    np.testing.assert_array_equal(p.scaler_.mean_, other.scaler_.mean_)
    np.testing.assert_array_equal(p.scaler_.scale_, other.scaler_.scale_)
    assert p.bmi_median_ == other.bmi_median_ == median(original.iloc[train]["bmi"])
    assert p.bmi_groups_ == other.bmi_groups_
    assert p.bmi_search_ == other.bmi_search_
    np.testing.assert_array_equal(p.get_feature_names_out(), other.get_feature_names_out())
    assert before == [(p.read_bytes(), p.stat().st_mtime_ns) for p in (csv, dest)]


def age_bands():
    x = patients(151)
    x["age"] = np.r_[np.linspace(10, 20, 75), np.linspace(50, 70, 76)]
    x["bmi"] = np.r_[np.full(75, 20.0), np.full(76, 40.0)]
    return x


def test_internal_mae_uses_only_hidden_predictions_and_case_weighting():
    x = patients(11)
    x["bmi"] = [2.0**i for i in range(len(x))]
    errors = []
    fold_means = []
    for train, hidden in KFold(5, shuffle=True, random_state=42).split(x):
        fitted_median = median(x.iloc[train]["bmi"])
        fold = [abs(float(value) - fitted_median) for value in x.iloc[hidden]["bmi"]]
        errors.extend(fold)
        fold_means.append(fmean(fold))
    expected = fmean(errors)
    assert expected != pytest.approx(fmean(fold_means))
    p = build_preprocessor("age_tree").fit(x)
    assert p.bmi_search_["candidate_mae"] == pytest.approx(dict.fromkeys([1, 2, 3, 4, 5], expected))


def test_age_groups_reproducibility_boundaries_and_available_bmi():
    x = age_bands()
    p = build_preprocessor("age_tree").fit(x)
    other = build_preprocessor("age_tree").fit(x)
    assert p.bmi_groups_ == other.bmi_groups_
    assert p.bmi_search_ == other.bmi_search_
    assert p.bmi_search_["selected_max_leaf_nodes"] == 2
    assert p.bmi_search_["effective_group_count"] == 2
    assert p.bmi_search_["candidate_mae"][2] == 0
    assert p.bmi_search_["candidate_mae"][1] > 0
    assert len(p.bmi_groups_) == 2
    assert all(group["support"] >= 30 for group in p.bmi_groups_)
    cut = p.bmi_groups_[0]["upper"]
    future = x.iloc[:5].copy()
    future["age"] = [0, cut, np.nextafter(cut, np.inf), 1000, 15]
    future["bmi"] = [np.nan, np.nan, np.nan, np.nan, 99]
    before = pickle.dumps(p)
    out = p.transform(future)
    np.testing.assert_allclose(raw_continuous(p, out)[:, 2], [20, 20, 40, 40, 99], atol=1e-5)
    np.testing.assert_array_equal(out[:, 5], [1, 1, 1, 1, 0])
    assert pickle.dumps(p) == before


def test_hidden_bmi_cannot_enter_its_fold_fit(monkeypatch):
    import src.preprocess as module

    x = age_bands()
    original = module._fit_age_tree
    calls = []

    def spy(age, bmi, leaves):
        calls.append((age.copy(), bmi.copy(), leaves))
        return original(age, bmi, leaves)

    monkeypatch.setattr(module, "_fit_age_tree", spy)
    age = x["age"].to_numpy()
    bmi = x["bmi"].to_numpy()
    module._evaluate_imputers(age, bmi)
    first = copy.deepcopy(calls[:4])
    hidden = next(KFold(5, shuffle=True, random_state=42).split(age))[1]
    changed = bmi.copy()
    changed[hidden] = 99999
    calls.clear()
    module._evaluate_imputers(age, changed)
    assert len(first) == len(calls[:4]) == 4
    for (a, b, leaves), (a2, b2, leaves2) in zip(first, calls[:4], strict=True):
        np.testing.assert_array_equal(a, a2)
        np.testing.assert_array_equal(b, b2)
        assert leaves == leaves2
        assert 99999 not in b2


@pytest.mark.parametrize("kind", ["few", "support", "constant_age", "constant_bmi"])
def test_age_fallback_records_reason_and_never_invents_cv(kind):
    x = patients(4 if kind == "few" else 90)
    if kind == "support":
        x = x.iloc[:40]
    elif kind == "constant_age":
        x["age"] = 30
    elif kind == "constant_bmi":
        x["bmi"] = 25
    p = build_preprocessor("age_tree").fit(x)
    assert p.bmi_groups_ == ()
    assert p.bmi_search_["selected_max_leaf_nodes"] == 1
    assert p.bmi_search_["effective_group_count"] == 1
    assert p.bmi_search_["reason"] == (
        "muestra insuficiente" if kind == "few" else "sin mejora interna"
    )
    assert bool(p.bmi_search_["candidate_mae"]) == (kind != "few")
    future = x.iloc[:1].copy()
    future["bmi"] = None
    assert raw_continuous(p, p.transform(future))[0, 2] == pytest.approx(median(x["bmi"]))


def test_selection_tolerance_and_simpler_tie():
    from src.preprocess import _choose_max_leaves

    assert _choose_max_leaves({1: 10, 2: 9, 3: 9 - 5e-13, 4: 9, 5: 9}) == 2
    assert _choose_max_leaves({1: 10, 2: 10 - 5e-13, 3: 10, 4: 10, 5: 10}) == 1
    assert _choose_max_leaves({1: 10, 2: 9, 3: 8, 4: 9, 5: 9}) == 3


@pytest.mark.parametrize("effective_groups", [1, 2])
def test_final_group_diagnostic_distinguishes_selected_maximum(monkeypatch, effective_groups):
    import src.preprocess as module

    x = patients(90) if effective_groups == 1 else age_bands()
    if effective_groups == 1:
        x["age"] = 30.0
    reached = []

    def selected_by_simulated_scores(age, bmi):
        reached.append((len(age), len(bmi)))
        return {1: 2.0, 2: 1.8, 3: 1.6, 4: 1.4, 5: 1.0}

    # Solo se simula la selección: el reajuste posterior usa el árbol real y datos válidos.
    monkeypatch.setattr(module, "_evaluate_imputers", selected_by_simulated_scores)
    p = build_preprocessor("age_tree").fit(x)
    assert reached == [(len(x), len(x))]
    assert p.bmi_search_["selected_max_leaf_nodes"] == 5
    assert len(p.bmi_groups_) == effective_groups
    assert p.bmi_search_["reason"] == (
        "reajuste final sin división" if effective_groups == 1 else "menor MAE interno"
    )
    assert p.bmi_search_["effective_group_count"] == effective_groups
    future = x.iloc[:2].copy()
    future["age"] = [30.0, 30.0] if effective_groups == 1 else [15.0, 65.0]
    future["bmi"] = np.nan
    expected = [median(x["bmi"])] * 2 if effective_groups == 1 else [20.0, 40.0]
    np.testing.assert_allclose(raw_continuous(p, p.transform(future))[:, 2], expected, atol=1e-5)


def test_general_median_reports_one_effective_group():
    p = build_preprocessor("median").fit(patients(60))
    assert p.bmi_groups_ == ()
    assert p.bmi_search_["selected_max_leaf_nodes"] == 1
    assert p.bmi_search_["effective_group_count"] == 1


def test_warning_filters_and_explicit_capture_per_transform():
    x = patients(60)
    x["gender"] = "Female"
    p = build_preprocessor().fit(x)
    future = x.iloc[:1].copy()
    future["gender"] = "Other"
    with warnings.catch_warnings(record=True) as visible:
        warnings.simplefilter("default", UserWarning)
        for _ in range(3):
            warnings.warn("Advertencia sintética repetida", UserWarning, stacklevel=1)
    assert len(visible) == 1
    # Las bibliotecas pueden cambiar filtros entre transformaciones; no se presupone
    # cuántas vería stderr. Cada consulta se captura explícitamente y por separado.
    for _ in range(3):
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always", UserWarning)
            result = p.transform(future)
        assert len(captured) == 1
        assert result[0, list(p.get_feature_names_out()).index("gender__Other")] == 1


def test_age_fit_scales_after_imputing_and_counts_only_known_patients():
    x = age_bands()
    absent = x.iloc[:2].copy()
    absent["age"] = [15.0, 65.0]
    absent["bmi"] = np.nan
    x = pd.concat([x, absent], ignore_index=True)
    p = build_preprocessor("age_tree").fit(x)
    assert sum(group["support"] for group in p.bmi_groups_) == 151
    expected_bmi = [20.0] * 75 + [40.0] * 76 + [20.0, 40.0]
    assert p.scaler_.mean_[2] == pytest.approx(fmean(expected_bmi))
    assert p.scaler_.scale_[2] == pytest.approx(pstdev(expected_bmi))
    expected_scaled = [
        (value - fmean(expected_bmi)) / pstdev(expected_bmi) for value in expected_bmi
    ]
    np.testing.assert_allclose(p.transform(x)[:, 2], expected_scaled, atol=1e-6)


def test_transform_validation_and_failed_refit_do_not_change_state():
    x = patients(60)
    p = build_preprocessor().fit(x)
    before = pickle.dumps(p)
    bad = x.copy()
    bad["stroke"] = 0
    for operation in (p.fit, p.transform):
        with pytest.raises(ValueError, match="stroke"):
            operation(bad)
        assert pickle.dumps(p) == before
    names = p.get_feature_names_out()
    names[0] = "mutated"
    assert p.get_feature_names_out()[0] == "age"
    with pytest.raises(ValueError, match="input_features"):
        p.get_feature_names_out(["not-the-schema"])


def test_duplicate_row_indices_keep_original_order():
    x = patients(60)
    x.index = [1] * len(x)
    p = build_preprocessor().fit(x)
    np.testing.assert_array_equal(p.transform(x), p.transform(x.reset_index(drop=True)))


def test_nonfinite_variance_is_rejected_before_publishing_fit():
    x = patients()
    x["age"] = [1e200, 2e200, 1e200, 2e200]
    p = build_preprocessor()
    # La entrada es finita; el fallo debe ser la varianza desbordada, no el esquema.
    with np.errstate(over="ignore", invalid="ignore"), pytest.raises(ValueError, match="Escalas"):
        p.fit(x)
    with pytest.raises(NotFittedError):
        p.transform(patients())
