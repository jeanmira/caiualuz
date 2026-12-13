"""Execução do pipeline: dos arquivos brutos aos arquivos JSON que o site lê.

Este módulo só organiza a ordem das etapas. As regras de limpeza ficam em
``cadealuz.limpeza`` e os cálculos em ``cadealuz.metricas``.
"""

import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from cadealuz.configuracao import Configuracao, Municipio
from cadealuz.exportacao import converter_tabela_em_registros, gravar_json
from cadealuz.juncao.classificacao_do_dia import classificar_dias
from cadealuz.limpeza.arquivos_da_aneel import ler_csv_da_aneel, ler_data_de_geracao_do_parquet
from cadealuz.limpeza.clima import ler_medicoes_horarias_do_inmet, resumir_clima_por_dia
from cadealuz.limpeza.indicadores import ler_indicadores_da_distribuidora
from cadealuz.limpeza.interrupcoes import ler_interrupcoes_dos_conjuntos
from cadealuz.limpeza.limites import padronizar_limites
from cadealuz.limpeza.municipios import (
    ler_populacao_dos_municipios,
    padronizar_ligacao_entre_conjuntos_e_municipios,
)
from cadealuz.limpeza.penalidades import padronizar_autos_de_infracao
from cadealuz.metricas.clima import listar_dias_com_mais_interrupcoes, resumir_por_tipo_de_dia
from cadealuz.metricas.compensacoes import somar_compensacoes_por_ano
from cadealuz.metricas.indicadores_anuais import calcular_indicadores_anuais
from cadealuz.metricas.interrupcoes import (
    contar_interrupcoes_por_causa,
    contar_interrupcoes_por_mes,
    distribuir_por_faixa_de_duracao,
    resumir_interrupcoes_por_ano,
)
from cadealuz.metricas.ranking import (
    contar_conjuntos_acima_do_limite_por_ano,
    montar_ranking,
    ultimo_ano_completo,
)

registro = logging.getLogger(__name__)

PADRAO_DOS_ARQUIVOS_DE_INDICADORES = "indicadores-continuidade-coletivos-[0-9]*.parquet"
PADRAO_DOS_ARQUIVOS_DE_COMPENSACOES = "indicadores-continuidade-coletivos-compensacao-*.parquet"
PADRAO_DOS_ARQUIVOS_DE_INTERRUPCOES = "interrupcoes-energia-eletrica-*.parquet"
ARQUIVO_DE_LIMITES = "indicadores-continuidade-coletivos-limite.csv"
ARQUIVO_DE_MUNICIPIOS = "indqual-municipio.csv"
ARQUIVO_DE_AUTOS_DE_INFRACAO = "auto-infracao.csv"
ARQUIVO_DE_POPULACAO = "populacao_censo_2022.json"
COLUNA_DA_DATA_DE_GERACAO = "DatGeracaoConjuntoDados"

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


@dataclass(frozen=True)
class TabelasDaDistribuidora:
    """Tabelas já limpas que valem para toda a distribuidora."""

    indicadores_anuais: pd.DataFrame
    compensacoes: pd.DataFrame
    autos_de_infracao: pd.DataFrame
    municipios_por_conjunto: dict[int, list[str]]
    populacao_por_municipio: dict[str, int]
    data_dos_indicadores: date
    data_da_ligacao_com_municipios: str | None
    data_dos_autos_de_infracao: str | None


@dataclass(frozen=True)
class DadosDeUmMunicipio:
    """Conteúdo da página de um município e as datas de atualização das fontes usadas."""

    conteudo: dict[str, Any]
    data_das_interrupcoes: str | None
    data_do_clima: date | None


