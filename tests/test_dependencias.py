"""Las dependencias base se importan (tarea 1.4): falla pronto si uv.lock no sirve."""

import importlib

import pytest


@pytest.mark.parametrize(
    "modulo",
    [
        "pandas",
        "sklearn",
        "tensorflow",
        "keras",
        "optuna",
        "mlflow",
        "fastapi",
        "uvicorn",
        "pydantic",
    ],
)
def test_dependencia_base_se_importa(modulo: str) -> None:
    importlib.import_module(modulo)
