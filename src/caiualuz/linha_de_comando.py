"""Linha de comando do pipeline.

Uso::

    python -m caiualuz baixar      # baixa os arquivos públicos para data/raw
    python -m caiualuz processar   # calcula e grava data/processed
    python -m caiualuz tudo        # as duas etapas em sequência
    python -m caiualuz conjuntos   # baixa a base geográfica e extrai o contorno dos conjuntos
    python -m caiualuz atualizar-ibge  # renova a cópia local do IBGE (data/referencia/ibge)
"""

import argparse
import json
import logging
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from caiualuz.configuracao import Configuracao, carregar_configuracao
from caiualuz.download import aneel
from caiualuz.download.cliente_http import ErroDeDownload, FonteIndisponivel, criar_sessao
from caiualuz.download.todas_as_fontes import baixar_todas_as_fontes
from caiualuz.pipeline import processar
from caiualuz.referencia import atualizar_copia_do_ibge, localizar_pasta_do_ibge

registro = logging.getLogger(__name__)

COMANDOS = ("baixar", "processar", "tudo", "conjuntos", "atualizar-ibge")
ARQUIVO_DA_MALHA_DOS_CONJUNTOS = "malha_dos_conjuntos.geojson"
CODIGO_DE_SUCESSO = 0
CODIGO_DE_ERRO = 1
# EX_TEMPFAIL do sysexits.h: falha temporária, vale tentar mais tarde.
CODIGO_DE_FONTE_INDISPONIVEL = 75


def executar(argumentos: Sequence[str] | None = None) -> int:
    """Interpreta os argumentos, executa o comando pedido e devolve o código de saída.

    Erros previsíveis (arquivo ausente, falha de download, dado inválido) viram
    uma mensagem curta e o código 1, em vez de uma pilha de chamadas. Uma fonte
    fora do ar tem código próprio: quem chamou pode esperar e tentar de novo.
    """
    opcoes = _interpretar_argumentos(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        _executar_comando(opcoes)
    except FonteIndisponivel as erro:
        registro.error("%s", erro)
        return CODIGO_DE_FONTE_INDISPONIVEL
    except (FileNotFoundError, ErroDeDownload, aneel.RecursoNaoEncontrado, ValueError) as erro:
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
    if opcoes.comando == "atualizar-ibge":
        with criar_sessao() as sessao:
            atualizar_copia_do_ibge(
                sessao, configuracao, localizar_pasta_do_ibge(pasta_bruta), hoje
            )


def _interpretar_argumentos(argumentos: Sequence[str] | None) -> argparse.Namespace:
    interpretador = argparse.ArgumentParser(
        prog="caiualuz", description="Baixa e processa dados públicos de interrupção de energia."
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
    """Baixa as bases geográficas e grava o contorno dos conjuntos elétricos.

    Fica fora do comando "tudo" porque os arquivos passam de 1 GB e só mudam
    uma vez por ano.
    """
    # Importado aqui porque só este comando precisa das bibliotecas geográficas.
    from caiualuz.geografia.conjuntos import extrair_malha_dos_conjuntos

    with criar_sessao() as sessao:
        arquivos_compactados = [
            aneel.baixar_base_geografica(
                sessao, base.identificador_do_arquivo, pasta_bruta / "aneel" / "bdgd"
            )
            for base in configuracao.bases_geograficas
        ]
    destino = extrair_malha_dos_conjuntos(
        arquivos_compactados,
        pasta_processada / ARQUIVO_DA_MALHA_DOS_CONJUNTOS,
        data_base=min(base.data_base for base in configuracao.bases_geograficas),
        codigos_de_interesse=_ler_codigos_dos_conjuntos_do_estado(pasta_processada),
    )
    registro.info("Contorno dos conjuntos gravado em %s", destino)


def _ler_codigos_dos_conjuntos_do_estado(pasta_processada: Path) -> set[int] | None:
    """Conjuntos que o pipeline já listou em mapa.json; sem o arquivo, entram todos."""
    arquivo_do_mapa = pasta_processada / "mapa.json"
    if not arquivo_do_mapa.exists():
        return None
    mapa = json.loads(arquivo_do_mapa.read_text(encoding="utf-8"))
    return {conjunto["codigo_do_conjunto"] for conjunto in mapa["conjuntos"]}
