"""Limite de valores não reconhecidos em cada arquivo anual de interrupções.

A limpeza tolera um valor estranho aqui e ali: uma data ilegível vira ausente,
uma causa desconhecida vira "Não classificada". Quando a ANEEL muda o formato de
uma coluna, porém, quase todas as linhas caem nesse caso, e o pipeline
publicaria zeros com aparência de dado. Por isso cada arquivo tem de ficar
abaixo de um limite de valores não reconhecidos. Nos arquivos de 2020 a 2026
são no máximo 0,2% das causas e nenhum valor das outras colunas.
"""

import pandas as pd

from caiualuz.esquemas import DadosForaDoEsquema

FRACAO_MAXIMA_NAO_RECONHECIDA = 0.01
FRACAO_MAXIMA_DE_CAUSAS_NAO_RECONHECIDAS = 0.05
# Nas amostras de teste e numa distribuidora muito pequena, uma linha só já
# passaria do percentual; abaixo desta quantidade o limite não é cobrado.
QUANTIDADE_MINIMA_DE_LINHAS = 100


def exigir_valores_reconhecidos(
    nome_da_coluna: str,
    nao_reconhecidos: pd.Series,
    fracao_maxima: float = FRACAO_MAXIMA_NAO_RECONHECIDA,
) -> None:
    """Interrompe o processamento se a coluna tiver valores demais fora do formato conhecido.

    Args:
        nome_da_coluna: nome usado na mensagem de erro.
        nao_reconhecidos: para cada linha, se o valor não foi reconhecido.
        fracao_maxima: fração tolerada, de 0 a 1.

    Raises:
        DadosForaDoEsquema: se a fração passar do limite.
    """
    if len(nao_reconhecidos) < QUANTIDADE_MINIMA_DE_LINHAS:
        return
    fracao = float(nao_reconhecidos.mean())
    if fracao > fracao_maxima:
        raise DadosForaDoEsquema(
            f"{nome_da_coluna}: {fracao:.1%} dos valores do arquivo não foram reconhecidos "
            f"(limite de {fracao_maxima:.0%}). O formato da coluna deve ter mudado: "
            "revise caiualuz/limpeza/interrupcoes.py antes de publicar."
        )
