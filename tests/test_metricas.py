"""Testes dos cálculos exibidos no site."""

from datetime import date

import pandas as pd
import pytest

import amostras
from caiualuz.configuracao import LimiaresDeClima
from caiualuz.esquemas import ESQUEMA_DO_RANKING, validar
from caiualuz.juncao.classificacao_do_dia import (
    CLIMA_SEVERO,
    SEM_DADO_METEOROLOGICO,
    TEMPO_BOM,
)
from caiualuz.limpeza.indicadores import padronizar_indicadores
from caiualuz.limpeza.interrupcoes import padronizar_interrupcoes
from caiualuz.limpeza.limites import padronizar_limites
from caiualuz.metricas.clima import listar_dias_com_mais_interrupcoes, resumir_por_tipo_de_dia
from caiualuz.metricas.cobertura import listar_meses_sem_cobertura, medir_cobertura_por_ano
from caiualuz.metricas.compensacoes import somar_compensacoes_por_ano
from caiualuz.metricas.indicadores_anuais import (
    calcular_indicadores_anuais,
    encontrar_fim_de_cada_conjunto,
    encontrar_inicio_de_cada_conjunto,
)
from caiualuz.metricas.interrupcoes import (
    contar_interrupcoes_por_causa,
    contar_interrupcoes_por_mes,
    distribuir_por_faixa_de_duracao,
    listar_meses_sem_interrupcoes,
    resumir_interrupcoes_por_ano,
)
from caiualuz.metricas.meses_ausentes import agrupar_meses_por_distribuidora, retirar_meses
from caiualuz.metricas.ranking import (
    contar_conjuntos_acima_do_limite_por_ano,
    montar_ranking,
    ultimo_ano_completo,
)
from caiualuz.metricas.sensibilidade import (
    LocalidadeAnalisada,
    analisar_sensibilidade,
    calcular_razao_por_metodo,
)

pytestmark = pytest.mark.unit


@pytest.fixture
def indicadores_anuais() -> pd.DataFrame:
    indicadores = padronizar_indicadores(amostras.indicadores_brutos())
    limites = padronizar_limites(amostras.limites_brutos(), amostras.CNPJS_DAS_DISTRIBUIDORAS)
    return calcular_indicadores_anuais(indicadores, limites)


def linha_do_ano(indicadores_anuais: pd.DataFrame, ano: int) -> pd.Series:
    return indicadores_anuais.query("ano == @ano").iloc[0]


def test_dec_e_fec_anuais_sao_a_soma_dos_meses(indicadores_anuais: pd.DataFrame) -> None:
    ano_de_2024 = linha_do_ano(indicadores_anuais, 2024)

    assert ano_de_2024["dec"] == pytest.approx(6.0)
    assert ano_de_2024["fec"] == pytest.approx(3.0)


def test_ano_com_doze_meses_e_completo_e_com_nove_e_parcial(
    indicadores_anuais: pd.DataFrame,
) -> None:
    assert linha_do_ano(indicadores_anuais, 2024)["ano_completo"]
    assert not linha_do_ano(indicadores_anuais, 2025)["ano_completo"]
    assert linha_do_ano(indicadores_anuais, 2025)["meses_com_dado"] == 9


def test_razao_compara_o_apurado_com_o_limite_do_mesmo_ano(
    indicadores_anuais: pd.DataFrame,
) -> None:
    ano_de_2024 = linha_do_ano(indicadores_anuais, 2024)

    assert ano_de_2024["limite_de_dec"] == pytest.approx(8.0)
    assert ano_de_2024["razao_de_dec"] == pytest.approx(0.75)
    assert ano_de_2024["razao_de_fec"] == pytest.approx(3.0 / 6.5)


def test_ano_sem_limite_publicado_fica_com_razao_ausente(
    indicadores_anuais: pd.DataFrame,
) -> None:
    ano_de_2025 = linha_do_ano(indicadores_anuais, 2025)

    assert pd.isna(ano_de_2025["limite_de_dec"])
    assert pd.isna(ano_de_2025["razao_de_dec"])


