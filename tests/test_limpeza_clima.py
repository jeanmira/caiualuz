"""Testes da leitura dos arquivos do INMET e do resumo diário do clima."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

import amostras
from caiualuz.leitura import ler_clima_de_todas_as_estacoes
from caiualuz.limpeza.clima import (
    ler_medicoes_horarias_do_inmet,
    resumir_clima_por_dia,
)

pytestmark = pytest.mark.unit


def test_le_data_hora_chuva_e_rajada(tmp_path: Path) -> None:
    caminho = amostras.gravar_arquivo_do_inmet(
        tmp_path / "A820_2024.csv", ["2024/06/15;1600 UTC;1,2;970,9;130;8,8;,8;"]
    )

    medicoes = ler_medicoes_horarias_do_inmet(caminho)

    medicao = medicoes.iloc[0]
    assert medicao["instante_em_utc"] == pd.Timestamp("2024-06-15 16:00", tz="UTC")
    assert medicao["chuva_em_milimetros"] == pytest.approx(1.2)
    assert medicao["rajada_em_metros_por_segundo"] == pytest.approx(8.8)


def test_campo_vazio_e_menos_9999_sao_medicoes_ausentes(tmp_path: Path) -> None:
    caminho = amostras.gravar_arquivo_do_inmet(
        tmp_path / "A820_2024.csv",
        [
            "2024/06/15;1600 UTC;;970,9;130;;;",
            "2024/06/15;1700 UTC;-9999;970,9;130;-9999;-9999;",
        ],
    )

    medicoes = ler_medicoes_horarias_do_inmet(caminho)

    assert medicoes["chuva_em_milimetros"].isna().all()
    assert medicoes["rajada_em_metros_por_segundo"].isna().all()


def medicoes_horarias(linhas: list[tuple[str, float | None, float | None]]) -> pd.DataFrame:
    """Monta medições a partir de (instante em UTC, chuva em mm, rajada em m/s)."""
    return pd.DataFrame(
        {
            "instante_em_utc": pd.to_datetime([linha[0] for linha in linhas], utc=True),
            "chuva_em_milimetros": [linha[1] for linha in linhas],
            "rajada_em_metros_por_segundo": [linha[2] for linha in linhas],
        }
    )


def test_medicao_das_duas_da_manha_em_utc_pertence_ao_dia_anterior_em_brasilia() -> None:
    medicoes = medicoes_horarias([("2024-03-10 02:00", 5.0, 3.0)])

    clima_diario = resumir_clima_por_dia(medicoes)

    assert clima_diario["data"].tolist() == [date(2024, 3, 9)]


def test_medicao_das_03h_utc_vale_para_a_hora_que_termina_a_meia_noite_local() -> None:
    """A linha das 03h UTC acumula de 02h a 03h UTC: 23h à meia-noite em Brasília.

    É a convenção de hora anterior (docs/verificacao e metodologia). A chuva das
    03h UTC do dia 10 caiu no fim do dia 9 no horário local; a das 04h UTC, entre
    meia-noite e 1h do dia 10.
    """
    medicoes = medicoes_horarias([("2024-03-10 03:00", 12.0, 5.0), ("2024-03-10 04:00", 1.0, 2.0)])

    clima_diario = resumir_clima_por_dia(medicoes).set_index("data")

    assert clima_diario.loc[date(2024, 3, 9), "chuva_em_milimetros"] == 12.0
    assert clima_diario.loc[date(2024, 3, 10), "chuva_em_milimetros"] == 1.0


def test_chuva_e_somada_e_rajada_e_a_maxima_do_dia_em_quilometros_por_hora() -> None:
    medicoes = medicoes_horarias(
        [
            ("2024-03-10 12:00", 10.0, 5.0),
            ("2024-03-10 13:00", 2.5, 20.0),
            ("2024-03-10 14:00", 0.0, 10.0),
        ]
    )

    clima_diario = resumir_clima_por_dia(medicoes).iloc[0]

    assert clima_diario["chuva_em_milimetros"] == pytest.approx(12.5)
    assert clima_diario["rajada_maxima_em_quilometros_por_hora"] == pytest.approx(72.0)


def test_hora_so_conta_como_medida_com_chuva_e_rajada_medidas() -> None:
    """Sem anemômetro (ou sem pluviômetro) o dia não pode ser declarado de tempo bom.

    Uma hora com só uma das duas medições não conta: um dia de vento forte sem
    rajada registrada viraria "tempo bom" (a estação A825 não mediu vento em
    mais de mil dias).
    """
    medicoes = medicoes_horarias(
        [
            ("2024-03-10 12:00", 1.0, 5.0),
            ("2024-03-10 13:00", None, None),
            ("2024-03-10 14:00", None, 4.0),
            ("2024-03-10 15:00", 0.0, None),
        ]
    )

    clima_diario = resumir_clima_por_dia(medicoes).iloc[0]

    assert clima_diario["horas_medidas"] == 1


def test_dia_sem_nenhuma_medicao_de_chuva_fica_com_chuva_ausente_e_nao_zero() -> None:
    medicoes = medicoes_horarias([("2024-03-10 12:00", None, 5.0)])

    clima_diario = resumir_clima_por_dia(medicoes).iloc[0]

    assert pd.isna(clima_diario["chuva_em_milimetros"])


def test_linha_em_branco_no_fim_do_arquivo_e_ignorada(tmp_path: Path) -> None:
    caminho = amostras.gravar_arquivo_do_inmet(
        tmp_path / "A820_2024.csv", ["2024/06/15;1600 UTC;1,2;970,9;130;8,8;,8;", ";;;;;;;"]
    )

    medicoes = ler_medicoes_horarias_do_inmet(caminho)

    assert len(medicoes) == 1


def test_hora_repetida_entre_dois_arquivos_conta_uma_vez() -> None:
    medicoes = medicoes_horarias([("2024-03-10 12:00", 10.0, 5.0), ("2024-03-10 12:00", 10.0, 5.0)])

    clima_diario = resumir_clima_por_dia(medicoes).iloc[0]

    assert clima_diario["chuva_em_milimetros"] == pytest.approx(10.0)
    assert clima_diario["horas_medidas"] == 1


def test_dia_com_rajada_forte_e_pluviometro_parado_continua_na_leitura_da_estacao(
    tmp_path: Path,
) -> None:
    """O dia tem zero horas completas, mas a rajada medida aconteceu: não pode sumir.

    Sem ele, a classificação nunca veria o registro severo (que vale mesmo com
    poucas horas medidas).
    """
    rajada_de_20_metros_por_segundo = "2024/06/15;1600 UTC;;970,9;130;20,0;8,0;"
    amostras.gravar_arquivo_do_inmet(tmp_path / "A820_2024.csv", [rajada_de_20_metros_por_segundo])

    clima_diario = ler_clima_de_todas_as_estacoes(tmp_path)["A820"].clima_diario

    assert len(clima_diario) == 1
    assert clima_diario.iloc[0]["horas_medidas"] == 0
    assert clima_diario.iloc[0]["rajada_maxima_em_quilometros_por_hora"] == pytest.approx(72.0)


def test_chuva_do_dia_e_somada_sem_residuo_de_ponto_flutuante() -> None:
    """A soma em ponto flutuante deixa resíduos: 0,1 + 0,2 dá 0,30000000000000004.

    Nos dados reais, em 30/09/2025 a A862 mediu 30,0 mm, e a soma do ano inteiro
    agrupada por dia chegava a 29,999999999999996, abaixo do limiar de 30 mm. O
    pluviômetro mede de 0,2 em 0,2 mm: a chuva do dia é arredondada a 0,1 mm.
    """
    medicoes = medicoes_horarias([("2025-09-30 04:00", 0.1, 5.0), ("2025-09-30 05:00", 0.2, 5.0)])

    clima_diario = resumir_clima_por_dia(medicoes)

    assert clima_diario.loc[0, "chuva_em_milimetros"] == 0.3


def test_dia_inteiro_com_rajada_zero_e_anemometro_parado_mas_a_chuva_vale() -> None:
    horas = [f"2024-03-10 {hora:02d}:00" for hora in range(5, 24)]
    parado = resumir_clima_por_dia(medicoes_horarias([(hora, 3.0, 0.0) for hora in horas])).iloc[0]
    com_vento = resumir_clima_por_dia(
        medicoes_horarias([(hora, 3.0, 0.1 if hora == horas[0] else 0.0) for hora in horas])
    ).iloc[0]

    assert pd.isna(parado["rajada_maxima_em_quilometros_por_hora"])
    assert parado["horas_medidas"] == 0
    assert parado["chuva_em_milimetros"] == pytest.approx(57.0)
    assert com_vento["horas_medidas"] == len(horas)
