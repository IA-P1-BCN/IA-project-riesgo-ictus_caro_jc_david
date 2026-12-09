#!/usr/bin/env bash
# Consumo de agy: totales de .agent-usage.jsonl (personal) y cuota restante de la cuenta.
# Uso: agent-usage.sh                       informe completo (task agent:usage)
#      agent-usage.sh --quota-line <modelo>  una línea de cuota del grupo del modelo
set -euo pipefail

# agy agrupa la cuota por familia de modelos.
group_for() {
  case "$1" in
    gemini-*) echo "Gemini Models" ;;
    *) echo "Claude and GPT models" ;;
  esac
}

quota_line() {
  agy usage --json </dev/null | jq -r --arg g "$1" '
    [ .command.data.groups[] | select(.name == $g) | .buckets[]
      | "\(if .window == "weekly" then "semanal" else .window end) \(.remaining_fraction * 100 | floor)%"
        + (if .reset_time then " (reinicia \(.reset_time[0:16] | sub("T"; " ")) UTC)" else "" end) ]
    | "cuota \($g): " + join(", ")'
}

if [[ "${1:-}" == "--quota-line" ]]; then
  quota_line "$(group_for "${2:?falta el modelo}")"
  exit 0
fi
(( $# == 0 )) || { echo "uso: $0 [--quota-line <modelo>]" >&2; exit 2; }

cd "$(git rev-parse --show-toplevel)"
log=".agent-usage.jsonl"

# Solo líneas válidas: una ejecución interrumpida puede dejar una línea a medias.
valid() { jq -cR 'fromjson? | select(type == "object" and (.total | type) == "number")' "$log"; }

if [[ -s "$log" ]] && [[ -n "$(valid)" ]]; then
  echo "Consumo de agy registrado en este equipo (${log}):"
  valid | jq -rs '
    def k: if . >= 1000 then "\((. / 100 | floor) / 10)k" else tostring end;
    def row(name): "  \(name | .+"        " | .[0:8]) \(length | tostring | .+" llamadas")  usados \(map(.total) | add | k)  (in \(map(.input) | add | k) · out \(map(.output) | add | k) · thinking \(map(.thinking) | add | k))  ≈evitados \(map(.avoided_est // 0) | add | k)";
    (group_by(.mode)[] | row(.[0].mode)),
    row("total"),
    "  desde \(.[0].ts[0:10]) · los tokens usados son trabajo movido a agy; los evitados son estimados (bytes/4)"
  '
else
  echo "Sin llamadas registradas todavía (${log})."
fi
if [[ -s "$log" ]]; then
  skipped=$(( $(grep -c . "$log" || true) - $(valid | grep -c . || true) ))
  if (( skipped > 0 )); then echo "  ($skipped líneas no válidas ignoradas)"; fi
fi

echo
quota_line "Gemini Models" 2>/dev/null || echo "cuota Gemini Models: no disponible (¿agy instalado y con sesión?)"
quota_line "Claude and GPT models" 2>/dev/null || echo "cuota Claude and GPT models: no disponible"