def test_numero_de_consumidores_e_o_do_ultimo_mes_do_ano(
    indicadores_anuais: pd.DataFrame,
) -> None:
    assert linha_do_ano(indicadores_anuais, 2024)["consumidores"] == 37000


def test_ultimo_ano_completo_ignora_o_ano_parcial(indicadores_anuais: pd.DataFrame) -> None:
    assert ultimo_ano_completo(indicadores_anuais) == 2024


def indicadores_anuais_de_tres_conjuntos() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "codigo_do_conjunto": [30, 10, 20, 40],
            "nome_do_conjunto": ["C", "A", "B", "D"],
            "ano": [2024, 2024, 2024, 2024],
            "razao_de_dec": [1.5, 0.8, 1.5, None],
            "ano_completo": [True, True, True, True],
        }
    )


def test_ranking_vai_da_maior_razao_para_a_menor() -> None:
    ranking = montar_ranking(indicadores_anuais_de_tres_conjuntos(), 2024)

    assert ranking["codigo_do_conjunto"].tolist() == [20, 30, 10, 40]


def test_empate_no_ranking_e_desfeito_pelo_codigo_do_conjunto() -> None:
    ranking = montar_ranking(indicadores_anuais_de_tres_conjuntos(), 2024)

    assert ranking["posicao"].tolist()[:2] == [1, 2]
    assert ranking["codigo_do_conjunto"].tolist()[:2] == [20, 30]


def test_conjunto_sem_limite_vai_para_o_fim_do_ranking_sem_posicao() -> None:
    ranking = montar_ranking(indicadores_anuais_de_tres_conjuntos(), 2024)

    ultimo = ranking.iloc[-1]
    assert ultimo["codigo_do_conjunto"] == 40
    assert pd.isna(ultimo["posicao"])


def test_ranking_so_inclui_o_ano_pedido_e_anos_completos() -> None:
    tabela = indicadores_anuais_de_tres_conjuntos()
    tabela.loc[0, "ano_completo"] = False
    tabela.loc[1, "ano"] = 2023

    ranking = montar_ranking(tabela, 2024)

    assert ranking["codigo_do_conjunto"].tolist() == [20, 40]


@pytest.fixture
def interrupcoes() -> pd.DataFrame:
    return padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())


def test_resumo_anual_conta_somente_as_de_tres_minutos_ou_mais(
    interrupcoes: pd.DataFrame,
) -> None:
    resumo = resumir_interrupcoes_por_ano(interrupcoes).iloc[0]

    assert resumo["ano"] == 2024
    assert resumo["quantidade"] == 3
    assert resumo["quantidade_programada"] == 1
    assert resumo["quantidade_nao_programada"] == 2


def test_tempo_de_restabelecimento_considera_so_as_nao_programadas(
    interrupcoes: pd.DataFrame,
) -> None:
    resumo = resumir_interrupcoes_por_ano(interrupcoes).iloc[0]

    # Não programadas consideradas: 150 e 3 minutos. A programada de 20 minutos
    # fica fora: a duração dela foi planejada, não é tempo de restabelecimento.
    assert resumo["mediana_de_restabelecimento_em_minutos"] == pytest.approx(76.5)
    assert resumo["unidades_consumidoras_atingidas"] == 131


def test_resumo_anual_nao_publica_a_media_que_um_registro_extremo_distorce(
    interrupcoes: pd.DataFrame,
) -> None:
    resumo = resumir_interrupcoes_por_ano(interrupcoes)

    assert "media_de_restabelecimento_em_minutos" not in resumo.columns


def test_contagem_por_mes(interrupcoes: pd.DataFrame) -> None:
    por_mes = contar_interrupcoes_por_mes(interrupcoes)

    assert por_mes.to_dict("records") == [{"ano": 2024, "mes": 3, "quantidade": 3}]


def test_faixas_de_duracao_aparecem_todas_mesmo_as_vazias(interrupcoes: pd.DataFrame) -> None:
    por_faixa = distribuir_por_faixa_de_duracao(interrupcoes)

    quantidade_por_faixa = dict(zip(por_faixa["faixa"], por_faixa["quantidade"], strict=True))
    assert quantidade_por_faixa == {
        "Até 1 hora": 2,
        "De 1 a 3 horas": 1,
        "De 3 a 8 horas": 0,
        "De 8 a 24 horas": 0,
        "Mais de 24 horas": 0,
    }


