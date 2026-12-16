"""Execução do pipeline: dos arquivos brutos aos arquivos JSON que o site lê.

Este módulo só organiza a ordem das etapas e o formato dos arquivos de saída.
A leitura fica em ``caiualuz.leitura``, as regras de limpeza em
``caiualuz.limpeza`` e os cálculos em ``caiualuz.metricas``.
"""

import logging
import shutil
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from caiualuz.configuracao import Configuracao
from caiualuz.dados_de_entrada import (
    DadosDeEntrada,
    ler_dados_de_entrada,
)
from caiualuz.esquemas import ESQUEMA_DO_RANKING, validar
from caiualuz.exportacao import converter_tabela_em_registros, gravar_json
from caiualuz.leitura import (
    TabelasDasDistribuidoras,
)
from caiualuz.metricas.compensacoes import somar_compensacoes_por_ano
from caiualuz.metricas.interrupcoes import (
    contar_interrupcoes_por_causa,
    distribuir_por_faixa_de_duracao,
    listar_meses_sem_interrupcoes,
    resumir_interrupcoes_por_ano,
)
from caiualuz.metricas.mapa import calcular_indicadores_do_mapa
from caiualuz.metricas.ranking import (
    contar_conjuntos_acima_do_limite_por_ano,
    montar_ranking,
    ultimo_ano_completo,
)
from caiualuz.montagem_do_clima import (
    contar_dias_usados_de_cada_estacao,
    montar_clima_da_pagina,
    montar_clima_do_estado,
    selecionar_interrupcoes_dos_conjuntos,
)
from caiualuz.municipios_atendidos import MunicipioAtendido
from caiualuz.referencia import localizar_pasta_do_ibge

registro = logging.getLogger(__name__)

# O site desenha o mapa a partir deste arquivo, repassado sem alteração.
ARQUIVO_DA_MALHA_PARA_O_SITE = "malha_dos_municipios.topojson"
ULTIMO_DIA_DE_UM_ANO = (12, 31)
QUANTIDADE_DE_MUNICIPIOS_ENTRE_AVISOS_DE_ANDAMENTO = 50

COLUNAS_DO_RANKING = [
    "posicao",
    "codigo_do_conjunto",
    "nome_do_conjunto",
    "dec",
    "limite_de_dec",
    "razao_de_dec",
    "fec",
    "limite_de_fec",
    "razao_de_fec",
    "consumidores",
]
COLUNAS_DA_SERIE_ANUAL = [
    "ano",
    "dec",
    "limite_de_dec",
    "razao_de_dec",
    "fec",
    "limite_de_fec",
    "razao_de_fec",
    "meses_com_dado",
    "ano_completo",
    "consumidores",
]


def processar(
    configuracao: Configuracao, pasta_bruta: Path, pasta_processada: Path, data_da_execucao: date
) -> list[Path]:
    """Lê os arquivos brutos, calcula as métricas e grava os JSON do site.

    Args:
        configuracao: escolhas do projeto (distribuidora, estado, limiares).
        pasta_bruta: pasta com os downloads (``data/raw``).
        pasta_processada: pasta de saída (``data/processed``).
        data_da_execucao: data registrada nos metadados como "gerado em".

    Returns:
        Os caminhos dos arquivos gravados.
    """
    dados = ler_dados_de_entrada(configuracao, pasta_bruta)
    arquivos_gravados = [
        gravar_json(_montar_ranking(dados.tabelas), pasta_processada / "ranking_de_conjuntos.json"),
        gravar_json(
            _montar_dados_das_distribuidoras(
                configuracao, dados.tabelas, dados.interrupcoes.tabela, dados.clima.ultimo_dia
            ),
            pasta_processada / "distribuidoras.json",
        ),
        gravar_json(montar_clima_do_estado(dados), pasta_processada / "clima_do_estado.json"),
    ]
    paginas = []
    for posicao, municipio in enumerate(dados.municipios, start=1):
        pagina = _montar_pagina_do_municipio(dados, municipio)
        destino = pasta_processada / "municipios" / f"{municipio.endereco_da_pagina}.json"
        arquivos_gravados.append(gravar_json(pagina, destino))
        paginas.append(pagina)
        if posicao % QUANTIDADE_DE_MUNICIPIOS_ENTRE_AVISOS_DE_ANDAMENTO == 0:
            registro.info("%d de %d municípios processados.", posicao, len(dados.municipios))

    arquivos_gravados.append(
        gravar_json(_montar_mapa(dados, paginas), pasta_processada / "mapa.json")
    )
    arquivos_gravados.append(
        gravar_json(_montar_metadados(dados, data_da_execucao), pasta_processada / "metadados.json")
    )
    arquivos_gravados.append(
        shutil.copyfile(
            localizar_pasta_do_ibge(pasta_bruta) / ARQUIVO_DA_MALHA_PARA_O_SITE,
            pasta_processada / ARQUIVO_DA_MALHA_PARA_O_SITE,
        )
    )
    return arquivos_gravados


