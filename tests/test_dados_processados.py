"""Regras que os dados processados (data/processed) precisam cumprir.

Estes testes leem os arquivos versionados que o site usa. Se uma mudança no
pipeline quebrar uma chave única, um total ou a ligação entre município e
conjunto, eles acusam antes de o site ser construído.
"""

import json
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


def test_dias_classificados_somam_o_periodo_inteiro_em_cada_municipio() -> None:
    """Clima severo, tempo bom e sem dado dividem todos os dias, sem sobra nem repetição."""
    for arquivo in list((PASTA_PROCESSADA / "municipios").glob("*.json"))[:40]:
        clima = json.loads(arquivo.read_text(encoding="utf-8"))["clima"]
        inicio = date.fromisoformat(clima["periodo"]["inicio"])
        fim = date.fromisoformat(clima["periodo"]["fim"])
        assert sum(linha["dias"] for linha in clima["resumo"]) == (fim - inicio).days + 1, (
            arquivo.name
        )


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
