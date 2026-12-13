"""Linha de comando do pipeline.

Uso::

    python -m cadealuz baixar      # baixa os arquivos públicos para data/raw
    python -m cadealuz processar   # calcula e grava data/processed
    python -m cadealuz tudo        # as duas etapas em sequência
    python -m cadealuz conjuntos   # baixa a base geográfica e extrai o contorno dos conjuntos
"""

import argparse
import logging
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from cadealuz.configuracao import Configuracao, carregar_configuracao
from cadealuz.download import aneel
from cadealuz.download.cliente_http import ErroDeDownload, criar_sessao
from cadealuz.download.todas_as_fontes import baixar_todas_as_fontes
from cadealuz.pipeline import processar

registro = logging.getLogger(__name__)

COMANDOS = ("baixar", "processar", "tudo", "conjuntos")
ARQUIVO_DA_MALHA_DOS_CONJUNTOS = "malha_dos_conjuntos.geojson"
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
    if opcoes.comando == "conjuntos":
        _atualizar_malha_dos_conjuntos(configuracao, pasta_bruta, pasta_processada)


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


def _atualizar_malha_dos_conjuntos(
    configuracao: Configuracao, pasta_bruta: Path, pasta_processada: Path
) -> None:
    """Baixa a base geográfica e grava o contorno dos conjuntos elétricos.

    Fica fora do comando "tudo" porque o arquivo tem mais de 1 GB e só muda
    uma vez por ano.
    """
    # Importado aqui porque só este comando precisa das bibliotecas geográficas.
    from cadealuz.geografia.conjuntos import extrair_malha_dos_conjuntos

    base = configuracao.base_geografica
    with criar_sessao() as sessao:
        arquivo_compactado = aneel.baixar_base_geografica(
            sessao, base.identificador_do_arquivo, pasta_bruta / "aneel" / "bdgd"
        )
    destino = extrair_malha_dos_conjuntos(
        arquivo_compactado, pasta_processada / ARQUIVO_DA_MALHA_DOS_CONJUNTOS, base.data_base
    )
    registro.info("Contorno dos conjuntos gravado em %s", destino)
