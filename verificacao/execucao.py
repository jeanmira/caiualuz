"""Execução da verificação: recálculo, comparação, linhagem, amostras e fontes."""

import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from verificacao import analises_complementares as complementares
from verificacao.amostras import conferir_dias_do_inmet, conferir_fusos, conferir_interrupcoes
from verificacao.banco import ARQUIVO_DE_LIMITES
from verificacao.caminhos import (
    ARQUIVO_DA_LINHAGEM,
    ARQUIVO_DAS_ANALISES_COMPLEMENTARES,
    ARQUIVO_DAS_DIVERGENCIAS,
    ARQUIVO_DE_CONFIGURACAO,
    ARQUIVO_DO_RECALCULO,
    ARQUIVO_DO_RECALCULO_DO_CLIMA,
    PASTA_BRUTA,
    PASTA_DA_VERIFICACAO,
    PASTA_DE_RESULTADOS,
    PASTA_PROCESSADA,
    dados_brutos_disponiveis,
)
from verificacao.comparacao import Divergencia, comparar
from verificacao.fontes import descrever_fontes
from verificacao.linhagem import montar_linhagem
from verificacao.preparacao import Preparacao, preparar
from verificacao.publicados import extrair_valores_publicados
from verificacao.recalculo import periodo_da_comparacao, recalcular
from verificacao.recorte import PRIMEIRO_ANO_DO_FORMATO_NOVO
from verificacao.relatorios import (
    converter_para_json,
    escrever_amostras,
    escrever_fontes,
    gravar_json,
)

registro = logging.getLogger(__name__)


@dataclass(frozen=True)
class DivergenciaConhecida:
    """Divergência já investigada: vale só para o caminho e os dois valores exatos."""

    divergencia: Divergencia
    explicacao: str


# Vazia: nenhuma diferença é aceita. Se um dia houver uma, ela entra com o
# caminho completo e os dois valores; mudando qualquer um, volta a ser erro.
EXPLICACOES_CONHECIDAS: tuple[DivergenciaConhecida, ...] = ()


@dataclass(frozen=True)
class ResultadoDaVerificacao:
    """Recálculo nas duas partes e as divergências contra os valores publicados."""

    principais: dict[str, Any]
    clima_das_paginas: dict[str, Any]
    divergencias: list[Divergencia]


def verificar(
    pasta_bruta: Path, arquivo_de_configuracao: Path, pasta_processada: Path
) -> tuple[Preparacao, ResultadoDaVerificacao]:
    """Recalcula tudo a partir de ``pasta_bruta`` e compara com ``pasta_processada``."""
    preparacao = preparar(pasta_bruta, arquivo_de_configuracao)
    principais, clima = (converter_para_json(parte) for parte in recalcular(preparacao.contexto))
    publicados_principais, publicado_clima = extrair_valores_publicados(pasta_processada)
    divergencias = comparar(publicados_principais, principais) + comparar(publicado_clima, clima)
    return preparacao, ResultadoDaVerificacao(principais, clima, divergencias)


def explicar_divergencias(divergencias: list[Divergencia]) -> dict[str, dict[str, Any]]:
    """Divergências com explicação conhecida, com os valores dos dois lados."""
    explicacoes = {conhecida.divergencia.caminho: conhecida for conhecida in EXPLICACOES_CONHECIDAS}
    return {
        divergencia.caminho: {
            "publicado": divergencia.publicado,
            "independente": divergencia.recalculado,
            "explicacao": explicacoes[divergencia.caminho].explicacao,
        }
        for divergencia in divergencias
        if divergencia.caminho in explicacoes
        and explicacoes[divergencia.caminho].divergencia == divergencia
    }


