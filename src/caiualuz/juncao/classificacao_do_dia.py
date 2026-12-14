"""Classificação de cada dia em clima severo, tempo bom ou sem dado meteorológico."""

from datetime import date

import pandas as pd

from caiualuz.configuracao import LimiaresDeClima

CLIMA_SEVERO = "clima_severo"
TEMPO_BOM = "tempo_bom"
SEM_DADO_METEOROLOGICO = "sem_dado_meteorologico"
COLUNA_DA_ESTACAO = "codigo_da_estacao"
TIPOS_DE_DIA = (CLIMA_SEVERO, TEMPO_BOM, SEM_DADO_METEOROLOGICO)


def classificar_dias(
    clima_diario: pd.DataFrame,
    limiares: LimiaresDeClima,
    primeiro_dia: date,
    ultimo_dia: date,
) -> pd.DataFrame:
    """Devolve uma linha para cada dia do período, com o tipo de dia.

    Regras, nesta ordem:

    1. se a rajada máxima ou a chuva do dia atingiu o limiar, é clima severo,
       mesmo que a estação tenha medido poucas horas: o que foi medido aconteceu;
    2. se a estação mediu menos horas que o mínimo configurado (ou o dia nem
       aparece no arquivo), fica sem dado: não dá para afirmar que o tempo
       esteve bom;
    3. nos demais casos, é tempo bom.
    """
    todos_os_dias = pd.DataFrame({"data": pd.date_range(primeiro_dia, ultimo_dia).date})
    dias = todos_os_dias.merge(clima_diario, on="data", how="left")

    atingiu_algum_limiar = (
        dias["rajada_maxima_em_quilometros_por_hora"] >= limiares.rajada_em_quilometros_por_hora
    ) | (dias["chuva_em_milimetros"] >= limiares.chuva_em_milimetros_por_dia)
    mediu_horas_suficientes = (
        dias["horas_medidas"].fillna(0) >= limiares.minimo_de_horas_medidas_por_dia
    )

    dias["tipo_de_dia"] = SEM_DADO_METEOROLOGICO
    dias.loc[mediu_horas_suficientes, "tipo_de_dia"] = TEMPO_BOM
    dias.loc[atingiu_algum_limiar, "tipo_de_dia"] = CLIMA_SEVERO
    colunas = [
        "data",
        "tipo_de_dia",
        "chuva_em_milimetros",
        "rajada_maxima_em_quilometros_por_hora",
    ]
    if COLUNA_DA_ESTACAO in dias.columns:
        # Presente quando o clima vem de mais de uma estação: diz qual valeu no dia.
        colunas.append(COLUNA_DA_ESTACAO)
    return dias[colunas]
