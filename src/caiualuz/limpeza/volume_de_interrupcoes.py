"""Conferência da quantidade de interrupções de cada distribuidora, ano a ano.

Se a ANEEL mudar a forma de escrever o CNPJ, ou publicar um arquivo pela
metade, as linhas de uma distribuidora somem sem nenhum valor inválido. A
quantidade por mês de um ano para o outro denuncia esse caso.
"""

from collections.abc import Mapping
from datetime import date
from itertools import pairwise

import pandas as pd

from caiualuz.esquemas import DadosForaDoEsquema

# De 2020 a 2026, a maior queda de um ano para o outro em interrupções por mês
# fica bem acima desta fração.
FRACAO_MINIMA_DO_ANO_ANTERIOR = 0.4
# Abaixo disso a variação de um ano para o outro é natural, e não um defeito.
QUANTIDADE_MINIMA_PARA_COMPARAR = 100
MESES_NO_ANO = 12


def exigir_volume_de_cada_distribuidora(
    interrupcoes: pd.DataFrame, sigla_por_cnpj: Mapping[int, str], ultimo_dia: date
) -> None:
    """Interrompe se uma distribuidora sumir ou encolher demais de um ano para o outro.

    Args:
        interrupcoes: todas as interrupções padronizadas do período.
        sigla_por_cnpj: distribuidoras esperadas, pelo CNPJ numérico.
        ultimo_dia: dia da interrupção mais recente; o ano dele é parcial.

    Raises:
        DadosForaDoEsquema: com a lista de distribuidoras e anos suspeitos.
    """
    contadas = interrupcoes[interrupcoes["entra_na_contagem"]]
    quantidades = contadas.groupby(
        [contadas["cnpj_da_distribuidora"], contadas["inicio"].dt.year]
    ).size()
    anos = sorted(contadas["inicio"].dt.year.unique())
    problemas = []
    for cnpj, sigla in sigla_por_cnpj.items():
        for anterior, ano in pairwise(anos):
            no_anterior = int(quantidades.get((cnpj, anterior), 0))
            no_ano = int(quantidades.get((cnpj, ano), 0))
            meses = ultimo_dia.month if ano == ultimo_dia.year else MESES_NO_ANO
            minimo = FRACAO_MINIMA_DO_ANO_ANTERIOR * no_anterior * meses / MESES_NO_ANO
            if no_anterior >= QUANTIDADE_MINIMA_PARA_COMPARAR and no_ano < minimo:
                problemas.append(f"{sigla}: {no_anterior} em {anterior} e {no_ano} em {ano}")
    if problemas:
        raise DadosForaDoEsquema(
            "Queda brusca no número de interrupções de uma distribuidora; o arquivo pode estar "
            "incompleto ou ter mudado a escrita do CNPJ ou das datas. " + "; ".join(problemas)
        )