def _montar_ranking(tabelas: TabelasDasDistribuidoras) -> dict[str, Any]:
    ano_de_referencia = ultimo_ano_completo(tabelas.indicadores_anuais)
    ranking = validar(
        montar_ranking(tabelas.indicadores_anuais, ano_de_referencia), ESQUEMA_DO_RANKING
    )
    conjuntos = converter_tabela_em_registros(ranking[COLUNAS_DO_RANKING])
    for conjunto in conjuntos:
        codigo_do_conjunto = conjunto["codigo_do_conjunto"]
        conjunto["municipios_atendidos"] = tabelas.municipios_por_conjunto.get(
            codigo_do_conjunto, []
        )
        conjunto["sigla_da_distribuidora"] = tabelas.sigla_da_distribuidora_por_conjunto[
            codigo_do_conjunto
        ]
    return {"ano_de_referencia": ano_de_referencia, "conjuntos": conjuntos}


def _montar_dados_das_distribuidoras(
    configuracao: Configuracao,
    tabelas: TabelasDasDistribuidoras,
    interrupcoes: pd.DataFrame,
    ultimo_dia: date,
) -> dict[str, Any]:
    """Números somados de todos os conjuntos do estado e a lista das distribuidoras.

    As interrupções são contadas uma vez por conjunto: somar as páginas dos
    municípios contaria várias vezes o conjunto que atende mais de um. Um
    conjunto de divisa entra inteiro, inclusive a parte em outro estado, como
    no DEC e no FEC publicados pela ANEEL.
    """
    siglas_dos_conjuntos = list(tabelas.sigla_da_distribuidora_por_conjunto.values())
    return {
        "distribuidoras": [
            {
                "sigla": distribuidora.sigla,
                "nome": distribuidora.nome,
                "quantidade_de_conjuntos": siglas_dos_conjuntos.count(distribuidora.sigla),
            }
            for distribuidora in configuracao.distribuidoras
        ],
        "conjuntos_acima_do_limite_por_ano": converter_tabela_em_registros(
            contar_conjuntos_acima_do_limite_por_ano(tabelas.indicadores_anuais)
        ),
        "compensacoes_por_ano": converter_tabela_em_registros(
            somar_compensacoes_por_ano(tabelas.compensacoes)
        ),
        "autos_de_infracao": converter_tabela_em_registros(tabelas.autos_de_infracao),
        "interrupcoes_por_ano": converter_tabela_em_registros(
            resumir_interrupcoes_por_ano(interrupcoes)[
                ["ano", "quantidade", "quantidade_nao_programada"]
            ]
        ),
        "meses_sem_interrupcoes_no_arquivo": listar_meses_sem_interrupcoes(
            interrupcoes, tabelas.sigla_da_distribuidora_por_conjunto, ultimo_dia
        ),
    }


def _montar_pagina_do_municipio(
    dados: DadosDeEntrada, municipio: MunicipioAtendido
) -> dict[str, Any]:
    interrupcoes = selecionar_interrupcoes_dos_conjuntos(dados, municipio.codigos_com_antecessores)
    interrupcoes_por_ano = resumir_interrupcoes_por_ano(interrupcoes)
    clima = montar_clima_da_pagina(dados, municipio, interrupcoes)
    indicadores_do_mapa = calcular_indicadores_do_mapa(
        interrupcoes_por_ano,
        _somar_consumidores_por_ano(dados.tabelas, municipio.codigos_com_antecessores),
        pd.DataFrame(clima["resumo_por_ano"]),
    )
    return {
        "municipio": {
            "nome": municipio.nome,
            "sigla_da_unidade_federativa": municipio.sigla_da_unidade_federativa,
            "endereco_da_pagina": municipio.endereco_da_pagina,
            "codigo_ibge": municipio.codigo_ibge,
            "populacao": dados.tabelas.populacao_por_municipio.get(municipio.codigo_ibge),
        },
        # Os dias usados são os da comparação com o clima (até 2025).
        "estacoes_meteorologicas": _montar_estacoes_do_municipio(dados, municipio),
        "conjuntos": _montar_conjuntos_do_municipio(municipio, dados.tabelas),
        "conjuntos_antecessores": _montar_conjuntos_antecessores(municipio, dados.tabelas),
        "interrupcoes": _distribuir_interrupcoes(interrupcoes, interrupcoes_por_ano),
        "clima": clima,
        "indicadores_do_mapa": converter_tabela_em_registros(indicadores_do_mapa),
    }


