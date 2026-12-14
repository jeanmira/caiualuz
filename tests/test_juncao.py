"""Testes da classificação dos dias e da junção das interrupções com o clima."""

from datetime import date

import pandas as pd
import pytest

from caiualuz.configuracao import LimiaresDeClima
from caiualuz.juncao.classificacao_do_dia import (
    CLIMA_SEVERO,
    SEM_DADO_METEOROLOGICO,
    TEMPO_BOM,
    classificar_dias,
)
from caiualuz.juncao.interrupcoes_com_clima import juntar_interrupcoes_com_tipo_de_dia

pytestmark = pytest.mark.unit

LIMIARES = LimiaresDeClima(
    rajada_em_quilometros_por_hora=60.0,
    chuva_em_milimetros_por_dia=50.0,
    minimo_de_horas_medidas_por_dia=18,
)


def clima_de_um_dia(
    chuva: float | None, rajada: float | None, horas_medidas: int = 24
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "data": [date(2024, 3, 10)],
            "chuva_em_milimetros": [chuva],
            "rajada_maxima_em_quilometros_por_hora": [rajada],
            "horas_medidas": [horas_medidas],
        }
    )


def tipo_do_dia(clima_diario: pd.DataFrame) -> str:
    dias = classificar_dias(clima_diario, LIMIARES, date(2024, 3, 10), date(2024, 3, 10))
    return dias["tipo_de_dia"].iloc[0]


def test_rajada_exatamente_no_limiar_e_clima_severo() -> None:
    assert tipo_do_dia(clima_de_um_dia(chuva=0.0, rajada=60.0)) == CLIMA_SEVERO


def test_chuva_no_limiar_sem_vento_e_clima_severo() -> None:
    assert tipo_do_dia(clima_de_um_dia(chuva=50.0, rajada=5.0)) == CLIMA_SEVERO


def test_abaixo_dos_dois_limiares_e_tempo_bom() -> None:
    assert tipo_do_dia(clima_de_um_dia(chuva=49.9, rajada=59.9)) == TEMPO_BOM


def test_poucas_horas_medidas_e_nada_severo_fica_sem_dado() -> None:
    clima_diario = clima_de_um_dia(chuva=0.0, rajada=10.0, horas_medidas=17)

    assert tipo_do_dia(clima_diario) == SEM_DADO_METEOROLOGICO


def test_exatamente_o_minimo_de_horas_medidas_ja_vale_como_dia_medido() -> None:
    clima_diario = clima_de_um_dia(chuva=0.0, rajada=10.0, horas_medidas=18)

    assert tipo_do_dia(clima_diario) == TEMPO_BOM


def test_poucas_horas_medidas_mas_rajada_acima_do_limiar_e_clima_severo() -> None:
    # Uma rajada medida continua tendo acontecido, mesmo que a estação tenha
    # ficado fora do ar no resto do dia.
    clima_diario = clima_de_um_dia(chuva=None, rajada=80.0, horas_medidas=3)

    assert tipo_do_dia(clima_diario) == CLIMA_SEVERO


def test_dia_que_nao_aparece_no_arquivo_do_clima_fica_sem_dado() -> None:
    dias = classificar_dias(
        clima_de_um_dia(chuva=0.0, rajada=10.0), LIMIARES, date(2024, 3, 9), date(2024, 3, 11)
    )

    assert dias["data"].tolist() == [date(2024, 3, 9), date(2024, 3, 10), date(2024, 3, 11)]
    assert dias["tipo_de_dia"].tolist() == [
        SEM_DADO_METEOROLOGICO,
        TEMPO_BOM,
        SEM_DADO_METEOROLOGICO,
    ]


def interrupcoes_iniciadas_em(instantes: list[str]) -> pd.DataFrame:
    return pd.DataFrame({"inicio": pd.to_datetime(instantes)})


def test_interrupcao_recebe_o_tipo_do_dia_em_que_comecou() -> None:
    dias = pd.DataFrame(
        {
            "data": [date(2024, 3, 10), date(2024, 3, 11)],
            "tipo_de_dia": [CLIMA_SEVERO, TEMPO_BOM],
        }
    )
    # A primeira começa às 23h50 do dia 10 e termina no dia 11: conta no dia 10.
    interrupcoes = interrupcoes_iniciadas_em(["2024-03-10 23:50", "2024-03-11 08:00"])

    resultado = juntar_interrupcoes_com_tipo_de_dia(interrupcoes, dias)

    assert resultado["tipo_de_dia"].tolist() == [CLIMA_SEVERO, TEMPO_BOM]


def test_interrupcao_fora_do_periodo_do_clima_fica_sem_dado_e_nao_some() -> None:
    dias = pd.DataFrame({"data": [date(2024, 3, 10)], "tipo_de_dia": [TEMPO_BOM]})
    interrupcoes = interrupcoes_iniciadas_em(["2024-03-10 10:00", "2030-01-01 10:00"])

    resultado = juntar_interrupcoes_com_tipo_de_dia(interrupcoes, dias)

    assert resultado["tipo_de_dia"].tolist() == [TEMPO_BOM, SEM_DADO_METEOROLOGICO]
