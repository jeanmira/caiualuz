"""Permite executar o pipeline com ``python -m cadealuz``."""

import sys

from cadealuz.linha_de_comando import executar

if __name__ == "__main__":
    sys.exit(executar())
