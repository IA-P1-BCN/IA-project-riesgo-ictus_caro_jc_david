# Proposal

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

## Why

El enunciado pide guardar las entradas y predicciones de la API en una base de datos (#40, #41)
para poder auditarlas. La API de #34–#37 no persiste nada por diseño, así que hay que cambiar su
contrato de forma explícita y acotada: solo con un registro configurado y solo con pacientes
sintéticos en pruebas y demo.

## What Changes

- `api/storage.py`: tabla SQLite `predictions` con entrada, clase, probabilidad, versión, umbral,
  origen y fecha; CLI `seed` (pacientes sintéticos) y `show`.
- `/predict` guarda cada predicción servida si `PREDICTIONS_DB` está configurada; si no se puede
  guardar, responde 500 sin predicción. Las peticiones 422/503 no se guardan.
- `task api` activa el registro en `data/predictions.db` (ignorado por Git); `task api:seed` y
  `task api:log`.

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `local-prediction-api`: deja de prohibir toda persistencia; permite el registro SQLite
  configurado y lo exige para cada predicción servida mientras esté activo.

## Impact

`api/main.py`, `api/storage.py`, `tests/test_api_storage.py`, `Taskfile.yml`, `docs/api.md`.
Sin dependencias nuevas (`sqlite3` es de la biblioteca estándar). La imagen Docker no fija
`PREDICTIONS_DB`, así que en contenedor no se registra hasta que se configure un volumen.
