"""DEC e FEC anuais de cada conjunto elétrico, comparados aos limites da ANEEL.

DEC é a duração equivalente de interrupção por unidade consumidora (horas) e
FEC é a frequência equivalente (número de interrupções). A ANEEL publica os
dois por mês; o valor do ano é a soma dos meses.
"""

from datetime import date, timedelta

import pandas as pd

from caiualuz.esquemas import ESQUEMA_DOS_INDICADORES_ANUAIS, validar

MESES_DE_UM_ANO_COMPLETO = 12
# A ANEEL publica DEC e FEC com duas casas decimais.
CASAS_DECIMAIS_DOS_INDICADORES = 2
SIGLA_DO_NUMERO_DE_CONSUMIDORES = "NumCon"
COLUNAS_QUE_IDENTIFICAM_UM_ANO = ["codigo_do_conjunto", "ano"]


def calcular_indicadores_anuais(indicadores: pd.DataFrame, limites: pd.DataFrame) -> pd.DataFrame:
    """Soma os meses de cada ano e compara o resultado com o limite do mesmo ano.

    Returns:
        Uma linha por conjunto e ano, com ``dec``, ``fec``, ``limite_de_dec``,
        ``limite_de_fec``, ``razao_de_dec`` e ``razao_de_fec`` (apurado dividido
        pelo limite; acima de 1 significa acima do limite), ``meses_com_dado``,
        ``ano_completo`` e ``consumidores``. Quando a ANEEL não publicou limite
        para o ano, limite e razão ficam ausentes.
    """
    tabela_anual = _somar_meses(indicadores, "DEC", "dec").merge(
        _somar_meses(indicadores, "FEC", "fec"), on=COLUNAS_QUE_IDENTIFICAM_UM_ANO, how="outer"
    )
    tabela_anual = tabela_anual.merge(
        _contar_meses_com_dado(indicadores), on=COLUNAS_QUE_IDENTIFICAM_UM_ANO, how="left"
    )
    tabela_anual = tabela_anual.merge(
        _consumidores_no_ultimo_mes(indicadores), on=COLUNAS_QUE_IDENTIFICAM_UM_ANO, how="left"
    )
    for sigla, nome_da_coluna in (("DEC", "dec"), ("FEC", "fec")):
        tabela_anual = tabela_anual.merge(
            _limites_de_um_indicador(limites, sigla, f"limite_de_{nome_da_coluna}"),
            on=COLUNAS_QUE_IDENTIFICAM_UM_ANO,
            how="left",
        )
        # Limite zero ou negativo não permite comparação: a razão fica ausente.
        limite_valido = tabela_anual[f"limite_de_{nome_da_coluna}"].where(
            tabela_anual[f"limite_de_{nome_da_coluna}"] > 0
        )
        tabela_anual[f"razao_de_{nome_da_coluna}"] = tabela_anual[nome_da_coluna] / limite_valido
        # Sem nenhum limite publicado, as duas colunas ficam vazias e o pandas as
        # guarda como texto; o tipo numérico é fixado aqui, e não pelo esquema.
        tabela_anual = tabela_anual.astype(
            {f"limite_de_{nome_da_coluna}": "float64", f"razao_de_{nome_da_coluna}": "float64"}
        )
    tabela_anual["ano_completo"] = tabela_anual["meses_com_dado"] == MESES_DE_UM_ANO_COMPLETO
    tabela_anual = tabela_anual.merge(
        _nome_mais_recente_de_cada_conjunto(indicadores), on="codigo_do_conjunto", how="left"
    )
    tabela_anual = tabela_anual.sort_values(COLUNAS_QUE_IDENTIFICAM_UM_ANO).reset_index(drop=True)
    return validar(tabela_anual, ESQUEMA_DOS_INDICADORES_ANUAIS)


def _somar_meses(indicadores: pd.DataFrame, sigla: str, nome_da_coluna: str) -> pd.DataFrame:
    valores_do_indicador = indicadores[indicadores["indicador"] == sigla]
    return (
        valores_do_indicador.groupby(COLUNAS_QUE_IDENTIFICAM_UM_ANO)["valor"]
        .sum()
        # Somar números de ponto flutuante deixa resíduos como 3,8500000000000005.
        # Sem o arredondamento, dois conjuntos com o mesmo DEC ficariam em ordem
        # arbitrária no ranking e um DEC igual ao limite poderia parecer maior.
        .round(CASAS_DECIMAIS_DOS_INDICADORES)
        .rename(nome_da_coluna)
        .reset_index()
    )


