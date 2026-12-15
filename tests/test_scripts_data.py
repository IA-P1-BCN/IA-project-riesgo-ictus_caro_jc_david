"""Tests de regresión sin red para scripts/data-describe.sh y scripts/data-fetch.sh."""

import hashlib
import os
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DESCRIBE_SH = ROOT / "scripts" / "data-describe.sh"
FETCH_SH = ROOT / "scripts" / "data-fetch.sh"


def _run_describe(csv_path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(DESCRIBE_SH), str(csv_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _run_fetch(
    url: str, sha256: str, dest: Path, force: str = "0"
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DATA_FETCH_URL"] = url
    env["DATA_FETCH_SHA256"] = sha256
    env["DATA_FETCH_DEST"] = str(dest)
    env["FORCE"] = force
    return subprocess.run(
        ["bash", str(FETCH_SH)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _make_zip(zip_path: Path, csv_name: str, content: bytes) -> str:
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr(csv_name, content)
    return hashlib.sha256(content).hexdigest()


def _parse_describe_rows(stdout: str) -> dict[str, tuple[str, int, int, int]]:
    rows: dict[str, tuple[str, int, int, int]] = {}
    for line in stdout.splitlines():
        parts = line.split()
        if len(parts) == 5 and parts[1] in {"numérica", "texto"}:
            col, tipo, nulos, unknown, distintos = parts
            rows[col] = (tipo, int(nulos), int(unknown), int(distintos))
    return rows


def test_describe_caso_normal(tmp_path: Path) -> None:
    csv_path = tmp_path / "stroke.csv"
    csv_path.write_text(
        "\n".join(
            [
                "id,gender,age,bmi,smoking_status,stroke",
                "1,Female,67,36.6,formerly smoked,1",
                "2,Male,61,,never smoked,1",
                "3,Male,80,N/A,Unknown,0",
                "4,Female,49,34.4,Unknown,0",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    res = _run_describe(csv_path)

    assert res.returncode == 0, res.stderr
    lines = res.stdout.splitlines()
    assert len(lines) <= 25
    assert "(4 filas, 6 columnas)" in lines[0]
    assert "Positivos (stroke=1): 2 / 4 (50.00 %)" in res.stdout

    cols = _parse_describe_rows(res.stdout)
    assert cols == {
        "id": ("numérica", 0, 0, 4),
        "gender": ("texto", 0, 0, 2),
        "age": ("numérica", 0, 0, 4),
        "bmi": ("numérica", 2, 0, 2),
        "smoking_status": ("texto", 0, 2, 3),
        "stroke": ("numérica", 0, 0, 2),
    }


def test_describe_comas_en_comillas(tmp_path: Path) -> None:
    csv_path = tmp_path / "quoted.csv"
    csv_path.write_text(
        "\n".join(
            [
                "id,nota,bmi,stroke",
                '1,"hola, mundo",25.5,1',
                '2,"otro, ""texto"", mas",,0',
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    res = _run_describe(csv_path)

    assert res.returncode == 0, res.stderr
    assert len(res.stdout.splitlines()) <= 25
    assert "(2 filas, 4 columnas)" in res.stdout
    assert "Positivos (stroke=1): 1 / 2 (50.00 %)" in res.stdout

    cols = _parse_describe_rows(res.stdout)
    assert cols["nota"] == ("texto", 0, 0, 2)
    assert cols["bmi"] == ("numérica", 1, 0, 1)


def test_describe_crlf(tmp_path: Path) -> None:
    csv_path = tmp_path / "crlf.csv"
    csv_path.write_bytes(b"id,gender,stroke\r\n1,Female,1\r\n2,Male,0\r\n")

    res = _run_describe(csv_path)

    assert res.returncode == 0, res.stderr
    assert "\r" not in res.stdout
    assert len(res.stdout.splitlines()) <= 25
    assert "(2 filas, 3 columnas)" in res.stdout
    assert "Positivos (stroke=1): 1 / 2 (50.00 %)" in res.stdout
    assert _parse_describe_rows(res.stdout)["stroke"] == ("numérica", 0, 0, 2)


def test_describe_fichero_vacio(tmp_path: Path) -> None:
    csv_path = tmp_path / "empty.csv"
    csv_path.write_bytes(b"")

    res = _run_describe(csv_path)

    assert res.returncode != 0
    assert "vacío" in res.stderr.lower()


def test_describe_fichero_inexistente(tmp_path: Path) -> None:
    res = _run_describe(tmp_path / "no_existe.csv")

    assert res.returncode != 0
    assert "task data:fetch" in res.stderr


def test_fetch_descarga_e_idempotencia(tmp_path: Path) -> None:
    csv_bytes = b"id,stroke\n1,1\n2,0\n"
    zip_path = tmp_path / "dataset.zip"
    sha = _make_zip(zip_path, "stroke.csv", csv_bytes)
    dest = tmp_path / "data" / "stroke.csv"

    first = _run_fetch(zip_path.as_uri(), sha, dest)
    assert first.returncode == 0, first.stderr
    assert dest.read_bytes() == csv_bytes
    assert "descargado y verificado" in first.stdout

    # Borra el ZIP para probar que la segunda ejecución no intenta descargar de nuevo.
    zip_path.unlink()
    second = _run_fetch(zip_path.as_uri(), sha, dest)
    assert second.returncode == 0, second.stderr
    assert dest.read_bytes() == csv_bytes
    assert "ya existe" in second.stdout


def test_fetch_force_redescarga(tmp_path: Path) -> None:
    v1_bytes = b"id,stroke\n1,0\n"
    v2_bytes = b"id,stroke\n1,1\n2,0\n"
    dest = tmp_path / "stroke.csv"
    dest.write_bytes(v1_bytes)

    zip_v2 = tmp_path / "v2.zip"
    sha_v2 = _make_zip(zip_v2, "stroke.csv", v2_bytes)

    res = _run_fetch(zip_v2.as_uri(), sha_v2, dest, force="1")

    assert res.returncode == 0, res.stderr
    assert dest.read_bytes() == v2_bytes
    assert "descargado y verificado" in res.stdout


def test_fetch_hash_incorrecto_borra_fichero(tmp_path: Path) -> None:
    zip_path = tmp_path / "bad.zip"
    _make_zip(zip_path, "stroke.csv", b"id,stroke\n1,1\n")
    dest = tmp_path / "stroke.csv"

    res = _run_fetch(zip_path.as_uri(), "0" * 64, dest)

    assert res.returncode != 0
    assert not dest.exists()
    assert "no coincide" in res.stderr
    assert "borrado" in res.stderr


def test_fetch_fallo_descarga_muestra_ayuda_manual(tmp_path: Path) -> None:
    missing_zip = tmp_path / "missing.zip"
    dest = tmp_path / "stroke.csv"

    res = _run_fetch(missing_zip.as_uri(), "0" * 64, dest)

    assert res.returncode != 0
    assert not dest.exists()
    assert "Alternativa manual" in res.stderr


# Regresión de #70. En POSIX la barra invertida es un carácter válido dentro de un nombre de
# fichero, y es la única forma de ejercitar allí lo que en Windows ocurre en cualquier ruta:
# sha256sum escapa su salida y antepone una barra a la línea, y awk -v interpreta secuencias
# de escape. Sin estos dos tests, la regresión solo se vería en Windows.
solo_posix = pytest.mark.skipif(
    os.name == "nt", reason="Windows no admite la barra invertida dentro de un nombre de fichero"
)


@solo_posix
def test_fetch_verifica_el_hash_con_barra_invertida_en_la_ruta(tmp_path: Path) -> None:
    csv_bytes = b"id,stroke\n1,1\n2,0\n"
    zip_path = tmp_path / "dataset.zip"
    sha = _make_zip(zip_path, "stroke.csv", csv_bytes)
    dest = tmp_path / "con\\barra.csv"

    res = _run_fetch(zip_path.as_uri(), sha, dest)

    assert res.returncode == 0, res.stderr
    assert dest.read_bytes() == csv_bytes
    assert "descargado y verificado" in res.stdout
    assert "no coincide" not in res.stderr


@solo_posix
def test_describe_muestra_intacta_una_ruta_con_barra_invertida(tmp_path: Path) -> None:
    csv_path = tmp_path / "con\\barra.csv"
    csv_path.write_text("id,stroke\n1,1\n2,0\n", encoding="utf-8")

    res = _run_describe(csv_path)

    assert res.returncode == 0, res.stderr
    assert str(csv_path) in res.stdout
    assert "escape sequence" not in res.stderr
