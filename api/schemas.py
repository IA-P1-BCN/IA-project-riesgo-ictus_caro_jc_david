"""Frontera HTTP; las reglas de los predictores viven en src.preprocess."""

import math
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictStr, create_model, field_validator

from src.preprocess import CATEGORIES, FEATURES, validate_predictor_value

Probability = Annotated[float, Field(strict=True, allow_inf_nan=False, ge=0, le=1)]
Number = Annotated[float, Field(strict=True, allow_inf_nan=False)]


class _Patient(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before", check_fields=False)
    @classmethod
    def validate_value(cls, value, info):
        validated = validate_predictor_value(info.field_name, value)
        if info.field_name not in CATEGORIES and value is not None:
            if not math.isfinite(validated):
                raise ValueError("El numero JSON debe ser finito; usar null solo en bmi.")
        return value if value is None else validated


# Orden, catálogo y validez se derivan de la fuente compartida, no de otra lista HTTP.
Patient = create_model(
    "Patient",
    __base__=_Patient,
    **{
        name: (
            str if name in CATEGORIES else (Number | None if name == "bmi" else Number),
            Field(..., json_schema_extra={"enum": list(CATEGORIES[name])})
            if name in CATEGORIES
            else Field(...),
        )
        for name in FEATURES
    },
)


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    class_: Annotated[int, Field(strict=True, ge=0, le=1, alias="class")]
    probability: Probability
    version: Annotated[StrictStr, Field(min_length=1)]
    threshold: Probability
    threshold_provenance: dict[str, Any]
    warnings: list[StrictStr]
    patient_warnings: list[StrictStr]

    @classmethod
    def from_result(cls, result):
        rows = result["predictions"]
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("Se requiere exactamente una prediccion.")
        row = rows[0]
        return cls(
            class_=row["class"],
            probability=row["probability"],
            version=result["version"],
            threshold=result["threshold"],
            threshold_provenance=result["threshold_provenance"],
            warnings=result["warnings"],
            patient_warnings=row["warnings"],
        )


class ErrorDetail(BaseModel):
    code: Literal["invalid_request", "model_unavailable", "internal_error"]
    message: str
    fields: list[str]


class ErrorResponse(BaseModel):
    error: ErrorDetail
