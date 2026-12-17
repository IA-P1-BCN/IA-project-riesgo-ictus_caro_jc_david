"""Servidor local: valida HTTP y delega toda la inferencia al paquete ajustado."""

import logging
import os
import threading
import warnings
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from api import storage
from api.schemas import ErrorDetail, ErrorResponse, Patient, Prediction
from src import model_package
from src.preprocess import FEATURES

ROOT = Path(__file__).resolve().parents[1]
INDEX_HTML = Path(__file__).resolve().parent / "static" / "index.html"
LOGGER = logging.getLogger(__name__)
MESSAGES = {
    422: ("invalid_request", "Entrada invalida. Revise los campos indicados y el esquema /docs."),
    503: ("model_unavailable", "Modelo no disponible. Revise la configuracion y reinicie."),
    500: ("internal_error", "No se pudo completar la consulta. No se genero una prediccion."),
}


def _json_response(content, *, status_code=200):
    # PowerShell 5.1 necesita la codificacion explicita para interpretar las tildes.
    return JSONResponse(
        content=content, status_code=status_code, media_type="application/json; charset=utf-8"
    )


def failure(status, fields=()):
    code, message = MESSAGES[status]
    body = ErrorResponse(error=ErrorDetail(code=code, message=message, fields=list(fields)))
    return _json_response(body.model_dump(), status_code=status)


def create_app(*, package_dir=None, loader=None, predictor=None, predictions_db=None):
    """Inyección solo por Python para tests; la CLI siempre usa las funciones reales.

    predictions_db (o PREDICTIONS_DB) activa el registro SQLite de cada predicción (#40).
    """
    load = model_package.load_package if loader is None else loader
    consult = model_package.predict if predictor is None else predictor
    lock = threading.Lock()

    def load_once(path):
        # Los avisos de carga no deben imprimir rutas locales ni detalles de excepciones.
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            package = load(path)
        if caught:
            LOGGER.warning("Carga con avisos: compruebe la procedencia y el entorno del paquete.")
        return package

    @asynccontextmanager
    async def lifespan(app):
        app.state.package = None
        db = predictions_db if predictions_db is not None else os.environ.get("PREDICTIONS_DB")
        app.state.predictions_db = storage.resolve(db) if db else None
        configured = package_dir if package_dir is not None else os.environ.get("MODEL_PACKAGE_DIR")
        if configured:
            try:
                path = Path(configured)
                if not path.is_absolute():
                    path = ROOT / path
                app.state.package = await run_in_threadpool(load_once, path)
            except Exception:
                LOGGER.warning("Modelo no disponible: no se pudo cargar el paquete configurado.")
        try:
            yield
        finally:
            app.state.package = None

    app = FastAPI(title="Clasificacion local de antecedentes de ictus", lifespan=lifespan)
    app.state.package = None
    app.state.predictions_db = None

    @app.middleware("http")
    async def private_errors(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception:
            LOGGER.error("Fallo interno de la API; no se registran datos de la peticion.")
            return failure(500)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        fields = set()
        for item in error.errors():
            location = item.get("loc", ())
            field = location[1] if len(location) > 1 and location[0] == "body" else None
            fields.add(field if field in FEATURES else "$")
        return failure(422, sorted(fields or {"$"}))

    # Formulario de demostracion: HTML propio sin recursos externos que solo llama a /predict.
    index = INDEX_HTML.read_text(encoding="utf-8")

    @app.get("/", include_in_schema=False)
    def home():
        return HTMLResponse(index)

    @app.get("/health")
    def health():
        return _json_response({"status": "ok"})

    @app.post(
        "/predict",
        response_model=Prediction,
        responses={code: {"model": ErrorResponse} for code in MESSAGES},
    )
    def predict_patient(patient: Patient):
        package = app.state.package
        if package is None:
            return failure(503)
        try:
            frame = pd.DataFrame([patient.model_dump()], columns=list(FEATURES))
            with lock:
                result = consult(package, frame)
            # Validar y serializar dentro de esta frontera, no dejar trazas al servidor.
            response = Prediction.from_result(result)
            if app.state.predictions_db is not None:
                # Sin registro no hay respuesta: una predicción servida queda siempre auditada.
                storage.save(
                    app.state.predictions_db,
                    patient.model_dump(),
                    response.model_dump(by_alias=True),
                )
            return _json_response(response.model_dump(mode="json", by_alias=True))
        except Exception:
            LOGGER.error("Fallo de inferencia; no se registran datos de la peticion.")
            return failure(500)

    return app