def test_contagem_por_causa_vai_da_mais_frequente_para_a_menos(
    interrupcoes: pd.DataFrame,
) -> None:
    por_causa = contar_interrupcoes_por_causa(interrupcoes)

    assert set(por_causa["causa"]) == {"Meio ambiente", "Manutenção", "Terceiros"}
    assert por_causa["quantidade"].tolist() == [1, 1, 1]


def dias_classificados() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "data": [date(2024, 3, 10), date(2024, 3, 11), date(2024, 3, 12)],
            "tipo_de_dia": [CLIMA_SEVERO, TEMPO_BOM, TEMPO_BOM],
        }
    )


def test_resumo_por_tipo_de_dia_usa_so_interrupcoes_nao_programadas(
    interrupcoes: pd.DataFrame,
) -> None:
    resumo = resumir_por_tipo_de_dia(interrupcoes, dias_classificados()).set_index("tipo_de_dia")

    # Dia 10 (severo): 1 não programada (a programada das 23h50 fica fora).
    # Dias 11 e 12 (tempo bom): 1 não programada de 3 minutos; a de 2min59s não conta.
    assert resumo.loc[CLIMA_SEVERO, "dias"] == 1
    assert resumo.loc[CLIMA_SEVERO, "interrupcoes"] == 1
    assert resumo.loc[CLIMA_SEVERO, "interrupcoes_por_dia"] == pytest.approx(1.0)
    assert resumo.loc[TEMPO_BOM, "dias"] == 2
    assert resumo.loc[TEMPO_BOM, "interrupcoes_por_dia"] == pytest.approx(0.5)


def test_tipo_de_dia_sem_nenhum_dia_fica_com_media_por_dia_ausente(
    interrupcoes: pd.DataFrame,
) -> None:
    resumo = resumir_por_tipo_de_dia(interrupcoes, dias_classificados()).set_index("tipo_de_dia")

    sem_dado = resumo.loc[SEM_DADO_METEOROLOGICO]
    assert sem_dado["dias"] == 0
    assert sem_dado["interrupcoes"] == 0
    # Sem nenhum dia não existe média por dia; zero daria a entender que foi medido.
    assert pd.isna(sem_dado["interrupcoes_por_dia"])
    assert pd.isna(sem_dado["unidades_consumidoras_atingidas_por_dia"])


def compensacoes(linhas: list[tuple[str, int, int, float]]) -> pd.DataFrame:
    return pd.DataFrame(linhas, columns=["indicador", "ano", "mes", "valor"]).assign(
        codigo_do_conjunto=15928
    )


def test_compensacoes_somam_valores_pagos_e_quantidades_por_ano() -> None:
    tabela = compensacoes(
        [
            ("PGUCBTU", 2024, 1, 100.0),
            ("PGUCMTNUDC", 2024, 2, 50.0),
            ("PGUGMTU", 2024, 2, 25.0),
            ("QTUCBTU", 2024, 1, 4.0),
            ("QTUGMTU", 2024, 2, 1.0),
        ]
    )

    resumo = somar_compensacoes_por_ano(tabela).iloc[0]

    assert resumo["valor_pago_em_reais"] == pytest.approx(175.0)
    assert resumo["quantidade_de_compensacoes"] == 5
    assert resumo["meses_com_dado"] == 2


def test_compensacoes_por_tensao_nao_entram_na_soma_de_continuidade() -> None:
    tabela = compensacoes([("PGUCBTU", 2024, 1, 100.0), ("PGUCTRP", 2024, 1, 999.0)])

    resumo = somar_compensacoes_por_ano(tabela).iloc[0]

    assert resumo["valor_pago_em_reais"] == pytest.approx(100.0)