def analisar_complementos(preparacao: Preparacao, periodo: tuple[date, date]) -> dict[str, Any]:
    """Análises complementares, na ordem em que não interferem umas nas outras."""
    contexto = preparacao.contexto
    caminho_dos_limites = str(preparacao.pasta_bruta / "aneel" / ARQUIVO_DE_LIMITES)
    return {
        "quase_duplicatas": complementares.analisar_quase_duplicatas(contexto, periodo),
        "convencao_da_hora_do_inmet": complementares.analisar_convencao_da_hora_do_inmet(
            contexto, periodo
        ),
        "dec_e_fec_a_partir_das_interrupcoes": complementares.resumir_dec_recalculado(contexto),
        "limites_sob_outro_cnpj": complementares.listar_limites_sob_outro_cnpj(
            contexto, caminho_dos_limites
        ),
    }


def gravar_amostras(preparacao: Preparacao, pasta_processada: Path) -> None:
    """Sorteia e confere as amostras e grava ``amostras.md`` e o JSON correspondente."""
    conexao = preparacao.contexto.conexao
    interrupcoes = conferir_interrupcoes(conexao, preparacao.pasta_bruta, pasta_processada)
    dias = conferir_dias_do_inmet(preparacao.pasta_bruta, pasta_processada)
    fusos = conferir_fusos(conexao, PRIMEIRO_ANO_DO_FORMATO_NOVO)
    gravar_json(
        {"interrupcoes": interrupcoes, "dias_do_inmet": dias, "fusos": fusos},
        PASTA_DE_RESULTADOS / "amostras.json",
    )
    escrever_amostras(interrupcoes, dias, fusos, PASTA_DA_VERIFICACAO / "amostras.md")


def gravar_resultados(preparacao: Preparacao, resultado: ResultadoDaVerificacao) -> None:
    """Grava o recálculo, as divergências, as análises complementares e a linhagem."""
    explicadas = explicar_divergencias(resultado.divergencias)
    gravar_json(
        {**resultado.principais, "divergencias_explicadas": explicadas}, ARQUIVO_DO_RECALCULO
    )
    gravar_json(resultado.clima_das_paginas, ARQUIVO_DO_RECALCULO_DO_CLIMA)
    gravar_json(
        [vars(divergencia) for divergencia in resultado.divergencias], ARQUIVO_DAS_DIVERGENCIAS
    )
    ultimo_dia = date.fromisoformat(resultado.principais["ultimo_dia_com_interrupcoes"])
    periodo = periodo_da_comparacao(ultimo_dia, preparacao.contexto.recorte.primeiro_ano)
    gravar_json(analisar_complementos(preparacao, periodo), ARQUIVO_DAS_ANALISES_COMPLEMENTARES)
    gravar_json(
        montar_linhagem(
            preparacao.contexto.conexao, preparacao.contexto.recorte, preparacao.pasta_bruta
        ),
        ARQUIVO_DA_LINHAGEM,
    )


def executar(
    pasta_bruta: Path = PASTA_BRUTA,
    arquivo_de_configuracao: Path = ARQUIVO_DE_CONFIGURACAO,
    pasta_processada: Path = PASTA_PROCESSADA,
) -> int:
    """Roda tudo e devolve 0 se só restarem divergências explicadas, 1 se não, 2 sem dados."""
    if not dados_brutos_disponiveis(pasta_bruta):
        registro.error(
            "Faltam os arquivos brutos em %s; rode antes: python -m caiualuz baixar", pasta_bruta
        )
        return 2
    preparacao, resultado = verificar(pasta_bruta, arquivo_de_configuracao, pasta_processada)
    gravar_resultados(preparacao, resultado)
    gravar_amostras(preparacao, pasta_processada)
    escrever_fontes(descrever_fontes(pasta_bruta), PASTA_DA_VERIFICACAO / "fontes.md")
    explicadas = explicar_divergencias(resultado.divergencias)
    sem_explicacao = [d for d in resultado.divergencias if d.caminho not in explicadas]
    registro.info(
        "%d divergências, %d explicadas, %d sem explicação.",
        len(resultado.divergencias),
        len(explicadas),
        len(sem_explicacao),
    )
    return 1 if sem_explicacao else 0
