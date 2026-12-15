"""Cada regra dos esquemas Pandera aceita o dado válido e reprova o inválido com mensagem clara."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from caiualuz.esquemas import (
    ESQUEMA_DAS_INTERRUPCOES_BRUTAS_A_PARTIR_DE_2026,
    ESQUEMA_DAS_INTERRUPCOES_PADRONIZADAS,
    ESQUEMA_DAS_MEDICOES_HORARIAS,
    ESQUEMA_DO_CLIMA_DIARIO,
    ESQUEMA_DO_RANKING,
    ESQUEMA_DOS_INDICADORES_ANUAIS,
    ESQUEMA_DOS_INDICADORES_MENSAIS,
    ESQUEMA_DOS_LIMITES,
    DadosForaDoEsquema,
    ler_data_de_geracao,
    montar_esquema_das_interrupcoes_do_periodo,
    validar,
)

PASTA_PROCESSADA = Path(__file__).resolve().parent.parent / "data" / "processed"
PERIODO = (date(2020, 1, 1), date(2026, 10, 31))


def montar_interrupcoes(**mudancas: list) -> pd.DataFrame:
    """Duas interrupções válidas; cada teste muda só o que quer reprovar."""
    inicio = pd.to_datetime(["2025-03-01 10:00:00", "2025-03-02 08:00:00"]).as_unit("s")
    fim = pd.to_datetime(["2025-03-01 11:30:00", "2025-03-02 08:01:00"]).as_unit("s")
    colunas = {
        "cnpj_da_distribuidora": [4368898000106, 4368898000106],
        "codigo_do_conjunto": [12639, 12639],
        "nome_do_conjunto": ["Toledo", "Toledo"],
        "codigo_ibge_do_municipio": ["4127700", None],
        "inicio": inicio,
        "fim": fim,
        "duracao_em_minutos": [90.0, 1.0],
        "programada": [False, True],
        "causa": ["Meio ambiente", "Manutenção"],
        "motivo_do_expurgo": ["Sem expurgo", "Sem expurgo"],
        "unidades_consumidoras_atingidas": [120, 3],
        "entra_na_contagem": [True, False],
    }
    colunas.update(mudancas)
    return pd.DataFrame(colunas)


def reprovar(tabela: pd.DataFrame, esquema, trecho_da_mensagem: str) -> None:
    with pytest.raises(DadosForaDoEsquema) as erro:
        validar(tabela, esquema)
    assert trecho_da_mensagem in str(erro.value)
    assert esquema.name in str(erro.value)


def esquema_do_periodo():
    return montar_esquema_das_interrupcoes_do_periodo(*PERIODO)


def test_interrupcoes_validas_passam_e_voltam_iguais() -> None:
    tabela = montar_interrupcoes()

    pd.testing.assert_frame_equal(validar(tabela, esquema_do_periodo()), tabela)


def test_fim_antes_do_inicio_reprova() -> None:
    fim = pd.to_datetime(["2025-03-01 09:00:00", "2025-03-02 08:01:00"]).as_unit("s")

    reprovar(
        montar_interrupcoes(fim=fim, duracao_em_minutos=[-60.0, 1.0]),
        esquema_do_periodo(),
        "o fim não pode ser antes do início",
    )


def test_duracao_negativa_reprova() -> None:
    reprovar(
        montar_interrupcoes(duracao_em_minutos=[-1.0, 1.0]),
        esquema_do_periodo(),
        "precisa ser um número finito maior ou igual a 0",
    )


def test_interrupcao_curta_que_entra_na_contagem_reprova() -> None:
    reprovar(
        montar_interrupcoes(entra_na_contagem=[True, True]),
        esquema_do_periodo(),
        "só entra na contagem a interrupção de 3 minutos ou mais",
    )


def test_duracao_diferente_de_fim_menos_inicio_reprova() -> None:
    reprovar(
        montar_interrupcoes(duracao_em_minutos=[95.0, 1.0]),
        esquema_do_periodo(),
        "duração igual a fim menos início",
    )


def test_inicio_fora_do_periodo_reprova() -> None:
    inicio = pd.to_datetime(["2019-12-31 23:00:00", "2025-03-02 08:00:00"]).as_unit("s")
    fim = pd.to_datetime(["2020-01-01 00:30:00", "2025-03-02 08:01:00"]).as_unit("s")

    reprovar(
        montar_interrupcoes(inicio=inicio, fim=fim), esquema_do_periodo(), "precisa estar entre"
    )


def test_inicio_no_ultimo_dia_do_periodo_passa() -> None:
    inicio = pd.to_datetime(["2026-10-31 23:59:00", "2025-03-02 08:00:00"]).as_unit("s")
    fim = pd.to_datetime(["2026-11-01 01:29:00", "2025-03-02 08:01:00"]).as_unit("s")

    validar(montar_interrupcoes(inicio=inicio, fim=fim), esquema_do_periodo())


def test_inicio_logo_depois_do_ultimo_dia_do_periodo_reprova() -> None:
    inicio = pd.to_datetime(["2026-11-01 00:00:00", "2025-03-02 08:00:00"]).as_unit("s")
    fim = pd.to_datetime(["2026-11-01 01:30:00", "2025-03-02 08:01:00"]).as_unit("s")

    reprovar(
        montar_interrupcoes(inicio=inicio, fim=fim),
        esquema_do_periodo(),
        "precisa estar entre 2020-01-01 00:00:00 e 2026-11-01 00:00:00",
    )


def test_data_de_geracao_ilegivel_para_com_mensagem_clara() -> None:
    assert ler_data_de_geracao("2026-11-03") == date(2026, 11, 3)
    with pytest.raises(DadosForaDoEsquema, match="data de geração"):
        ler_data_de_geracao("None")


@pytest.mark.parametrize("codigo", ["412770", "9927700", "41277OO"])
def test_codigo_ibge_invalido_reprova(codigo: str) -> None:
    reprovar(
        montar_interrupcoes(codigo_ibge_do_municipio=[codigo, None]),
        esquema_do_periodo(),
        "código IBGE com sete dígitos e estado existente",
    )


def test_codigo_ibge_de_outro_estado_passa_porque_e_como_a_fonte_publica() -> None:
    validar(montar_interrupcoes(codigo_ibge_do_municipio=["4205407", None]), esquema_do_periodo())


def test_conjunto_zero_so_passa_antes_do_filtro_do_estado() -> None:
    tabela = montar_interrupcoes(codigo_do_conjunto=[0, 12639])
    padronizada = tabela.assign(identificador_da_interrupcao=["A1", "A2"])

    validar(padronizada, ESQUEMA_DAS_INTERRUPCOES_PADRONIZADAS)
    reprovar(tabela, esquema_do_periodo(), "precisa ser maior que 0")


def test_coluna_a_mais_ou_a_menos_reprova() -> None:
    reprovar(montar_interrupcoes().drop(columns="causa"), esquema_do_periodo(), "causa")
    reprovar(montar_interrupcoes().assign(extra=1), esquema_do_periodo(), "extra")


def test_coluna_obrigatoria_ausente_no_arquivo_bruto_reprova() -> None:
    colunas = ESQUEMA_DAS_INTERRUPCOES_BRUTAS_A_PARTIR_DE_2026.columns
    bruta = pd.DataFrame({coluna: ["1"] for coluna in colunas}).drop(columns="DatFimInterrupcao")

    reprovar(bruta, ESQUEMA_DAS_INTERRUPCOES_BRUTAS_A_PARTIR_DE_2026, "DatFimInterrupcao")


def montar_indicadores_mensais(**mudancas: list) -> pd.DataFrame:
    colunas = {
        "cnpj_da_distribuidora": [4368898000106, 4368898000106],
        "codigo_do_conjunto": [12639, 12639],
        "nome_do_conjunto": ["Toledo", "Toledo"],
        "indicador": ["DEC", "DEC"],
        "ano": [2025, 2025],
        "mes": [1, 2],
        "valor": [0.52, 0.61],
        "data_de_geracao": [date(2026, 11, 3), date(2026, 11, 3)],
    }
    colunas.update(mudancas)
    return pd.DataFrame(colunas)


def test_indicadores_mensais_reprovam_mes_13_valor_negativo_e_mes_repetido() -> None:
    validar(montar_indicadores_mensais(), ESQUEMA_DOS_INDICADORES_MENSAIS)
    reprovar(
        montar_indicadores_mensais(mes=[1, 13]),
        ESQUEMA_DOS_INDICADORES_MENSAIS,
        "precisa estar entre",
    )
    reprovar(
        montar_indicadores_mensais(valor=[-0.1, 0.61]),
        ESQUEMA_DOS_INDICADORES_MENSAIS,
        "precisa ser um número finito maior ou igual a 0",
    )
    reprovar(
        montar_indicadores_mensais(mes=[1, 1]), ESQUEMA_DOS_INDICADORES_MENSAIS, "chave repetida"
    )


def test_limites_aceitam_o_historico_desde_1978_e_reprovam_ano_anterior() -> None:
    limites = pd.DataFrame(
        {"codigo_do_conjunto": [12639], "indicador": ["DEC"], "ano": [1990], "limite": [12.0]}
    )

    validar(limites, ESQUEMA_DOS_LIMITES)
    reprovar(limites.assign(ano=[1977]), ESQUEMA_DOS_LIMITES, "precisa ser maior ou igual a 1978")
    # Sem conversão automática de tipo: um ano quebrado não é truncado para 2020.
    reprovar(limites.assign(ano=[2020.7]), ESQUEMA_DOS_LIMITES, "precisa ser do tipo int64")
    reprovar(
        limites.assign(limite=[float("inf")]),
        ESQUEMA_DOS_LIMITES,
        "precisa ser um número finito maior ou igual a 0",
    )


def test_medicoes_do_inmet_precisam_estar_em_utc() -> None:
    em_utc = pd.DataFrame(
        {
            "instante_em_utc": pd.to_datetime(["2025-01-01 03:00"]).tz_localize("UTC"),
            "chuva_em_milimetros": [0.2],
            "rajada_em_metros_por_segundo": [float("nan")],
        }
    )
    em_hora_local = em_utc.assign(
        instante_em_utc=em_utc["instante_em_utc"].dt.tz_convert("America/Sao_Paulo")
    )

    validar(em_utc, ESQUEMA_DAS_MEDICOES_HORARIAS)
    reprovar(em_hora_local, ESQUEMA_DAS_MEDICOES_HORARIAS, "data e hora em UTC")


def test_clima_diario_reprova_mais_de_24_horas_e_dia_repetido() -> None:
    clima = pd.DataFrame(
        {
            "data": [date(2025, 1, 1), date(2025, 1, 2)],
            "chuva_em_milimetros": [None, 3.2],
            "rajada_maxima_em_quilometros_por_hora": [40.0, 61.2],
            "horas_medidas": [24, 20],
        }
    )

    validar(clima, ESQUEMA_DO_CLIMA_DIARIO)
    reprovar(clima.assign(horas_medidas=[25, 20]), ESQUEMA_DO_CLIMA_DIARIO, "precisa estar entre")
    reprovar(clima.assign(data=[date(2025, 1, 1)] * 2), ESQUEMA_DO_CLIMA_DIARIO, "valor repetido")


def montar_indicadores_anuais(**mudancas: list) -> pd.DataFrame:
    colunas = {
        "codigo_do_conjunto": [12639],
        "ano": [2025],
        "dec": [6.79],
        "fec": [4.1],
        "meses_com_dado": [12],
        "consumidores": pd.array([51000], dtype="Int64"),
        "limite_de_dec": [7.0],
        "razao_de_dec": [6.79 / 7.0],
        "limite_de_fec": [5.0],
        "razao_de_fec": [4.1 / 5.0],
        "ano_completo": [True],
        "nome_do_conjunto": ["Toledo"],
    }
    colunas.update(mudancas)
    return pd.DataFrame(colunas)


def test_indicadores_anuais_conferem_ano_completo_e_razao() -> None:
    validar(montar_indicadores_anuais(), ESQUEMA_DOS_INDICADORES_ANUAIS)
    reprovar(
        montar_indicadores_anuais(meses_com_dado=[11]),
        ESQUEMA_DOS_INDICADORES_ANUAIS,
        "ano completo é o que tem 12 meses",
    )
    reprovar(
        montar_indicadores_anuais(razao_de_dec=[1.2]),
        ESQUEMA_DOS_INDICADORES_ANUAIS,
        "razão igual ao apurado dividido pelo limite",
    )
    reprovar(
        montar_indicadores_anuais(dec=[-1.0], razao_de_dec=[-1.0 / 7.0]),
        ESQUEMA_DOS_INDICADORES_ANUAIS,
        "precisa ser um número finito maior ou igual a 0",
    )


def test_sem_limite_publicado_a_razao_fica_ausente_e_passa() -> None:
    validar(
        montar_indicadores_anuais(limite_de_fec=[float("nan")], razao_de_fec=[float("nan")]),
        ESQUEMA_DOS_INDICADORES_ANUAIS,
    )


def test_ranking_reprova_posicao_com_falha() -> None:
    ranking = pd.DataFrame(
        {
            "posicao": [1, 3],
            "codigo_do_conjunto": [1, 2],
            "dec": [10.0, 9.0],
            "limite_de_dec": [5.0, 6.0],
            "razao_de_dec": [2.0, 1.5],
        }
    )

    reprovar(ranking, ESQUEMA_DO_RANKING, "posições 1, 2, 3... sem falhas")


@pytest.mark.skipif(
    not (PASTA_PROCESSADA / "ranking_de_conjuntos.json").exists(),
    reason="dados processados ausentes",
)
def test_o_ranking_publicado_segue_o_esquema() -> None:
    publicado = json.loads((PASTA_PROCESSADA / "ranking_de_conjuntos.json").read_text("utf-8"))

    validar(pd.DataFrame(publicado["conjuntos"]), ESQUEMA_DO_RANKING)
