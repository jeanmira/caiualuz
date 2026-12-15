"""Cobertura das estações em cada ano: quanto do ano foi de fato medido.

Um dia com poucas horas medidas só é classificado quando já registrou chuva ou
vento acima do limiar. Num ano em que a estação quase não mediu, sobram quase só
dias severos, e o percentual em tempo bom tende a zero sem que isso diga algo
sobre o tempo. Por isso um ano pouco medido fica fora da comparação inteiro.
"""

from collections.abc import Collection
from datetime import date

import pandas as pd

from caiualuz.metricas.meses_ausentes import Mes

MESES_DO_ANO = range(1, 13)


def medir_cobertura_por_ano(
    dias_considerados: pd.Series, dias_medidos: Collection[date], cobertura_minima: float
) -> pd.DataFrame:
    """Uma linha por ano, com a fração dos dias em que alguma estação mediu.

    Args:
        dias_considerados: datas em que o lugar existe e o arquivo da ANEEL tem dados.
        dias_medidos: datas em que ao menos uma estação mediu o mínimo de horas.
        cobertura_minima: fração a partir da qual o ano entra na comparação.
    """
    anos = pd.to_datetime(dias_considerados).dt.year.rename("ano")
    tabela = (
        dias_considerados.isin(dias_medidos)
        .groupby(anos)
        .agg(dias_considerados="size", dias_com_medicao="sum")
        .reset_index()
    )
    tabela["cobertura"] = tabela["dias_com_medicao"] / tabela["dias_considerados"]
    tabela["entra_na_comparacao"] = tabela["cobertura"] >= cobertura_minima
    return tabela.astype({"ano": "int64", "dias_com_medicao": "int64"})


def listar_meses_sem_cobertura(cobertura_por_ano: pd.DataFrame) -> set[Mes]:
    """Todos os meses dos anos que não entram na comparação."""
    reprovados = cobertura_por_ano.loc[~cobertura_por_ano["entra_na_comparacao"], "ano"]
    return {(int(ano), mes) for ano in reprovados for mes in MESES_DO_ANO}
