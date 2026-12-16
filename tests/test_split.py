"""Particiones: exclusivamente archivos y pacientes sintéticos, sin red."""

import csv
import errno
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import pytest

from src.split import FRACTIONS, SCHEMA_VERSION, SEED, create_split, generate_split, load_split


@pytest.fixture
def csv_path(tmp_path: Path) -> Path:
    path = tmp_path / "synthetic.csv"
    with path.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "stroke", "synthetic_note"])
        writer.writerows((i, int(i < 50), "SYNTHETIC_ONLY") for i in range(1000))
    return path


def test_split_sizes(csv_path: Path) -> None:
    result = generate_split(csv_path)
    assert {key: len(rows) for key, rows in result["indices"].items()} == {
        "train": 600,
        "validation": 200,
        "test": 200,
    }


def test_split_is_reproducible(csv_path: Path) -> None:
    assert generate_split(csv_path) == generate_split(csv_path)


def test_split_covers_every_position_once(csv_path: Path) -> None:
    groups = list(generate_split(csv_path)["indices"].values())
    combined = [index for group in groups for index in group]
    assert sorted(combined) == list(range(1000))


def test_positive_proportions_are_similar(csv_path: Path) -> None:
    for group in generate_split(csv_path)["indices"].values():
        positives = sum(index < 50 for index in group)
        assert 0 < positives < len(group)
        assert abs(positives / len(group) - 0.05) <= 1 / len(group)


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        (b"", "incluir stroke"),
        (b"stroke\n", "ambas clases"),
        (b"id\n1\n", "incluir stroke"),
        (b"stroke,stroke\n0,1\n", "columnas "),
        (b"stroke\n0\n2\n", "\u00fanicamente 0 y 1"),
        (b"stroke\nTrue\nFalse\n", "\u00fanicamente 0 y 1"),
        (b"id,stroke\n1,\n", "sin nulos"),
        (b"id,stroke\n1\n", "sin nulos"),
        (b"stroke\n0\n0\n", "ambas clases"),
        (b"stroke\n0\n1\n", "suficientes casos"),
        (b"stroke\n0\n0\n0\n1\n1\n1\n", "suficientes casos"),
        (b"id,stroke\n,0\n", "id contiene"),
        (b"id,stroke\n1,0\n1,1\n", "id contiene"),
        (b"id,stroke\n  ,0\n", "id contiene"),
        (b"stroke\n\xff\n", "UTF-8"),
    ],
)
def test_invalid_input_is_rejected(tmp_path: Path, contents: bytes, message: str) -> None:
    path = tmp_path / "invalid.csv"
    path.write_bytes(contents)
    with pytest.raises(ValueError, match=message):
        generate_split(path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["invalid.csv"]


def test_rounding_and_optional_id(tmp_path: Path) -> None:
    path = tmp_path / "synthetic.csv"
    path.write_text("stroke\n" + "1\n" * 53 + "0\n" * 950)
    result = generate_split(path)
    assert {key: len(rows) for key, rows in result["indices"].items()} == {
        "train": 601,
        "validation": 201,
        "test": 201,
    }


def test_second_split_rounding_matches_quarter_of_remaining_rows(tmp_path: Path) -> None:
    # Test reserva 3 filas exactamente; el error estaba en las 12 restantes:
    # ceil(12 * 0.2 / 0.8) daba 4, pero ceil(12 * (0.2 / 0.8)) da 3.
    path = tmp_path / "small.csv"
    path.write_text("stroke\n" + "1\n" * 7 + "0\n" * 8)
    result = generate_split(path)
    assert {name: len(group) for name, group in result["indices"].items()} == {
        "train": 9,
        "validation": 3,
        "test": 3,
    }


def test_manifest_roundtrip_and_identity(csv_path: Path, tmp_path: Path) -> None:
    dest = tmp_path / "splits" / "manifest.json"
    manifest = create_split(csv_path, dest)
    assert manifest == json.loads(dest.read_text()) == load_split(csv_path, dest)
    assert manifest["dataset"] == {
        "sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "n_rows": 1000,
    }
    assert manifest["config"] == {
        "seed": 42,
        "fractions": {"train": 0.6, "validation": 0.2, "test": 0.2},
    }
    assert manifest["schema_version"] == 1
    assert isinstance(manifest["sklearn_version"], str)
    assert "SYNTHETIC_ONLY" not in dest.read_text()


def test_reuse_does_not_generate_or_rewrite(
    csv_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "manifest.json"
    first = create_split(csv_path, dest)
    stat = dest.stat()

    def forbidden(*args, **kwargs):
        pytest.fail("No recalcular las pertenencias de una partición existente")

    monkeypatch.setattr("src.split._generate", forbidden)
    assert create_split(csv_path, dest) == first
    assert load_split(csv_path, dest) == first
    assert dest.stat().st_mtime_ns == stat.st_mtime_ns
    assert dest.stat().st_ino == stat.st_ino


@pytest.mark.parametrize("operation", [load_split, create_split])
@pytest.mark.parametrize("installed_version", ["1.8.0", "2.0.0"])
def test_version_difference_warns_without_regeneration_or_rewrite(
    csv_path: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    operation,
    installed_version: str,
) -> None:
    dest = tmp_path / "manifest.json"
    original = create_split(csv_path, dest)
    before = dest.read_bytes()
    stat = dest.stat()
    monkeypatch.setattr("src.split.sklearn.__version__", installed_version)

    def forbidden(*args, **kwargs):
        pytest.fail("Una diferencia de versión no debe regenerar ni publicar índices")

    monkeypatch.setattr("src.split._generate", forbidden)
    monkeypatch.setattr("src.split._publish", forbidden)
    with pytest.warns(RuntimeWarning, match="scikit-learn.*distinta") as caught:
        loaded = operation(csv_path, dest)
    assert len(caught) == 1
    assert original["sklearn_version"] in str(caught[0].message)
    assert installed_version in str(caught[0].message)
    assert loaded == original
    assert dest.read_bytes() == before
    assert dest.stat().st_mtime_ns == stat.st_mtime_ns
    assert dest.stat().st_ino == stat.st_ino


@pytest.mark.parametrize("version", [None, True, 123, [], {}, "", "   "])
def test_invalid_version_metadata_is_rejected(
    csv_path: Path, tmp_path: Path, version: object
) -> None:
    dest = tmp_path / "manifest.json"
    manifest = create_split(csv_path, dest)
    manifest["sklearn_version"] = version
    dest.write_text(json.dumps(manifest), encoding="utf-8")
    before = dest.read_bytes()
    with pytest.raises(ValueError, match="versión|Versión"):
        load_split(csv_path, dest)
    assert dest.read_bytes() == before


def test_missing_version_metadata_is_rejected(csv_path: Path, tmp_path: Path) -> None:
    dest = tmp_path / "manifest.json"
    manifest = create_split(csv_path, dest)
    del manifest["sklearn_version"]
    dest.write_text(json.dumps(manifest), encoding="utf-8")
    before = dest.read_bytes()
    with pytest.raises(ValueError, match="Estructura"):
        load_split(csv_path, dest)
    assert dest.read_bytes() == before


def test_version_warning_does_not_bypass_index_validation(
    csv_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "manifest.json"
    manifest = create_split(csv_path, dest)
    manifest["indices"]["train"][0] = -1
    dest.write_text(json.dumps(manifest), encoding="utf-8")
    before = dest.read_bytes()
    monkeypatch.setattr("src.split.sklearn.__version__", "2.0.0")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with pytest.raises(ValueError, match="índices"):
            load_split(csv_path, dest)
    assert not caught
    assert dest.read_bytes() == before


@pytest.mark.parametrize("change", ["reverse", "predictor"])
def test_csv_change_is_rejected_without_overwrite(
    csv_path: Path, tmp_path: Path, change: str
) -> None:
    dest = tmp_path / "manifest.json"
    create_split(csv_path, dest)
    before = dest.read_bytes()
    if change == "reverse":
        lines = csv_path.read_text().splitlines()
        csv_path.write_text("\n".join([lines[0], *reversed(lines[1:])]) + "\n")
    else:
        csv_path.write_text(csv_path.read_text().replace("SYNTHETIC_ONLY", "CHANGED", 1))
    for operation in (create_split, load_split):
        with pytest.raises(ValueError, match="CSV"):
            operation(csv_path, dest)
    assert dest.read_bytes() == before


@pytest.mark.parametrize(
    "change",
    [
        "schema",
        "seed",
        "seed_float",
        "fractions",
        "rows",
        "rows_float",
        "hash",
        "boolean",
        "float",
        "negative",
        "out_of_range",
        "duplicate",
        "overlap",
        "size",
        "group",
        "labels",
        "root",
    ],
)
def test_corrupt_manifest_is_rejected(csv_path: Path, tmp_path: Path, change: str) -> None:
    dest = tmp_path / "manifest.json"
    result = create_split(csv_path, dest)
    indices = result["indices"]
    if change == "schema":
        result["schema_version"] = True
    elif change == "seed":
        result["config"]["seed"] = 43
    elif change == "seed_float":
        result["config"]["seed"] = 42.0  # Igualdad numérica no implica tipo entero.
    elif change == "fractions":
        result["config"]["fractions"]["train"] = 0.7
    elif change == "rows":
        result["dataset"]["n_rows"] = 999
    elif change == "rows_float":
        result["dataset"]["n_rows"] = 1000.0
    elif change == "hash":
        result["dataset"]["sha256"] = "0" * 64
    elif change in {"boolean", "float", "negative", "out_of_range"}:
        indices["train"][0] = {"boolean": True, "float": 2.0, "negative": -1, "out_of_range": 1000}[
            change
        ]
    elif change == "duplicate":
        indices["train"][0] = indices["train"][1]
    elif change == "overlap":
        indices["train"][0] = indices["test"][0]
    elif change == "size":
        indices["train"].pop()
    elif change == "group":
        indices["extra"] = []
    elif change == "labels":
        result["indices"] = {
            "train": list(range(600)),
            "validation": list(range(600, 800)),
            "test": list(range(800, 1000)),
        }
    elif change == "root":
        result = []
    dest.write_text(json.dumps(result))
    before = dest.read_bytes()
    with pytest.raises(ValueError):
        create_split(csv_path, dest)
    assert dest.read_bytes() == before


def test_invalid_json_is_not_replaced(csv_path: Path, tmp_path: Path) -> None:
    dest = tmp_path / "manifest.json"
    dest.write_text("{broken")
    with pytest.raises(ValueError, match="JSON"):
        create_split(csv_path, dest)
    assert dest.read_text() == "{broken"


def test_hash_and_labels_use_one_csv_read(
    csv_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = Path.read_bytes
    calls = []

    def read(path):
        if path == csv_path:
            calls.append(path)
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", read)
    create_split(csv_path, tmp_path / "manifest.json")
    assert calls == [csv_path]


@pytest.mark.parametrize(
    "failure",
    [
        PermissionError("simulated publication failure"),
        OSError(errno.EOPNOTSUPP, "simulated publication: unsupported hard links"),
    ],
)
def test_write_failure_reaches_publication_and_leaves_no_manifest(
    csv_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: OSError
) -> None:
    dest = tmp_path / "splits" / "manifest.json"
    reached = []

    def denied(source, target):
        staged = json.loads(Path(source).read_text())
        assert staged["dataset"]["n_rows"] == 1000
        assert Path(target) == dest
        reached.append(True)
        raise failure

    monkeypatch.setattr("src.split.os.link", denied)
    with pytest.raises(type(failure), match="simulated publication"):
        create_split(csv_path, dest)
    assert reached == [True]
    assert list(dest.parent.iterdir()) == []


def test_simulated_publication_race_does_not_overwrite_winner(
    csv_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "manifest.json"
    winner = generate_split(csv_path)
    reached = []

    def occupied(source, target):
        reached.append(True)
        Path(target).write_text(json.dumps(winner, indent=4))
        raise FileExistsError("another process published")

    monkeypatch.setattr("src.split.os.link", occupied)
    assert create_split(csv_path, dest) == winner
    assert reached == [True]
    assert dest.read_text() == json.dumps(winner, indent=4)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["manifest.json", "synthetic.csv"]


def test_invalid_input_never_creates_manifest(tmp_path: Path) -> None:
    csv_path = tmp_path / "invalid.csv"
    csv_path.write_text("stroke\n0\n1\n")
    destination = tmp_path / "splits" / "manifest.json"
    with pytest.raises(ValueError, match="suficientes casos"):
        create_split(csv_path, destination)
    assert not destination.exists()
    assert not destination.parent.exists()


@pytest.mark.skipif(
    sys.platform == "win32" or (hasattr(os, "geteuid") and os.geteuid() == 0),
    reason="Comprueba permisos POSIX con usuario no root, no permisos Windows ni privilegios root",
)
def test_native_unwritable_directory(csv_path: Path, tmp_path: Path) -> None:
    parent = tmp_path / "read_only"
    parent.mkdir()
    parent.chmod(0o500)
    try:
        assert not os.access(parent, os.W_OK)
        with pytest.raises(PermissionError):
            create_split(csv_path, parent / "manifest.json")
        assert list(parent.iterdir()) == []
    finally:
        parent.chmod(0o700)


def _cli(csv_path: Path, destination: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "src.split", "--csv", str(csv_path), "--output", str(destination)],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_creates_reuses_and_does_not_show_patients(csv_path: Path, tmp_path: Path) -> None:
    destination = tmp_path / "directory with spaces" / "manifest.json"
    first = _cli(csv_path, destination)
    assert first.returncode == 0, first.stderr
    assert destination.is_file()
    assert "train: 600" in first.stdout
    assert "validation: 200" in first.stdout
    assert "test: 200" in first.stdout
    assert "SYNTHETIC_ONLY" not in first.stdout + first.stderr
    before = destination.stat().st_mtime_ns
    second = _cli(csv_path, destination)
    assert second.returncode == 0, second.stderr
    assert second.stdout == first.stdout
    assert destination.stat().st_mtime_ns == before


def test_cli_reports_error_without_traceback(tmp_path: Path) -> None:
    destination = tmp_path / "manifest.json"
    result = _cli(tmp_path / "missing.csv", destination)
    assert result.returncode != 0
    assert "Error:" in result.stderr
    assert "Traceback" not in result.stderr
    assert not destination.exists()


def test_task_accepts_paths_with_spaces(csv_path: Path, tmp_path: Path) -> None:
    destination = tmp_path / "split with spaces" / "manifest.json"
    result = subprocess.run(
        ["task", "data:split", f"CSV={csv_path}", f"OUTPUT={destination}"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert load_split(csv_path, destination)["dataset"]["n_rows"] == 1000


def test_git_allows_only_the_shared_manifest_under_data(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    (tmp_path / ".gitignore").write_bytes((root / ".gitignore").read_bytes())
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    paths = [
        "data/stroke.csv",
        "data/other.csv",
        "data/nested/private.json",
        "data/splits/other.json",
        "data/splits/.manifest.json.tmp",
        "data/splits/manifest.json.backup",
        "data/splits/manifest.json",
    ]
    # En bytes: en modo texto el salto se traduce a \r\n al escribir al pipe y git toma
    # el \r como parte del nombre, de modo que ni siquiera la negación del manifiesto casa.
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "--stdin"],
        input=("\n".join(paths) + "\n").encode(),
        cwd=tmp_path,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert result.stdout.decode().splitlines() == paths[:-1]


def _assert_shared_manifest() -> None:
    # No CSV real: el manifiesto compartido no debe incluir registros de pacientes.
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "data/splits/manifest.json").read_text(encoding="utf-8"))
    assert manifest.keys() == {"schema_version", "dataset", "config", "sklearn_version", "indices"}
    assert manifest["schema_version"] == SCHEMA_VERSION
    assert manifest["config"] == {"seed": SEED, "fractions": FRACTIONS}
    assert manifest["dataset"].keys() == {"sha256", "n_rows"}
    assert isinstance(manifest["dataset"]["sha256"], str)
    assert len(manifest["dataset"]["sha256"]) == 64
    downloader = (root / "scripts/data-fetch.sh").read_text(encoding="utf-8")
    expected_hash = re.search(
        r'^EXPECTED_SHA256="\$\{DATA_FETCH_SHA256:-([0-9a-f]{64})\}"$', downloader, re.MULTILINE
    )
    assert expected_hash, "No se reconoce la definición del hash aprobado en el descargador"
    assert manifest["dataset"]["sha256"] == expected_hash.group(1), (
        "El manifiesto no corresponde al CSV aprobado por el descargador"
    )
    assert isinstance(manifest["sklearn_version"], str) and manifest["sklearn_version"].strip()
    n_rows = manifest["dataset"]["n_rows"]
    assert type(n_rows) is int and n_rows > 0
    assert manifest["indices"].keys() == FRACTIONS.keys()
    combined = []
    for positions in manifest["indices"].values():
        assert isinstance(positions, list)
        assert all(type(index) is int for index in positions)
        combined.extend(positions)
    assert sorted(combined) == list(range(n_rows))


def test_shared_manifest_contains_only_positions_and_metadata() -> None:
    _assert_shared_manifest()


def test_shared_manifest_rejects_another_dataset_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    _assert_shared_manifest()  # Confirmar que la preparación es válida antes de simular el cambio.
    path = Path(__file__).resolve().parents[1] / "data/splits/manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["dataset"]["sha256"] = "0" * 64
    contents = json.dumps(manifest)
    read_text = Path.read_text

    def changed_manifest(self, *args, **kwargs):
        return contents if self == path else read_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", changed_manifest)
    with pytest.raises(AssertionError, match="CSV aprobado"):
        _assert_shared_manifest()


def test_manifest_is_written_with_lf_when_the_platform_would_translate(
    csv_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El manifiesto se publica con LF aunque la plataforma traduzca por omisión (#83).

    `data/splits/manifest.json` está versionado y `.gitattributes` fuerza `eol=lf`, así
    que un manifiesto escrito con CRLF es byte-distinto del que el equipo tiene en
    checkout: el `manifest_sha256` que el informe EDA registra sobre esos bytes deja de
    cuadrar, y CI falla en Linux con «El informe no corresponde al manifiesto compartido»
    sin un diff que lo explique, porque git normaliza antes de comparar.

    La simulación reproduce la regla real: el modo texto traduce `\\n` al separador del
    sistema **cuando quien escribe no fija `newline`**, y lo respeta cuando sí lo fija.
    Por eso solo rellena el valor ausente. El manifiesto se **regenera**, no se copia:
    copiarlo no ejercitaría el escritor, que es donde está el defecto.
    """
    real_named_temporary_file = tempfile.NamedTemporaryFile

    def translating_named_temporary_file(*args, **kwargs):
        kwargs.setdefault("newline", "\r\n")
        return real_named_temporary_file(*args, **kwargs)

    monkeypatch.setattr("src.split.tempfile.NamedTemporaryFile", translating_named_temporary_file)
    destination = tmp_path / "splits" / "manifest.json"
    create_split(csv_path, destination)
    published = destination.read_bytes()
    assert b"\r" not in published, (
        "el manifiesto salió con CRLF: sus bytes no coinciden con los del repositorio, "
        "aunque su contenido sea el mismo"
    )
    assert published.endswith(b"\n")
    assert json.loads(published.decode("utf-8"))["schema_version"] == SCHEMA_VERSION
