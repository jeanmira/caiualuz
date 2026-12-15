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
from urllib.parse import urljoin, urlsplit

import requests

registro = logging.getLogger(__name__)

# O portal do INMET encerra a conexão de clientes que não enviam um User-Agent
# parecido com o de um navegador. O texto é genérico de propósito: não
# identifica quem está executando o pipeline.
IDENTIFICACAO_DO_CLIENTE = "Mozilla/5.0 (compatible; pipeline-de-dados-abertos)"

TEMPO_LIMITE_PARA_CONECTAR_EM_SEGUNDOS = 30
# O portal da ANEEL às vezes trava no meio de um arquivo: é melhor recomeçar logo.
TEMPO_LIMITE_SEM_RECEBER_DADOS_EM_SEGUNDOS = 120
TAMANHO_DO_BLOCO_DE_LEITURA_EM_BYTES = 1024 * 1024
PRIMEIRO_CODIGO_DE_ERRO_DO_SERVIDOR = 500
# 408 (tempo esgotado) e 429 (requisições demais) também se resolvem esperando.
CODIGOS_DE_FALHA_PASSAGEIRA_DO_CLIENTE = frozenset({408, 429})

Pausa = Callable[[float], None]


CODIGO_DE_ACESSO_RECUSADO = 403
CODIGO_DE_ENDERECO_INEXISTENTE = 404
PREFIXO_DE_ENDERECO_SEGURO = "https://"
# Domínios das fontes de dados. Um endereço de outro domínio (vindo de um
# catálogo alterado ou de um redirecionamento) é recusado antes de qualquer
# byte ser gravado: o pipeline só lê dados destas quatro origens.
DOMINIOS_PERMITIDOS = frozenset(
    {
        "dadosabertos.aneel.gov.br",
        "portal.inmet.gov.br",
        "servicodados.ibge.gov.br",
        "www.arcgis.com",
    }
)
# O maior arquivo usado (interrupções de um ano) tem cerca de 0,4 GB. O teto
# existe para que um servidor com defeito, ou um endereço trocado no catálogo,
# não encha o disco da máquina que roda a atualização.
TAMANHO_MAXIMO_DE_UM_DOWNLOAD_EM_BYTES = 2 * 1024**3


class ErroDeDownload(RuntimeError):
    """O arquivo ou a consulta não pôde ser obtido."""


class ArquivoNaoPublicado(ErroDeDownload):
    """O servidor respondeu que o endereço não existe (código 404).

    Tem classe própria porque, para o ano em curso, isso é esperado: o arquivo
    ainda não foi publicado. Qualquer outra falha continua sendo erro.
    """


class FonteIndisponivel(ErroDeDownload):
    """A fonte está fora do ar ou recusou o acesso, mesmo depois das novas tentativas.

    Tem classe própria porque não é um defeito do programa: a atualização
    semanal espera e tenta de novo, e mantém os dados que já estão publicados.
    """


class _FalhaPassageira(Exception):
    """Falha que costuma se resolver sozinha, como um 503 ou uma queda de conexão."""


def criar_sessao() -> requests.Session:
    """Cria a sessão HTTP usada em todos os downloads, já identificada.

    Cada resposta de redirecionamento passa por ``_conferir_proximo_salto``
    antes de o requests seguir para o endereço novo.
    """
    sessao = requests.Session()
    sessao.headers["User-Agent"] = IDENTIFICACAO_DO_CLIENTE
    sessao.hooks["response"].append(_conferir_proximo_salto)
    return sessao


