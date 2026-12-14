"""Testes das regras usadas para cobrir todos os municípios do estado."""

from datetime import date

import pandas as pd
import pytest

from caiualuz.configuracao import LimiaresDeClima
from caiualuz.juncao.classificacao_do_dia import CLIMA_SEVERO, SEM_DADO_METEOROLOGICO, TEMPO_BOM
from caiualuz.juncao.clima_combinado import combinar_clima_das_estacoes
from caiualuz.juncao.conjuntos_principais import (
    calcular_parcela_de_cada_conjunto,
    escolher_conjuntos_principais,
    escolher_municipio_sede_de_cada_conjunto,
)
from caiualuz.metricas.clima import calcular_percentual_em_tempo_bom
from caiualuz.metricas.mapa import calcular_indicadores_do_mapa
from caiualuz.metricas.sensibilidade import LocalidadeAnalisada, analisar_sensibilidade

pytestmark = pytest.mark.unit

MINIMO_DE_HORAS = 18


def clima_diario(linhas: list[tuple[date, float, float, int]]) -> pd.DataFrame:
    return pd.DataFrame(
        linhas,
        columns=[
            "data",
            "chuva_em_milimetros",
            "rajada_maxima_em_quilometros_por_hora",
            "horas_medidas",
        ],
    )


LIMIARES_EM_USO = LimiaresDeClima(60.0, 50.0, MINIMO_DE_HORAS)


def test_dia_sem_medicao_na_estacao_principal_usa_a_estacao_seguinte() -> None:
    principal = clima_diario([(date(2024, 3, 10), 0.0, 10.0, 24), (date(2024, 3, 11), 0.0, 0.0, 2)])
    alternativa = clima_diario(
        [(date(2024, 3, 10), 5.0, 90.0, 24), (date(2024, 3, 11), 55.0, 30.0, 24)]
    )

    combinado = combinar_clima_das_estacoes(
        [("A820", principal), ("A825", alternativa)], LIMIARES_EM_USO
    ).set_index("data")

    assert combinado.loc[date(2024, 3, 10), "codigo_da_estacao"] == "A820"
    assert combinado.loc[date(2024, 3, 10), "rajada_maxima_em_quilometros_por_hora"] == 10.0
    assert combinado.loc[date(2024, 3, 11), "codigo_da_estacao"] == "A825"
    assert combinado.loc[date(2024, 3, 11), "chuva_em_milimetros"] == 55.0


def test_dia_ausente_na_principal_tambem_usa_a_alternativa() -> None:
    principal = clima_diario([(date(2024, 3, 10), 0.0, 10.0, 24)])
    alternativa = clima_diario([(date(2024, 3, 11), 1.0, 20.0, 20)])

    combinado = combinar_clima_das_estacoes(
        [("A820", principal), ("A825", alternativa)], LIMIARES_EM_USO
    )

    assert combinado["codigo_da_estacao"].tolist() == ["A820", "A825"]


def test_registro_severo_da_estacao_mais_proxima_vale_mesmo_com_poucas_horas() -> None:
    # A mais próxima mediu 70 mm em 10 horas; a distante mediu o dia inteiro sem chuva.
    principal = clima_diario([(date(2024, 3, 10), 70.0, 20.0, 10)])
    alternativa = clima_diario([(date(2024, 3, 10), 0.0, 15.0, 24)])

    combinado = combinar_clima_das_estacoes(
        [("A820", principal), ("A825", alternativa)], LIMIARES_EM_USO
    )

    # O que foi medido perto aconteceu: o dia não pode virar tempo bom.
    assert combinado.loc[0, "codigo_da_estacao"] == "A820"
    assert combinado.loc[0, "chuva_em_milimetros"] == 70.0


