"""Regras que os dados processados (data/processed) precisam cumprir.

Estes testes leem os arquivos versionados que o site usa. Se uma mudança no
pipeline quebrar uma chave única, um total ou a ligação entre município e
conjunto, eles acusam antes de o site ser construído.
"""

import json
from calendar import monthrange
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

PASTA_PROCESSADA = Path(__file__).resolve().parent.parent / "data" / "processed"
QUANTIDADE_DE_MUNICIPIOS_DO_PARANA = 399
CODIGO_IBGE_DO_PARANA = "41"

pytestmark = pytest.mark.skipif(
    not (PASTA_PROCESSADA / "mapa.json").exists(), reason="dados processados ausentes"
)


def ler(nome: str) -> dict:
    return json.loads((PASTA_PROCESSADA / nome).read_text(encoding="utf-8"))


def repetidos(valores: list) -> list:
    return [valor for valor, vezes in Counter(valores).items() if vezes > 1]


def test_cada_municipio_aparece_uma_vez_no_mapa_e_todos_sao_do_parana() -> None:
    codigos = [municipio["codigo_ibge"] for municipio in ler("mapa.json")["municipios"]]

    assert repetidos(codigos) == []
    assert len(codigos) == QUANTIDADE_DE_MUNICIPIOS_DO_PARANA
    assert all(codigo.startswith(CODIGO_IBGE_DO_PARANA) and len(codigo) == 7 for codigo in codigos)


def test_cada_municipio_tem_uma_pagina_com_o_mesmo_codigo_do_mapa() -> None:
    paginas = [
        json.loads(arquivo.read_text(encoding="utf-8"))["municipio"]
        for arquivo in (PASTA_PROCESSADA / "municipios").glob("*.json")
    ]
    codigos_das_paginas = sorted(pagina["codigo_ibge"] for pagina in paginas)
    codigos_do_mapa = sorted(m["codigo_ibge"] for m in ler("mapa.json")["municipios"])

    assert codigos_das_paginas == codigos_do_mapa
    assert repetidos([pagina["endereco_da_pagina"] for pagina in paginas]) == []


def test_cada_conjunto_aparece_uma_vez_no_ranking_e_no_mapa() -> None:
    no_ranking = [
        conjunto["codigo_do_conjunto"] for conjunto in ler("ranking_de_conjuntos.json")["conjuntos"]
    ]
    no_mapa = [conjunto["codigo_do_conjunto"] for conjunto in ler("mapa.json")["conjuntos"]]

    assert repetidos(no_ranking) == []
    assert repetidos(no_mapa) == []
    assert set(no_ranking) <= set(no_mapa)


def test_cada_ano_aparece_uma_vez_nas_series_anuais() -> None:
    for municipio in ler("mapa.json")["municipios"]:
        assert repetidos([linha["ano"] for linha in municipio["indicadores_por_ano"]]) == []
    for conjunto in ler("mapa.json")["conjuntos"]:
        assert repetidos([linha["ano"] for linha in conjunto["indicadores_por_ano"]]) == []
    distribuidoras = ler("distribuidoras.json")
    assert repetidos([linha["ano"] for linha in distribuidoras["interrupcoes_por_ano"]]) == []
    assert (
        repetidos([linha["ano"] for linha in distribuidoras["conjuntos_acima_do_limite_por_ano"]])
        == []
    )


def test_autos_de_infracao_nao_se_repetem() -> None:
    autos = ler("distribuidoras.json")["autos_de_infracao"]

    assert (
        repetidos([(auto["sigla_da_distribuidora"], auto["numero_do_auto"]) for auto in autos])
        == []
    )


def test_conjuntos_de_cada_municipio_nao_se_repetem_e_existem_no_mapa() -> None:
    conjuntos_do_mapa = {
        conjunto["codigo_do_conjunto"] for conjunto in ler("mapa.json")["conjuntos"]
    }
    for arquivo in (PASTA_PROCESSADA / "municipios").glob("*.json"):
        conjuntos = [
            c["codigo_do_conjunto"]
            for c in json.loads(arquivo.read_text(encoding="utf-8"))["conjuntos"]
        ]
        assert conjuntos, arquivo.name
        assert repetidos(conjuntos) == [], arquivo.name
        assert set(conjuntos) <= conjuntos_do_mapa, arquivo.name