def _conferir_proximo_salto(resposta: requests.Response, *_args: Any, **_kwargs: Any) -> None:
    """Recusa um redirecionamento para fora das fontes antes de ele ser seguido.

    Conferir só o endereço final deixaria o requests pedir a um domínio
    qualquer no meio do caminho, e uma cadeia que volta a uma fonte passaria.
    """
    if not resposta.is_redirect:
        return
    proximo = urljoin(resposta.url, resposta.headers.get("Location", ""))
    try:
        _exigir_endereco_seguro(proximo)
        exigir_dominio_permitido(proximo)
    except ErroDeDownload:
        resposta.close()
        raise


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
        FonteIndisponivel: se todas as tentativas falharem ou o acesso for recusado.
        ErroDeDownload: se o pedido não puder ser atendido por outro motivo.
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
        FonteIndisponivel: se todas as tentativas falharem ou o acesso for recusado.
        ErroDeDownload: se o pedido não puder ser atendido por outro motivo.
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
        except (_FalhaPassageira, requests.RequestException) as falha:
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
    raise FonteIndisponivel(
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
        try:
            return resposta.json()
        except ValueError as falha:
            # Em momentos de instabilidade o servidor devolve uma página HTML
            # com código 200 no lugar do JSON.
            raise _FalhaPassageira("a resposta não é um JSON válido") from falha


def _abrir_resposta(
    sessao: requests.Session, endereco: str, parametros: dict[str, str] | None
) -> requests.Response:
    """Abre a resposta sem ler o corpo e separa falhas passageiras de definitivas."""
    _exigir_endereco_seguro(endereco)
    exigir_dominio_permitido(endereco)
    resposta = sessao.get(
        endereco,
        params=parametros,
        stream=True,
        timeout=(
            TEMPO_LIMITE_PARA_CONECTAR_EM_SEGUNDOS,
            TEMPO_LIMITE_SEM_RECEBER_DADOS_EM_SEGUNDOS,
        ),
    )
    falha_passageira = (
        resposta.status_code >= PRIMEIRO_CODIGO_DE_ERRO_DO_SERVIDOR
        or resposta.status_code in CODIGOS_DE_FALHA_PASSAGEIRA_DO_CLIENTE
    )
    if falha_passageira:
        resposta.close()
        raise _FalhaPassageira(f"o servidor respondeu {resposta.status_code}")
    if resposta.status_code == CODIGO_DE_ENDERECO_INEXISTENTE:
        resposta.close()
        raise ArquivoNaoPublicado(f"O servidor não tem o arquivo {endereco}.")
    # O servidor pode redirecionar; o endereço final também precisa ser seguro.
    if not resposta.url.startswith(PREFIXO_DE_ENDERECO_SEGURO):
        resposta.close()
        raise ErroDeDownload(f"{endereco} redirecionou para um endereço sem https.")
    try:
        exigir_dominio_permitido(resposta.url)
    except ErroDeDownload:
        resposta.close()
        raise
    if not resposta.ok:
        resposta.close()
        # Erros 4xx (endereço errado, acesso negado) não mudam com nova tentativa.
        if resposta.status_code == CODIGO_DE_ACESSO_RECUSADO:
            raise FonteIndisponivel(f"O servidor recusou o acesso a {endereco}.")
        raise ErroDeDownload(f"O servidor respondeu {resposta.status_code} para {endereco}.")
    return resposta


def exigir_dominio_permitido(endereco: str) -> None:
    """Recusa endereços fora dos domínios das fontes.

    Compara o nome do servidor já separado pela biblioteca de URLs, e não o
    texto do endereço: "aneel.gov.br.exemplo.org" ou um usuário antes do "@"
    não passam por uma fonte.
    """
    dominio = (urlsplit(endereco).hostname or "").lower()
    if dominio not in DOMINIOS_PERMITIDOS:
        raise ErroDeDownload(
            f"{dominio or endereco} não está entre os domínios das fontes de dados."
        )


def _exigir_endereco_seguro(endereco: str) -> None:
    """Recusa endereços sem criptografia, que permitiriam alterar os dados no caminho."""
    if not endereco.startswith(PREFIXO_DE_ENDERECO_SEGURO):
        raise ErroDeDownload(f"Só são aceitos endereços https; recebido: {endereco}")


def _copia_local_esta_atualizada(destino: Path, resposta: requests.Response) -> bool:
    """Diz se o arquivo local foi gravado depois da última alteração no servidor."""
    data_no_servidor = resposta.headers.get("Last-Modified")
    if not destino.exists() or data_no_servidor is None:
        return False
    try:
        alteracao_no_servidor = parsedate_to_datetime(data_no_servidor)
    except (TypeError, ValueError):
        # Data ilegível: na dúvida, baixa de novo.
        return False
    if alteracao_no_servidor.tzinfo is None:
        alteracao_no_servidor = alteracao_no_servidor.replace(tzinfo=UTC)
    gravacao_local = datetime.fromtimestamp(destino.stat().st_mtime, tz=UTC)
    return gravacao_local >= alteracao_no_servidor


def _gravar_conteudo(resposta: requests.Response, destino: Path) -> None:
    arquivo_parcial = destino.with_name(destino.name + ".parcial")
    try:
        with arquivo_parcial.open("wb") as arquivo:
            bytes_gravados = 0
            for bloco in resposta.iter_content(TAMANHO_DO_BLOCO_DE_LEITURA_EM_BYTES):
                bytes_gravados += len(bloco)
                if bytes_gravados > TAMANHO_MAXIMO_DE_UM_DOWNLOAD_EM_BYTES:
                    raise ErroDeDownload(
                        f"{resposta.url} é maior que o esperado "
                        f"(mais de {TAMANHO_MAXIMO_DE_UM_DOWNLOAD_EM_BYTES} bytes)."
                    )
                arquivo.write(bloco)
        arquivo_parcial.replace(destino)
    except requests.RequestException as falha:
        raise _FalhaPassageira(f"a transferência foi interrompida: {falha}") from falha
    finally:
        # Depois de um download completo o arquivo parcial já foi renomeado e
        # não existe mais; em qualquer falha (rede, disco, interrupção pelo
        # usuário) ele é apagado para não ser confundido com um arquivo bom.
        arquivo_parcial.unlink(missing_ok=True)