def _contar_meses_com_dado(indicadores: pd.DataFrame) -> pd.DataFrame:
    """Conta os meses em que o DEC foi publicado com valor."""
    meses_do_dec = indicadores[(indicadores["indicador"] == "DEC") & indicadores["valor"].notna()]
    return (
        meses_do_dec.groupby(COLUNAS_QUE_IDENTIFICAM_UM_ANO)["mes"]
        .nunique()
        .rename("meses_com_dado")
        .reset_index()
    )


def _consumidores_no_ultimo_mes(indicadores: pd.DataFrame) -> pd.DataFrame:
    """Número de consumidores do conjunto no último mês publicado de cada ano."""
    consumidores = indicadores[indicadores["indicador"] == SIGLA_DO_NUMERO_DE_CONSUMIDORES]
    ultimo_mes_de_cada_ano = consumidores.sort_values("mes").drop_duplicates(
        COLUNAS_QUE_IDENTIFICAM_UM_ANO, keep="last"
    )
    tabela = ultimo_mes_de_cada_ano[[*COLUNAS_QUE_IDENTIFICAM_UM_ANO, "valor"]].rename(
        columns={"valor": "consumidores"}
    )
    return tabela.assign(consumidores=tabela["consumidores"].round().astype("Int64"))


def _limites_de_um_indicador(
    limites: pd.DataFrame, sigla: str, nome_da_coluna: str
) -> pd.DataFrame:
    limites_do_indicador = limites[limites["indicador"] == sigla]
    return limites_do_indicador[[*COLUNAS_QUE_IDENTIFICAM_UM_ANO, "limite"]].rename(
        columns={"limite": nome_da_coluna}
    )


def _nome_mais_recente_de_cada_conjunto(indicadores: pd.DataFrame) -> pd.DataFrame:
    """Um conjunto pode mudar de grafia ao longo dos anos; vale a mais recente."""
    return (
        indicadores.sort_values(["ano", "mes"])
        .drop_duplicates("codigo_do_conjunto", keep="last")[
            ["codigo_do_conjunto", "nome_do_conjunto"]
        ]
        .reset_index(drop=True)
    )


def encontrar_inicio_de_cada_conjunto(indicadores: pd.DataFrame) -> dict[int, date]:
    """Primeiro dia do primeiro mês com DEC publicado de cada conjunto.

    A ANEEL publica o DEC de um conjunto a partir da sua criação. Contar dias
    antes disso poria na conta dias em que o conjunto não existia, sem nenhuma
    interrupção registrada, e baixaria as interrupções por dia.
    """
    return {
        codigo: date(ano, mes, 1)
        for codigo, (ano, mes) in _meses_extremos_com_dec(indicadores, primeiro=True).items()
    }


def encontrar_fim_de_cada_conjunto(indicadores: pd.DataFrame) -> dict[int, date]:
    """Último dia com DEC dos conjuntos extintos; os que ainda existem não entram.

    Extinto é o conjunto cujo último DEC vem antes do último mês publicado pela
    mesma distribuidora. Sem essa comparação, uma atualização feita antes de a
    ANEEL publicar os últimos meses encerraria todos os conjuntos de uma vez.
    """
    dec = indicadores[indicadores["indicador"] == "DEC"]
    ultimo_mes_da_distribuidora = (
        (dec["ano"] * 12 + dec["mes"]).groupby(dec["cnpj_da_distribuidora"]).max()
    )
    distribuidora_de_cada_conjunto = dec.groupby("codigo_do_conjunto")[
        "cnpj_da_distribuidora"
    ].last()
    fins = {}
    for codigo, (ano, mes) in _meses_extremos_com_dec(indicadores, primeiro=False).items():
        cnpj = distribuidora_de_cada_conjunto[codigo]
        if ano * 12 + mes < ultimo_mes_da_distribuidora[cnpj]:
            primeiro_dia_do_mes_seguinte = date(ano + mes // 12, mes % 12 + 1, 1)
            fins[codigo] = primeiro_dia_do_mes_seguinte - timedelta(days=1)
    return fins


def _meses_extremos_com_dec(
    indicadores: pd.DataFrame, primeiro: bool
) -> dict[int, tuple[int, int]]:
    dec = indicadores[indicadores["indicador"] == "DEC"].sort_values(["ano", "mes"])
    extremos = dec.drop_duplicates("codigo_do_conjunto", keep="first" if primeiro else "last")
    return {
        int(linha.codigo_do_conjunto): (int(linha.ano), int(linha.mes))
        for linha in extremos.itertuples()
    }
