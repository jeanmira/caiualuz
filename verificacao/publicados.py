"""Valores publicados pelo site, extraídos de ``data/processed`` no formato da verificação.

Este módulo só lê JSON: roda na integração contínua, onde não há dados brutos.
O formato é o mesmo dos arquivos de ``docs/verificacao/resultados``, para que a
comparação seja feita chave a chave. Listas guardam os campos sempre na mesma
ordem, indicada nas constantes abaixo.
"""

import json
from pathlib import Path
from typing import Any

from verificacao.caminhos import PASTA_PROCESSADA

CODIGO_IBGE_DE_TOLEDO = "4127700"
CAMPOS_DA_SENSIBILIDADE = (
    "dias_de_clima_severo",
    "dias_de_tempo_bom",
    "dias_sem_dado",
    "interrupcoes_em_clima_severo",
    "interrupcoes_em_tempo_bom",
    "interrupcoes_por_dia_em_clima_severo",
    "interrupcoes_por_dia_em_tempo_bom",
    "razao_entre_clima_severo_e_tempo_bom",
    "percentual_em_tempo_bom",
    "razao_ajustada",
)
CAMPOS_DA_SENSIBILIDADE_DA_COBERTURA = (
    "pares_de_municipio_e_ano",
    "pares_de_conjunto_e_ano",
    "razao_entre_clima_severo_e_tempo_bom",
    "razao_ajustada",
    "percentual_em_tempo_bom",
)
CAMPOS_DA_COBERTURA_POR_ANO = (
    "dias_considerados",
    "dias_com_medicao",
    "cobertura",
    "entra_na_comparacao",
)
CAMPOS_DO_RESUMO = (
    "dias",
    "interrupcoes",
    "unidades_consumidoras_atingidas",
    "mediana_de_restabelecimento_em_minutos",
    "interrupcoes_por_dia",
    "unidades_consumidoras_atingidas_por_dia",
)
CAMPOS_DOS_DIAS_COM_MAIS_INTERRUPCOES = (
    "data",
    "tipo_de_dia",
    "interrupcoes",
    "chuva_em_milimetros",
    "rajada_maxima_em_quilometros_por_hora",
    "codigo_da_estacao",
)
CAMPOS_DAS_ESTACOES = (
    "codigo_inmet",
    "sigla_da_unidade_federativa",
    "distancia_em_quilometros",
    "dias_usados",
)
CAMPOS_DOS_INDICADORES = (
    "dec",
    "fec",
    "limite_de_dec",
    "limite_de_fec",
    "meses_com_dado",
    "consumidores",
)


def ler_json(caminho: Path) -> Any:
    """Lê um arquivo JSON em UTF-8."""
    return json.loads(caminho.read_text(encoding="utf-8"))


def chave_da_combinacao(chuva: float, rajada: float) -> str:
    """Chave estável de uma combinação de limiares, como ``chuva_50_rajada_60``."""
    return f"chuva_{chuva:g}_rajada_{rajada:g}"


def chave_do_metodo(unidade: str, comparacao: str) -> str:
    """Chave de um método de cálculo da razão do estado, como ``registro/agregada``."""
    return f"{unidade}/{comparacao}"


def extrair_sensibilidade(linhas: list[dict[str, Any]]) -> dict[str, list[Any]]:
    """Linhas da análise de sensibilidade indexadas pela combinação de limiares."""
    return {
        chave_da_combinacao(
            linha["chuva_em_milimetros_por_dia"], linha["rajada_em_quilometros_por_hora"]
        ): [linha.get(campo) for campo in CAMPOS_DA_SENSIBILIDADE]
        for linha in linhas
    }


def _extrair_distribuidoras(distribuidoras: dict[str, Any], mapa: dict[str, Any]) -> dict:
    campos_do_limite = (
        "conjuntos_com_limite",
        "acima_do_limite_de_dec",
        "acima_do_limite_de_fec",
        "ano_completo",
    )
    return {
        "interrupcoes_por_ano": {
            str(linha["ano"]): [linha["quantidade"], linha["quantidade_nao_programada"]]
            for linha in distribuidoras["interrupcoes_por_ano"]
        },
        "meses_sem_interrupcoes_no_arquivo": distribuidoras["meses_sem_interrupcoes_no_arquivo"],
        "conjuntos_acima_do_limite_por_ano": {
            str(linha["ano"]): [linha[campo] for campo in campos_do_limite]
            for linha in distribuidoras["conjuntos_acima_do_limite_por_ano"]
        },
        "interrupcoes_fora_das_paginas_por_ano": {
            str(linha["ano"]): [
                linha["interrupcoes"],
                linha["fora_das_paginas"],
                linha["percentual_fora_das_paginas"],
            ]
            for linha in mapa["interrupcoes_fora_das_paginas_por_ano"]
        },
    }


def _extrair_ranking(ranking: dict[str, Any]) -> dict[str, Any]:
    campos = ("codigo_do_conjunto", "posicao", "dec", "limite_de_dec", "razao_de_dec")
    return {
        "ano_de_referencia": ranking["ano_de_referencia"],
        "conjuntos": [[conjunto[campo] for campo in campos] for conjunto in ranking["conjuntos"]],
    }


def _extrair_indicadores(mapa: dict[str, Any]) -> dict[str, Any]:
    return {
        str(conjunto["codigo_do_conjunto"]): {
            str(linha["ano"]): [linha[campo] for campo in CAMPOS_DOS_INDICADORES]
            for linha in conjunto["indicadores_por_ano"]
        }
        for conjunto in mapa["conjuntos"]
    }


