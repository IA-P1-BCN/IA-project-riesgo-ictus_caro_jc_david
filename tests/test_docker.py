"""Imagen Docker de la API (#38, #39) y su despliegue en Render (#42, #43).

CI no construye la imagen (varios GB) ni despliega; estos tests leen Dockerfile, .dockerignore,
Taskfile y render.yaml para que nadie amplíe por error lo que entra en la imagen ni meta
secretos en la configuración. Las pruebas reales están en docs/docker.md y docs/despliegue.md.
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FINAL_MODEL = "models/2026-12-16-red-optuna-4c5e184c"
ALLOWED = {"pyproject.toml", "uv.lock", "src", "api", FINAL_MODEL}


def _lines(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]


def _dockerfile():
    # Une las instrucciones partidas con barra invertida al final de línea.
    return re.sub(r"\\\n\s*", " ", (ROOT / "Dockerfile").read_text(encoding="utf-8"))


def test_dockerignore_es_una_lista_blanca():
    lines = _lines(".dockerignore")
    assert lines[0] == "*", "La primera regla debe excluirlo todo."
    included = {line[1:].rstrip("/") for line in lines if line.startswith("!")}
    assert included == ALLOWED


def test_el_dockerfile_solo_copia_lo_permitido():
    sources = []
    for line in _dockerfile().splitlines():
        parts = line.split()
        if parts and parts[0] == "COPY" and not any(p.startswith("--from") for p in parts):
            sources += [part.rstrip("/") for part in parts[1:-1]]
    assert sources
    assert set(sources) <= ALLOWED


def test_la_imagen_no_declara_secretos():
    text = _dockerfile()
    assert not re.search(r"(?i)(token|password|secret|api_key|credential)", text)
    assert "ARG " not in text, "Los ARG quedan en el historial de la imagen."


def test_la_imagen_sirve_el_modelo_final_con_la_api():
    text = _dockerfile()
    assert f"MODEL_PACKAGE_DIR={FINAL_MODEL}" in text
    assert (ROOT / FINAL_MODEL / "config.json").is_file()
    assert "uvicorn api.main:create_app --factory" in text
    assert "USER api" in text


def test_la_imagen_escucha_en_el_puerto_que_indica_port():
    # Render fija PORT; sin él, task docker:run sigue usando 8000.
    text = _dockerfile()
    assert '--port \\"${PORT:-8000}\\"' in text
    assert "os.environ.get('PORT', '8000')" in text


def test_docker_run_publica_el_puerto_solo_en_localhost():
    taskfile = (ROOT / "Taskfile.yml").read_text(encoding="utf-8")
    runs = re.findall(r"docker run [^\n]*", taskfile)
    assert runs
    assert all("-p 127.0.0.1:8000:8000" in run for run in runs)


def _render_service():
    blueprint = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    services = blueprint["services"]
    assert len(services) == 1
    return services[0]


def test_render_despliega_la_imagen_del_dockerfile_en_el_plan_gratuito():
    service = _render_service()
    assert service["type"] == "web"
    assert service["runtime"] == "docker"
    assert service["plan"] == "free"
    assert service["dockerfilePath"] == "./Dockerfile"
    assert service["healthCheckPath"] == "/health"
    assert service["branch"] == "main"


def test_render_se_configura_con_variables_sin_secretos():
    env = {item["key"]: item for item in _render_service()["envVars"]}
    assert env["MODEL_PACKAGE_DIR"]["value"] == FINAL_MODEL
    assert env["PORT"]["value"] == "10000"
    for key, item in env.items():
        assert set(item) == {"key", "value"}, f"{key}: solo valores fijos, nada de sync ni secretos"
        assert not re.search(r"(?i)(token|password|secret|api_key|credential)", key)


def test_render_no_activa_el_registro_sqlite_de_predicciones():
    # URL pública sin autenticación: guardar entradas ajenas sería guardar datos que no
    # controlamos. El registro de #40 (PREDICTIONS_DB) es solo local.
    keys = {item["key"] for item in _render_service()["envVars"]}
    assert "PREDICTIONS_DB" not in keys
    assert "PREDICTIONS_DB" not in _dockerfile()