def processar(
    configuracao: Configuracao, pasta_bruta: Path, pasta_processada: Path, data_da_execucao: date
) -> list[Path]:
    """Lê os arquivos brutos, calcula as métricas e grava os JSON do site.

    Args:
        configuracao: escolhas do projeto (distribuidora, municípios, limiares).
        pasta_bruta: pasta com os downloads (``data/raw``).
        pasta_processada: pasta de saída (``data/processed``).
        data_da_execucao: data registrada nos metadados como "gerado em".

    Returns:
        Os caminhos dos arquivos gravados.
    """
    tabelas = _ler_tabelas_da_distribuidora(configuracao, pasta_bruta)
    arquivos_gravados = [
        gravar_json(_montar_ranking(tabelas), pasta_processada / "ranking_de_conjuntos.json"),
        gravar_json(
            _montar_dados_da_distribuidora(configuracao, tabelas),
            pasta_processada / "distribuidora.json",
        ),
    ]
    dados_dos_municipios = [
        _montar_dados_do_municipio(configuracao, municipio, tabelas, pasta_bruta)
        for municipio in configuracao.municipios
    ]
    for municipio, dados in zip(configuracao.municipios, dados_dos_municipios, strict=True):
        destino = pasta_processada / "municipios" / f"{municipio.endereco_da_pagina}.json"
        arquivos_gravados.append(gravar_json(dados.conteudo, destino))

    metadados = _montar_metadados(configuracao, tabelas, dados_dos_municipios, data_da_execucao)
    arquivos_gravados.append(gravar_json(metadados, pasta_processada / "metadados.json"))
    return arquivos_gravados


def _ler_tabelas_da_distribuidora(
    configuracao: Configuracao, pasta_bruta: Path
) -> TabelasDaDistribuidora:
    pasta_da_aneel = pasta_bruta / "aneel"
    cnpj = configuracao.distribuidora.cnpj_numerico

    indicadores = _ler_e_juntar_indicadores(
        pasta_da_aneel, PADRAO_DOS_ARQUIVOS_DE_INDICADORES, cnpj, configuracao.primeiro_ano
    )
    compensacoes = _ler_e_juntar_indicadores(
        pasta_da_aneel, PADRAO_DOS_ARQUIVOS_DE_COMPENSACOES, cnpj, configuracao.primeiro_ano
    )
    limites = padronizar_limites(ler_csv_da_aneel(pasta_da_aneel / ARQUIVO_DE_LIMITES), cnpj)
    ligacao_bruta = ler_csv_da_aneel(pasta_da_aneel / ARQUIVO_DE_MUNICIPIOS)
    ligacao = padronizar_ligacao_entre_conjuntos_e_municipios(ligacao_bruta)
    autos_brutos = ler_csv_da_aneel(pasta_da_aneel / ARQUIVO_DE_AUTOS_DE_INFRACAO)
    autos = padronizar_autos_de_infracao(autos_brutos, cnpj)
    return TabelasDaDistribuidora(
        indicadores_anuais=calcular_indicadores_anuais(indicadores, limites),
        compensacoes=compensacoes,
        autos_de_infracao=autos,
        municipios_por_conjunto=_agrupar_municipios_por_conjunto(ligacao),
        populacao_por_municipio=ler_populacao_dos_municipios(
            pasta_bruta / "ibge" / ARQUIVO_DE_POPULACAO
        ),
        data_dos_indicadores=indicadores["data_de_geracao"].max(),
        data_da_ligacao_com_municipios=_ler_data_de_geracao_do_csv(ligacao_bruta),
        data_dos_autos_de_infracao=_ler_data_de_geracao_do_csv(autos_brutos),
    )


def _ler_data_de_geracao_do_csv(tabela_bruta: pd.DataFrame) -> str | None:
    """Data (``AAAA-MM-DD``) em que a ANEEL gerou o arquivo, ou ``None`` se ele não informa."""
    if COLUNA_DA_DATA_DE_GERACAO not in tabela_bruta.columns or tabela_bruta.empty:
        return None
    return str(tabela_bruta[COLUNA_DA_DATA_DE_GERACAO].max())[: len("AAAA-MM-DD")]


