#!/usr/bin/env bash
# Descarga data/stroke.csv desde la API pública de Kaggle (sin login) y verifica su sha256.
# Idempotente: si ya existe con el hash esperado no descarga. Usa FORCE=1 para redescargar.
# Si no hay red o Kaggle falla, muestra cómo descargarlo a mano y verificarlo.
set -euo pipefail

# DATA_FETCH_URL, DATA_FETCH_SHA256 y DATA_FETCH_DEST: solo para tests (tests/test_scripts_data.py).
URL="${DATA_FETCH_URL:-https://www.kaggle.com/api/v1/datasets/download/fedesoriano/stroke-prediction-dataset}"
KAGGLE_PAGE="https://www.kaggle.com/datasets/fedesoriano/stroke-prediction-dataset"
EXPECTED_SHA256="${DATA_FETCH_SHA256:-644d473b05d2797006bd94865e4f8bb057f0c721617911613c82c8fcfc707420}"
DEST="${DATA_FETCH_DEST:-data/stroke.csv}"

cd "$(git rev-parse --show-toplevel)"

compute_sha256() {
  local file="$1" out
  # Por la entrada estándar: con el nombre como argumento, sha256sum antepone \ a la línea
  # y escapa la ruta cuando contiene una barra invertida (cualquier ruta de Windows).
  if command -v sha256sum >/dev/null 2>&1; then
    out="$(sha256sum <"$file")"
  elif command -v shasum >/dev/null 2>&1; then
    out="$(shasum -a 256 <"$file")"
  else
    echo "✗ No se encontró 'sha256sum' ni 'shasum' para verificar el sha256." >&2
    exit 1
  fi
  printf '%s\n' "${out%% *}"
}

verify_or_remove() {
  local file="$1" actual
  actual="$(compute_sha256 "$file")"
  if [[ "$actual" != "$EXPECTED_SHA256" ]]; then
    rm -f "$file"
    echo "✗ El sha256 de $file no coincide (fichero borrado):" >&2
    echo "  esperado: $EXPECTED_SHA256" >&2
    echo "  obtenido: $actual" >&2
    exit 1
  fi
}

manual_help() {
  cat >&2 <<EOF
  Alternativa manual:
  1. Descarga el dataset desde $KAGGLE_PAGE
  2. Descomprime el CSV y déjalo en $DEST
  3. Ejecuta 'task data:fetch' para verificar su sha256.
EOF
}

if [[ -f "$DEST" && "${FORCE:-0}" != "1" ]]; then
  verify_or_remove "$DEST"
  echo "✓ $DEST ya existe y su sha256 es correcto."
  exit 0
fi

for cmd in curl unzip; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "✗ Falta '$cmd' para descargar/descomprimir el dataset." >&2
    manual_help
    exit 1
  fi
done

tmpdir="$(mktemp -d "${TMPDIR:-/tmp}/data-fetch.XXXXXX")"
cleanup() {
  rm -rf "${tmpdir:-}"
}
trap cleanup EXIT

tmpzip="$tmpdir/dataset.zip"
extract_dir="$tmpdir/extracted"
mkdir -p "$extract_dir"

if ! curl -fsSL "$URL" -o "$tmpzip"; then
  echo "✗ No se pudo descargar el dataset desde Kaggle (sin red o error de la API)." >&2
  manual_help
  exit 1
fi

if ! unzip -oqj "$tmpzip" -d "$extract_dir"; then
  echo "✗ El archivo descargado no se pudo descomprimir como ZIP." >&2
  manual_help
  exit 1
fi

shopt -s nullglob
csvs=("$extract_dir"/*.csv)
shopt -u nullglob

if (( ${#csvs[@]} != 1 )); then
  echo "✗ Se esperaba 1 fichero CSV en el ZIP y se encontraron ${#csvs[@]}." >&2
  exit 1
fi

mkdir -p "$(dirname "$DEST")"
mv -f "${csvs[0]}" "$DEST"
verify_or_remove "$DEST"
echo "✓ $DEST descargado y verificado (sha256 correcto)."