def _distribuir_interrupcoes(
    interrupcoes: pd.DataFrame, interrupcoes_por_ano: pd.DataFrame
) -> dict[str, Any]:
    """Contagens da página por ano, por faixa de duração e por causa."""
    return {
        "por_ano": converter_tabela_em_registros(interrupcoes_por_ano),
        "por_faixa_de_duracao": converter_tabela_em_registros(
            distribuir_por_faixa_de_duracao(interrupcoes)
        ),
        "por_causa": converter_tabela_em_registros(contar_interrupcoes_por_causa(interrupcoes)),
    }


def _somar_consumidores_por_ano(
    tabelas: TabelasDasDistribuidoras, codigos_dos_conjuntos: tuple[int, ...]
) -> pd.Series:
    """Unidades consumidoras dos conjuntos em cada ano, com o ano como índice."""
    indicadores = tabelas.indicadores_anuais
    dos_conjuntos = indicadores[indicadores["codigo_do_conjunto"].isin(codigos_dos_conjuntos)]
    return dos_conjuntos.groupby("ano")["consumidores"].sum(min_count=1)


def _montar_estacoes_do_municipio(
    dados: DadosDeEntrada, municipio: MunicipioAtendido
) -> list[dict[str, Any]]:
    """Estações do município, com a distância e em quantos dias cada uma foi usada."""
    dias_por_estacao = contar_dias_usados_de_cada_estacao(dados, municipio)
    return [
        {
            "codigo_inmet": estacao.codigo_inmet,
            "nome": estacao.nome,
            "sigla_da_unidade_federativa": estacao.sigla_da_unidade_federativa,
            "distancia_em_quilometros": round(estacao.distancia_em_quilometros),
            "dias_usados": dias_por_estacao.get(estacao.codigo_inmet, 0),
        }
        for estacao in municipio.estacoes
    ]


def _montar_conjuntos_do_municipio(
    municipio: MunicipioAtendido, tabelas: TabelasDasDistribuidoras
) -> list[dict[str, Any]]:
    """Série anual e compensações de cada conjunto principal que tem indicadores."""
    conjuntos = []
    for conjunto in municipio.conjuntos_principais:
        descricao = _descrever_conjunto(conjunto.codigo_do_conjunto, tabelas)
        if descricao is not None:
            parcela = round(conjunto.parcela_das_interrupcoes, 4)
            conjuntos.append({**descricao, "parcela_das_interrupcoes": parcela})
    return conjuntos


def _montar_conjuntos_antecessores(
    municipio: MunicipioAtendido, tabelas: TabelasDasDistribuidoras
) -> list[dict[str, Any]]:
    """Conjuntos extintos que contam o período anterior aos principais, com o último mês."""
    antecessores = []
    for codigo in municipio.conjuntos_antecessores:
        descricao = _descrever_conjunto(codigo, tabelas)
        if descricao is not None:
            fim = tabelas.fim_de_cada_conjunto[codigo]
            antecessores.append({**descricao, "ultimo_dia_com_dados": fim.isoformat()})
    return antecessores


def _descrever_conjunto(codigo: int, tabelas: TabelasDasDistribuidoras) -> dict[str, Any] | None:
    serie_anual = tabelas.indicadores_anuais[
        tabelas.indicadores_anuais["codigo_do_conjunto"] == codigo
    ]
    if serie_anual.empty:
        registro.warning("Conjunto %d sem indicadores publicados.", codigo)
        return None
    compensacoes = tabelas.compensacoes[tabelas.compensacoes["codigo_do_conjunto"] == codigo]
    return {
        "codigo_do_conjunto": codigo,
        "nome_do_conjunto": serie_anual["nome_do_conjunto"].iloc[-1],
        "sigla_da_distribuidora": tabelas.sigla_da_distribuidora_por_conjunto[codigo],
        "municipios_atendidos": tabelas.municipios_por_conjunto.get(codigo, []),
        "indicadores_por_ano": converter_tabela_em_registros(serie_anual[COLUNAS_DA_SERIE_ANUAL]),
        "compensacoes_por_ano": converter_tabela_em_registros(
            somar_compensacoes_por_ano(compensacoes)
        ),
    }