def test_quando_nenhuma_estacao_mediu_o_minimo_fica_a_que_mediu_mais_horas() -> None:
    principal = clima_diario([(date(2024, 3, 10), 0.0, 10.0, 3)])
    alternativa = clima_diario([(date(2024, 3, 10), 0.0, 12.0, 9)])

    combinado = combinar_clima_das_estacoes(
        [("A820", principal), ("A825", alternativa)], LIMIARES_EM_USO
    )

    # O dia continua com poucas horas e será classificado como sem dado.
    assert combinado.loc[0, "codigo_da_estacao"] == "A825"
    assert combinado.loc[0, "horas_medidas"] == 9


def interrupcoes_por_municipio(linhas: list[tuple[str | None, int, int]]) -> pd.DataFrame:
    """Monta interrupções a partir de (município, conjunto, quantidade)."""
    registros = [
        {"codigo_ibge_do_municipio": municipio, "codigo_do_conjunto": conjunto}
        for municipio, conjunto, quantidade in linhas
        for _ in range(quantidade)
    ]
    return pd.DataFrame(registros).assign(entra_na_contagem=True)


def test_conjuntos_principais_somam_a_parcela_minima_das_interrupcoes() -> None:
    interrupcoes = interrupcoes_por_municipio(
        [("4127700", 15968, 47), ("4127700", 15928, 40), ("4127700", 15000, 13)]
    )

    parcelas = calcular_parcela_de_cada_conjunto(interrupcoes)
    principais = escolher_conjuntos_principais(parcelas, parcela_minima=0.8)

    # 47% não chega a 80%; com o segundo conjunto, 87%, a regra para.
    assert principais == {"4127700": (15968, 15928)}


def test_municipio_com_um_conjunto_dominante_fica_so_com_ele() -> None:
    interrupcoes = interrupcoes_por_municipio([("4100103", 100, 90), ("4100103", 200, 10)])

    principais = escolher_conjuntos_principais(
        calcular_parcela_de_cada_conjunto(interrupcoes), parcela_minima=0.8
    )

    assert principais == {"4100103": (100,)}


def test_interrupcoes_sem_municipio_ou_curtas_nao_entram_na_parcela() -> None:
    interrupcoes = interrupcoes_por_municipio([("4100103", 100, 2), (None, 200, 5)])
    interrupcoes.loc[0, "entra_na_contagem"] = False

    parcelas = calcular_parcela_de_cada_conjunto(interrupcoes)

    assert parcelas.to_dict("records") == [
        {
            "codigo_ibge_do_municipio": "4100103",
            "codigo_do_conjunto": 100,
            "interrupcoes": 1,
            "parcela": 1.0,
        }
    ]


def test_sede_do_conjunto_e_o_municipio_com_mais_interrupcoes_dele() -> None:
    interrupcoes = interrupcoes_por_municipio(
        [("4127700", 15928, 40), ("4117453", 15928, 5), ("4127700", 15968, 47)]
    )

    sedes = escolher_municipio_sede_de_cada_conjunto(
        calcular_parcela_de_cada_conjunto(interrupcoes)
    )

    assert sedes == {15928: "4127700", 15968: "4127700"}


def resumo_do_clima(
    interrupcoes_em_clima_severo: int, interrupcoes_em_tempo_bom: int
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ano": [2024, 2024, 2024],
            "tipo_de_dia": [CLIMA_SEVERO, TEMPO_BOM, SEM_DADO_METEOROLOGICO],
            "interrupcoes": [interrupcoes_em_clima_severo, interrupcoes_em_tempo_bom, 50],
        }
    )


def test_percentual_em_tempo_bom_ignora_os_dias_sem_dado() -> None:
    # 30 em tempo bom e 10 em clima severo: 75%. As 50 em dias sem dado ficam fora.
    assert calcular_percentual_em_tempo_bom(resumo_do_clima(10, 30)) == pytest.approx(75.0)


def test_percentual_em_tempo_bom_fica_ausente_sem_interrupcoes_classificadas() -> None:
    assert calcular_percentual_em_tempo_bom(resumo_do_clima(0, 0)) is None


