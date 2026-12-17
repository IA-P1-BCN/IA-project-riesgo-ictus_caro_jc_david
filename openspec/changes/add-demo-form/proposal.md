# Proposal

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

## Why

La API desplegada en Render responde 404 en `/` y solo se puede probar desde `/docs`. Para la
demo hace falta algo parecido a una app de Streamlit: un formulario que pida los datos del
paciente y muestre la predicción, sin añadir otro servicio ni dependencias.

## What Changes

- `GET /`: página HTML propia (`api/static/index.html`) con los diez predictores y el resultado
  (clase, probabilidad frente al umbral, versión y avisos). Solo llama a `POST /predict`.
- Sin recursos externos (funciona sin Internet) y fuera del esquema OpenAPI.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `local-prediction-api`: añade el formulario de demostración en la raíz.

## Impact

`api/main.py`, `api/static/index.html`, `tests/test_api_front.py`, `docs/api.md`, `docs/demo.md`.
Sin dependencias nuevas. La imagen Docker ya copia `api/`, así que Render lo sirve tras el merge.
