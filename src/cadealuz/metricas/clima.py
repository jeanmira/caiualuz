"""Comparação descritiva das interrupções em dias de clima severo e de tempo bom."""

import pandas as pd

from cadealuz.juncao.classificacao_do_dia import (
    CLIMA_SEVERO,
    COLUNA_DA_ESTACAO,
    TEMPO_BOM,
    TIPOS_DE_DIA,
)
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

    # Onde não houve nenhum dia não existe média por dia: o valor fica ausente.
    dias_ou_ausente = resumo["dias"].where(resumo["dias"] > 0)
    resumo["interrupcoes_por_dia"] = resumo["interrupcoes"] / dias_ou_ausente
    resumo["unidades_consumidoras_atingidas_por_dia"] = (
        resumo["unidades_consumidoras_atingidas"] / dias_ou_ausente
    )
    return resumo.rename_axis("tipo_de_dia").reset_index()


def calcular_percentual_em_tempo_bom(resumo: pd.DataFrame) -> float | None:
    """Percentual das interrupções classificadas que começaram em dia de tempo bom.

    As interrupções em dias sem dado meteorológico ficam fora da conta: não se
    sabe em qual das duas categorias cairiam. Sem nenhuma interrupção
    classificada, o percentual não existe e a função devolve ``None``.
    """
    interrupcoes_por_tipo = resumo.groupby("tipo_de_dia")["interrupcoes"].sum()
    em_tempo_bom = int(interrupcoes_por_tipo.get(TEMPO_BOM, 0))
    classificadas = em_tempo_bom + int(interrupcoes_por_tipo.get(CLIMA_SEVERO, 0))
    if classificadas == 0:
        return None
    return 100 * em_tempo_bom / classificadas


def listar_dias_com_mais_interrupcoes(
    interrupcoes: pd.DataFrame, dias_classificados: pd.DataFrame, quantidade_de_dias: int = 10
) -> pd.DataFrame:
    """Devolve os dias com mais interrupções não programadas iniciadas, com o clima medido.

    Serve para o leitor conferir casos concretos: a data, o tipo de dia, a
    chuva e a rajada registradas pela estação.
    """
    nao_programadas = interrupcoes[interrupcoes["entra_na_contagem"] & ~interrupcoes["programada"]]
    interrupcoes_por_data = (
        nao_programadas.groupby(nao_programadas["inicio"].dt.date).size().rename("interrupcoes")
    )
    dias_com_contagem = dias_classificados.merge(
        interrupcoes_por_data, left_on="data", right_index=True, how="inner"
    )
    colunas = [
        "data",
        "tipo_de_dia",
        "interrupcoes",
        "chuva_em_milimetros",
        "rajada_maxima_em_quilometros_por_hora",
    ]
    if COLUNA_DA_ESTACAO in dias_com_contagem.columns:
        colunas.append(COLUNA_DA_ESTACAO)
    return (
        dias_com_contagem.sort_values(["interrupcoes", "data"], ascending=[False, True])
        .head(quantidade_de_dias)[colunas]
        .reset_index(drop=True)
    )