def _formatar_cnpj(cnpj: str) -> str:
    """CNPJ no formato 00.000.000/0000-00, como aparece em documentos.

    O site identifica cada distribuidora pelo CNPJ dos arquivos da ANEEL, para
    que nenhum número seja atribuído a outra empresa do mesmo grupo.
    """
    numeros = cnpj.zfill(14)
    return f"{numeros[:2]}.{numeros[2:5]}.{numeros[5:8]}/{numeros[8:12]}-{numeros[12:]}"


def _montar_mapa(dados: DadosDeEntrada, paginas: list[dict[str, Any]]) -> dict[str, Any]:
    """Resumo de todos os municípios, com os indicadores que colorem o mapa."""
    anos = sorted({linha["ano"] for pagina in paginas for linha in pagina["indicadores_do_mapa"]})
    ultimo_dia = dados.clima.ultimo_dia
    ultimo_ano_esta_incompleto = (ultimo_dia.month, ultimo_dia.day) != ULTIMO_DIA_DE_UM_ANO
    return {
        "anos": anos,
        # No ano em curso as contagens ainda vão crescer; o site avisa.
        "anos_incompletos": [ultimo_dia.year] if ultimo_ano_esta_incompleto else [],
        "ultimo_dia_com_interrupcoes": ultimo_dia.isoformat(),
        "conjuntos": _montar_conjuntos_do_mapa(dados.tabelas),
        "municipios_sem_dados": _listar_municipios_sem_dados(dados),
        "interrupcoes_fora_das_paginas_por_ano": _contar_interrupcoes_fora_das_paginas(dados),
        "municipios": [
            {
                "codigo_ibge": pagina["municipio"]["codigo_ibge"],
                "nome": pagina["municipio"]["nome"],
                "endereco_da_pagina": pagina["municipio"]["endereco_da_pagina"],
                "populacao": pagina["municipio"]["populacao"],
                "conjuntos": [conjunto["nome_do_conjunto"] for conjunto in pagina["conjuntos"]],
                "distribuidoras": sorted(
                    {conjunto["sigla_da_distribuidora"] for conjunto in pagina["conjuntos"]}
                ),
                "indicadores_por_ano": pagina["indicadores_do_mapa"],
            }
            for pagina in paginas
        ],
    }


def _contar_interrupcoes_fora_das_paginas(dados: DadosDeEntrada) -> list[dict[str, Any]]:
    """Interrupções do estado que não estão na página de nenhum município, por ano.

    Elas entram nos totais do estado. Ficam fora das páginas as dos conjuntos
    que não são principais de nenhum município (nenhum município tem 80% das
    suas interrupções neles) nem antecessores de um conjunto principal.
    """
    nas_paginas = {
        codigo for municipio in dados.municipios for codigo in municipio.codigos_com_antecessores
    }
    contadas = dados.interrupcoes.tabela[dados.interrupcoes.tabela["entra_na_contagem"]]
    por_ano = contadas.groupby(contadas["inicio"].dt.year)
    linhas = []
    for ano, tabela in por_ano:
        fora = int((~tabela["codigo_do_conjunto"].isin(nas_paginas)).sum())
        linhas.append(
            {
                "ano": int(ano),
                "interrupcoes": len(tabela),
                "fora_das_paginas": fora,
                "percentual_fora_das_paginas": round(100 * fora / len(tabela), 1),
            }
        )
    return linhas


def _listar_municipios_sem_dados(dados: DadosDeEntrada) -> list[dict[str, str]]:
    """Municípios do estado sem interrupções registradas pela distribuidora analisada.

    São os atendidos por outra distribuidora. O mapa precisa do nome deles
    para dizer por que estão sem cor.
    """
    codigos_com_pagina = {municipio.codigo_ibge for municipio in dados.municipios}
    codigo_do_estado = dados.configuracao.abrangencia.codigo_ibge_da_unidade_federativa
    return [
        {"codigo_ibge": codigo_ibge, "nome": nome}
        for codigo_ibge, nome in sorted(dados.tabelas.nome_por_municipio.items())
        if codigo_ibge.startswith(codigo_do_estado) and codigo_ibge not in codigos_com_pagina
    ]


