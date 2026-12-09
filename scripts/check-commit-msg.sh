#!/usr/bin/env bash
# Valida un mensaje de commit contra Conventional Commits.
# Uso: check-commit-msg.sh <fichero-con-el-mensaje>   (así lo llama el hook commit-msg)
#      check-commit-msg.sh -m "feat(api): ..."         (para probar a mano)
set -euo pipefail

if [[ "${1:-}" == "-m" ]]; then
  subject="${2:-}"
else
  subject="$(head -n1 "${1:?falta el fichero del mensaje}")"
fi

# Commits que genera git y no escribe una persona.
if [[ "$subject" =~ ^(Merge\ (branch|pull\ request|remote-tracking|commit|tag)\ |Revert\ \"|fixup!\ |squash!\ ) ]]; then
  exit 0
fi

types='feat|fix|docs|chore|refactor|test|ci|perf|build|style|revert'
pattern="^(${types})(\([a-z0-9._/-]+\))?!?: .{1,100}$"

if [[ ! "$subject" =~ $pattern ]]; then
  {
    echo "✗ Mensaje de commit no convencional: \"$subject\""
    echo "  Formato: tipo(ámbito): descripción   (tipos: ${types//|/, })"
    echo "  Ejemplo: feat(model): añade red densa con dropout (#12)"
    echo "  Guía: docs/agents/workflow.md"
  } >&2
  exit 1
fi