def test_dias_considerados_somam_o_periodo_sem_os_meses_que_faltam_no_arquivo() -> None:
    """Os dias considerados na cobertura são todos os do período que têm arquivo."""
    lacunas = ler("distribuidoras.json")["meses_sem_interrupcoes_no_arquivo"]
    fim = date.fromisoformat(ler("mapa.json")["ultimo_dia_com_interrupcoes"])
    for arquivo in sorted((PASTA_PROCESSADA / "municipios").glob("*.json")):
        pagina = json.loads(arquivo.read_text(encoding="utf-8"))
        inicio = date.fromisoformat(pagina["clima"]["periodo"]["inicio"])
        siglas = {
            conjunto["sigla_da_distribuidora"]
            for conjunto in pagina["conjuntos"] + pagina["conjuntos_antecessores"]
        }
        meses_ausentes = {
            (lacuna["ano"], lacuna["mes"])
            for lacuna in lacunas
            if lacuna["sigla_da_distribuidora"] in siglas
            and inicio <= date(lacuna["ano"], lacuna["mes"], 1) <= fim
        }
        dias_ausentes = sum(monthrange(ano, mes)[1] for ano, mes in meses_ausentes)

        considerados = sum(
            linha["dias_considerados"] for linha in pagina["clima"]["cobertura_por_ano"]
        )
        assert considerados == (fim - inicio).days + 1 - dias_ausentes, arquivo.name


def test_ano_parcial_esta_marcado_no_mapa() -> None:
    mapa = ler("mapa.json")
    ultimo_dia = mapa["ultimo_dia_com_interrupcoes"]

    if not ultimo_dia.endswith("12-31"):
        assert int(ultimo_dia[:4]) in mapa["anos_incompletos"]


def test_dias_usados_de_cada_estacao_somam_os_dias_com_dado_da_mesma_secao() -> None:
    """A seção do clima da página cobre de 2020 a 2025; os dias de cada estação também."""
    for pagina in sorted((PASTA_PROCESSADA / "municipios").glob("*.json")):
        municipio = json.loads(pagina.read_text(encoding="utf-8"))
        resumo = {linha["tipo_de_dia"]: linha["dias"] for linha in municipio["clima"]["resumo"]}
        dias_usados = sum(
            estacao["dias_usados"] for estacao in municipio["estacoes_meteorologicas"]
        )

        assert dias_usados == resumo.get("clima_severo", 0) + resumo.get("tempo_bom", 0), (
            pagina.name
        )


def test_dias_com_medicao_das_estacoes_do_estado_ficam_no_periodo_da_analise() -> None:
    clima = ler("clima_do_estado.json")
    dias_do_periodo = (
        date.fromisoformat(clima["periodo"]["fim"]) - date.fromisoformat(clima["periodo"]["inicio"])
    ).days + 1

    acima = [
        e["codigo_inmet"] for e in clima["estacoes"] if e["dias_com_medicao"] > dias_do_periodo
    ]

    assert acima == []


def test_nenhum_par_de_municipio_e_ano_abaixo_da_cobertura_minima_aparece_com_numero() -> None:
    """Ano pouco medido não pode ter percentual, linha no resumo nem dias na comparação."""
    minimo = ler("metadados.json")["limiares_de_clima"]["cobertura_minima_por_ano"]
    no_mapa = {
        (municipio["codigo_ibge"], linha["ano"]): linha["percentual_em_tempo_bom"]
        for municipio in ler("mapa.json")["municipios"]
        for linha in municipio["indicadores_por_ano"]
    }
    abaixo = 0
    for arquivo in sorted((PASTA_PROCESSADA / "municipios").glob("*.json")):
        pagina = json.loads(arquivo.read_text(encoding="utf-8"))
        clima, codigo = pagina["clima"], pagina["municipio"]["codigo_ibge"]
        anos_no_resumo = {linha["ano"] for linha in clima["resumo_por_ano"]}
        aceitos_ate_2025 = 0
        for linha in clima["cobertura_por_ano"]:
            par = f"{arquivo.stem} {linha['ano']}"
            assert linha["entra_na_comparacao"] == (linha["cobertura"] >= minimo), par
            assert (linha["ano"] in anos_no_resumo) == linha["entra_na_comparacao"], par
            if linha["entra_na_comparacao"]:
                aceitos_ate_2025 += linha["dias_considerados"] if linha["ano"] <= 2025 else 0
            else:
                abaixo += 1
                assert no_mapa[codigo, linha["ano"]] is None, par
        assert sum(linha["dias"] for linha in clima["resumo"]) == aceitos_ate_2025, arquivo.stem
        for linha in clima["sensibilidade"]:
            dias = linha["dias_de_clima_severo"] + linha["dias_de_tempo_bom"]
            assert dias + linha["dias_sem_dado"] == aceitos_ate_2025, arquivo.stem
    assert abaixo > 0


def test_a_conclusao_do_estado_se_mantem_com_todos_os_cortes_de_cobertura() -> None:
    linhas = ler("clima_do_estado.json")["sensibilidade_da_cobertura"]

    assert [linha["cobertura_minima"] for linha in linhas] == [0.0, 0.5, 0.7, 0.8]
    for linha in linhas:
        assert linha["razao_ajustada"] > 1, linha["cobertura_minima"]
        assert linha["percentual_em_tempo_bom"] > 50, linha["cobertura_minima"]
    pares = [linha["pares_de_municipio_e_ano"] for linha in linhas]
    assert pares == sorted(pares, reverse=True)
