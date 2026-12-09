#!/usr/bin/env bash
# Imprime un notebook sin salidas: solo celdas de código y markdown, numeradas.
# Así un agente lee el notebook sin cargar imágenes en base64 ni tablas enormes.
# La última línea estima los tokens evitados frente a leer el .ipynb en crudo (bytes/4).
# Uso: nb-read.sh <fichero.ipynb>
set -euo pipefail

nb="${1:?uso: $0 <fichero.ipynb>}"
[[ -f "$nb" ]] || { echo "✗ No existe: $nb" >&2; exit 1; }
if ! jq -e '.cells | type == "array"' "$nb" >/dev/null 2>&1; then
  echo "✗ $nb no es un notebook nbformat 4 (falta .cells)." >&2
  exit 1
fi

text="$(jq -r '
  def text: if type == "array" then join("") else (. // "") end;
  ([.cells[] | (.outputs // []) | length] | add // 0) as $omitted
  | (.cells | to_entries[]
     | "── [\(.key)] \(.value.cell_type) ──\n\(.value.source | text)\n"),
    "(\($omitted) salidas omitidas)"
' "$nb")"

printf '%s\n' "$text"
raw="$(wc -c <"$nb" | tr -d ' ')"
saved=$(( (raw - $(printf '%s' "$text" | wc -c)) / 4 ))
if (( saved < 0 )); then saved=0; fi
echo "(≈${saved} tokens evitados frente al .ipynb en crudo)"