def test_conta_por_ano_os_conjuntos_acima_do_limite() -> None:
    tabela = pd.DataFrame(
        {
            "codigo_do_conjunto": [10, 20, 30, 10],
            "ano": [2024, 2024, 2024, 2025],
            "razao_de_dec": [1.2, 0.8, None, 1.0],
            "razao_de_fec": [0.5, 1.1, None, 0.9],
            "ano_completo": [True, True, True, False],
        }
    )

    contagem = contar_conjuntos_acima_do_limite_por_ano(tabela).to_dict("records")

    assert contagem == [
        {
            "ano": 2024,
            "conjuntos_com_limite": 2,
            "acima_do_limite_de_dec": 1,
            "acima_do_limite_de_fec": 1,
            "ano_completo": True,
        },
        {
            "ano": 2025,
            "conjuntos_com_limite": 1,
            "acima_do_limite_de_dec": 0,
            "acima_do_limite_de_fec": 0,
            "ano_completo": False,
        },
    ]


def test_lista_os_dias_com_mais_interrupcoes_nao_programadas(
    interrupcoes: pd.DataFrame,
) -> None:
    dias = dias_classificados().assign(
        chuva_em_milimetros=[60.0, 0.0, 0.0],
        rajada_maxima_em_quilometros_por_hora=[70.0, 10.0, 12.0],
    )

    dias_em_destaque = listar_dias_com_mais_interrupcoes(interrupcoes, dias, quantidade_de_dias=1)

    assert dias_em_destaque.to_dict("records") == [
        {
            "data": date(2024, 3, 10),
            "tipo_de_dia": CLIMA_SEVERO,
            "interrupcoes": 1,
            "chuva_em_milimetros": 60.0,
            "rajada_maxima_em_quilometros_por_hora": 70.0,
        }
    ]


def indicadores_mensais(linhas: list[tuple[int, str, int, int, float | None]]) -> pd.DataFrame:
    """Monta indicadores já padronizados a partir de (conjunto, sigla, ano, mês, valor)."""
    return pd.DataFrame(
        linhas, columns=["codigo_do_conjunto", "indicador", "ano", "mes", "valor"]
    ).assign(nome_do_conjunto="Conjunto", data_de_geracao=date(2026, 12, 5))


def limites_anuais(linhas: list[tuple[int, str, int, float]]) -> pd.DataFrame:
    return pd.DataFrame(linhas, columns=["codigo_do_conjunto", "indicador", "ano", "limite"])


def test_soma_dos_meses_nao_carrega_ruido_de_ponto_flutuante() -> None:
    # 0,1 + 0,2 em ponto flutuante dá 0,30000000000000004; a ANEEL publica com 2 casas.
    indicadores = indicadores_mensais(
        [(10, "DEC", 2024, 1, 0.1), (10, "DEC", 2024, 2, 0.2), (20, "DEC", 2024, 1, 0.3)]
    )
    limites = limites_anuais([(10, "DEC", 2024, 0.3), (20, "DEC", 2024, 0.3)])

    tabela = calcular_indicadores_anuais(indicadores, limites)

    assert tabela["dec"].tolist() == [0.3, 0.3]
    assert tabela["razao_de_dec"].tolist() == [1.0, 1.0]


def test_mes_com_valor_ausente_nao_conta_como_mes_com_dado() -> None:
    meses = [(10, "DEC", 2024, mes, 1.0) for mes in range(1, 12)]
    indicadores = indicadores_mensais([*meses, (10, "DEC", 2024, 12, None)])

    tabela = calcular_indicadores_anuais(indicadores, limites_anuais([]))

    assert tabela.loc[0, "meses_com_dado"] == 11
    assert not tabela.loc[0, "ano_completo"]


def test_limite_zero_deixa_a_razao_ausente() -> None:
    indicadores = indicadores_mensais([(10, "DEC", 2024, 1, 2.0)])

    tabela = calcular_indicadores_anuais(indicadores, limites_anuais([(10, "DEC", 2024, 0.0)]))

    assert pd.isna(tabela.loc[0, "razao_de_dec"])


def test_numero_de_consumidores_e_inteiro() -> None:
    indicadores = indicadores_mensais([(10, "DEC", 2024, 1, 2.0), (10, "NumCon", 2024, 1, 350.0)])

    tabela = calcular_indicadores_anuais(indicadores, limites_anuais([]))

    assert str(tabela["consumidores"].dtype) == "Int64"
    assert tabela.loc[0, "consumidores"] == 350


