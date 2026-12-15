"""Ponto de entrada: ``python -m verificacao [--pasta-bruta P] [--configuracao C]``."""

import argparse
import logging
from pathlib import Path

from verificacao.caminhos import ARQUIVO_DE_CONFIGURACAO, PASTA_BRUTA, PASTA_PROCESSADA
from verificacao.execucao import executar


def ler_argumentos() -> argparse.Namespace:
    """Pastas e arquivo de configuração; por padrão, os do repositório."""
    leitor = argparse.ArgumentParser(
        description="Refaz os números do site com uma segunda implementação e compara."
    )
    leitor.add_argument("--pasta-bruta", type=Path, default=PASTA_BRUTA)
    leitor.add_argument("--configuracao", type=Path, default=ARQUIVO_DE_CONFIGURACAO)
    leitor.add_argument("--pasta-processada", type=Path, default=PASTA_PROCESSADA)
    return leitor.parse_args()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    argumentos = ler_argumentos()
    raise SystemExit(
        executar(argumentos.pasta_bruta, argumentos.configuracao, argumentos.pasta_processada)
    )
