"""Download dos dados históricos das estações automáticas do INMET.

O INMET publica um arquivo ZIP por ano com um CSV para cada estação do país.
O projeto guarda o ZIP em ``data/raw`` e extrai apenas as estações configuradas.
"""

import shutil
import zipfile
from pathlib import Path, PurePosixPath

import requests

from cadealuz.download.cliente_http import ErroDeDownload, baixar_arquivo

ENDERECO_DOS_DADOS_HISTORICOS = "https://portal.inmet.gov.br/uploads/dadoshistoricos"
# Um ano de medições horárias de uma estação ocupa menos de 1 MB. O teto evita
# que um ZIP adulterado, com um arquivo interno gigante, encha o disco.
TAMANHO_MAXIMO_DO_ARQUIVO_DA_ESTACAO_EM_BYTES = 50 * 1024**2


def endereco_do_arquivo_anual(ano: int) -> str:
    """Endereço do ZIP com as medições de todas as estações em um ano."""
    return f"{ENDERECO_DOS_DADOS_HISTORICOS}/{ano}.zip"


def baixar_arquivo_anual(sessao: requests.Session, ano: int, pasta_de_destino: Path) -> Path:
    """Baixa o ZIP de um ano e devolve o caminho local."""
    return baixar_arquivo(sessao, endereco_do_arquivo_anual(ano), pasta_de_destino / f"{ano}.zip")


def extrair_arquivo_da_estacao(
    caminho_do_arquivo_anual: Path, codigo_da_estacao: str, ano: int, pasta_de_destino: Path
) -> Path | None:
    """Extrai do ZIP anual o CSV de uma estação.

    O arquivo extraído recebe um nome fixo (``<código>_<ano>.csv``). O nome que
    vem dentro do ZIP nunca é usado como caminho, então um ZIP adulterado não
    consegue gravar fora da pasta de destino.

    Returns:
        O caminho do CSV extraído, ou ``None`` se a estação não tiver arquivo
        naquele ano (por exemplo, por ainda não existir).

    Raises:
        ErroDeDownload: se o arquivo anual não for um ZIP válido.
    """
    try:
        arquivo_anual = zipfile.ZipFile(caminho_do_arquivo_anual)
    except zipfile.BadZipFile as falha:
        # Um ZIP inválido (por exemplo, uma página de erro gravada no lugar do
        # arquivo) é apagado: assim a próxima execução baixa de novo, em vez de
        # reencontrar o mesmo arquivo defeituoso.
        caminho_do_arquivo_anual.unlink()
        raise ErroDeDownload(
            f"{caminho_do_arquivo_anual.name} não é um arquivo ZIP válido e foi apagado; "
            "execute o download novamente."
        ) from falha

    with arquivo_anual:
        nome_dentro_do_arquivo = _encontrar_arquivo_da_estacao(arquivo_anual, codigo_da_estacao)
        if nome_dentro_do_arquivo is None:
            return None
        tamanho_descompactado = arquivo_anual.getinfo(nome_dentro_do_arquivo).file_size
        if tamanho_descompactado > TAMANHO_MAXIMO_DO_ARQUIVO_DA_ESTACAO_EM_BYTES:
            raise ErroDeDownload(
                f"O arquivo da estação {codigo_da_estacao} em {caminho_do_arquivo_anual.name} "
                f"é maior que o esperado ({tamanho_descompactado} bytes)."
            )
        pasta_de_destino.mkdir(parents=True, exist_ok=True)
        destino = pasta_de_destino / f"{codigo_da_estacao}_{ano}.csv"
        # Mesma técnica dos downloads: só o arquivo completo recebe o nome final.
        arquivo_parcial = destino.with_name(destino.name + ".parcial")
        with (
            arquivo_anual.open(nome_dentro_do_arquivo) as origem,
            arquivo_parcial.open("wb") as saida,
        ):
            shutil.copyfileobj(origem, saida)
        arquivo_parcial.replace(destino)
    return destino


def _encontrar_arquivo_da_estacao(
    arquivo_anual: zipfile.ZipFile, codigo_da_estacao: str
) -> str | None:
    """Procura o CSV cujo nome contém o código da estação entre sublinhados.

    Os nomes seguem o padrão ``INMET_S_PR_A820_NOME_..._.CSV`` e, em alguns
    anos, ficam dentro de uma subpasta com o ano.
    """
    trecho_com_o_codigo = f"_{codigo_da_estacao}_"
    for nome in arquivo_anual.namelist():
        nome_sem_pastas = PurePosixPath(nome).name
        if trecho_com_o_codigo in nome_sem_pastas and nome_sem_pastas.upper().endswith(".CSV"):
            return nome
    return None
