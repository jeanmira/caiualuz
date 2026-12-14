"""Ranking dos conjuntos elétricos pela relação entre DEC apurado e limite."""

import logging

import pandas as pd

registro = logging.getLogger(__name__)

# Um ano só serve de referência se pelo menos esta fração dos conjuntos com
# dado no ano tiver os 12 meses. Evita montar o ranking com meia dúzia de
# conjuntos caso a ANEEL publique dezembro aos poucos.
FRACAO_MINIMA_DE_CONJUNTOS_COMPLETOS = 0.5


def ultimo_ano_completo(indicadores_anuais: pd.DataFrame) -> int:
    """Ano mais recente em que a maioria dos conjuntos tem os 12 meses publicados.

    O ano em curso tem menos meses e, por isso, valores menores; compará-lo com
    o limite anual daria a impressão errada de que tudo está dentro do limite.
    """
    fracao_de_conjuntos_completos = indicadores_anuais.groupby("ano")["ano_completo"].mean()
    anos_completos = fracao_de_conjuntos_completos[
        fracao_de_conjuntos_completos >= FRACAO_MINIMA_DE_CONJUNTOS_COMPLETOS
    ].index
    if anos_completos.empty:
        raise ValueError("Nenhum ano tem os 12 meses de indicadores publicados.")
    return int(anos_completos.max())


def montar_ranking(indicadores_anuais: pd.DataFrame, ano: int) -> pd.DataFrame:
    """Ordena os conjuntos de um ano da maior razão DEC/limite para a menor.

    Empates são desfeitos pelo código do conjunto, para que a ordem não mude
    entre uma execução e outra. Conjuntos sem limite publicado não podem ser
    comparados: vão para o fim da lista e ficam sem posição.
    """
    do_ano = indicadores_anuais[indicadores_anuais["ano"] == ano]
    conjuntos_do_ano = do_ano[do_ano["ano_completo"]]
    quantidade_de_incompletos = len(do_ano) - len(conjuntos_do_ano)
    if quantidade_de_incompletos:
        registro.warning(
            "%d conjuntos ficaram fora do ranking de %d por não terem os 12 meses.",
            quantidade_de_incompletos,
            ano,
        )
    ranking = conjuntos_do_ano.sort_values(
        ["razao_de_dec", "codigo_do_conjunto"], ascending=[False, True], na_position="last"
    ).reset_index(drop=True)
    tem_razao = ranking["razao_de_dec"].notna()
    ranking["posicao"] = (tem_razao.cumsum()).where(tem_razao).astype("Int64")
    return ranking


def contar_conjuntos_acima_do_limite_por_ano(indicadores_anuais: pd.DataFrame) -> pd.DataFrame:
    """Conta, em cada ano, quantos conjuntos ficaram acima do limite de DEC e de FEC.

    Só entram conjuntos com limite de DEC publicado no ano (a ANEEL publica os
    limites de DEC e de FEC juntos). ``ano_completo`` indica se
    os conjuntos têm os 12 meses; em ano parcial a contagem tende a ser menor,
    porque o apurado ainda está acumulando.
    """
    com_limite = indicadores_anuais[indicadores_anuais["razao_de_dec"].notna()]
    por_ano = com_limite.groupby("ano")
    contagem = pd.DataFrame(
        {
            "conjuntos_com_limite": por_ano.size(),
            "acima_do_limite_de_dec": por_ano["razao_de_dec"].agg(_contar_acima_de_um),
            "acima_do_limite_de_fec": por_ano["razao_de_fec"].agg(_contar_acima_de_um),
            "ano_completo": por_ano["ano_completo"].all(),
        }
    )
    return contagem.reset_index()


def _contar_acima_de_um(razoes: pd.Series) -> int:
    """Razão maior que 1 significa apurado maior que o limite."""
    return int((razoes > 1).sum())
