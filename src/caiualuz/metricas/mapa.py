"""Indicadores anuais que colorem o mapa dos municípios."""

import pandas as pd

from caiualuz.metricas.clima import calcular_percentual_em_tempo_bom

UNIDADES_CONSUMIDORAS_DE_REFERENCIA = 1000


def calcular_indicadores_do_mapa(
    interrupcoes_por_ano: pd.DataFrame,
    consumidores_por_ano: pd.Series,
    resumo_do_clima_por_ano: pd.DataFrame,
) -> pd.DataFrame:
    """Devolve os três indicadores do mapa para cada ano com interrupções.

    Args:
        interrupcoes_por_ano: saída de ``resumir_interrupcoes_por_ano``.
        consumidores_por_ano: unidades consumidoras dos conjuntos do município,
            com o ano como índice.
        resumo_do_clima_por_ano: interrupções por ``ano`` e ``tipo_de_dia``.

    Um indicador fica ausente quando falta o dado de que ele depende; o mapa
    mostra o município sem cor nesse ano, em vez de um zero enganoso.
    """
    indicadores = interrupcoes_por_ano[["ano", "mediana_de_restabelecimento_em_minutos"]].copy()
    consumidores = interrupcoes_por_ano["ano"].map(consumidores_por_ano).astype("float64")
    indicadores["interrupcoes_por_mil_unidades_consumidoras"] = (
        interrupcoes_por_ano["quantidade"]
        * UNIDADES_CONSUMIDORAS_DE_REFERENCIA
        / consumidores.where(consumidores > 0)
    )
    percentual_por_ano = {
        ano: calcular_percentual_em_tempo_bom(resumo_do_ano)
        for ano, resumo_do_ano in (
            # Sem nenhum ano com cobertura mínima, o resumo chega vazio.
            [] if resumo_do_clima_por_ano.empty else resumo_do_clima_por_ano.groupby("ano")
        )
    }
    indicadores["percentual_em_tempo_bom"] = (
        indicadores["ano"].map(percentual_por_ano).astype("float64")
    )
    return indicadores[
        [
            "ano",
            "interrupcoes_por_mil_unidades_consumidoras",
            "mediana_de_restabelecimento_em_minutos",
            "percentual_em_tempo_bom",
        ]
    ]
