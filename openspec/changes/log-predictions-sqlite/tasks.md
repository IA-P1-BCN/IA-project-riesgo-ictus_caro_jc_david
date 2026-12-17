# Tasks

Autor: Juan Carlos Escamilla (`jcxk`), con asistencia de IA mediante Claude Code.

Plan de #40 y #41. Tests con bases temporales y pacientes inventados; ninguno lee el dataset.

## 1. Registro

- [x] 1.1 `api/storage.py`: esquema, `save`, `read`, pacientes sintéticos, `seed` y CLI.
- [x] 1.2 `/predict` guarda cada predicción con `PREDICTIONS_DB`; fallo de registro, 500.
- [x] 1.3 `task api` con `data/predictions.db`; `task api:seed` y `task api:log`.
- [x] 1.4 Tests: ida y vuelta, columnas, rechazos, 422/503 sin fila, 500, sin configuración,
  variable de entorno, sintéticos válidos, `seed`, `.gitignore` y CLI en consola cp1252.
