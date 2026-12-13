"""Comparação descritiva das interrupções em dias de clima severo e de tempo bom."""

import pandas as pd

from cadealuz.juncao.classificacao_do_dia import TIPOS_DE_DIA
from cadealuz.juncao.interrupcoes_com_clima import juntar_interrupcoes_com_tipo_de_dia


def resumir_por_tipo_de_dia(
    interrupcoes: pd.DataFrame, dias_classificados: pd.DataFrame
) -> pd.DataFrame:
    """Devolve, para cada tipo de dia, quantos dias houve e quantas interrupções começaram neles.

    Entram somente interrupções não programadas de 3 minutos ou mais: um
    desligamento programado é marcado com antecedência e não depende do clima
    do dia.

    O resultado descreve o que foi registrado; não mede o efeito do clima.
    A estação meteorológica pode estar a dezenas de quilômetros da rede, e
    fatores como descargas atmosféricas não são medidos por ela.
    """
    nao_programadas = interrupcoes[interrupcoes["entra_na_contagem"] & ~interrupcoes["programada"]]
    nao_programadas = juntar_interrupcoes_com_tipo_de_dia(nao_programadas, dias_classificados)

    dias_por_tipo = dias_classificados.groupby("tipo_de_dia").size()
    interrupcoes_por_tipo = nao_programadas.groupby("tipo_de_dia")
    resumo = pd.DataFrame(
        {
            "dias": dias_por_tipo,
            "interrupcoes": interrupcoes_por_tipo.size(),
            "unidades_consumidoras_atingidas": interrupcoes_por_tipo[
                "unidades_consumidoras_atingidas"
            ].sum(),
            "mediana_de_restabelecimento_em_minutos": interrupcoes_por_tipo[
                "duracao_em_minutos"
            ].median(),
        }
    ).reindex(list(TIPOS_DE_DIA))
    colunas_de_contagem = ["dias", "interrupcoes", "unidades_consumidoras_atingidas"]
    resumo[colunas_de_contagem] = resumo[colunas_de_contagem].fillna(0).astype("int64")

    # Onde não houve nenhum dia, a média por dia é zero, e não uma divisão por zero.
    dias_ou_ausente = resumo["dias"].where(resumo["dias"] > 0)
    resumo["interrupcoes_por_dia"] = (resumo["interrupcoes"] / dias_ou_ausente).fillna(0.0)
    resumo["unidades_consumidoras_atingidas_por_dia"] = (
        resumo["unidades_consumidoras_atingidas"] / dias_ou_ausente
    ).fillna(0.0)
    return resumo.rename_axis("tipo_de_dia").reset_index()
