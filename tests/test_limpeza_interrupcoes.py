"""Testes da unificação dos dois formatos de interrupções."""

from pathlib import Path

import pandas as pd
import pytest

import amostras
from cadealuz.limpeza.interrupcoes import (
    EsquemaDesconhecido,
    identificar_esquema,
    ler_interrupcoes_dos_conjuntos,
    padronizar_interrupcoes,
)

pytestmark = pytest.mark.unit


def test_identifica_o_esquema_publicado_ate_2025() -> None:
    colunas = amostras.interrupcoes_brutas_ate_2025().columns

    assert identificar_esquema(colunas) == "ate_2025"


def test_identifica_o_esquema_publicado_a_partir_de_2026() -> None:
    colunas = amostras.interrupcoes_brutas_a_partir_de_2026().columns

    assert identificar_esquema(colunas) == "a_partir_de_2026"


def test_colunas_desconhecidas_geram_erro_que_lista_o_que_chegou() -> None:
    with pytest.raises(EsquemaDesconhecido, match="ColunaNova"):
        identificar_esquema(["ColunaNova", "OutraColuna"])


def test_os_dois_esquemas_geram_a_mesma_tabela_padronizada() -> None:
    do_esquema_antigo = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())
    do_esquema_novo = padronizar_interrupcoes(amostras.interrupcoes_brutas_a_partir_de_2026())

    # O município só existe no esquema novo; todo o resto precisa coincidir.
    colunas_em_comum = [
        coluna for coluna in do_esquema_novo.columns if coluna != "codigo_ibge_do_municipio"
    ]
    pd.testing.assert_frame_equal(
        do_esquema_antigo[colunas_em_comum], do_esquema_novo[colunas_em_comum]
    )


def test_esquema_novo_preenche_o_municipio_e_o_antigo_nao() -> None:
    do_esquema_antigo = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())
    do_esquema_novo = padronizar_interrupcoes(amostras.interrupcoes_brutas_a_partir_de_2026())

    assert do_esquema_antigo["codigo_ibge_do_municipio"].isna().all()
    assert set(do_esquema_novo["codigo_ibge_do_municipio"]) == {"4127700"}


def test_linha_repetida_conta_uma_vez() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())

    assert len(interrupcoes) == 4


def test_texto_do_esquema_novo_vira_data_e_numero() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_a_partir_de_2026())

    primeira = interrupcoes.iloc[0]
    assert primeira["inicio"] == pd.Timestamp("2024-03-10 14:00:00")
    assert primeira["unidades_consumidoras_atingidas"] == 120
    assert primeira["duracao_em_minutos"] == pytest.approx(150.0)


def test_somente_interrupcoes_de_tres_minutos_ou_mais_entram_na_contagem() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())

    entra_por_duracao = dict(
        zip(
            interrupcoes["duracao_em_minutos"].round(2),
            interrupcoes["entra_na_contagem"],
            strict=True,
        )
    )
    assert entra_por_duracao == {150.0: True, 20.0: True, 2.98: False, 3.0: True}


def test_interrupcao_sem_data_de_fim_nao_entra_na_contagem() -> None:
    tabela_bruta = amostras.interrupcoes_brutas_a_partir_de_2026()
    tabela_bruta.loc[0, "DatFimInterrupcao"] = None

    interrupcoes = padronizar_interrupcoes(tabela_bruta)

    assert not interrupcoes.iloc[0]["entra_na_contagem"]


def test_programada_e_causa_ficam_em_colunas_proprias() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())

    assert interrupcoes["programada"].tolist() == [False, True, False, False]
    assert interrupcoes["causa"].tolist() == [
        "Meio ambiente",
        "Manutenção programada",
        "Próprias do sistema",
        "Terceiros",
    ]


def test_motivo_do_expurgo_usa_os_mesmos_rotulos_nos_dois_esquemas() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())

    assert interrupcoes["motivo_do_expurgo"].tolist() == [
        "Sem expurgo",
        "Sem expurgo",
        "Situação de emergência",
        "Dia crítico",
    ]


def test_le_do_arquivo_somente_os_conjuntos_pedidos(tmp_path: Path) -> None:
    caminho = tmp_path / "interrupcoes-2024.parquet"
    amostras.interrupcoes_brutas_ate_2025().to_parquet(caminho)

    interrupcoes = ler_interrupcoes_dos_conjuntos(
        caminho, amostras.CNPJ_DA_DISTRIBUIDORA, codigos_dos_conjuntos=(15968,)
    )

    assert set(interrupcoes["codigo_do_conjunto"]) == {15968}
    assert len(interrupcoes) == 2


def test_le_os_conjuntos_pedidos_tambem_no_esquema_novo(tmp_path: Path) -> None:
    caminho = tmp_path / "interrupcoes-2026.parquet"
    amostras.interrupcoes_brutas_a_partir_de_2026().to_parquet(caminho)

    interrupcoes = ler_interrupcoes_dos_conjuntos(
        caminho, amostras.CNPJ_DA_DISTRIBUIDORA, codigos_dos_conjuntos=(15928,)
    )

    assert set(interrupcoes["codigo_do_conjunto"]) == {15928}