def _ler_e_juntar_indicadores(
    pasta: Path, padrao_dos_arquivos: str, cnpj_numerico: int, primeiro_ano: int
) -> pd.DataFrame:
    """Lê todos os arquivos de década que casam com o padrão e junta em uma tabela."""
    arquivos = _listar_arquivos(pasta, padrao_dos_arquivos)
    tabela = pd.concat(
        [ler_indicadores_da_distribuidora(arquivo, cnpj_numerico) for arquivo in arquivos],
        ignore_index=True,
    )
    return tabela[tabela["ano"] >= primeiro_ano]


def _listar_arquivos(pasta: Path, padrao_dos_arquivos: str) -> list[Path]:
    arquivos = sorted(pasta.glob(padrao_dos_arquivos))
    if not arquivos:
        raise FileNotFoundError(
            f"Nenhum arquivo {padrao_dos_arquivos!r} em {pasta}. "
            "Execute antes o download: python -m cadealuz baixar"
        )
    return arquivos


def _agrupar_municipios_por_conjunto(ligacao: pd.DataFrame) -> dict[int, list[str]]:
    """Para cada conjunto elétrico, os nomes dos municípios atendidos, em ordem alfabética."""
    nomes_por_conjunto = ligacao.groupby("codigo_do_conjunto")["nome_do_municipio"]
    return {int(codigo): sorted(set(nomes)) for codigo, nomes in nomes_por_conjunto}


def _montar_ranking(tabelas: TabelasDaDistribuidora) -> dict[str, Any]:
    ano_de_referencia = ultimo_ano_completo(tabelas.indicadores_anuais)
    ranking = montar_ranking(tabelas.indicadores_anuais, ano_de_referencia)
    conjuntos = converter_tabela_em_registros(ranking[COLUNAS_DO_RANKING])
    for conjunto in conjuntos:
        conjunto["municipios_atendidos"] = tabelas.municipios_por_conjunto.get(
            conjunto["codigo_do_conjunto"], []
        )
    return {"ano_de_referencia": ano_de_referencia, "conjuntos": conjuntos}


def _montar_dados_da_distribuidora(
    configuracao: Configuracao, tabelas: TabelasDaDistribuidora
) -> dict[str, Any]:
    return {
        "sigla": configuracao.distribuidora.sigla,
        "conjuntos_acima_do_limite_por_ano": converter_tabela_em_registros(
            contar_conjuntos_acima_do_limite_por_ano(tabelas.indicadores_anuais)
        ),
        "compensacoes_por_ano": converter_tabela_em_registros(
            somar_compensacoes_por_ano(tabelas.compensacoes)
        ),
        "autos_de_infracao": converter_tabela_em_registros(tabelas.autos_de_infracao),
    }


def _montar_dados_do_municipio(
    configuracao: Configuracao,
    municipio: Municipio,
    tabelas: TabelasDaDistribuidora,
    pasta_bruta: Path,
) -> DadosDeUmMunicipio:
    arquivos_de_interrupcoes = _listar_arquivos(
        pasta_bruta / "aneel", PADRAO_DOS_ARQUIVOS_DE_INTERRUPCOES
    )
    interrupcoes = _ler_interrupcoes_do_municipio(configuracao, municipio, arquivos_de_interrupcoes)
    clima_diario = _ler_clima_diario(municipio, pasta_bruta / "inmet" / "estacoes")
    conteudo = {
        "municipio": {
            "nome": municipio.nome,
            "sigla_da_unidade_federativa": municipio.sigla_da_unidade_federativa,
            "endereco_da_pagina": municipio.endereco_da_pagina,
            "codigo_ibge": municipio.codigo_ibge,
            "populacao": tabelas.populacao_por_municipio.get(municipio.codigo_ibge),
        },
        "estacao_meteorologica": {
            "codigo_inmet": municipio.estacao_meteorologica.codigo_inmet,
            "nome": municipio.estacao_meteorologica.nome,
            "distancia_em_quilometros": municipio.estacao_meteorologica.distancia_em_quilometros,
        },
        "conjuntos": _montar_conjuntos_do_municipio(municipio, tabelas),
        "interrupcoes": _montar_resumo_das_interrupcoes(interrupcoes),
        "clima": _montar_resumo_do_clima(configuracao, interrupcoes, clima_diario),
    }
    return DadosDeUmMunicipio(
        conteudo=conteudo,
        data_das_interrupcoes=max(
            ler_data_de_geracao_do_parquet(arquivo) for arquivo in arquivos_de_interrupcoes
        ),
        data_do_clima=None if clima_diario.empty else clima_diario["data"].max(),
    )