def test_ultimo_ano_completo_exige_a_maioria_dos_conjuntos_completos() -> None:
    tabela = pd.DataFrame(
        {
            "codigo_do_conjunto": [10, 20, 30, 10, 20, 30],
            "ano": [2024, 2024, 2024, 2025, 2025, 2025],
            "ano_completo": [True, True, True, True, False, False],
        }
    )

    assert ultimo_ano_completo(tabela) == 2024


def _interrupcoes_nos_meses(meses_por_conjunto: dict[int, list[str]]) -> pd.DataFrame:
    """Uma interrupção contada por mês informado (texto "AAAA-MM"), em cada conjunto."""
    linhas = [
        {"codigo_do_conjunto": conjunto, "inicio": pd.Timestamp(f"{mes}-15 10:00")}
        for conjunto, meses in meses_por_conjunto.items()
        for mes in meses
    ]
    return pd.DataFrame(linhas).assign(entra_na_contagem=True)


def test_mes_sem_nenhuma_interrupcao_de_uma_distribuidora_e_listado() -> None:
    meses_de_2025 = [f"2025-{mes:02d}" for mes in range(1, 13)]
    interrupcoes = _interrupcoes_nos_meses(
        {
            1: [mes for mes in meses_de_2025 if mes != "2025-06"],
            2: meses_de_2025,
            3: [*meses_de_2025, "2026-01", "2026-02"],
        }
    )
    sigla_por_conjunto = {1: "COPEL", 2: "COPEL", 3: "COCEL"}

    lacunas = listar_meses_sem_interrupcoes(interrupcoes, sigla_por_conjunto, date(2026, 2, 28))

    # Junho de 2025 tem interrupções no conjunto 2, então a COPEL não fica sem o mês.
    assert lacunas == []


def test_distribuidora_inteira_sem_um_mes_aparece_e_ano_parcial_vai_ate_o_ultimo_dia() -> None:
    meses_de_2025 = [f"2025-{mes:02d}" for mes in range(1, 13)]
    interrupcoes = _interrupcoes_nos_meses(
        {
            1: [mes for mes in meses_de_2025 if mes != "2025-06"] + ["2026-01"],
            3: [*meses_de_2025, "2026-01"],
        }
    )
    sigla_por_conjunto = {1: "COPEL", 3: "COCEL"}

    lacunas = listar_meses_sem_interrupcoes(interrupcoes, sigla_por_conjunto, date(2026, 1, 31))

    assert lacunas == [
        {"sigla_da_distribuidora": "COPEL", "ano": 2025, "mes": 6, "interrupcoes": 0}
    ]


def test_distribuidora_que_entra_no_meio_do_ano_nao_tem_os_meses_anteriores_listados() -> None:
    interrupcoes = _interrupcoes_nos_meses({1: [f"2025-{mes:02d}" for mes in range(3, 13)]})

    lacunas = listar_meses_sem_interrupcoes(interrupcoes, {1: "PACTO"}, date(2025, 12, 31))

    assert lacunas == []


def test_inicio_do_conjunto_e_o_primeiro_mes_com_dec_publicado() -> None:
    """O conjunto criado em 2022 só existe a partir do primeiro mês com DEC."""
    mensais = pd.DataFrame(
        {
            "codigo_do_conjunto": [10, 10, 20, 20, 20],
            "indicador": ["DEC", "DEC", "FEC", "DEC", "DEC"],
            "ano": [2020, 2020, 2022, 2022, 2023],
            "mes": [1, 2, 2, 3, 1],
            "valor": [1.0, 0.5, 0.2, 0.3, 0.4],
        }
    )

    inicios = encontrar_inicio_de_cada_conjunto(mensais)

    # O FEC de fevereiro de 2022 não conta: o início é o primeiro mês com DEC.
    assert inicios == {10: date(2020, 1, 1), 20: date(2022, 3, 1)}


