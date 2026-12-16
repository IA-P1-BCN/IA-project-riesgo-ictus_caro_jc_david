"""Reserva reproducible de filas, sin preprocesado, entrenamiento ni evaluación."""

import argparse
import csv
import hashlib
import io
import json
import math
import os
import sys
import tempfile
import warnings
from dataclasses import dataclass
from pathlib import Path

import sklearn
from sklearn.model_selection import train_test_split

SEED = 42
FRACTIONS = {"train": 0.6, "validation": 0.2, "test": 0.2}
_VALIDATION_SHARE = FRACTIONS["validation"] / (FRACTIONS["train"] + FRACTIONS["validation"])
SCHEMA_VERSION = 1
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "data" / "stroke.csv"
DEFAULT_MANIFEST = ROOT / "data" / "splits" / "manifest.json"


@dataclass(frozen=True)
class _Dataset:
    sha256: str
    labels: tuple[int, ...]


def _read_dataset(csv_path: Path) -> _Dataset:
    """Hash y etiquetas de la misma lectura; no conserva predictores ni registros."""
    raw = Path(csv_path).read_bytes()
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        fields = reader.fieldnames
        if not fields or "stroke" not in fields or len(fields) != len(set(fields)):
            raise ValueError("El CSV debe tener columnas únicas e incluir stroke.")
        labels = []
        ids = set()
        for row in reader:
            value = row.get("stroke")
            if None in row or value is None or value.strip() not in {"0", "1"}:
                raise ValueError("stroke debe contener únicamente 0 y 1, sin nulos.")
            labels.append(int(value))
            if "id" in fields:
                patient_id = (row.get("id") or "").strip()
                if not patient_id or patient_id in ids:
                    raise ValueError("id contiene valores ausentes o repetidos; revisar pacientes.")
                ids.add(patient_id)
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError("El archivo no es un CSV UTF-8 válido.") from error
    if set(labels) != {0, 1}:
        raise ValueError("El CSV debe tener filas de ambas clases de stroke.")
    if min(labels.count(0), labels.count(1)) < 3:
        raise ValueError("No hay suficientes casos de ambas clases para tres grupos.")
    return _Dataset(hashlib.sha256(raw).hexdigest(), tuple(labels))


def _sizes(n_rows: int) -> dict[str, int]:
    test = math.ceil(n_rows * FRACTIONS["test"])
    validation = math.ceil((n_rows - test) * _VALIDATION_SHARE)
    return {"train": n_rows - test - validation, "validation": validation, "test": test}


def _validate_indices(indices: object, dataset: _Dataset) -> None:
    if not isinstance(indices, dict) or indices.keys() != FRACTIONS.keys():
        raise ValueError("El manifiesto debe contener train, validation y test.")
    n_rows = len(dataset.labels)
    combined = []
    expected_sizes = _sizes(n_rows)
    for name, group in indices.items():
        if not isinstance(group, list) or len(group) != expected_sizes[name]:
            raise ValueError("Tamaños de partición incompatibles con la configuración.")
        if any(type(index) is not int or not 0 <= index < n_rows for index in group):
            raise ValueError("Los índices deben ser enteros válidos, no booleanos.")
        positives = sum(dataset.labels[index] for index in group)
        expected = sum(dataset.labels) / n_rows * len(group)
        if not 0 < positives < len(group) or abs(positives - expected) > 1 + 1e-12:
            raise ValueError("No hay suficientes casos para una estratificación equilibrada.")
        combined.extend(group)
    if sorted(combined) != list(range(n_rows)):
        raise ValueError("Índices repetidos, solapados o con filas sin asignar.")


def _generate(dataset: _Dataset) -> dict:
    positions = list(range(len(dataset.labels)))
    try:
        remaining, test = train_test_split(
            positions, test_size=FRACTIONS["test"], stratify=dataset.labels, random_state=SEED
        )
        train, validation = train_test_split(
            remaining,
            test_size=_VALIDATION_SHARE,
            stratify=[dataset.labels[index] for index in remaining],
            random_state=SEED,
        )
    except ValueError as error:
        raise ValueError(
            "No hay suficientes casos para crear tres grupos estratificados."
        ) from error
    indices = {"train": train, "validation": validation, "test": test}
    _validate_indices(indices, dataset)
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset": {"sha256": dataset.sha256, "n_rows": len(dataset.labels)},
        "config": {"seed": SEED, "fractions": FRACTIONS.copy()},
        "sklearn_version": sklearn.__version__,
        "indices": indices,
    }


