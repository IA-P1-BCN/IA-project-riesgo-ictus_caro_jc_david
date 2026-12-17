"""Reglas compartidas y frontera JSON: solo valores y pacientes inventados."""

import numpy as np
import pandas as pd
import pytest

from src import preprocess


@pytest.mark.parametrize("column,values", list(preprocess.CATEGORIES.items()))
def test_shared_value_validation_accepts_catalogue(column, values):
    for value in values:
        assert preprocess.validate_predictor_value(column, value) == value


@pytest.mark.parametrize(
    "column,value",
    [
        ("age", -1),
        ("age", True),
        ("age", "40"),
        ("age", None),
        ("avg_glucose_level", 0),
        ("bmi", 0),
        ("hypertension", 2),
        ("heart_disease", False),
        ("gender", "invented"),
        ("gender", pd.NA),
    ],
)
def test_shared_value_validation_rejects_invalid_values(column, value):
    with pytest.raises(ValueError):
        preprocess.validate_predictor_value(column, value)


def test_shared_value_validation_preserves_bmi_absence():
    assert np.isnan(preprocess.validate_predictor_value("bmi", None))
    assert preprocess.validate_predictor_value("age", 0) == 0
    assert preprocess.validate_predictor_value("hypertension", 1.0) == 1


def patient():
    return {
        "age": 50,
        "avg_glucose_level": 100,
        "bmi": None,
        "hypertension": 0,
        "heart_disease": 0,
        **{name: values[0] for name, values in preprocess.CATEGORIES.items()},
    }


def test_http_schema_requires_exact_fields_and_keeps_null():
    from api.schemas import Patient

    parsed = Patient.model_validate(patient())
    assert set(parsed.model_dump()) == set(preprocess.FEATURES)
    assert parsed.bmi is None
    assert Patient.model_json_schema()["required"] == list(preprocess.FEATURES)


@pytest.mark.parametrize("column", preprocess.FEATURES)
def test_http_schema_requires_every_field(column):
    from pydantic import ValidationError

    from api.schemas import Patient

    entry = patient()
    entry.pop(column)
    with pytest.raises(ValidationError):
        Patient.model_validate(entry)


@pytest.mark.parametrize(
    "column,value",
    [
        ("age", "50"),
        ("age", True),
        ("age", -1),
        ("bmi", 0),
        ("bmi", np.nan),
        ("bmi", np.inf),
        ("hypertension", True),
        ("heart_disease", "0"),
        ("avg_glucose_level", None),
        ("gender", "invented"),
    ],
)
def test_http_schema_rejects_bad_values(column, value):
    from pydantic import ValidationError

    from api.schemas import Patient

    with pytest.raises(ValidationError):
        Patient.model_validate({**patient(), column: value})


@pytest.mark.parametrize("column", ["id", "stroke", "threshold", "model_path"])
def test_http_schema_forbids_extras(column):
    from pydantic import ValidationError

    from api.schemas import Patient

    with pytest.raises(ValidationError):
        Patient.model_validate({**patient(), column: "PRIVATE_MARKER"})
