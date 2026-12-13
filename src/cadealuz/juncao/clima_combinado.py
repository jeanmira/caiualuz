"""Combinação do clima diário de várias estações em uma série por município."""

from collections.abc import Sequence

import pandas as pd


def combinar_clima_das_estacoes(
    clima_por_estacao: Sequence[tuple[str, pd.DataFrame]], minimo_de_horas_medidas: int
) -> pd.DataFrame:
    """Escolhe, para cada dia, a estação cujo clima vale.

    As estações chegam na ordem de preferência (a mais próxima primeiro). Em
    cada dia vale a primeira que mediu o mínimo de horas. Se nenhuma mediu, fica
    a que mediu mais horas: o dia continua abaixo do mínimo e será classificado
    como sem dado, a menos que o pouco que foi medido já atinja um limiar.

    Returns:
        O clima diário com uma linha por dia e a coluna ``codigo_da_estacao``
        dizendo de onde veio a medição.
    """
    tabelas = [
        clima.assign(codigo_da_estacao=codigo, ordem_de_preferencia=ordem)
        for ordem, (codigo, clima) in enumerate(clima_por_estacao)
    ]
    todas_as_medicoes = pd.concat(tabelas, ignore_index=True)
    todas_as_medicoes["mediu_o_minimo"] = (
        todas_as_medicoes["horas_medidas"] >= minimo_de_horas_medidas
    )
    # Entre as que mediram o mínimo, a ordem de preferência decide; as horas
    # medidas só desempatam quando nenhuma chegou ao mínimo.
    todas_as_medicoes["horas_para_desempate"] = todas_as_medicoes["horas_medidas"].where(
        ~todas_as_medicoes["mediu_o_minimo"], 0
    )
    da_melhor_para_a_pior = todas_as_medicoes.sort_values(
        ["data", "mediu_o_minimo", "horas_para_desempate", "ordem_de_preferencia"],
        ascending=[True, False, False, True],
    )
    escolhidas = da_melhor_para_a_pior.drop_duplicates("data", keep="first")
    return escolhidas.drop(
        columns=["ordem_de_preferencia", "mediu_o_minimo", "horas_para_desempate"]
    ).reset_index(drop=True)