def generate_split(csv_path: Path = DEFAULT_CSV) -> dict:
    """Genera índices 60/20/20 sin escribir. Redondea test y validación hacia arriba.

    Para uso habitual se persistirán una vez; no llamar en cada experimento.
    """
    return _generate(_read_dataset(csv_path))


def _validate_manifest(manifest: object, dataset: _Dataset) -> None:
    keys = {"schema_version", "dataset", "config", "sklearn_version", "indices"}
    if not isinstance(manifest, dict) or manifest.keys() != keys:
        raise ValueError("Estructura del manifiesto incompatible.")
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Versión de formato del manifiesto incompatible.")
    identity = manifest["dataset"]
    expected_identity = {"sha256": dataset.sha256, "n_rows": len(dataset.labels)}
    if (
        not isinstance(identity, dict)
        or identity != expected_identity
        or type(identity["n_rows"]) is not int
    ):
        raise ValueError("El CSV no corresponde al manifiesto: hash o número de filas distinto.")
    config = manifest["config"]
    if (
        not isinstance(config, dict)
        or config != {"seed": SEED, "fractions": FRACTIONS}
        or type(config["seed"]) is not int
    ):
        raise ValueError("Configuración del manifiesto incompatible; no se regeneran los índices.")
    recorded_version = manifest["sklearn_version"]
    if not isinstance(recorded_version, str) or not recorded_version.strip():
        raise ValueError("La versión de scikit-learn registrada debe ser texto no vacío.")
    _validate_indices(manifest["indices"], dataset)
    if recorded_version != sklearn.__version__:
        warnings.warn(
            f"Versión de scikit-learn distinta: manifiesto {recorded_version}, "
            f"instalada {sklearn.__version__}. Se reutilizan los índices validados "
            "sin regenerar ni modificar el manifiesto.",
            RuntimeWarning,
            stacklevel=2,
        )


def _load_manifest(manifest_path: Path, dataset: _Dataset) -> dict:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("El manifiesto no es un JSON UTF-8 válido; no se sobrescribe.") from error
    _validate_manifest(manifest, dataset)
    return manifest


def load_split(csv_path: Path = DEFAULT_CSV, manifest_path: Path = DEFAULT_MANIFEST) -> dict:
    """Carga índices existentes y valida su identidad sin recalcular la división."""
    return _load_manifest(Path(manifest_path), _read_dataset(csv_path))


def _publish(manifest: dict, destination: Path) -> None:
    """Publica un JSON completo sin reemplazar destinos, incluso con otro escritor.

    El temporal está en el mismo directorio: el enlace duro es atómico y falla si
    existe el destino. Un error elimina solo nuestro temporal, nunca el destino.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            # LF explicito: el manifiesto esta versionado con eol=lf y en Windows el
            # modo texto traduciria el salto final a CRLF, cambiando sus bytes (#83).
            newline="\n",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary = Path(file.name)
            json.dump(manifest, file, ensure_ascii=False, allow_nan=False, sort_keys=True)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.link(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def create_split(csv_path: Path = DEFAULT_CSV, manifest_path: Path = DEFAULT_MANIFEST) -> dict:
    """Crea una vez o reutiliza un manifiesto compatible, sin sobrescritura silenciosa."""
    dataset = _read_dataset(csv_path)
    destination = Path(manifest_path)
    if destination.exists():
        return _load_manifest(destination, dataset)
    manifest = _generate(dataset)
    try:
        _publish(manifest, destination)
    except FileExistsError:
        # Otro proceso publicó primero: validar su archivo en lugar de reemplazarlo.
        return _load_manifest(destination, dataset)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="CSV original verificado")
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_MANIFEST, help="Manifiesto local JSON"
    )
    args = parser.parse_args(argv)
    try:
        manifest = create_split(args.csv, args.output)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Partición validada: {args.output}")
    for name in FRACTIONS:
        print(f"{name}: {len(manifest['indices'][name])} filas")
    print("Test reservado; sin evaluación de modelos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
