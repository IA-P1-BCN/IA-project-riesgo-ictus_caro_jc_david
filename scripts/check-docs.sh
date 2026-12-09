#!/usr/bin/env bash
# Comprueba la divulgación progresiva de la documentación:
#   1. Presupuesto de líneas de los ficheros índice (que AGENTS.md no engorde).
#   2. Los enlaces relativos de los .md apuntan a ficheros que existen.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

fail=0

# fichero:máximo de líneas
budgets=(
  "AGENTS.md:60"
  "CLAUDE.md:5"
  "README.md:60"
  "docs/agents/workflow.md:80"
  "docs/agents/issue-tracker.md:80"
  "docs/agents/openspec.md:60"
  "docs/agents/ml-rules.md:60"
  "docs/agents/security.md:50"
  "docs/agents/triage.md:60"
  "docs/agents/executor.md:60"
  "docs/agents/acuerdos.md:60"
  "docs/evaluacion.md:50"
  "docs/setup-windows.md:40"
)

for entry in "${budgets[@]}"; do
  file="${entry%%:*}"
  max="${entry##*:}"
  if [[ ! -f "$file" ]]; then
    echo "✗ Falta $file" >&2; fail=1; continue
  fi
  lines=$(wc -l <"$file" | tr -d ' ')
  if ((lines > max)); then
    echo "✗ $file tiene $lines líneas (máximo $max). Mueve el detalle a docs/." >&2
    fail=1
  fi
done

# Enlaces markdown relativos: [texto](ruta) sin esquema ni ancla pura.
# Se ignoran las skills generadas por OpenSpec (.agents/, .claude/).
while IFS= read -r md; do
  dir="$(dirname "$md")"
  while IFS= read -r target; do
    path="${target%%#*}"          # quita el ancla
    [[ -z "$path" ]] && continue
    if [[ ! -e "$dir/$path" ]]; then
      echo "✗ Enlace roto en $md → $target" >&2
      fail=1
    fi
  done < <(grep -oE '\]\([^)]+\)' "$md" | sed -E 's/^\]\((.*)\)$/\1/' \
            | grep -vE '^(https?:|mailto:|#)' || true)
done < <(git ls-files --cached --others --exclude-standard -- '*.md' \
          | grep -vE '^(\.agents|\.claude|openspec)/')

if ((fail)); then exit 1; fi
echo "✓ Documentación: presupuestos y enlaces correctos"
