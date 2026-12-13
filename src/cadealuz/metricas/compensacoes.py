"""Compensações pagas aos consumidores por violação dos limites de continuidade.

Quando uma unidade consumidora fica sem energia por mais tempo ou mais vezes do
que o limite individual (indicadores DIC, FIC, DMIC e DICRI), a distribuidora
credita uma compensação na fatura. A ANEEL publica, por conjunto e por mês, o
valor pago e a quantidade de compensações, separados por faixa de tensão.

As siglas seguem o arquivo ``dominio-indicadores.csv`` da ANEEL. O sufixo diz
qual limite foi violado: sem sufixo, o limite do mês; ``T``, o do trimestre;
``A``, o do ano; ``DC``, o de dia crítico (DICRI); ``DS``, o de situação de
emergência (DISE). São pagamentos distintos, por isso a soma de todos é o
total pago. Nem todas as siglas existem em todos os anos (nos dados de 2020 a
2026, ``T`` e ``A`` só têm valores até 2021 e ``DS`` só aparece em 2026), o que
limita a comparação entre anos.
"""

import pandas as pd

# Siglas que começam assim são valores pagos (PG) ou quantidades (QT) a
# unidades consumidoras (UC) e a unidades geradoras (UG).
PREFIXOS_DE_VALOR_PAGO = ("PGUC", "PGUG")
PREFIXOS_DE_QUANTIDADE = ("QTUC", "QTUG")
# As siglas com TRP tratam de nível de tensão, que é outro assunto.
TRECHO_DAS_SIGLAS_DE_TENSAO = "TRP"


def somar_compensacoes_por_ano(compensacoes: pd.DataFrame) -> pd.DataFrame:
    """Soma, por ano, o valor pago e a quantidade de compensações por continuidade.

    A quantidade conta compensações, não consumidores diferentes: a mesma
    unidade consumidora pode ser compensada em vários meses do ano.
    """
    de_continuidade = compensacoes[
        ~compensacoes["indicador"].str.contains(TRECHO_DAS_SIGLAS_DE_TENSAO, regex=False)
    ]
    valores_pagos = de_continuidade[
        de_continuidade["indicador"].str.startswith(PREFIXOS_DE_VALOR_PAGO)
    ]
    quantidades = de_continuidade[
        de_continuidade["indicador"].str.startswith(PREFIXOS_DE_QUANTIDADE)
    ]
    resumo = pd.DataFrame(
        {
            "valor_pago_em_reais": valores_pagos.groupby("ano")["valor"].sum(),
            "quantidade_de_compensacoes": quantidades.groupby("ano")["valor"].sum(),
            "meses_com_dado": de_continuidade.groupby("ano")["mes"].nunique(),
        }
    )
    resumo["valor_pago_em_reais"] = resumo["valor_pago_em_reais"].fillna(0.0)
    resumo["quantidade_de_compensacoes"] = (
        resumo["quantidade_de_compensacoes"].fillna(0).round().astype("int64")
    )
    return resumo.rename_axis("ano").reset_index()
