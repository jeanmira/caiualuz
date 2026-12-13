"""Download de tudo o que o pipeline precisa, na ordem certa."""

import logging
from pathlib import Path

import requests

from cadealuz.configuracao import Configuracao
from cadealuz.download import aneel, ibge, inmet
from cadealuz.download.cliente_http import ArquivoNaoPublicado

registro = logging.getLogger(__name__)

QUANTIDADE_DE_DIGITOS_DO_ESTADO_NO_CODIGO_DO_MUNICIPIO = 2


def baixar_todas_as_fontes(
    sessao: requests.Session, configuracao: Configuracao, pasta_bruta: Path, ultimo_ano: int
) -> None:
    """Baixa os arquivos da ANEEL, do INMET e do IBGE para ``pasta_bruta``.

    Args:
        sessao: sessão HTTP.
        configuracao: define o primeiro ano, os municípios e as estações.
        pasta_bruta: pasta de destino (``data/raw``).
        ultimo_ano: ano em curso. Os arquivos desse ano podem ainda não ter
            sido publicados (em janeiro, por exemplo); nesse caso o download
            segue sem eles.
    """
    anos = list(range(configuracao.primeiro_ano, ultimo_ano + 1))
    _baixar_populacao(sessao, configuracao, pasta_bruta / "ibge")
    _baixar_clima(sessao, configuracao, anos, pasta_bruta / "inmet")
    aneel.baixar_fontes_da_aneel(sessao, pasta_bruta / "aneel", anos)


def _baixar_populacao(
    sessao: requests.Session, configuracao: Configuracao, pasta_de_destino: Path
) -> None:
    # Os dois primeiros dígitos do código IBGE do município identificam o estado.
    codigos_dos_estados = {
        municipio.codigo_ibge[:QUANTIDADE_DE_DIGITOS_DO_ESTADO_NO_CODIGO_DO_MUNICIPIO]
        for municipio in configuracao.municipios
    }
    if len(codigos_dos_estados) != 1:
        raise ValueError("Por enquanto todos os municípios configurados devem ser do mesmo estado.")
    ibge.baixar_populacao_dos_municipios(sessao, codigos_dos_estados.pop(), pasta_de_destino)


def _baixar_clima(
    sessao: requests.Session, configuracao: Configuracao, anos: list[int], pasta_do_inmet: Path
) -> None:
    codigos_das_estacoes = sorted(
        {municipio.estacao_meteorologica.codigo_inmet for municipio in configuracao.municipios}
    )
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
        for codigo_da_estacao in codigos_das_estacoes:
            inmet.extrair_arquivo_da_estacao(
                arquivo_anual, codigo_da_estacao, ano, pasta_do_inmet / "estacoes"
            )
