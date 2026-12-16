"""Montagem do contexto comum: banco do recorte, clima diário, estações e páginas."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from verificacao import indicadores
from verificacao import interrupcoes as contagens
from verificacao.analise_de_clima import Contexto, usar_fonte
from verificacao.banco import abrir_banco
from verificacao.caminhos import ARQUIVO_DE_CONFIGURACAO, PASTA_BRUTA, localizar_pasta_do_ibge
from verificacao.clima import ler_estacoes, montar_clima_diario
from verificacao.exposicao import montar_exposicao
from verificacao.geografia import (
    ler_centros_dos_municipios,
    ler_nomes_dos_municipios,
    ler_populacao_dos_municipios,
)
from verificacao.meses_ausentes import montar_meses_fora_da_exposicao
from verificacao.recorte import ler_recorte


@dataclass(frozen=True)
class Preparacao:
    """Contexto das análises e dados de apoio usados nos relatórios."""

    contexto: Contexto
    pasta_bruta: Path
    nomes_dos_municipios: dict[str, str]


def preparar(
    pasta_bruta: Path = PASTA_BRUTA, arquivo_de_configuracao: Path = ARQUIVO_DE_CONFIGURACAO
) -> Preparacao:
    """Lê os brutos de ``pasta_bruta`` uma vez e cria todas as tabelas de trabalho."""
    recorte = ler_recorte(arquivo_de_configuracao)
    conexao = abrir_banco(recorte, pasta_bruta / "aneel")
    arquivo_do_censo = localizar_pasta_do_ibge(pasta_bruta) / "populacao_censo_2022.json"
    nomes = ler_nomes_dos_municipios(arquivo_do_censo)
    centros = ler_centros_dos_municipios(
        localizar_pasta_do_ibge(pasta_bruta) / "malha_dos_municipios.geojson"
    )
    estacoes, linhas_do_inmet = ler_estacoes(
        pasta_bruta / "inmet", recorte.unidades_federativas_das_estacoes
    )
    montar_clima_diario(conexao, linhas_do_inmet)
    contagens.montar_conjuntos_das_paginas(conexao, recorte, set(nomes) & set(centros))
    indicadores.montar_indicadores_anuais(conexao)
    montar_exposicao(
        conexao, date(recorte.primeiro_ano, 1, 1), ler_populacao_dos_municipios(arquivo_do_censo)
    )
    montar_meses_fora_da_exposicao(conexao, recorte)
    usar_fonte(conexao)
    contexto = Contexto(
        conexao=conexao,
        recorte=recorte,
        estacoes=sorted(estacoes.values(), key=lambda estacao: estacao.codigo),
        centros=centros,
    )
    return Preparacao(contexto, pasta_bruta, nomes)
