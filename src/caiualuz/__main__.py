"""Permite executar o pipeline com ``python -m caiualuz``."""

import sys

from caiualuz.linha_de_comando import executar

if __name__ == "__main__":
    sys.exit(executar())