def _ler_interrupcoes_do_municipio(
    configuracao: Configuracao, municipio: Municipio, arquivos_de_interrupcoes: list[Path]
) -> pd.DataFrame:
    """Junta as interrupções dos conjuntos principais do município em todos os anos.

    Entram todas as interrupções dos conjuntos, inclusive as registradas em
    municípios vizinhos atendidos pelo mesmo conjunto. Só os arquivos a partir
    de 2026 informam o município de cada interrupção; filtrar apenas esses anos
    quebraria a série, e o DEC e o FEC também são do conjunto inteiro.
    """
    tabelas_anuais = [
        ler_interrupcoes_dos_conjuntos(
            arquivo, configuracao.distribuidora.cnpj_numerico, municipio.conjuntos_principais
        )
        for arquivo in arquivos_de_interrupcoes
    ]
    interrupcoes = pd.concat(tabelas_anuais, ignore_index=True)
    return interrupcoes[interrupcoes["inicio"].dt.year >= configuracao.primeiro_ano]


def _ler_clima_diario(municipio: Municipio, pasta_das_estacoes: Path) -> pd.DataFrame:
    """Lê todos os anos da estação do município e resume por dia.

    Os anos são juntados antes do resumo porque o arquivo está em UTC: as
    últimas horas de 31 de dezembro, no horário local, estão no arquivo do ano
    seguinte.
    """
    codigo_da_estacao = municipio.estacao_meteorologica.codigo_inmet
    arquivos_da_estacao = sorted(pasta_das_estacoes.glob(f"{codigo_da_estacao}_*.csv"))
    if not arquivos_da_estacao:
        registro.warning("Nenhum arquivo de clima para a estação %s.", codigo_da_estacao)
        return pd.DataFrame(
            columns=[
                "data",
                "chuva_em_milimetros",
                "rajada_maxima_em_quilometros_por_hora",
                "horas_medidas",
            ]
        )
    medicoes = pd.concat(
        [ler_medicoes_horarias_do_inmet(arquivo) for arquivo in arquivos_da_estacao],
        ignore_index=True,
    )
    clima_diario = resumir_clima_por_dia(medicoes)
    return clima_diario[clima_diario["horas_medidas"] > 0]


def _montar_conjuntos_do_municipio(
    municipio: Municipio, tabelas: TabelasDaDistribuidora
) -> list[dict[str, Any]]:
    """Série anual e compensações de cada conjunto principal que tem indicadores."""
    conjuntos = []
    for codigo_do_conjunto in municipio.conjuntos_principais:
        serie_anual = tabelas.indicadores_anuais[
            tabelas.indicadores_anuais["codigo_do_conjunto"] == codigo_do_conjunto
        ]
        if serie_anual.empty:
            registro.warning("Conjunto %d sem indicadores publicados.", codigo_do_conjunto)
            continue
        compensacoes_do_conjunto = tabelas.compensacoes[
            tabelas.compensacoes["codigo_do_conjunto"] == codigo_do_conjunto
        ]
        conjuntos.append(
            {
                "codigo_do_conjunto": codigo_do_conjunto,
                "nome_do_conjunto": serie_anual["nome_do_conjunto"].iloc[-1],
                "municipios_atendidos": tabelas.municipios_por_conjunto.get(codigo_do_conjunto, []),
                "indicadores_por_ano": converter_tabela_em_registros(
                    serie_anual[COLUNAS_DA_SERIE_ANUAL]
                ),
                "compensacoes_por_ano": converter_tabela_em_registros(
                    somar_compensacoes_por_ano(compensacoes_do_conjunto)
                ),
            }
        )
    return conjuntos


