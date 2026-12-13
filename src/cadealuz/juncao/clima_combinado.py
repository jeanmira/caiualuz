"""Combinação do clima diário de várias estações em uma série por município."""

from collections.abc import Sequence

import pandas as pd

from cadealuz.configuracao import LimiaresDeClima


def combinar_clima_das_estacoes(
    clima_por_estacao: Sequence[tuple[str, pd.DataFrame]], limiares: LimiaresDeClima
) -> pd.DataFrame:
    """Escolhe, para cada dia, a estação cujo clima vale.

    As estações chegam na ordem de preferência (a mais próxima primeiro). Em
    cada dia vale a primeira cuja medição serve para classificar o dia: a que
    mediu o mínimo de horas ou que, mesmo com poucas horas, já registrou
    rajada ou chuva acima do limiar (o que foi medido perto aconteceu, e uma
    estação mais distante não deve apagar esse registro). Se nenhuma serve,
    fica a que mediu mais horas, e o dia será classificado como sem dado.

    Returns:
        O clima diário com uma linha por dia e a coluna ``codigo_da_estacao``
        dizendo de onde veio a medição.
    """
    tabelas = [
        clima.assign(codigo_da_estacao=codigo, ordem_de_preferencia=ordem)
        for ordem, (codigo, clima) in enumerate(clima_por_estacao)
    ]
    todas_as_medicoes = pd.concat(tabelas, ignore_index=True)
    atingiu_algum_limiar = (
        todas_as_medicoes["rajada_maxima_em_quilometros_por_hora"]
        >= limiares.rajada_em_quilometros_por_hora
    ) | (todas_as_medicoes["chuva_em_milimetros"] >= limiares.chuva_em_milimetros_por_dia)
    todas_as_medicoes["serve_para_classificar"] = atingiu_algum_limiar | (
        todas_as_medicoes["horas_medidas"] >= limiares.minimo_de_horas_medidas_por_dia
    )
    # Entre as que servem para classificar o dia, a ordem de preferência decide;
    # as horas medidas só desempatam quando nenhuma serve.
    todas_as_medicoes["horas_para_desempate"] = todas_as_medicoes["horas_medidas"].where(
        ~todas_as_medicoes["serve_para_classificar"], 0
    )
    da_melhor_para_a_pior = todas_as_medicoes.sort_values(
        ["data", "serve_para_classificar", "horas_para_desempate", "ordem_de_preferencia"],
        ascending=[True, False, False, True],
    )
    escolhidas = da_melhor_para_a_pior.drop_duplicates("data", keep="first")
    return escolhidas.drop(
        columns=["ordem_de_preferencia", "serve_para_classificar", "horas_para_desempate"]
    ).reset_index(drop=True)