def _montar_conjuntos_do_mapa(tabelas: TabelasDasDistribuidoras) -> list[dict[str, Any]]:
    """Série anual de DEC e FEC de cada conjunto, para a camada de conjuntos do mapa."""
    return [
        {
            "codigo_do_conjunto": int(codigo_do_conjunto),
            "nome_do_conjunto": serie_anual["nome_do_conjunto"].iloc[-1],
            "sigla_da_distribuidora": tabelas.sigla_da_distribuidora_por_conjunto[
                int(codigo_do_conjunto)
            ],
            "municipios_atendidos": tabelas.municipios_por_conjunto.get(
                int(codigo_do_conjunto), []
            ),
            "indicadores_por_ano": converter_tabela_em_registros(
                serie_anual[COLUNAS_DA_SERIE_ANUAL]
            ),
        }
        for codigo_do_conjunto, serie_anual in tabelas.indicadores_anuais.groupby(
            "codigo_do_conjunto"
        )
    ]


def _montar_metadados(dados: DadosDeEntrada, data_da_execucao: date) -> dict[str, Any]:
    """Registra quando os arquivos foram gerados, com quais escolhas e de quando é cada fonte.

    O site mostra essas datas junto de cada gráfico.
    """
    configuracao = dados.configuracao
    return {
        "gerado_em": data_da_execucao.isoformat(),
        "primeiro_ano": configuracao.primeiro_ano,
        "sigla_da_unidade_federativa": configuracao.abrangencia.sigla_da_unidade_federativa,
        "distribuidoras": [
            {
                "sigla": distribuidora.sigla,
                "nome": distribuidora.nome,
                "cnpj": _formatar_cnpj(distribuidora.cnpj),
            }
            for distribuidora in configuracao.distribuidoras
        ],
        "quantidade_de_municipios": len(dados.municipios),
        **_montar_escolhas_do_metodo(configuracao),
        "fontes": _montar_datas_das_fontes(dados),
    }


def _montar_escolhas_do_metodo(configuracao: Configuracao) -> dict[str, Any]:
    """Limiares de clima e regras de escolha de conjuntos e estações, que a metodologia cita."""
    limiares = configuracao.limiares_de_clima
    return {
        "limiares_de_clima": {
            "rajada_em_quilometros_por_hora": limiares.rajada_em_quilometros_por_hora,
            "chuva_em_milimetros_por_dia": limiares.chuva_em_milimetros_por_dia,
            "minimo_de_horas_medidas_por_dia": limiares.minimo_de_horas_medidas_por_dia,
            "cobertura_minima_por_ano": limiares.cobertura_minima_por_ano,
        },
        "escolha_de_conjuntos": {
            "parcela_minima_das_interrupcoes": (
                configuracao.escolha_de_conjuntos.parcela_minima_das_interrupcoes
            ),
        },
        "escolha_de_estacoes": {
            "unidades_federativas": list(configuracao.escolha_de_estacoes.unidades_federativas),
            "quantidade_maxima_por_municipio": (
                configuracao.escolha_de_estacoes.quantidade_maxima_por_municipio
            ),
            "distancia_maxima_em_quilometros": (
                configuracao.escolha_de_estacoes.distancia_maxima_em_quilometros
            ),
        },
    }


def _montar_datas_das_fontes(dados: DadosDeEntrada) -> dict[str, dict[str, str]]:
    """Data de atualização de cada fonte, mostrada junto de cada gráfico."""
    tabelas = dados.tabelas
    ultimo_dia_de_clima = max(
        clima.clima_diario["data"].max()
        for clima in dados.clima_por_estacao.values()
        if not clima.clima_diario.empty
    )
    return {
        "indicadores": {"atualizado_em": tabelas.data_dos_indicadores.isoformat()},
        "municipios_dos_conjuntos": {"atualizado_em": tabelas.data_da_ligacao_com_municipios},
        "autos_de_infracao": {"atualizado_em": tabelas.data_dos_autos_de_infracao},
        "interrupcoes": {"atualizado_em": dados.interrupcoes.data_de_geracao},
        "clima": {"atualizado_em": ultimo_dia_de_clima.isoformat()},
    }