def _montar_resumo_das_interrupcoes(interrupcoes: pd.DataFrame) -> dict[str, Any]:
    return {
        "por_ano": converter_tabela_em_registros(resumir_interrupcoes_por_ano(interrupcoes)),
        "por_mes": converter_tabela_em_registros(contar_interrupcoes_por_mes(interrupcoes)),
        "por_faixa_de_duracao": converter_tabela_em_registros(
            distribuir_por_faixa_de_duracao(interrupcoes)
        ),
        "por_causa": converter_tabela_em_registros(contar_interrupcoes_por_causa(interrupcoes)),
    }


def _montar_resumo_do_clima(
    configuracao: Configuracao, interrupcoes: pd.DataFrame, clima_diario: pd.DataFrame
) -> dict[str, Any]:
    """Classifica os dias do período analisado e resume as interrupções por tipo de dia.

    O período vai do primeiro dia do primeiro ano configurado até o dia da
    última interrupção publicada: depois disso não há como contar interrupções.
    """
    primeiro_dia = date(configuracao.primeiro_ano, 1, 1)
    ultimo_dia = primeiro_dia if interrupcoes.empty else interrupcoes["inicio"].max().date()
    dias = classificar_dias(clima_diario, configuracao.limiares_de_clima, primeiro_dia, ultimo_dia)
    return {
        "periodo": {"inicio": primeiro_dia.isoformat(), "fim": ultimo_dia.isoformat()},
        "resumo": converter_tabela_em_registros(resumir_por_tipo_de_dia(interrupcoes, dias)),
        "resumo_por_ano": _resumir_clima_de_cada_ano(interrupcoes, dias),
        "dias_com_mais_interrupcoes": converter_tabela_em_registros(
            listar_dias_com_mais_interrupcoes(interrupcoes, dias)
        ),
    }


def _resumir_clima_de_cada_ano(
    interrupcoes: pd.DataFrame, dias: pd.DataFrame
) -> list[dict[str, Any]]:
    ano_de_cada_dia = pd.to_datetime(dias["data"]).dt.year
    resumos = []
    for ano in sorted(ano_de_cada_dia.unique()):
        resumo_do_ano = resumir_por_tipo_de_dia(
            interrupcoes[interrupcoes["inicio"].dt.year == ano], dias[ano_de_cada_dia == ano]
        )
        resumos.extend(converter_tabela_em_registros(resumo_do_ano.assign(ano=int(ano))))
    return resumos


def _montar_metadados(
    configuracao: Configuracao,
    tabelas: TabelasDaDistribuidora,
    dados_dos_municipios: list[DadosDeUmMunicipio],
    data_da_execucao: date,
) -> dict[str, Any]:
    """Registra quando os arquivos foram gerados e de quando é cada fonte.

    O site mostra essas datas junto de cada gráfico.
    """
    datas_das_interrupcoes = [
        dados.data_das_interrupcoes for dados in dados_dos_municipios if dados.data_das_interrupcoes
    ]
    datas_do_clima = [dados.data_do_clima for dados in dados_dos_municipios if dados.data_do_clima]
    limiares = configuracao.limiares_de_clima
    return {
        "gerado_em": data_da_execucao.isoformat(),
        "primeiro_ano": configuracao.primeiro_ano,
        "limiares_de_clima": {
            "rajada_em_quilometros_por_hora": limiares.rajada_em_quilometros_por_hora,
            "chuva_em_milimetros_por_dia": limiares.chuva_em_milimetros_por_dia,
            "minimo_de_horas_medidas_por_dia": limiares.minimo_de_horas_medidas_por_dia,
        },
        "fontes": {
            "indicadores": {"atualizado_em": tabelas.data_dos_indicadores.isoformat()},
            "municipios_dos_conjuntos": {"atualizado_em": tabelas.data_da_ligacao_com_municipios},
            "autos_de_infracao": {"atualizado_em": tabelas.data_dos_autos_de_infracao},
            "interrupcoes": {"atualizado_em": max(datas_das_interrupcoes, default=None)},
            "clima": {"atualizado_em": max(datas_do_clima).isoformat() if datas_do_clima else None},
        },
    }
