"""Ranking dos conjuntos elétricos pela relação entre DEC apurado e limite."""

import pandas as pd


def ultimo_ano_completo(indicadores_anuais: pd.DataFrame) -> int:
    """Ano mais recente em que há conjunto com os 12 meses publicados.

    O ano em curso tem menos meses e, por isso, valores menores; compará-lo com
    o limite anual daria a impressão errada de que tudo está dentro do limite.
    """
    anos_completos = indicadores_anuais.loc[indicadores_anuais["ano_completo"], "ano"]
    if anos_completos.empty:
        raise ValueError("Nenhum ano tem os 12 meses de indicadores publicados.")
    return int(anos_completos.max())


def montar_ranking(indicadores_anuais: pd.DataFrame, ano: int) -> pd.DataFrame:
    """Ordena os conjuntos de um ano da maior razão DEC/limite para a menor.

    Empates são desfeitos pelo código do conjunto, para que a ordem não mude
    entre uma execução e outra. Conjuntos sem limite publicado não podem ser
    comparados: vão para o fim da lista e ficam sem posição.
    """
    conjuntos_do_ano = indicadores_anuais[
        (indicadores_anuais["ano"] == ano) & indicadores_anuais["ano_completo"]
    ]
    ranking = conjuntos_do_ano.sort_values(
        ["razao_de_dec", "codigo_do_conjunto"], ascending=[False, True], na_position="last"
    ).reset_index(drop=True)
    tem_razao = ranking["razao_de_dec"].notna()
    ranking["posicao"] = (tem_razao.cumsum()).where(tem_razao).astype("Int64")
    return ranking
