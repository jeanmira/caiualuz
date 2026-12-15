#!/usr/bin/env bash
# Baixa as fontes na atualização semanal e tenta de novo, com espera, quando uma
# delas está fora do ar. Cada download já repete falhas curtas por conta própria;
# aqui a espera é de minutos, para quedas mais longas.
#
# Uso: scripts/baixar_com_novas_tentativas.sh python -m caiualuz baixar
#
# Escreve "situacao" nas saídas do passo do GitHub Actions:
#   baixado             as fontes estão em data/raw
#   fonte-indisponivel  todas as tentativas falharam: termina com um aviso, sem
#                       reprovar, e os dados publicados não mudam
# Um erro que não é da fonte reprova na hora: esperar não resolveria.
set -uo pipefail

TENTATIVAS=3
ESPERA_EM_SEGUNDOS=${ESPERA_EM_SEGUNDOS:-600}
LIMITE_DE_CADA_TENTATIVA=30m
# 75: o pipeline diz que a fonte não respondeu. 124: o timeout esgotou o limite.
CODIGO_DE_FONTE_INDISPONIVEL=75
CODIGO_DE_TEMPO_ESGOTADO=124

mensagens=$(mktemp)
trap 'rm -f "$mensagens"' EXIT

ultimo_erro() {
  grep ERROR "$mensagens" | tail -n 1
}

for tentativa in $(seq "$TENTATIVAS"); do
  timeout "$LIMITE_DE_CADA_TENTATIVA" "$@" 2>&1 | tee "$mensagens"
  codigo=${PIPESTATUS[0]}
  if [ "$codigo" -eq 0 ]; then
    echo "situacao=baixado" >> "$GITHUB_OUTPUT"
    exit 0
  fi
  if [ "$codigo" -ne "$CODIGO_DE_FONTE_INDISPONIVEL" ] && [ "$codigo" -ne "$CODIGO_DE_TEMPO_ESGOTADO" ]; then
    echo "::error title=Erro ao baixar::$(ultimo_erro)"
    exit "$codigo"
  fi
  echo "Tentativa $tentativa de $TENTATIVAS: uma fonte não respondeu."
  if [ "$tentativa" -lt "$TENTATIVAS" ]; then sleep "$ESPERA_EM_SEGUNDOS"; fi
done

aviso="Uma fonte não respondeu em $TENTATIVAS tentativas. Os dados publicados continuam os mesmos; a próxima execução tenta de novo. $(ultimo_erro)"
echo "::warning title=Fonte fora do ar::$aviso"
echo "$aviso" >> "$GITHUB_STEP_SUMMARY"
echo "situacao=fonte-indisponivel" >> "$GITHUB_OUTPUT"