def test_indicadores_do_mapa_de_um_ano() -> None:
    interrupcoes_por_ano = pd.DataFrame(
        {
            "ano": [2024],
            "quantidade": [500],
            "mediana_de_restabelecimento_em_minutos": [120.0],
        }
    )
    consumidores_por_ano = pd.Series({2024: 20000})

    indicadores = calcular_indicadores_do_mapa(
        interrupcoes_por_ano, consumidores_por_ano, resumo_do_clima(10, 30)
    )

    assert indicadores.to_dict("records") == [
        {
            "ano": 2024,
            "interrupcoes_por_mil_unidades_consumidoras": 25.0,
            "mediana_de_restabelecimento_em_minutos": 120.0,
            "percentual_em_tempo_bom": 75.0,
        }
    ]


def test_indicador_por_mil_unidades_fica_ausente_sem_numero_de_consumidores() -> None:
    interrupcoes_por_ano = pd.DataFrame(
        {"ano": [2024], "quantidade": [500], "mediana_de_restabelecimento_em_minutos": [120.0]}
    )

    indicadores = calcular_indicadores_do_mapa(
        interrupcoes_por_ano, pd.Series(dtype="float64"), resumo_do_clima(10, 30)
    )

    assert pd.isna(indicadores.loc[0, "interrupcoes_por_mil_unidades_consumidoras"])


def test_sensibilidade_refaz_a_separacao_com_cada_combinacao_de_limiares() -> None:
    dias = [date(2024, 3, 10), date(2024, 3, 11), date(2024, 3, 12)]
    localidade = LocalidadeAnalisada(
        # Dia 10: chuva de 35 mm. Dia 11: rajada de 55 km/h. Dia 12: calmo.
        clima_por_estacao=(
            (
                "A001",
                clima_diario(
                    [(dias[0], 35.0, 10.0, 24), (dias[1], 0.0, 55.0, 24), (dias[2], 0.0, 5.0, 24)]
                ),
            ),
        ),
        interrupcoes_por_dia=pd.Series({dias[0]: 30, dias[1]: 20, dias[2]: 4}),
    )
    limiares_em_uso = LimiaresDeClima(60.0, 50.0, MINIMO_DE_HORAS)

    tabela = analisar_sensibilidade(
        [localidade],
        limiares_em_uso,
        limiares_de_chuva=(30.0, 50.0),
        limiares_de_rajada=(50.0, 60.0),
        primeiro_dia=dias[0],
        ultimo_dia=dias[2],
    ).set_index(["chuva_em_milimetros_por_dia", "rajada_em_quilometros_por_hora"])

    mais_sensivel = tabela.loc[(30.0, 50.0)]
    assert mais_sensivel["dias_de_clima_severo"] == 2
    assert mais_sensivel["interrupcoes_por_dia_em_clima_severo"] == pytest.approx(25.0)
    assert mais_sensivel["interrupcoes_por_dia_em_tempo_bom"] == pytest.approx(4.0)
    assert mais_sensivel["percentual_em_tempo_bom"] == pytest.approx(100 * 4 / 54)

    em_uso = tabela.loc[(50.0, 60.0)]
    assert em_uso["limiares_em_uso"]
    assert em_uso["dias_de_clima_severo"] == 0
    assert pd.isna(em_uso["interrupcoes_por_dia_em_clima_severo"])
    assert em_uso["dias_de_tempo_bom"] == 3


def test_sede_do_conjunto_e_escolhida_so_entre_os_municipios_aceitos() -> None:
    # O conjunto tem mais interrupções em Ourinhos (SP), mas a análise é do Paraná.
    interrupcoes = interrupcoes_por_municipio([("3534708", 16246, 90), ("4111803", 16246, 10)])

    sedes = escolher_municipio_sede_de_cada_conjunto(
        calcular_parcela_de_cada_conjunto(interrupcoes), municipios_aceitos={"4111803"}
    )

    assert sedes == {16246: "4111803"}