def test_fim_do_conjunto_extinto_e_o_ultimo_dia_do_ultimo_mes_com_dec_publicado() -> None:
    mensais = pd.DataFrame(
        {
            "cnpj_da_distribuidora": [1, 1, 1, 1],
            "codigo_do_conjunto": [10, 10, 10, 20],
            "indicador": ["DEC", "DEC", "FEC", "DEC"],
            "ano": [2020, 2021, 2022, 2022],
            "mes": [5, 12, 1, 3],
            "valor": [1.0, 0.5, 0.2, 0.3],
        }
    )

    # O FEC de janeiro de 2022 não conta: o fim do 10 é o último mês com DEC.
    # O 20 vai até o último mês publicado pela distribuidora: não é extinto.
    assert encontrar_fim_de_cada_conjunto(mensais) == {10: date(2021, 12, 31)}


def test_conjunto_que_vai_ate_o_fim_do_arquivo_da_distribuidora_nao_e_extinto() -> None:
    """O arquivo da distribuidora acabar não encerra os conjuntos.

    Numa atualização feita antes de a ANEEL publicar os últimos meses, o arquivo
    inteiro acaba antes: isso não pode encerrar todos os conjuntos.
    """
    mensais = pd.DataFrame(
        {
            "cnpj_da_distribuidora": [1, 1, 2],
            "codigo_do_conjunto": [10, 20, 30],
            "indicador": ["DEC", "DEC", "DEC"],
            "ano": [2025, 2025, 2025],
            "mes": [9, 9, 6],
            "valor": [1.0, 0.5, 0.2],
        }
    )

    assert encontrar_fim_de_cada_conjunto(mensais) == {}


def test_retirar_meses_tira_so_o_ano_e_o_mes_pedidos() -> None:
    dias = pd.DataFrame(
        {"data": pd.to_datetime(["2025-05-31", "2025-06-01", "2025-06-30", "2024-06-10"])}
    )

    restantes = retirar_meses(dias, dias["data"], {(2025, 6)})

    assert restantes["data"].dt.strftime("%Y-%m-%d").tolist() == ["2025-05-31", "2024-06-10"]


def test_lacunas_sao_agrupadas_por_distribuidora() -> None:
    lacunas = [
        {"sigla_da_distribuidora": "A", "ano": 2025, "mes": 6},
        {"sigla_da_distribuidora": "A", "ano": 2022, "mes": 8},
    ]

    assert agrupar_meses_por_distribuidora(lacunas) == {"A": {(2025, 6), (2022, 8)}}


def _localidade(
    por_dia: dict[str, int], chuva: list[float], estacao: str = "X", **campos
) -> LocalidadeAnalisada:
    """Localidade com uma estação que mediu todos os dias a partir de 01/01/2025."""
    datas = [dia.date() for dia in pd.date_range("2025-01-01", periods=len(chuva))]
    clima = pd.DataFrame(
        {
            "data": datas,
            "chuva_em_milimetros": chuva,
            "rajada_maxima_em_quilometros_por_hora": 10.0,
            "horas_medidas": 24,
        }
    )
    contagem = pd.Series({date.fromisoformat(dia): vezes for dia, vezes in por_dia.items()})
    return LocalidadeAnalisada(((estacao, clima),), contagem, **campos)


def test_razao_ajustada_nao_confunde_conjunto_movimentado_com_efeito_do_tempo() -> None:
    # Nos dois conjuntos o tempo não muda nada: 10 por dia num, 1 por dia no outro. O
    # movimentado teve mais dias severos, e só por isso a razão agregada passa de 1.
    movimentado = _localidade(
        {f"2025-01-0{dia}": 10 for dia in range(1, 5)}, [80.0, 80.0, 80.0, 0.0]
    )
    calmo = _localidade({f"2025-01-0{dia}": 1 for dia in range(1, 5)}, [80.0, 0.0, 0.0, 0.0], "Y")
    limiares = LimiaresDeClima(
        rajada_em_quilometros_por_hora=60.0,
        chuva_em_milimetros_por_dia=50.0,
        minimo_de_horas_medidas_por_dia=18,
    )

    razoes = calcular_razao_por_metodo(
        [movimentado, calmo], limiares, date(2025, 1, 1), date(2025, 1, 4)
    ).set_index(["unidade", "comparacao"])["razao"]

    assert razoes["registro", "agregada"] == pytest.approx((31 / 4) / (13 / 4))
    assert razoes["registro", "conjunto"] == pytest.approx(1.0)


