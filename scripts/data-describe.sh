#!/usr/bin/env bash
# Resume un CSV en ~20 líneas: columnas, tipo deducido, nulos, Unknown, distintos y balance de stroke.
# Uso: data-describe.sh [ruta.csv]  (por defecto: data/stroke.csv)
set -euo pipefail

file="${1:-data/stroke.csv}"

if [[ ! -f "$file" && "$file" == "data/stroke.csv" ]]; then
  root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
  if [[ -n "$root" && -f "$root/$file" ]]; then
    cd "$root"
  fi
fi

if [[ ! -f "$file" ]]; then
  echo "✗ Falta '$file'. Ejecuta 'task data:fetch' para descargarlo." >&2
  exit 1
fi

# Por el entorno y no con -v: POSIX exige que -v interprete \, que mutila las rutas de
# Windows (C:\Users\… llega como C:Users…) y provoca avisos de secuencia de escape.
LC_ALL=C CSV_LABEL="$file" awk '
BEGIN { label = ENVIRON["CSV_LABEL"] }
function parse_csv(line, fields,    k, n, i, len, ch, in_q, val) {
  for (k in fields) delete fields[k]
  if (index(line, "\"") == 0) {
    if (line == "") return 0
    return split(line, fields, ",")
  }
  len = length(line)
  n = 0
  in_q = 0
  val = ""
  for (i = 1; i <= len; i++) {
    ch = substr(line, i, 1)
    if (in_q) {
      if (ch == "\"") {
        if (i < len && substr(line, i + 1, 1) == "\"") {
          val = val "\""
          i++
        } else {
          in_q = 0
        }
      } else {
        val = val ch
      }
    } else {
      if (ch == "\"") {
        in_q = 1
      } else if (ch == ",") {
        n++
        fields[n] = val
        val = ""
      } else {
        val = val ch
      }
    }
  }
  n++
  fields[n] = val
  return n
}

NR == 1 {
  sub(/\r$/, "")
  ncols = parse_csv($0, hdr)
  stroke_col = 0
  for (c = 1; c <= ncols; c++) {
    col_name[c] = hdr[c]
    nulls[c] = 0
    unknowns[c] = 0
    non_null[c] = 0
    non_num[c] = 0
    distinct[c] = 0
    if (hdr[c] == "stroke") stroke_col = c
  }
  next
}

{
  sub(/\r$/, "")
  if ($0 == "") next
  rows++
  nf = parse_csv($0, row)
  for (c = 1; c <= ncols; c++) {
    v = (c <= nf) ? row[c] : ""
    if (v == "" || v == "N/A") {
      nulls[c]++
    } else {
      non_null[c]++
      if (v == "Unknown") unknowns[c]++
      if (!(v ~ /^[+-]?([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$/)) {
        non_num[c]++
      }
      if (!((c, v) in seen)) {
        seen[c, v] = 1
        distinct[c]++
      }
    }
  }
  if (stroke_col > 0 && stroke_col <= nf && row[stroke_col] == "1") {
    positives++
  }
}

END {
  if (NR == 0 || ncols == 0) {
    print "✗ CSV vacío o sin cabecera: " label > "/dev/stderr"
    exit 1
  }
  max_w = 7
  for (c = 1; c <= ncols; c++) {
    if (length(col_name[c]) > max_w) max_w = length(col_name[c])
  }
  printf "Dataset: %s (%d filas, %d columnas)\n", label, rows, ncols
  printf "%-*s  %-8s  %6s  %7s  %9s\n", max_w, "Columna", "Tipo", "Nulos", "Unknown", "Distintos"
  sep = ""
  for (i = 1; i <= max_w; i++) sep = sep "-"
  printf "%s  --------  ------  -------  ---------\n", sep
  for (c = 1; c <= ncols; c++) {
    tipo = (non_null[c] > 0 && non_num[c] == 0) ? "numérica" : "texto"
    printf "%-*s  %-8s  %6d  %7d  %9d\n", max_w, col_name[c], tipo, nulls[c], unknowns[c], distinct[c]
  }
  if (stroke_col > 0) {
    pct = (rows > 0) ? (positives * 100.0 / rows) : 0
    printf "Positivos (stroke=1): %d / %d (%.2f %%)\n", positives, rows, pct
  }
  print "Nota: nulos = celda vacía o '\''N/A'\''; '\''Unknown'\'' no cuenta como nulo."
}
' "$file"
