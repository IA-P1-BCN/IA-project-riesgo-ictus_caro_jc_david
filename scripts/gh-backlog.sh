#!/usr/bin/env bash
# Crea en GitHub el backlog de .github/backlog.json: historias, sub-issues, etiquetas,
# hitos, responsables, tablero 80 y dependencias "blocked by". Idempotente: las issues
# se reconocen por su título y lo que ya existe no se duplica.
# Uso: gh-backlog.sh --validate    solo valida el fichero (sin red; lo usa task check)
#      gh-backlog.sh --summary     resumen legible por hito y carga por persona (sin red)
#      gh-backlog.sh --dry-run     muestra lo que haría
#      gh-backlog.sh               lo crea (requiere task gh:bootstrap antes)
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
file=".github/backlog.json"
owner="IA-P1-BCN"
project=80

mode="run"
(( $# <= 1 )) || { echo "uso: $0 [--validate|--summary|--dry-run]" >&2; exit 2; }
case "${1:-}" in
  "") ;;
  --validate) mode="validate" ;;
  --dry-run) mode="dry" ;;
  --summary) mode="summary" ;;
  *) echo "uso: $0 [--validate|--summary|--dry-run]" >&2; exit 2 ;;
esac

# ---------- Validación (las reglas de docs/agents/triage.md) ----------
errors="$(jq -r '
  . as $root
  | ($root.items | map(.key)) as $keys
  | ($root.milestones | map(.key)) as $ms
  | ($root.people | keys) as $people
  | [
      ($keys | group_by(.) | map(select(length > 1) | "clave repetida: \(.[0])") | .[]),
      ($root.items | map(.title) | group_by(.) | map(select(length > 1) | "título repetido: \(.[0])") | .[]),
      ($root.items[] | . as $i
        | (if ($i.type | IN("story", "task", "spike", "bug")) | not then "\($i.key): tipo \($i.type)" else empty end),
          (if $i.type == "story" and $i.size != null then "\($i.key): una historia no lleva size" else empty end),
          (if $i.type != "story" and (($i.size // "") | IN("XS", "S", "M", "L") | not) then "\($i.key): size inválido o XL (dividir)" else empty end),
          (if ($i.prio | IN("alta", "media", "baja")) | not then "\($i.key): prio \($i.prio)" else empty end),
          (if ($i.nivel | IN("esencial", "medio", "avanzado")) | not then "\($i.key): nivel \($i.nivel)" else empty end),
          (if ($i.area | length) < 1 then "\($i.key): sin area" else empty end),
          ($i.area[] | select(IN("datos", "modelo", "mlflow", "api", "docs", "infra") | not) | "\($i.key): area \(.)"),
          (if ($ms | index($i.milestone)) == null then "\($i.key): hito \($i.milestone) no existe" else empty end),
          ($i.assignees[] | . as $a | select(($people | index($a)) == null) | "\($i.key): persona \($a) no existe"),
          (if $i.type != "story" and ($i.parent == null or ($keys | index($i.parent)) == null) then "\($i.key): sin historia padre válida" else empty end),
          (($i.blocked_by // [])[] | . as $b | select(($keys | index($b)) == null) | "\($i.key): bloqueada por \($b), que no existe"),
          (if ($i.body | length) < 10 then "\($i.key): sin criterios de aceptación" else empty end),
          (if $i.reviewer and (($people | index($i.reviewer)) == null) then "\($i.key): revisor \($i.reviewer) no existe" else empty end),
          (if $i.reviewer and (($i.assignees | index($i.reviewer)) != null) then "\($i.key): revisa quien la hace" else empty end),
          (($i.co_reviewers // [])[] | . as $c | select(($people | index($c)) == null or ($i.assignees | index($c)) != null or $c == $i.reviewer) | "\($i.key): co-revisor \($c) no existe, hace la tarea o ya es el revisor")
      )
    ] | .[]' "$file")"

# Las historias van antes que sus tareas, y los bloqueantes antes que lo que bloquean.
order_errors="$(jq -r '
  .items as $it
  | ($it | to_entries | map({(.value.key): .key}) | add) as $pos
  | $it[] | . as $i
  | (if $i.parent and $pos[$i.parent] > $pos[$i.key] then "\($i.key): su historia va después" else empty end),
    (($i.blocked_by // [])[] | select($pos[.] > $pos[$i.key]) | "\($i.key): bloqueada por \(.), que va después")
' "$file")"
errors="$(printf '%s\n%s' "$errors" "$order_errors" | grep . || true)"

if [[ -n "$errors" ]]; then
  echo "✗ $file no es válido:" >&2
  while IFS= read -r line; do echo "  $line" >&2; done <<<"$errors"
  exit 1
fi
counts="$(jq -r '"\(.milestones | length) hitos, \([.items[] | select(.type == "story")] | length) historias, \([.items[] | select(.type != "story")] | length) tareas"' "$file")"
echo "✓ $file válido: $counts"
[[ "$mode" == "validate" ]] && exit 0

if [[ "$mode" == "summary" ]]; then
  jq -r '
    def h: {"XS": 0.5, "S": 2, "M": 4, "L": 8}[.size // "x"] // 0;
    def who: [.assignees[]] | join("+");
    . as $r
    | ($r.milestones[] | . as $m
        | "\n## \($m.title) · fecha límite \($m.due_on[0:10])",
          ($r.items[] | select(.milestone == $m.key)
            | if .type == "story"
              then "  ▸ \(.key) \(.title)  [\(.nivel), prio:\(.prio)] (\(who))"
              else "      \(.key | .+"     " | .[0:5]) \(.size | .+"  " | .[0:2]) \(who | .+"      " | .[0:6]) \(if .reviewer then "rev " + .reviewer + (if .co_reviewers then "+" + (.co_reviewers | join("+")) else "  " end) else "       " end) \(.title)\(if .nivel != "esencial" then "  [\(.nivel)]" else "" end)\(if .closed then "  ✓ hecha" else "" end)\(if .blocked_by then "  ⛓ " + (.blocked_by | join(",")) else "" end)"
              end)),
      # Regla 8 (tramos verticales): un relevo es una dependencia entre tareas de personas distintas.
      ( [ $r.items as $all | $all[] | select(.type != "story") | . as $t
          | ($t.blocked_by // [])[] as $b
          | ($all[] | select(.key == $b)) as $bt
          | select(([$t.assignees[]] - $bt.assignees) == [$t.assignees[]])
          | "  \($bt.key) (\($bt.assignees | join("+"))) → \($t.key) (\($t.assignees | join("+")))  \($t.title)" ]
        | "\n## Relevos entre personas: \(length) (regla 8: los mínimos)", .[] ),
      "\n## Carga por persona (horas aprox.: XS 0,5 · S 2 · M 4)",
      ($r.people | to_entries[] | .key as $p
        | [$r.items[] | select(.type != "story" and (.assignees | index($p)))] as $t
        | "  \($p) @\(.value): \($t | length) tareas, ~\([$t[] | h] | add) h"
          + "  (esencial ~\([$t[] | select(.nivel == "esencial") | h] | add // 0) h"
          + " · medio ~\([$t[] | select(.nivel == "medio") | h] | add // 0) h"
          + " · avanzado ~\([$t[] | select(.nivel == "avanzado") | h] | add // 0) h)")
  ' "$file"
  exit 0
fi

# ---------- Creación ----------
if [[ "$mode" == "run" ]] && ! grep -q "'project'" <<<"$(gh auth status 2>&1)"; then
  echo "✗ Al token de gh le falta el scope 'project'. Ejecuta: gh auth refresh -s project" >&2
  exit 1
fi
repo="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
run() { if [[ "$mode" == "dry" ]]; then echo "[dry-run] $*" >&2; else "$@"; fi; }

# Hitos con fecha (los crea gh:bootstrap; aquí se asegura fecha y descripción).
existing_ms="$(gh api "repos/$repo/milestones?state=all&per_page=100")"
while IFS= read -r m; do
  title="$(jq -r .title <<<"$m")"
  number="$(jq -r --arg t "$title" '.[] | select(.title == $t) | .number' <<<"$existing_ms")"
  if [[ -z "$number" ]]; then
    echo "✗ Falta el hito \"$title\". Ejecuta antes: task gh:bootstrap" >&2
    [[ "$mode" == "dry" ]] && continue
    exit 1
  fi
  run gh api --method PATCH "repos/$repo/milestones/$number" --silent \
    -f due_on="$(jq -r .due_on <<<"$m")" -f description="$(jq -r .description <<<"$m")"
  echo "= hito $title → $(jq -r .due_on <<<"$m")"
done < <(jq -c '.milestones[]' "$file")

# Issues existentes, por título.
existing="$(gh issue list --state all --limit 1000 --json number,title)"
declare_map=""   # líneas "clave<TAB>número"
num_of() { awk -F'\t' -v k="$1" '($1 "") == (k "") { print $2 }' <<<"$declare_map"; }  # texto: en awk "7" == "7.0" como números

while IFS= read -r item; do
  key="$(jq -r .key <<<"$item")"
  title="$(jq -r .title <<<"$item")"
  ms_key="$(jq -r .milestone <<<"$item")"
  ms_title="$(jq -r --arg k "$ms_key" '.milestones[] | select(.key == $k) | .title' "$file")"
  labels="$(jq -r '[.type, (if .size then "size:" + .size else empty end), "prio:" + .prio,
                    (.area[] | "area:" + .), "nivel:" + .nivel] | join(",")' <<<"$item")"
  assignees="$(jq -r --slurpfile f "$file" '[.assignees[] as $a | $f[0].people[$a]] | join(",")' <<<"$item")"
  body="$(jq -r --slurpfile f "$file" '.body + (if .reviewer then "\n\n**Revisa:** @" + $f[0].people[.reviewer] + " (quien consume este trabajo)" else "" end) + (if .co_reviewers then "\n**Co-revisa (no bloqueante):** " + ([.co_reviewers[] | "@" + $f[0].people[.]] | join(", ")) + " · es una decisión del equipo" else "" end)' <<<"$item")"

  number="$(jq -r --arg t "$title" '[.[] | select(.title == $t)][0].number // empty' <<<"$existing")"
  if [[ -n "$number" ]]; then
    echo "= #$number ya existe: $title"
  else
    args=(--title "$title" --body "$body" --label "$labels" --milestone "$ms_title" --assignee "$assignees")
    parent="$(jq -r '.parent // empty' <<<"$item")"
    if [[ -n "$parent" ]]; then
      parent_num="$(num_of "$parent")"
      args+=(--parent "${parent_num:-?}")
    fi
    if [[ "$mode" == "dry" ]]; then
      echo "[dry-run] + $key ${title} [$labels] → $assignees${parent:+ (sub-issue de $parent)}" >&2
      number="<$key>"
    else
      url="$(gh issue create "${args[@]}")"
      number="${url##*/}"
      gh project item-add "$project" --owner "$owner" --url "$url" >/dev/null
      echo "+ #$number $title"
    fi
  fi
  declare_map+="$key"$'\t'"$number"$'\n'

  if [[ "$(jq -r '.closed // false' <<<"$item")" == "true" && "$mode" == "run" ]]; then
    state="$(gh issue view "$number" --json state --jq .state)"
    [[ "$state" == "OPEN" ]] && gh issue close "$number" --reason completed >/dev/null && echo "  ✓ #$number cerrada (ya hecha)"
  fi
done < <(jq -c '.items[]' "$file")

# Dependencias "blocked by" nativas y etiqueta `bloqueada` si algún bloqueante sigue abierto.
while IFS=$'\t' read -r key blocker_key; do
  n="$(num_of "$key")"; b="$(num_of "$blocker_key")"
  if [[ "$mode" == "dry" ]]; then
    echo "[dry-run] ⛓ $key bloqueada por $blocker_key" >&2
    continue
  fi
  current="$(gh api "repos/$repo/issues/$n/dependencies/blocked_by" --jq '.[].number')"
  if ! grep -qx "$b" <<<"$current"; then
    id="$(gh api "repos/$repo/issues/$b" --jq .id)"
    gh api --method POST "repos/$repo/issues/$n/dependencies/blocked_by" -F issue_id="$id" --silent
    echo "⛓ #$n bloqueada por #$b"
  fi
  if [[ "$(gh issue view "$b" --json state --jq .state)" == "OPEN" ]]; then
    gh issue edit "$n" --add-label bloqueada >/dev/null
  fi
done < <(jq -r '.items[] | .key as $k | (.blocked_by // [])[] | "\($k)\t\(.)"' "$file")

echo "✓ Backlog listo. Revisa: task gh:triage"
