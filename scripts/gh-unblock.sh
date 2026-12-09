#!/usr/bin/env bash
# Sincroniza la etiqueta `bloqueada` con las dependencias nativas de GitHub:
# la quita si ya no queda ningún bloqueante abierto, y la pone si falta.
# Uso: gh-unblock.sh [--dry-run]
set -euo pipefail

dry=0
case "${1:-}" in
  "") ;;
  --dry-run) dry=1 ;;
  *) echo "uso: $0 [--dry-run]" >&2; exit 2 ;;
esac

repo="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
changed=0

while IFS=$'\t' read -r number labelled; do
  open_blockers="$(gh api "repos/$repo/issues/$number/dependencies/blocked_by" \
    --jq '[.[] | select(.state == "open") | "#\(.number)"] | join(" ")')"
  if [[ "$labelled" == "true" && -z "$open_blockers" ]]; then
    echo "− #$number: sin bloqueantes abiertos → quito «bloqueada»"
    if [[ "$dry" == 0 ]]; then gh issue edit "$number" --remove-label bloqueada >/dev/null; fi
    changed=$((changed + 1))
  elif [[ "$labelled" == "false" && -n "$open_blockers" ]]; then
    echo "+ #$number: bloqueada por $open_blockers → pongo «bloqueada»"
    if [[ "$dry" == 0 ]]; then gh issue edit "$number" --add-label bloqueada >/dev/null; fi
    changed=$((changed + 1))
  fi
done < <(gh issue list --state open --limit 500 --json number,labels \
  --jq '.[] | "\(.number)\t\([.labels[].name] | index("bloqueada") != null)"')

prefix=""; [[ "$dry" == 1 ]] && prefix="[dry-run] "
echo "✓ ${prefix}etiqueta «bloqueada» al día ($changed cambios)"
