"""Junção de cada interrupção com o tipo do dia em que ela começou."""

import pandas as pd

from caiualuz.juncao.classificacao_do_dia import SEM_DADO_METEOROLOGICO


def juntar_interrupcoes_com_tipo_de_dia(
    interrupcoes: pd.DataFrame, dias_classificados: pd.DataFrame
) -> pd.DataFrame:
    """Acrescenta a coluna ``tipo_de_dia`` a cada interrupção.

    A interrupção é atribuída ao dia em que começou, mesmo que termine no dia
    seguinte. Nenhuma interrupção é descartada: as que começaram em um dia fora
    do período do clima ficam como "sem dado meteorológico".
    """
    tipo_por_data = dias_classificados.set_index("data")["tipo_de_dia"]
    data_de_inicio = interrupcoes["inicio"].dt.date
    tipo_de_dia = data_de_inicio.map(tipo_por_data).fillna(SEM_DADO_METEOROLOGICO)
    return interrupcoes.assign(tipo_de_dia=tipo_de_dia.astype("object"))