def _extrair_um_municipio(pagina: dict[str, Any], resumo_no_mapa: dict[str, Any]) -> dict:
    do_mapa = {linha["ano"]: linha for linha in resumo_no_mapa["indicadores_por_ano"]}
    return {
        "conjuntos": [conjunto["codigo_do_conjunto"] for conjunto in pagina["conjuntos"]],
        "conjuntos_antecessores": sorted(
            conjunto["codigo_do_conjunto"] for conjunto in pagina.get("conjuntos_antecessores", [])
        ),
        "estacoes": [estacao["codigo_inmet"] for estacao in pagina["estacoes_meteorologicas"]],
        "por_ano": {
            str(linha["ano"]): [
                linha["quantidade"],
                linha["quantidade_nao_programada"],
                linha["mediana_de_restabelecimento_em_minutos"],
                do_mapa[linha["ano"]]["interrupcoes_por_mil_unidades_consumidoras"],
                do_mapa[linha["ano"]]["percentual_em_tempo_bom"],
            ]
            for linha in pagina["interrupcoes"]["por_ano"]
        },
    }


def _por_tipo(linhas: list[dict[str, Any]]) -> dict[str, list[Any]]:
    return {linha["tipo_de_dia"]: [linha[campo] for campo in CAMPOS_DO_RESUMO] for linha in linhas}


def _extrair_clima_de_uma_pagina(pagina: dict[str, Any]) -> dict[str, Any]:
    clima = pagina["clima"]
    por_ano: dict[str, list[dict[str, Any]]] = {}
    for linha in clima["resumo_por_ano"]:
        por_ano.setdefault(str(linha["ano"]), []).append(linha)
    return {
        "periodo": [clima["periodo"]["inicio"], clima["periodo"]["fim"]],
        # Ausente do arquivo, a lista fica vazia e cada ano vira uma divergência.
        "cobertura_por_ano": {
            str(linha["ano"]): [linha[campo] for campo in CAMPOS_DA_COBERTURA_POR_ANO]
            for linha in clima.get("cobertura_por_ano", [])
        },
        "resumo": _por_tipo(clima["resumo"]),
        "resumo_por_ano": {ano: _por_tipo(linhas) for ano, linhas in por_ano.items()},
        "sensibilidade": extrair_sensibilidade(clima["sensibilidade"]),
        "dias_sem_dado_so_com_a_estacao_mais_proxima": clima[
            "dias_sem_dado_so_com_a_estacao_mais_proxima"
        ],
        "dias_com_mais_interrupcoes": [
            [dia[campo] for campo in CAMPOS_DOS_DIAS_COM_MAIS_INTERRUPCOES]
            for dia in clima["dias_com_mais_interrupcoes"]
        ],
        "estacoes": [
            [estacao[campo] for campo in CAMPOS_DAS_ESTACOES]
            for estacao in pagina["estacoes_meteorologicas"]
        ],
    }


def _extrair_clima_do_estado(clima: dict[str, Any]) -> dict[str, Any]:
    return {
        "periodo": [clima["periodo"]["inicio"], clima["periodo"]["fim"]],
        "quantidade_de_conjuntos": clima["quantidade_de_conjuntos"],
        "dias_sem_dado_so_com_a_estacao_mais_proxima": clima[
            "dias_sem_dado_so_com_a_estacao_mais_proxima"
        ],
        "maior_distancia_da_estacao_mais_proxima_em_quilometros": clima.get(
            "maior_distancia_da_estacao_mais_proxima_em_quilometros"
        ),
        "sensibilidade": extrair_sensibilidade(clima["sensibilidade"]),
        # Ausente do arquivo, a lista fica vazia e cada método vira uma divergência.
        "razao_por_metodo": {
            chave_do_metodo(linha["unidade"], linha["comparacao"]): linha["razao"]
            for linha in clima.get("razao_por_metodo", [])
        },
        "sensibilidade_da_cobertura": {
            f"{linha['cobertura_minima']:g}": [
                linha[campo] for campo in CAMPOS_DA_SENSIBILIDADE_DA_COBERTURA
            ]
            for linha in clima.get("sensibilidade_da_cobertura", [])
        },
        "estacoes": {
            estacao["codigo_inmet"]: [
                estacao.get("sigla_da_unidade_federativa"),
                estacao["dias_com_medicao"],
            ]
            for estacao in clima["estacoes"]
        },
    }


def extrair_valores_publicados(pasta: Path = PASTA_PROCESSADA) -> tuple[dict, dict]:
    """Valores principais e clima de cada página, lidos dos arquivos que o site publica."""
    mapa = ler_json(pasta / "mapa.json")
    municipios, clima_das_paginas = {}, {}
    for resumo in mapa["municipios"]:
        pagina = ler_json(pasta / "municipios" / f"{resumo['endereco_da_pagina']}.json")
        municipios[resumo["codigo_ibge"]] = _extrair_um_municipio(pagina, resumo)
        clima_das_paginas[resumo["codigo_ibge"]] = _extrair_clima_de_uma_pagina(pagina)
    principais = {
        **_extrair_distribuidoras(ler_json(pasta / "distribuidoras.json"), mapa),
        "ranking": _extrair_ranking(ler_json(pasta / "ranking_de_conjuntos.json")),
        "indicadores_por_conjunto": _extrair_indicadores(mapa),
        "municipios": municipios,
        "ultimo_dia_com_interrupcoes": mapa["ultimo_dia_com_interrupcoes"],
        "clima_do_estado": _extrair_clima_do_estado(ler_json(pasta / "clima_do_estado.json")),
    }
    return principais, {"clima_das_paginas": clima_das_paginas}
