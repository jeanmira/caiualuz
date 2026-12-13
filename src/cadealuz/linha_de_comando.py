"""Linha de comando do pipeline.

Uso::

    python -m cadealuz baixar      # baixa os arquivos públicos para data/raw
    python -m cadealuz processar   # calcula e grava data/processed
    python -m cadealuz tudo        # as duas etapas em sequência
"""

import argparse
import logging
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from cadealuz.configuracao import Configuracao, carregar_configuracao
from cadealuz.download.cliente_http import ErroDeDownload, criar_sessao
from cadealuz.download.todas_as_fontes import baixar_todas_as_fontes
from cadealuz.pipeline import processar

registro = logging.getLogger(__name__)

COMANDOS = ("baixar", "processar", "tudo")
CODIGO_DE_SUCESSO = 0
CODIGO_DE_ERRO = 1


def executar(argumentos: Sequence[str] | None = None) -> int:
    """Interpreta os argumentos, executa o comando pedido e devolve o código de saída.

    Erros previsíveis (arquivo ausente, falha de download, dado inválido) viram
    uma mensagem curta e o código 1, em vez de uma pilha de chamadas.
    """
    opcoes = _interpretar_argumentos(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        _executar_comando(opcoes)
    except (FileNotFoundError, ErroDeDownload, ValueError) as erro:
        registro.error("%s", erro)
        return CODIGO_DE_ERRO
    return CODIGO_DE_SUCESSO


def _executar_comando(opcoes: argparse.Namespace) -> None:
    configuracao = carregar_configuracao(opcoes.configuracao)
    pasta_bruta = opcoes.pasta_de_dados / "raw"
    pasta_processada = opcoes.pasta_de_dados / "processed"
    hoje = date.today()

    if opcoes.comando in ("baixar", "tudo"):
        _baixar(configuracao, pasta_bruta, hoje)
    if opcoes.comando in ("processar", "tudo"):
        arquivos_gravados = processar(configuracao, pasta_bruta, pasta_processada, hoje)
        registro.info("%d arquivos gravados em %s", len(arquivos_gravados), pasta_processada)


def _interpretar_argumentos(argumentos: Sequence[str] | None) -> argparse.Namespace:
    interpretador = argparse.ArgumentParser(
        prog="cadealuz", description="Baixa e processa dados públicos de interrupção de energia."
    )
    interpretador.add_argument("comando", choices=COMANDOS)
    interpretador.add_argument(
        "--configuracao",
        type=Path,
        default=Path("config/projeto.toml"),
        help="arquivo de configuração (padrão: config/projeto.toml)",
    )
    interpretador.add_argument(
        "--pasta-de-dados",
        type=Path,
        default=Path("data"),
        help="pasta que contém raw/ e processed/ (padrão: data)",
    )
    return interpretador.parse_args(argumentos)


def _baixar(configuracao: Configuracao, pasta_bruta: Path, hoje: date) -> None:
    with criar_sessao() as sessao:
        baixar_todas_as_fontes(sessao, configuracao, pasta_bruta, ultimo_ano=hoje.year)
