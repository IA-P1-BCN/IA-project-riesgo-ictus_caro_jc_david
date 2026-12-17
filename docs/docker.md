# API en Docker (#38, #39)

La misma API de [docs/api.md](api.md), dentro de un contenedor: se ejecuta igual en cualquier
equipo con Docker, sin instalar Python, uv ni las dependencias.

## Uso

Requisito: [Docker Desktop](https://docs.docker.com/get-docker/) (Windows/macOS) o Docker Engine
(Linux) en marcha. Desde la raíz del repositorio:

```sh
task docker:run   # construye la imagen y arranca la API; Ctrl+C la detiene
```

En otra terminal, `curl -s http://localhost:8000/health` → `{"status":"ok"}`. Las peticiones a
`/predict` y la documentación interactiva (`http://localhost:8000/docs`) son las de
[docs/api.md](api.md); en PowerShell, usar sus ejemplos con `Invoke-RestMethod`.
**Solo pacientes inventados.**

- `task docker:build` solo construye la imagen `riesgo-ictus-api`.
- La primera construcción descarga la imagen base y las dependencias: varios minutos y unos
  8 GB en disco (TensorFlow, MLflow, Optuna…). Las siguientes reutilizan las capas mientras
  no cambien `pyproject.toml` ni `uv.lock`.
- El contenedor se borra al pararse (`--rm`): no guarda entradas ni predicciones.
- Escucha en el puerto de la variable `PORT` (8000 si no existe). Render la usa al
  desplegar la misma imagen: ver [despliegue](despliegue.md).

## Qué lleva la imagen

| Entra | No entra nunca |
|---|---|
| `pyproject.toml`, `uv.lock` y dependencias sin las de desarrollo | `.env` ni otros secretos |
| `src/` y `api/` | `data/` (CSV y manifiesto) |
| el paquete del modelo final `models/2026-12-16-red-optuna-4c5e184c/` | `mlruns/`, `mlflow.db`, otros paquetes de `models/` |

`.dockerignore` es una **lista blanca**: excluye todo y solo admite lo de la primera columna.
`tests/test_docker.py` comprueba que la lista blanca, los `COPY` del `Dockerfile` y la
publicación del puerto no se amplían por error. CI no construye la imagen; esa prueba es manual.

## Decisiones

- **Modelo dentro de la imagen.** `MODEL_PACKAGE_DIR` ya apunta al paquete final: no hay que
  configurar nada. Para otro paquete propio, cambiar la variable y el `COPY` del `Dockerfile`.
- **Solo en el equipo local.** Dentro del contenedor uvicorn escucha en `0.0.0.0` (si no, Docker
  no puede reenviar el puerto), pero `task docker:run` lo publica solo en `127.0.0.1:8000`.
  Mismo alcance que `task api`: no es un despliegue público ni tiene autenticación.
- **Usuario sin privilegios** (`api`) y `HEALTHCHECK` sobre `/health`:
  `docker inspect --format '{{.State.Health.Status}}' riesgo-ictus-api` → `healthy`.
- **Sin `.git` en la imagen.** La carga no puede comparar el commit del paquete con el del
  código, así que no muestra el aviso de commit distinto que sí aparece con `task api`.
