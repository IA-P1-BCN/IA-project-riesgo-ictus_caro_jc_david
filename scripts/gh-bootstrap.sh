#!/usr/bin/env bash
# Prepara GitHub para Scrum: hitos, etiquetas y enlace del repo al tablero.
# Idempotente: lo que ya existe se deja como está.
# Uso: gh-bootstrap.sh [--dry-run]
set -euo pipefail

owner="IA-P1-BCN"
project=80
dry=0
(( $# <= 1 )) || { echo "uso: $0 [--dry-run]" >&2; exit 2; }
case "${1:-}" in
  "") ;;
  --dry-run) dry=1 ;;
  *) echo "uso: $0 [--dry-run]" >&2; exit 2 ;;
esac

# El enlace al tablero necesita el scope `project`; se comprueba antes de crear nada.
if ! grep -q "'project'" <<<"$(gh auth status 2>&1)"; then
  echo "✗ Al token de gh le falta el scope 'project'. Ejecuta: gh auth refresh -s project" >&2
  exit 1
fi

repo="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
run() { if ((dry)); then echo "[dry-run] $*"; else "$@"; fi; }

# Hitos: títulos, fechas y descripciones salen de .github/backlog.json (una sola fuente).
backlog="$(git rev-parse --show-toplevel)/.github/backlog.json"
existing="$(gh api "repos/$repo/milestones?state=all&per_page=100" --jq '.[].title')"
while IFS= read -r m; do
  title="$(jq -r .title <<<"$m")"
  if grep -qxF "$title" <<<"$existing"; then
    echo "= hito ya existe: $title"
  else
    run gh api --method POST "repos/$repo/milestones" --silent -f title="$title" \
      -f due_on="$(jq -r .due_on <<<"$m")" -f description="$(jq -r .description <<<"$m")"
    echo "+ hito: $title ($(jq -r .due_on <<<"$m"))"
  fi
done < <(jq -c '.milestones[]' "$backlog")

# nombre|color|descripción
labels=(
  "story|1d76db|Historia de usuario (con criterios de aceptación)"
  "task|c5def5|Tarea técnica, sub-issue de una historia"
  "spike|fbca04|Investigación acotada en el tiempo"
  "bug|d73a4a|Algo no funciona"
  "size:XS|e6f4ea|Menos de 1 hora"
  "size:S|c3e6cb|Unas 2 horas"
  "size:M|8fd19e|Media jornada"
  "size:L|4caf50|Una jornada"
  "size:XL|1b5e20|Más de una jornada: dividir antes de empezar"
  "prio:alta|b60205|Bloquea a otras tareas o a la entrega"
  "prio:media|fbca04|Necesaria en este hito"
  "prio:baja|c2e0c6|Mejora; puede esperar"
  "area:datos|5319e7|Dataset, EDA y preprocesado"
  "area:modelo|0e8a16|Baseline y red neuronal"
  "area:mlflow|0052cc|Experimentos y registro"
  "area:api|006b75|API FastAPI o app Streamlit"
  "area:docs|0075ca|README, informe y docs"
  "area:infra|bfd4f2|Taskfile, CI, Docker y scripts"
  "nivel:esencial|d93f0b|Obligatorio para la entrega"
  "nivel:medio|f9d0c4|Suma solo con el esencial hecho"
  "nivel:avanzado|fef2c0|Suma solo con el esencial hecho"
  "bloqueada|000000|Tiene una dependencia abierta"
  "necesita-info|d876e3|Falta una decisión o un dato para seguir"
)
for l in "${labels[@]}"; do
  IFS='|' read -r name color desc <<<"$l"
  run gh label create "$name" --color "$color" --description "$desc" --force --repo "$repo"
  echo "+ etiqueta: $name"
done

run gh project link "$project" --owner "$owner" --repo "$repo"
echo "+ repo enlazado al tablero $owner/projects/$project"
