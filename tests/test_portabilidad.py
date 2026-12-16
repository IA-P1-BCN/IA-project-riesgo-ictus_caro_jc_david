"""Regla 9 de AGENTS.md: el código funciona igual en Windows, macOS y Linux.

El CI solo corre en Linux, así que estos tests buscan en el código fuente los dos fallos que
ya aparecieron en Windows: caracteres que la consola cp1252 no puede imprimir (#94) y ficheros
abiertos sin codificación o sin saltos de línea fijos (#73, #83).
"""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCES = sorted(
    path for folder in ("src", "api") for path in (ROOT / folder).rglob("*.py") if path.is_file()
)
TEXT_IO = {"open", "write_text", "read_text", "NamedTemporaryFile"}


def _name(call: ast.Call) -> str | None:
    func = call.func
    return func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)


def _mode(call: ast.Call) -> str:
    for keyword in call.keywords:
        if keyword.arg == "mode" and isinstance(keyword.value, ast.Constant):
            return str(keyword.value.value)
    if _name(call) == "open" and call.args:
        index = 1 if isinstance(call.func, ast.Name) else 0
        if len(call.args) > index and isinstance(call.args[index], ast.Constant):
            return str(call.args[index].value)
    return "w+b" if _name(call) == "NamedTemporaryFile" else "r"


def _problems(path: Path, root: Path = ROOT) -> list[str]:
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Call) or _name(node) not in TEXT_IO:
            continue
        name, mode = _name(node), _mode(node)
        if name != "write_text" and name != "read_text" and "b" in mode:
            continue
        keywords = {keyword.arg for keyword in node.keywords}
        writes = name == "write_text" or any(flag in mode for flag in "wax+")
        missing = {"encoding"} | ({"newline"} if writes else set())
        if missing - keywords:
            found.append(f"{path.relative_to(root)}:{node.lineno} {name} sin {sorted(missing)}")
    return found


def test_hay_codigo_que_comprobar():
    assert any(path.parent.name == "src" for path in SOURCES)


@pytest.mark.parametrize("path", SOURCES, ids=lambda path: str(path.relative_to(ROOT)))
def test_el_codigo_se_puede_imprimir_en_la_consola_de_windows(path):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        try:
            line.encode("cp1252")
        except UnicodeEncodeError as error:
            character = line[error.start]
            pytest.fail(f"{path.name}:{number}: {character!r} no existe en cp1252; usar ASCII")


@pytest.mark.parametrize("path", SOURCES, ids=lambda path: str(path.relative_to(ROOT)))
def test_los_ficheros_de_texto_fijan_codificacion_y_saltos_de_linea(path):
    assert _problems(path) == []


def test_la_comprobacion_detecta_un_fichero_sin_codificacion(tmp_path):
    bad = tmp_path / "malo.py"
    bad.write_text(
        'from pathlib import Path\nPath("a").write_text("x")\nPath("b").read_text()\n'
        'open("c", "w", encoding="utf-8")\nopen("d", "rb")\n',
        encoding="utf-8",
        newline="\n",
    )
    assert _problems(bad, root=tmp_path) == [
        "malo.py:2 write_text sin ['encoding', 'newline']",
        "malo.py:3 read_text sin ['encoding']",
        "malo.py:4 open sin ['encoding', 'newline']",
    ]
