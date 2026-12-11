"""Ejecutor compartido: notebooks sintéticos, sin CSV ni servicios externos."""

import json
from pathlib import Path

import pytest


def _notebook(path: Path, cells: list[tuple[str, str]]) -> Path:
    path.write_text(
        json.dumps(
            {"cells": [{"cell_type": kind, "source": [source]} for kind, source in cells]},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def test_runner_orders_code_ignores_markdown_and_preserves_notebook(tmp_path: Path) -> None:
    from src.eda import run_notebook

    path = _notebook(
        tmp_path / "test.ipynb",
        [
            ("code", "number = 20"),
            ("markdown", "raise RuntimeError('No ejecutar')"),
            ("code", "number += 22"),
        ],
    )
    before = path.read_bytes()
    assert run_notebook(path)["number"] == 42
    assert path.read_bytes() == before


def test_runner_uses_a_new_namespace_for_each_execution(tmp_path: Path) -> None:
    from src.eda import run_notebook

    path = _notebook(tmp_path / "fresh.ipynb", [("code", "seen = globals().get('seen', 0) + 1")])
    assert run_notebook(path)["seen"] == 1
    assert run_notebook(path)["seen"] == 1


def test_runner_stops_at_error_and_identifies_cell(tmp_path: Path) -> None:
    from src.eda import run_notebook

    path = _notebook(
        tmp_path / "error.ipynb",
        [
            ("code", "number = 1"),
            ("code", "raise ValueError('fallo sintético')"),
            ("code", "raise AssertionError('No se debe llegar aquí')"),
        ],
    )
    with pytest.raises(ValueError, match="fallo sintético") as caught:
        run_notebook(path)
    filenames = []
    frame = caught.value.__traceback__
    while frame:
        filenames.append(frame.tb_frame.f_code.co_filename)
        frame = frame.tb_next
    assert f"{path}:cell-1" in filenames


def test_runner_reads_utf8_when_default_reading_is_cp1252(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.eda import run_notebook

    text = "Acción — IMC en kg/m²"
    path = _notebook(tmp_path / "acentos.ipynb", [("code", f"title = {text!r}")])
    raw = path.read_bytes()
    assert (
        json.loads(raw.decode("cp1252"))["cells"][0]["source"]
        != json.loads(raw)["cells"][0]["source"]
    )
    original = Path.read_text

    def cp1252_default(self, encoding=None, errors=None):
        return original(self, encoding=encoding or "cp1252", errors=errors)

    monkeypatch.setattr(Path, "read_text", cp1252_default)
    assert run_notebook(path)["title"] == text
