"""Requisições HTTP com novas tentativas, usadas por todos os downloads.

Os servidores de dados abertos respondem ``503`` com alguma frequência e os
arquivos chegam a centenas de megabytes. Por isso todo download:

- tenta de novo, com espera crescente, quando a falha é passageira;
- grava primeiro em um arquivo ``.parcial`` e só troca o nome ao terminar, para
  que um download interrompido nunca seja confundido com um arquivo completo;
- é pulado quando a cópia local já é mais recente que a do servidor.
"""

import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

import requests

registro = logging.getLogger(__name__)

# O portal do INMET encerra a conexão de clientes que não enviam um User-Agent
# parecido com o de um navegador. O texto é genérico de propósito: não
# identifica quem está executando o pipeline.
IDENTIFICACAO_DO_CLIENTE = "Mozilla/5.0 (compatible; pipeline-de-dados-abertos)"

TEMPO_LIMITE_PARA_CONECTAR_EM_SEGUNDOS = 30
TEMPO_LIMITE_SEM_RECEBER_DADOS_EM_SEGUNDOS = 300
TAMANHO_DO_BLOCO_DE_LEITURA_EM_BYTES = 1024 * 1024
PRIMEIRO_CODIGO_DE_ERRO_DO_SERVIDOR = 500

Pausa = Callable[[float], None]


class ErroDeDownload(RuntimeError):
    """O arquivo ou a consulta não pôde ser obtido."""


class _FalhaPassageira(Exception):
    """Falha que costuma se resolver sozinha, como um 503 ou uma queda de conexão."""


def criar_sessao() -> requests.Session:
    """Cria a sessão HTTP usada em todos os downloads, já identificada."""
    sessao = requests.Session()
    sessao.headers["User-Agent"] = IDENTIFICACAO_DO_CLIENTE
    return sessao


def baixar_arquivo(
    sessao: requests.Session,
    endereco: str,
    destino: Path,
    *,
    quantidade_de_tentativas: int = 5,
    espera_inicial_em_segundos: float = 2.0,
    esperar: Pausa = time.sleep,
) -> Path:
    """Baixa ``endereco`` para ``destino`` e devolve o caminho gravado.

    Raises:
        ErroDeDownload: se o servidor recusar o pedido ou se todas as
            tentativas falharem.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    return _executar_com_novas_tentativas(
        lambda: _baixar_uma_vez(sessao, endereco, destino),
        endereco,
        quantidade_de_tentativas,
        espera_inicial_em_segundos,
        esperar,
    )


def buscar_json(
    sessao: requests.Session,
    endereco: str,
    parametros: dict[str, str] | None = None,
    *,
    quantidade_de_tentativas: int = 5,
    espera_inicial_em_segundos: float = 2.0,
    esperar: Pausa = time.sleep,
) -> Any:
    """Faz uma consulta e devolve a resposta JSON já convertida.

    Raises:
        ErroDeDownload: se o servidor recusar o pedido ou se todas as
            tentativas falharem.
    """
    return _executar_com_novas_tentativas(
        lambda: _buscar_json_uma_vez(sessao, endereco, parametros),
        endereco,
        quantidade_de_tentativas,
        espera_inicial_em_segundos,
        esperar,
    )


def _executar_com_novas_tentativas[Resultado](
    operacao: Callable[[], Resultado],
    endereco: str,
    quantidade_de_tentativas: int,
    espera_inicial_em_segundos: float,
    esperar: Pausa,
) -> Resultado:
    """Repete ``operacao`` enquanto a falha for passageira, dobrando a espera a cada vez."""
    ultima_falha: Exception | None = None
    for numero_da_tentativa in range(1, quantidade_de_tentativas + 1):
        try:
            return operacao()
        except (_FalhaPassageira, requests.ConnectionError, requests.Timeout) as falha:
            ultima_falha = falha
            registro.warning(
                "Tentativa %d de %d falhou para %s: %s",
                numero_da_tentativa,
                quantidade_de_tentativas,
                endereco,
                falha,
            )
            if numero_da_tentativa < quantidade_de_tentativas:
                esperar(espera_inicial_em_segundos * 2 ** (numero_da_tentativa - 1))
    raise ErroDeDownload(
        f"Não foi possível obter {endereco} após {quantidade_de_tentativas} tentativas."
    ) from ultima_falha


def _baixar_uma_vez(sessao: requests.Session, endereco: str, destino: Path) -> Path:
    with _abrir_resposta(sessao, endereco, parametros=None) as resposta:
        if _copia_local_esta_atualizada(destino, resposta):
            registro.info("Já atualizado, download pulado: %s", destino.name)
            return destino
        _gravar_conteudo(resposta, destino)
    registro.info("Baixado: %s", destino.name)
    return destino


def _buscar_json_uma_vez(
    sessao: requests.Session, endereco: str, parametros: dict[str, str] | None
) -> Any:
    with _abrir_resposta(sessao, endereco, parametros) as resposta:
        return resposta.json()


def _abrir_resposta(
    sessao: requests.Session, endereco: str, parametros: dict[str, str] | None
) -> requests.Response:
    """Abre a resposta sem ler o corpo e separa falhas passageiras de definitivas."""
    resposta = sessao.get(
        endereco,
        params=parametros,
        stream=True,
        timeout=(
            TEMPO_LIMITE_PARA_CONECTAR_EM_SEGUNDOS,
            TEMPO_LIMITE_SEM_RECEBER_DADOS_EM_SEGUNDOS,
        ),
    )
    if resposta.status_code >= PRIMEIRO_CODIGO_DE_ERRO_DO_SERVIDOR:
        resposta.close()
        raise _FalhaPassageira(f"o servidor respondeu {resposta.status_code}")
    if not resposta.ok:
        resposta.close()
        # Erros 4xx (endereço errado, acesso negado) não mudam com nova tentativa.
        raise ErroDeDownload(f"O servidor respondeu {resposta.status_code} para {endereco}.")
    return resposta


def _copia_local_esta_atualizada(destino: Path, resposta: requests.Response) -> bool:
    """Diz se o arquivo local foi gravado depois da última alteração no servidor."""
    data_no_servidor = resposta.headers.get("Last-Modified")
    if not destino.exists() or data_no_servidor is None:
        return False
    alteracao_no_servidor = parsedate_to_datetime(data_no_servidor)
    gravacao_local = datetime.fromtimestamp(destino.stat().st_mtime, tz=UTC)
    return gravacao_local >= alteracao_no_servidor


def _gravar_conteudo(resposta: requests.Response, destino: Path) -> None:
    arquivo_parcial = destino.with_name(destino.name + ".parcial")
    try:
        with arquivo_parcial.open("wb") as arquivo:
            for bloco in resposta.iter_content(TAMANHO_DO_BLOCO_DE_LEITURA_EM_BYTES):
                arquivo.write(bloco)
    except requests.RequestException as falha:
        arquivo_parcial.unlink(missing_ok=True)
        raise _FalhaPassageira(f"a transferência foi interrompida: {falha}") from falha
    arquivo_parcial.replace(destino)
