#!/usr/bin/env bash
# Lista las issues abiertas sin triar según docs/agents/triage.md. Solo lee.
# Sale con 1 si alguna incumple, para poder usarlo como comprobación.
set -euo pipefail

issues="$(gh issue list --state open --limit 500 --json number,title,labels,milestone)"

report="$(jq -r '
  def has(p): [.labels[].name | select(startswith(p))] | length;
  def is(n): [.labels[].name | select(. == n)] | length;
  .[]
  | (is("story") + is("task") + is("spike") + is("bug")) as $type
  | [ (if $type != 1 then "tipo (\($type))" else empty end),
      (if is("story") == 0 and has("size:") != 1 then "size: (\(has("size:")))" else empty end),
      (if is("story") == 1 and has("size:") > 0 then "size: en historia (se suma de sus tareas)" else empty end),
      (if has("prio:") != 1 then "prio: (\(has("prio:")))" else empty end),
      (if has("area:") < 1 then "area:" else empty end),
      (if has("nivel:") != 1 then "nivel: (\(has("nivel:")))" else empty end),
      (if .milestone == null then "hito" else empty end),
      (if is("size:XL") == 1 then "size:XL → dividir" else empty end)
    ] as $missing
  | select($missing | length > 0)
  | "#\(.number) \(.title)\n    falta o sobra: \($missing | join(", "))"
' <<<"$issues")"

if [[ -n "$report" ]]; then
  echo "✗ Issues sin triar (ver docs/agents/triage.md):"
  echo "$report"
  exit 1
fi
echo "✓ Todas las issues abiertas están triadas ($(jq length <<<"$issues"))"
