"""Testes do pipeline completo e da gravação dos arquivos que o site lê."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

import amostras
from cadealuz.configuracao import Configuracao, carregar_configuracao
from cadealuz.exportacao import converter_tabela_em_registros, gravar_json
from cadealuz.linha_de_comando import executar
from cadealuz.pipeline import processar

DATA_DA_EXECUCAO = date(2026, 12, 13)


def recusar_valor_que_nao_e_json(valor: str) -> None:
    raise AssertionError(f"O arquivo contém {valor}, que não é JSON válido.")


def ler_json_estrito(caminho: Path) -> dict:
    """Lê o arquivo recusando NaN e Infinity, que navegadores não aceitam."""
    return json.loads(
        caminho.read_text(encoding="utf-8"), parse_constant=recusar_valor_que_nao_e_json
    )


@pytest.mark.unit
def test_registros_trocam_valor_ausente_por_nulo_e_data_por_texto() -> None:
    tabela = pd.DataFrame(
        {"dia": [date(2024, 3, 10)], "valor": [float("nan")], "quantidade": [pd.NA]}
    ).astype({"quantidade": "Int64"})

    registros = converter_tabela_em_registros(tabela)

    assert registros == [{"dia": "2024-03-10", "valor": None, "quantidade": None}]


@pytest.mark.unit
def test_registros_arredondam_numeros_para_quatro_casas() -> None:
    registros = converter_tabela_em_registros(pd.DataFrame({"razao": [1 / 3]}))

    assert registros == [{"razao": 0.3333}]


@pytest.mark.unit
def test_gravar_duas_vezes_os_mesmos_dados_gera_arquivos_identicos(tmp_path: Path) -> None:
    primeiro = gravar_json({"b": 1, "a": [1.5, None]}, tmp_path / "primeiro.json")
    segundo = gravar_json({"a": [1.5, None], "b": 1}, tmp_path / "pasta" / "segundo.json")

    assert primeiro.read_bytes() == segundo.read_bytes()


@pytest.fixture
def configuracao(caminho_da_configuracao_do_projeto: Path) -> Configuracao:
    return carregar_configuracao(caminho_da_configuracao_do_projeto)


@pytest.fixture
def pasta_processada(tmp_path: Path, configuracao: Configuracao) -> Path:
    pasta_bruta = amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")
    destino = tmp_path / "processed"
    processar(configuracao, pasta_bruta, destino, DATA_DA_EXECUCAO)
    return destino


@pytest.mark.integration
def test_pipeline_grava_todos_os_arquivos_do_site(pasta_processada: Path) -> None:
    arquivos = sorted(
        str(caminho.relative_to(pasta_processada)) for caminho in pasta_processada.rglob("*.json")
    )

    assert arquivos == [
        "distribuidora.json",
        "metadados.json",
        "municipios/toledo.json",
        "ranking_de_conjuntos.json",
    ]


@pytest.mark.integration
def test_ranking_usa_o_ultimo_ano_completo(pasta_processada: Path) -> None:
    ranking = ler_json_estrito(pasta_processada / "ranking_de_conjuntos.json")

    primeiro_conjunto = ranking["conjuntos"][0]
    assert ranking["ano_de_referencia"] == 2024
    assert primeiro_conjunto["codigo_do_conjunto"] == 15928
    assert primeiro_conjunto["razao_de_dec"] == 0.75
    assert primeiro_conjunto["municipios_atendidos"] == ["Ouro Verde do Oeste", "Toledo"]


@pytest.mark.integration
def test_pagina_do_municipio_tem_populacao_conjuntos_e_interrupcoes(
    pasta_processada: Path,
) -> None:
    toledo = ler_json_estrito(pasta_processada / "municipios" / "toledo.json")

    assert toledo["municipio"]["populacao"] == 150470
    assert [conjunto["codigo_do_conjunto"] for conjunto in toledo["conjuntos"]] == [15928]
    assert toledo["conjuntos"][0]["compensacoes_por_ano"][0]["valor_pago_em_reais"] == 150.0
    assert toledo["interrupcoes"]["por_ano"][0]["quantidade"] == 3


@pytest.mark.integration
def test_pagina_do_municipio_separa_clima_severo_de_tempo_bom(pasta_processada: Path) -> None:
    toledo = ler_json_estrito(pasta_processada / "municipios" / "toledo.json")

    resumo_por_tipo = {linha["tipo_de_dia"]: linha for linha in toledo["clima"]["resumo"]}
    assert resumo_por_tipo["clima_severo"]["dias"] == 1
    assert resumo_por_tipo["clima_severo"]["interrupcoes"] == 1
    assert toledo["clima"]["periodo"] == {"inicio": "2020-01-01", "fim": "2024-03-12"}


@pytest.mark.integration
def test_distribuidora_tem_compensacoes_e_autos_de_infracao(pasta_processada: Path) -> None:
    distribuidora = ler_json_estrito(pasta_processada / "distribuidora.json")

    assert distribuidora["compensacoes_por_ano"][0]["quantidade_de_compensacoes"] == 5
    assert len(distribuidora["autos_de_infracao"]) == 2


@pytest.mark.integration
def test_metadados_registram_data_limiares_e_data_de_cada_fonte(pasta_processada: Path) -> None:
    metadados = ler_json_estrito(pasta_processada / "metadados.json")

    assert metadados["gerado_em"] == "2026-12-13"
    assert metadados["limiares_de_clima"]["rajada_em_quilometros_por_hora"] == 60.0
    assert metadados["fontes"]["indicadores"]["atualizado_em"] == "2026-12-05"
    assert metadados["fontes"]["interrupcoes"]["atualizado_em"] == "2026-09-21"
    assert metadados["fontes"]["clima"]["atualizado_em"] == "2024-03-10"
    assert metadados["fontes"]["municipios_dos_conjuntos"]["atualizado_em"] == "2026-12-05"
    assert metadados["fontes"]["autos_de_infracao"]["atualizado_em"] is not None


@pytest.mark.integration
def test_comando_processar_le_a_pasta_raw_e_grava_a_pasta_processed(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path
) -> None:
    amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")

    codigo_de_saida = executar(
        [
            "processar",
            "--configuracao",
            str(caminho_da_configuracao_do_projeto),
            "--pasta-de-dados",
            str(tmp_path),
        ]
    )

    assert codigo_de_saida == 0
    assert (tmp_path / "processed" / "metadados.json").exists()


@pytest.mark.integration
def test_comando_processar_sem_dados_brutos_devolve_erro_sem_interromper_com_excecao(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path
) -> None:
    codigo_de_saida = executar(
        [
            "processar",
            "--configuracao",
            str(caminho_da_configuracao_do_projeto),
            "--pasta-de-dados",
            str(tmp_path),
        ]
    )

    assert codigo_de_saida == 1