def test_dias_de_mes_ausente_nao_entram_na_comparacao_com_o_clima() -> None:
    datas = 59  # janeiro e fevereiro de 2025
    limiares = LimiaresDeClima(
        rajada_em_quilometros_por_hora=60.0,
        chuva_em_milimetros_por_dia=50.0,
        minimo_de_horas_medidas_por_dia=18,
    )
    localidade = _localidade({"2025-01-10": 4}, [0.0] * datas, meses_fora=frozenset({(2025, 2)}))

    linha = analisar_sensibilidade(
        [localidade], limiares, [50.0], [60.0], date(2025, 1, 1), date(2025, 2, 28)
    ).iloc[0]

    assert linha["dias_de_tempo_bom"] == 31
    assert linha["interrupcoes_por_dia_em_tempo_bom"] == pytest.approx(4 / 31)


def test_ranking_com_conjunto_sem_limite_passa_pelo_esquema(
    indicadores_anuais: pd.DataFrame,
) -> None:
    sem_limite = indicadores_anuais.assign(
        codigo_do_conjunto=99999, limite_de_dec=float("nan"), razao_de_dec=float("nan")
    )
    ranking = montar_ranking(
        pd.concat([indicadores_anuais, sem_limite], ignore_index=True),
        ultimo_ano_completo(indicadores_anuais),
    )

    validado = validar(ranking, ESQUEMA_DO_RANKING)

    assert validado["codigo_do_conjunto"].iloc[-1] == 99999
    assert pd.isna(validado["posicao"].iloc[-1])


def _interrupcoes_por_mes(quantidades: dict[str, int]) -> pd.DataFrame:
    inicios = [f"{mes}-01" for mes, vezes in quantidades.items() for _ in range(vezes)]
    return pd.DataFrame(
        {"codigo_do_conjunto": 1, "inicio": pd.to_datetime(inicios), "entra_na_contagem": True}
    )


def test_mes_com_um_registro_isolado_continua_sendo_um_mes_que_falta() -> None:
    quantidades = {f"2025-{mes:02d}": 1000 for mes in range(1, 13)} | {"2025-06": 1}

    lacunas = listar_meses_sem_interrupcoes(
        _interrupcoes_por_mes(quantidades), {1: "COPEL"}, date(2025, 12, 31)
    )

    assert [(lacuna["mes"], lacuna["interrupcoes"]) for lacuna in lacunas] == [(6, 1)]


def test_ultimo_mes_e_comparado_pelos_dias_que_tem_e_distribuidora_pequena_nao_e_cobrada() -> None:
    # Até 3 de abril, 100 interrupções são o esperado de um mês de 1.000.
    quantidades = {"2025-01": 1000, "2025-02": 1000, "2025-03": 1000, "2025-04": 100}
    pequena = {"2025-01": 30, "2025-02": 2, "2025-03": 30, "2025-04": 30}

    for por_mes in (quantidades, pequena):
        tabela = _interrupcoes_por_mes(por_mes)
        assert listar_meses_sem_interrupcoes(tabela, {1: "A"}, date(2025, 4, 3)) == []


def test_cobertura_conta_os_dias_medidos_de_cada_ano_e_aplica_o_corte() -> None:
    dias = pd.Series(pd.date_range("2024-12-30", "2025-01-04").date)
    medidos = {date(2024, 12, 30), date(2025, 1, 1)}

    cobertura = medir_cobertura_por_ano(dias, medidos, 0.5)

    assert cobertura["dias_considerados"].tolist() == [2, 4]
    assert cobertura["cobertura"].tolist() == [0.5, 0.25]
    # Exatamente no corte, o ano entra.
    assert cobertura["entra_na_comparacao"].tolist() == [True, False]
    assert listar_meses_sem_cobertura(cobertura) == {(2025, mes) for mes in range(1, 13)}
