#!/usr/bin/env bash
# Delegar en agy (docs/agents/executor.md).
#   agent.sh exec   <issue>   agy implementa la tarea en la rama actual (sin commit)
#   agent.sh review <issue>   agy revisa el diff desde la bifurcación con $BASE, solo lectura
# Variables: AGY_MODEL y AGY_REVIEW_MODEL (por defecto en Taskfile.yml), BASE, FORCE=1,
# ALLOW="bash scripts/<x>.sh" (un script más que agy puede ejecutar para probarse).
# Tras cada llamada imprime tokens usados, tokens evitados (≈) y cuota restante, y lo
# añade a .agent-usage.jsonl (personal, ignorado por git). Resumen: task agent:usage.
set -euo pipefail

usage() { echo "uso: $0 exec|review <número-de-issue>" >&2; exit 2; }
(( $# == 2 )) || usage
mode="$1"
issue="$2"
[[ "$issue" =~ ^[0-9]+$ ]] || usage

: "${AGY_MODEL:?define AGY_MODEL (lo hace Taskfile.yml)}"
: "${AGY_REVIEW_MODEL:?define AGY_REVIEW_MODEL (lo hace Taskfile.yml)}"
BASE="${BASE:-main}"
MAX_DIFF_LINES=3000
MAX_PROMPT_BYTES=100000   # Linux limita un argumento a 128 KiB; y es mucho contexto
here="$(cd "$(dirname "$0")" && pwd)"

cd "$(git rev-parse --show-toplevel)"
log=".agent-usage.jsonl"

branch="$(git branch --show-current)"
if [[ "$branch" == "$BASE" || -z "$branch" ]]; then
  echo "✗ Estás en '${branch:-HEAD suelta}'. Crea la rama de la issue: git switch -c feat/${issue}-…" >&2
  exit 1
fi

json="$(gh issue view "$issue" --json number,title,body,labels,state)"
title="$(jq -r .title <<<"$json")"
body="$(jq -r '.body // ""' <<<"$json")"
labels="$(jq -r '[.labels[].name] | join(", ")' <<<"$json")"
avoided=0   # tokens estimados (bytes/4) que no se envían gracias a los filtros

case "$mode" in
  exec)
    if [[ "$(jq -r .state <<<"$json")" != "OPEN" ]]; then
      echo "✗ La issue #$issue no está abierta." >&2; exit 1
    fi
    if [[ "${FORCE:-0}" != "1" ]] && ! jq -e '[.labels[].name]
          | any(. == "size:S" or . == "size:M") and any(. == "task" or . == "bug")' <<<"$json" >/dev/null; then
      echo "✗ La issue #$issue no es una task/bug size:S o size:M ($labels)." >&2
      echo "  Solo se delegan esas (docs/agents/executor.md). FORCE=1 para forzar." >&2
      exit 1
    fi
    prompt="Implementa la issue #$issue: $title
Etiquetas: $labels

$body

Instrucciones:
- Sigue AGENTS.md; abre de docs/agents/ solo lo que esta tarea necesite.
- Cumple los criterios de aceptación de arriba, con tests si tocas src/ o api/.
- No hagas commit, push ni merge. No leas .env ni ficheros .ipynb en crudo.
- Al terminar ejecuta 'task check' y responde en 10 líneas como máximo: ficheros cambiados,
  resultado de 'task check' y lo que quede pendiente."
    model="$AGY_MODEL"
    agy_mode="accept-edits"
    ;;
  review)
    fork="$(git merge-base "$BASE" HEAD)"   # solo los cambios de esta rama
    diff="$(git -c core.quotePath=false diff "$fork" -- . ':(exclude)*.ipynb')"
    notebooks=()      # notebooks cambiados (versionados o nuevos)
    new_notebooks=()  # solo los nuevos: sin filtro se enviarían enteros
    while IFS= read -r -d '' f; do notebooks+=("$f"); done \
      < <(git diff -z --name-only "$fork" -- '*.ipynb')
    while IFS= read -r -d '' f; do
      if [[ "$f" == *.ipynb ]]; then notebooks+=("$f"); new_notebooks+=("$f"); continue; fi
      diff+=$'\n'"$(git -c core.quotePath=false diff --no-index -- /dev/null "$f" || true)"
    done < <(git ls-files -z --others --exclude-standard)

    # Notebooks: en vez del JSON (imágenes en base64), su código y markdown actuales.
    if (( ${#notebooks[@]} > 0 )); then
      nb_text=""
      for f in "${notebooks[@]}"; do
        if [[ ! -f "$f" ]]; then
          nb_text+=$'\n'"NOTEBOOK $f: eliminado"
          continue
        fi
        if ! nb_out="$(bash "$here/nb-read.sh" "$f")"; then
          echo "✗ $f no es legible como notebook (¿corrupto o con marcas de conflicto?)." >&2
          exit 1
        fi
        nb_text+=$'\n'"NOTEBOOK $f (versión actual, sin salidas):"$'\n'"$(sed '$d' <<<"$nb_out")"
      done
      diff+=$'\n'"$nb_text"

      # Evitado ≈ lo que se habría enviado sin filtro (diff de los versionados + nuevos
      # enteros) menos lo que se envía. Estimación bytes/4.
      raw_bytes="$(git diff "$fork" -- '*.ipynb' | wc -c | tr -d ' ')"
      for f in ${new_notebooks[@]+"${new_notebooks[@]}"}; do
        raw_bytes=$(( raw_bytes + $(wc -c <"$f" | tr -d ' ') ))
      done
      sent_bytes="$(printf '%s' "$nb_text" | wc -c | tr -d ' ')"
      avoided=$(( (raw_bytes - sent_bytes) / 4 ))
      if (( avoided < 0 )); then avoided=0; fi
    fi

    if ! grep -q '[^[:space:]]' <<<"$diff"; then
      echo "✗ No hay cambios respecto a $BASE que revisar." >&2; exit 1
    fi
    lines="$(wc -l <<<"$diff" | tr -d ' ')"
    if (( lines > MAX_DIFF_LINES )); then
      echo "✗ El diff tiene $lines líneas (máximo $MAX_DIFF_LINES). Divide la PR." >&2; exit 1
    fi
    prompt="Eres un revisor adversario con contexto limpio. No modifiques nada.
Revisa este diff frente a la issue #$issue: $title

$body

Busca solo problemas materiales: errores, casos límite, tests que faltan, reglas de AGENTS.md
incumplidas (secretos, test mirado más de una vez, lógica fuera de src/), código sobrante.
Si no hay ninguno, responde exactamente [LGTM]. Si los hay, lista cada uno con [P0]-[P3],
fichero:línea y la corrección propuesta en una línea. Máximo 300 palabras.

DIFF:
$diff"
    model="$AGY_REVIEW_MODEL"
    agy_mode="plan"
    ;;
  *) usage ;;
esac

bytes="$(printf '%s' "$prompt" | wc -c | tr -d ' ')"
if (( bytes > MAX_PROMPT_BYTES )); then
  echo "✗ El prompt ocupa $bytes bytes (máximo $MAX_PROMPT_BYTES). Divide la tarea o la PR." >&2
  exit 1
fi

# En modo headless agy no puede pedir permiso: solo se le permiten comprobaciones locales.
# Nunca `bash`, `task` a secas ni `gh`: el sandbox de agy tiene red y el gh de quien lo lanza,
# así que gh:backlog o un `gh` publicarían en GitHub con su cuenta. Las reglas casan por
# palabras completas: `command(bash scripts/x.sh)` permite `bash scripts/x.sh --dry-run`.
rules=(shellcheck "task check" "task lint" "task test" "task docs:check" "git status" "git diff"
  "uv run ruff" "uv run pytest")
if [[ -n "${ALLOW:-}" ]]; then
  # Solo un nombre de script, sin espacios ni `;`: p. ej. ALLOW="bash scripts/data-fetch.sh"
  if [[ ! "$ALLOW" =~ ^bash\ scripts/[A-Za-z0-9_-]+\.sh$ ]]; then
    echo "✗ ALLOW solo acepta 'bash scripts/<nombre>.sh' (recibido: $ALLOW)" >&2; exit 2
  fi
  rules+=("$ALLOW")
fi
settings="$(printf '%s\n' "${rules[@]}" \
  | jq -Rsc 'split("\n") | map(select(. != "") | "command(\(.))") | {permissions: {allow: .}}')"

allowed="$(printf "'%s', " "${rules[@]}")"
prompt+="

Terminal: solo puedes ejecutar ${allowed%, } (con sus argumentos). Cualquier otro comando se
deniega y termina la sesión sin resultado. Para listar, leer o buscar ficheros usa tus
herramientas de ficheros, no la terminal (nada de ls, cat, find ni grep)."

export RUFF_NO_CACHE=true   # el sandbox de agy no deja escribir .ruff_cache
echo "→ agy ($mode) · $model · issue #$issue · rama $branch" >&2
rc=0
out="$(agy -p "$prompt" --model "$model" --mode "$agy_mode" --sandbox --settings "$settings" \
  --output-format json </dev/null)" || rc=$?

if ! jq -e '.usage.total_tokens | numbers' <<<"$out" >/dev/null 2>&1; then
  printf '%s\n' "$out"            # salida no JSON (error de agy): se muestra tal cual
  exit $(( rc == 0 ? 1 : rc ))
fi

jq -r '.response // ""' <<<"$out"

# Registro y resumen: tokens usados, evitados (≈) y cuota restante.
entry="$(jq -c --arg mode "$mode" --arg issue "$issue" --arg model "$model" --argjson avoided "$avoided" '
  { ts: (now | todate), mode: $mode, issue: ($issue | tonumber), model: $model,
    status: .status, seconds: .duration_seconds,
    input: .usage.input_tokens, output: .usage.output_tokens,
    thinking: .usage.thinking_tokens, cache_read: .usage.cache_read_tokens,
    total: .usage.total_tokens, avoided_est: $avoided }' <<<"$out")"
printf '%s\n' "$entry" >>"$log"

quota="$(bash "$here/agent-usage.sh" --quota-line "$model" 2>/dev/null || echo "cuota: no disponible")"
jq -r --arg quota "$quota" '
  def k: if . >= 1000 then "\((. / 100 | floor) / 10)k" else tostring end;
  "tokens: \(.input | k) in · \(.output | k) out · \(.thinking | k) thinking · ≈\(.avoided_est | k) evitados · \($quota)"
' <<<"$entry" >&2

[[ "$(jq -r .status <<<"$entry")" == "SUCCESS" ]] || exit 1
