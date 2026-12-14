"""Download dos dados históricos das estações automáticas do INMET.

O INMET publica um arquivo ZIP por ano com um CSV para cada estação do país.
O projeto guarda o ZIP em ``data/raw`` e extrai as estações do estado analisado.
"""

import re
import shutil
import zipfile
from pathlib import Path, PurePosixPath

import requests

from caiualuz.download.cliente_http import ErroDeDownload, baixar_arquivo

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


def extrair_arquivos_das_estacoes_do_estado(
    caminho_do_arquivo_anual: Path,
    sigla_da_unidade_federativa: str,
    ano: int,
    pasta_de_destino: Path,
) -> list[Path]:
    """Extrai do ZIP anual o CSV de cada estação de um estado.

    Cada arquivo extraído recebe um nome fixo (``<código>_<ano>.csv``). O nome
    que vem dentro do ZIP nunca é usado como caminho, então um ZIP adulterado
    não consegue gravar fora da pasta de destino.

    Raises:
        ErroDeDownload: se o arquivo anual não for um ZIP válido ou trouxer um
            arquivo de estação maior que o esperado.
    """
    formato_do_nome = _montar_formato_do_nome(sigla_da_unidade_federativa)
    pasta_de_destino.mkdir(parents=True, exist_ok=True)
    extraidos = []
    with _abrir_arquivo_anual(caminho_do_arquivo_anual) as arquivo_anual:
        for nome_dentro_do_arquivo in arquivo_anual.namelist():
            nome_reconhecido = formato_do_nome.fullmatch(PurePosixPath(nome_dentro_do_arquivo).name)
            if nome_reconhecido is None:
                continue
            destino = pasta_de_destino / f"{nome_reconhecido['codigo']}_{ano}.csv"
            _extrair_um_arquivo(arquivo_anual, nome_dentro_do_arquivo, destino)
            extraidos.append(destino)
    return extraidos


def _montar_formato_do_nome(sigla_da_unidade_federativa: str) -> re.Pattern[str]:
    """Formato ``INMET_<região>_<estado>_<código>_<nome>_<período>.CSV``."""
    return re.compile(
        rf"INMET_[A-Z]{{1,2}}_{re.escape(sigla_da_unidade_federativa)}_(?P<codigo>[A-Z]\d{{3}})_.*\.CSV",
        re.IGNORECASE,
    )


def _abrir_arquivo_anual(caminho_do_arquivo_anual: Path) -> zipfile.ZipFile:
    try:
        return zipfile.ZipFile(caminho_do_arquivo_anual)
    except zipfile.BadZipFile as falha:
        # Um ZIP inválido (por exemplo, uma página de erro gravada no lugar do
        # arquivo) é apagado: assim a próxima execução baixa de novo, em vez de
        # reencontrar o mesmo arquivo defeituoso.
        caminho_do_arquivo_anual.unlink()
        raise ErroDeDownload(
            f"{caminho_do_arquivo_anual.name} não é um arquivo ZIP válido e foi apagado; "
            "execute o download novamente."
        ) from falha


def _extrair_um_arquivo(
    arquivo_anual: zipfile.ZipFile, nome_dentro_do_arquivo: str, destino: Path
) -> None:
    tamanho_descompactado = arquivo_anual.getinfo(nome_dentro_do_arquivo).file_size
    if tamanho_descompactado > TAMANHO_MAXIMO_DO_ARQUIVO_DA_ESTACAO_EM_BYTES:
        raise ErroDeDownload(
            f"O arquivo {destino.name} é maior que o esperado ({tamanho_descompactado} bytes)."
        )
    # Mesma técnica dos downloads: só o arquivo completo recebe o nome final.
    arquivo_parcial = destino.with_name(destino.name + ".parcial")
    with arquivo_anual.open(nome_dentro_do_arquivo) as origem, arquivo_parcial.open("wb") as saida:
        shutil.copyfileobj(origem, saida)
    arquivo_parcial.replace(destino)
