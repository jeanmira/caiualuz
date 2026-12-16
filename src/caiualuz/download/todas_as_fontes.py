"""Download de tudo o que o pipeline precisa, na ordem certa."""

import logging
from pathlib import Path

import requests

from caiualuz.configuracao import Configuracao
from caiualuz.download import aneel, inmet
from caiualuz.download.cliente_http import ArquivoNaoPublicado

registro = logging.getLogger(__name__)


def baixar_todas_as_fontes(
    sessao: requests.Session, configuracao: Configuracao, pasta_bruta: Path, ultimo_ano: int
) -> None:
    """Baixa os arquivos da ANEEL e do INMET para ``pasta_bruta``.

    Os do IBGE não são baixados: vêm da cópia versionada (``caiualuz.referencia``).

    Args:
        sessao: sessão HTTP.
        configuracao: define o primeiro ano e o estado analisado.
        pasta_bruta: pasta de destino (``data/raw``).
        ultimo_ano: ano em curso. Os arquivos desse ano podem ainda não ter
            sido publicados (em janeiro, por exemplo); nesse caso o download
            segue sem eles.
    """
    anos = list(range(configuracao.primeiro_ano, ultimo_ano + 1))
    _baixar_clima(sessao, configuracao, anos, pasta_bruta / "inmet")
    aneel.baixar_fontes_da_aneel(sessao, pasta_bruta / "aneel", anos)


def _baixar_clima(
    sessao: requests.Session, configuracao: Configuracao, anos: list[int], pasta_do_inmet: Path
) -> None:
    for ano in anos:
        try:
            arquivo_anual = inmet.baixar_arquivo_anual(sessao, ano, pasta_do_inmet)
        except ArquivoNaoPublicado:
            # Só a ausência do arquivo é tolerada. Servidor fora do ar precisa
            # interromper a execução; do contrário todos os dias do ano
            # apareceriam como "sem dado meteorológico" sem ninguém perceber.
            if ano != anos[-1]:
                raise
            registro.warning("Clima de %d ainda não publicado pelo INMET; seguindo sem ele.", ano)
            continue
        for sigla in configuracao.escolha_de_estacoes.unidades_federativas:
            inmet.extrair_arquivos_das_estacoes_do_estado(
                arquivo_anual, sigla, ano, pasta_do_inmet / "estacoes"
            )