def test_cada_cenario_da_sensibilidade_escolhe_a_estacao_com_os_proprios_limiares() -> None:
    """A metodologia: vale a estação que registrou chuva ou vento acima dos limiares.

    A mais próxima mediu poucas horas, mas registrou rajada de 55 km/h: acima do
    limiar de 50 do cenário, abaixo dos 60 em uso. No cenário de 50, o dia é de
    clima severo pela estação mais próxima; escolher a estação com os limiares
    em uso trocaria para a mais distante, calma, e o dia viraria tempo bom.
    """
    dia = date(2024, 3, 11)
    localidade = LocalidadeAnalisada(
        clima_por_estacao=(
            ("PERTO", clima_diario([(dia, 0.0, 55.0, MINIMO_DE_HORAS - 8)])),
            ("LONGE", clima_diario([(dia, 0.0, 10.0, 24)])),
        ),
        interrupcoes_por_dia=pd.Series({dia: 12}),
    )

    tabela = analisar_sensibilidade(
        [localidade],
        LimiaresDeClima(60.0, 50.0, MINIMO_DE_HORAS),
        limiares_de_chuva=(50.0,),
        limiares_de_rajada=(50.0, 60.0),
        primeiro_dia=dia,
        ultimo_dia=dia,
    ).set_index("rajada_em_quilometros_por_hora")

    assert tabela.loc[50.0, "dias_de_clima_severo"] == 1
    assert tabela.loc[50.0, "dias_de_tempo_bom"] == 0
    # Com os limiares em uso (60), a mais próxima não serve: vale a mais distante.
    assert tabela.loc[60.0, "dias_de_tempo_bom"] == 1


def test_localidade_so_conta_os_dias_a_partir_do_proprio_inicio() -> None:
    """Um conjunto criado no meio do período não tem dias de tempo bom antes de existir."""
    dias = [date(2024, 3, 10), date(2024, 3, 11), date(2024, 3, 12)]
    clima_calmo = clima_diario([(dia, 0.0, 5.0, 24) for dia in dias])
    localidade = LocalidadeAnalisada(
        clima_por_estacao=(("A001", clima_calmo),),
        interrupcoes_por_dia=pd.Series({dias[2]: 6}),
        primeiro_dia=dias[2],
    )

    tabela = analisar_sensibilidade(
        [localidade],
        LIMIARES_EM_USO,
        limiares_de_chuva=(50.0,),
        limiares_de_rajada=(60.0,),
        primeiro_dia=dias[0],
        ultimo_dia=dias[2],
    )

    assert tabela.loc[0, "dias_de_tempo_bom"] == 1
    assert tabela.loc[0, "interrupcoes_por_dia_em_tempo_bom"] == pytest.approx(6.0)


def test_conjunto_extinto_nao_conta_os_dias_depois_de_deixar_de_existir() -> None:
    dias = [date(2021, 12, 30), date(2021, 12, 31), date(2022, 1, 1)]
    localidade = LocalidadeAnalisada(
        clima_por_estacao=(("A001", clima_diario([(dia, 0.0, 5.0, 24) for dia in dias])),),
        interrupcoes_por_dia=pd.Series({dias[0]: 4, dias[1]: 2}),
        ultimo_dia=dias[1],
    )

    tabela = analisar_sensibilidade(
        [localidade],
        LIMIARES_EM_USO,
        limiares_de_chuva=(50.0,),
        limiares_de_rajada=(60.0,),
        primeiro_dia=dias[0],
        ultimo_dia=dias[2],
    )

    assert tabela.loc[0, "dias_de_tempo_bom"] == 2
    assert tabela.loc[0, "interrupcoes_por_dia_em_tempo_bom"] == pytest.approx(3.0)
