#!/usr/bin/env bash
# Roda um comando e, se ele falhar, publica as últimas mensagens de erro como
# anotação do GitHub Actions: as anotações são públicas, e o log completo só abre
# com login. O código de saída é o do comando.
#
# Uso: scripts/anotar_falha.sh python -m caiualuz processar
set -uo pipefail

QUANTIDADE_DE_LINHAS=8
mensagens=$(mktemp)
trap 'rm -f "$mensagens"' EXIT

"$@" 2>&1 | tee "$mensagens"
codigo=${PIPESTATUS[0]}
if [ "$codigo" -ne 0 ]; then
  grep -E '(ERROR|Error|Killed|^FAILED|^not ok|^E  )' "$mensagens" | tail -n "$QUANTIDADE_DE_LINHAS" |
    while IFS= read -r linha; do echo "::error title=Erro::$linha"; done
  echo "::error title=Comando que falhou (código $codigo)::$*"
fi
exit "$codigo"
