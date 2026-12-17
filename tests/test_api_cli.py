"""Arranque real local, puerto y grupo de procesos propios, sin CSV ni test reservado."""

import json
import os
import signal
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pytest

from api.main import ROOT
from tests.test_api_validation import patient


def test_entry_point_defaults(monkeypatch):
    import uvicorn

    from api.__main__ import main

    calls = []
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: calls.append((a, k)))
    main()
    args, kwargs = calls[0]
    assert args == ("api.main:create_app",)
    assert kwargs == {"factory": True, "host": "127.0.0.1", "port": 8000, "access_log": False}


def test_import_does_not_load_or_start_server():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import src.model_package as m; "
            "m.load_package=lambda *a: (_ for _ in ()).throw(AssertionError('loaded')); "
            "import api.main; assert 'tensorflow' not in __import__('sys').modules",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("available", [True, False])
def test_task_api_over_real_local_http(available):
    # Si hay un servidor ajeno no se detiene ni se usa como prueba de nuestro proceso.
    with socket.socket() as reservation:
        # TIME_WAIT de nuestro ensayo anterior no es otro servidor escuchando.
        reservation.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            reservation.bind(("127.0.0.1", 8000))
        except OSError:
            pytest.skip("Puerto 8000 ocupado; no se detienen procesos ajenos")
    selection = json.loads((ROOT / "reports/final_selection.json").read_text(encoding="utf-8"))
    package = ROOT / "models" / selection["package_version"]
    env = {
        **os.environ,
        "MODEL_PACKAGE_DIR": str(package if available else ROOT / "missing-own-package"),
        "UV_PROJECT_ENVIRONMENT": sys.prefix,
        "UV_NO_SYNC": "1",
    }
    kwargs = (
        {"start_new_session": True}
        if os.name != "nt"
        else {
            "creationflags": subprocess.CREATE_NEW_PROCESS_GROUP,
        }
    )
    process = subprocess.Popen(
        ["task", "api"],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        **kwargs,
    )
    try:
        deadline = time.monotonic() + 60
        while True:
            if process.poll() is not None:
                pytest.fail("El proceso propio no alcanzo el servidor HTTP")
            try:
                with urlopen(
                    "http://127.0.0.1:8000/health?PRIVATE_MARKER", timeout=0.3
                ) as response:
                    assert response.headers.get_content_charset() == "utf-8"
                    assert json.load(response) == {"status": "ok"}
                break
            except (URLError, TimeoutError):
                if time.monotonic() > deadline:
                    pytest.fail("El servidor propio no estuvo listo en 60 segundos")
                time.sleep(0.05)

        def send(body):
            request = Request(
                "http://127.0.0.1:8000/predict",
                data=json.dumps(body).encode(),
                headers={"Content-Type": "application/json"},
            )
            return urlopen(request, timeout=30)

        entry = {**patient(), "work_type": "Private", "Residence_type": "Urban"}
        if available:
            with send(entry) as response:
                assert response.headers.get_content_charset() == "utf-8"
                actual = json.loads(response.read().decode(response.headers.get_content_charset()))
                assert response.status == 200
                assert actual["version"] == selection["package_version"]
                assert actual["class"] in (0, 1)
                assert 0 <= actual["probability"] <= 1
        else:
            with pytest.raises(HTTPError) as missing:
                send(entry)
            assert missing.value.code == 503
            assert missing.value.headers.get_content_charset() == "utf-8"
            assert json.load(missing.value)["error"]["code"] == "model_unavailable"
        with pytest.raises(HTTPError) as invalid:
            send({**entry, "age": "PRIVATE_MARKER"})
        assert invalid.value.code == 422
        assert invalid.value.headers.get_content_charset() == "utf-8"
        assert "PRIVATE_MARKER" not in invalid.value.read().decode()
    finally:
        if process.poll() is None:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    capture_output=True,
                    check=False,
                )
            else:
                os.killpg(process.pid, signal.SIGTERM)
        output, _ = process.communicate(timeout=20)
    logs = output.decode("utf-8", errors="replace")
    assert "PRIVATE_MARKER" not in logs
    assert "Traceback" not in logs
    logs.encode("cp1252", errors="strict")
