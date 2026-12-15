"""Testes do download de arquivos com novas tentativas."""

import re
from pathlib import Path

import pytest
import responses

from caiualuz.download import cliente_http
from caiualuz.download.cliente_http import (
    ArquivoNaoPublicado,
    ErroDeDownload,
    FonteIndisponivel,
    baixar_arquivo,
    buscar_json,
    criar_sessao,
)

# Os testes usam o domínio fictício exemplo.test, aceito só aqui.
pytestmark = [pytest.mark.unit, pytest.mark.usefixtures("aceitar_o_dominio_de_teste")]

ENDERECO = "https://exemplo.test/arquivo.parquet"


def nao_esperar(_segundos: float) -> None:
    """Substitui a pausa entre tentativas para o teste não demorar."""


@responses.activate
def test_baixa_o_conteudo_para_o_destino(tmp_path: Path) -> None:
    responses.get(ENDERECO, body=b"conteudo")
    destino = tmp_path / "pasta" / "arquivo.parquet"

    caminho = baixar_arquivo(criar_sessao(), ENDERECO, destino)

    assert caminho.read_bytes() == b"conteudo"


@responses.activate
def test_tenta_de_novo_quando_o_servidor_responde_503(tmp_path: Path) -> None:
    responses.get(ENDERECO, status=503)
    responses.get(ENDERECO, status=503)
    responses.get(ENDERECO, body=b"conteudo")
    destino = tmp_path / "arquivo.parquet"

    baixar_arquivo(criar_sessao(), ENDERECO, destino, esperar=nao_esperar)

    assert destino.read_bytes() == b"conteudo"
    assert len(responses.calls) == 3


@responses.activate
def test_desiste_depois_do_numero_maximo_de_tentativas(tmp_path: Path) -> None:
    responses.get(ENDERECO, status=503)
    destino = tmp_path / "arquivo.parquet"

    with pytest.raises(ErroDeDownload, match=r"exemplo\.test"):
        baixar_arquivo(
            criar_sessao(), ENDERECO, destino, quantidade_de_tentativas=3, esperar=nao_esperar
        )

    assert len(responses.calls) == 3


@responses.activate
def test_falha_nao_deixa_arquivo_incompleto_para_tras(tmp_path: Path) -> None:
    responses.get(ENDERECO, status=503)
    destino = tmp_path / "arquivo.parquet"

    with pytest.raises(ErroDeDownload):
        baixar_arquivo(
            criar_sessao(), ENDERECO, destino, quantidade_de_tentativas=2, esperar=nao_esperar
        )

    assert list(tmp_path.iterdir()) == []


@responses.activate
def test_erro_404_nao_e_tentado_de_novo(tmp_path: Path) -> None:
    responses.get(ENDERECO, status=404)

    with pytest.raises(ErroDeDownload):
        baixar_arquivo(criar_sessao(), ENDERECO, tmp_path / "arquivo", esperar=nao_esperar)

    assert len(responses.calls) == 1


@responses.activate
def test_nao_baixa_de_novo_arquivo_que_ja_esta_atualizado(tmp_path: Path) -> None:
    destino = tmp_path / "arquivo.parquet"
    destino.write_bytes(b"conteudo antigo")
    responses.get(
        ENDERECO,
        body=b"conteudo novo!!",
        headers={"Last-Modified": "Mon, 01 Jan 2001 00:00:00 GMT"},
    )

    baixar_arquivo(criar_sessao(), ENDERECO, destino)

    assert destino.read_bytes() == b"conteudo antigo"


@responses.activate
def test_baixa_de_novo_quando_o_arquivo_remoto_e_mais_recente(tmp_path: Path) -> None:
    destino = tmp_path / "arquivo.parquet"
    destino.write_bytes(b"conteudo antigo")
    responses.get(
        ENDERECO,
        body=b"conteudo novo!!",
        headers={"Last-Modified": "Fri, 01 Jan 2100 00:00:00 GMT"},
    )

    baixar_arquivo(criar_sessao(), ENDERECO, destino)

    assert destino.read_bytes() == b"conteudo novo!!"


@responses.activate
def test_toda_requisicao_se_identifica_com_user_agent(tmp_path: Path) -> None:
    responses.get(ENDERECO, body=b"conteudo")

    baixar_arquivo(criar_sessao(), ENDERECO, tmp_path / "arquivo")

    assert responses.calls[0].request.headers["User-Agent"].startswith("Mozilla/5.0")


@pytest.mark.parametrize("situacao", [403, 429, 503])
@responses.activate
def test_fonte_fora_do_ar_ou_que_recusa_o_acesso_tem_erro_proprio(
    tmp_path: Path, situacao: int
) -> None:
    """A atualização semanal trata esse erro como problema da fonte, e não do programa."""
    responses.get(ENDERECO, status=situacao)

    with pytest.raises(FonteIndisponivel):
        baixar_arquivo(criar_sessao(), ENDERECO, tmp_path / "a.zip", esperar=nao_esperar)


@responses.activate
def test_busca_json_com_nova_tentativa() -> None:
    responses.get("https://exemplo.test/api", status=503)
    responses.get("https://exemplo.test/api", json={"success": True})

    conteudo = buscar_json(criar_sessao(), "https://exemplo.test/api", esperar=nao_esperar)

    assert conteudo == {"success": True}


@responses.activate
def test_excesso_de_requisicoes_e_tentado_de_novo(tmp_path: Path) -> None:
    responses.get(ENDERECO, status=429)
    responses.get(ENDERECO, body=b"conteudo")

    baixar_arquivo(criar_sessao(), ENDERECO, tmp_path / "arquivo", esperar=nao_esperar)

    assert len(responses.calls) == 2


@responses.activate
def test_resposta_que_nao_e_json_e_tentada_de_novo() -> None:
    responses.get("https://exemplo.test/api", body="<html>em manutenção</html>")
    responses.get("https://exemplo.test/api", json={"success": True})

    conteudo = buscar_json(criar_sessao(), "https://exemplo.test/api", esperar=nao_esperar)

    assert conteudo == {"success": True}


@responses.activate
def test_data_de_alteracao_ilegivel_no_servidor_leva_a_baixar_de_novo(tmp_path: Path) -> None:
    destino = tmp_path / "arquivo.parquet"
    destino.write_bytes(b"conteudo antigo")
    responses.get(ENDERECO, body=b"conteudo novo", headers={"Last-Modified": "ontem"})

    baixar_arquivo(criar_sessao(), ENDERECO, destino)

    assert destino.read_bytes() == b"conteudo novo"


@responses.activate
def test_arquivo_inexistente_no_servidor_tem_erro_proprio(tmp_path: Path) -> None:
    responses.get("https://exemplo.test/ainda-nao-publicado.zip", status=404)

    with pytest.raises(ArquivoNaoPublicado):
        baixar_arquivo(
            criar_sessao(), "https://exemplo.test/ainda-nao-publicado.zip", tmp_path / "a.zip"
        )


def test_endereco_fora_dos_dominios_das_fontes_e_recusado_antes_de_qualquer_requisicao(
    tmp_path: Path,
) -> None:
    with pytest.raises(
        ErroDeDownload, match=re.escape("dados.exemplo.org não está entre os domínios")
    ):
        baixar_arquivo(criar_sessao(), "https://dados.exemplo.org/a.csv", tmp_path / "a.csv")


@pytest.mark.parametrize(
    "endereco",
    [
        "https://dadosabertos.aneel.gov.br/dataset/x/resource/y/download/a.csv",
        "https://portal.inmet.gov.br/uploads/dadoshistoricos/2025.zip",
        "https://servicodados.ibge.gov.br/api/v4/malhas/estados/41",
        "https://www.arcgis.com/sharing/rest/content/items/abc/data",
    ],
)
def test_os_dominios_das_quatro_fontes_sao_aceitos(endereco: str) -> None:
    cliente_http.exigir_dominio_permitido(endereco)


def test_dominio_parecido_com_o_de_uma_fonte_nao_e_aceito() -> None:
    for endereco in (
        "https://dadosabertos.aneel.gov.br.exemplo.org/a.csv",
        "https://exemplo.org/?https://dadosabertos.aneel.gov.br",
        "https://usuario@exemplo.org/portal.inmet.gov.br",
    ):
        with pytest.raises(ErroDeDownload, match="não está entre os domínios"):
            cliente_http.exigir_dominio_permitido(endereco)


@responses.activate
def test_salto_intermediario_para_fora_dos_dominios_nao_chega_a_ser_pedido(tmp_path: Path) -> None:
    """Uma cadeia que passa por fora e volta a uma fonte é recusada no primeiro salto."""
    responses.get(ENDERECO, status=302, headers={"Location": "https://fora.exemplo.org/x"})
    responses.get(
        "https://fora.exemplo.org/x", status=302, headers={"Location": "https://exemplo.test/final"}
    )
    responses.get("https://exemplo.test/final", body=b"x")

    with pytest.raises(
        ErroDeDownload, match=re.escape("fora.exemplo.org não está entre os domínios")
    ):
        baixar_arquivo(criar_sessao(), ENDERECO, tmp_path / "a.parquet", esperar=nao_esperar)

    assert [chamada.request.url for chamada in responses.calls] == [ENDERECO]


@responses.activate
def test_redirecionamento_para_fora_dos_dominios_e_recusado(tmp_path: Path) -> None:
    responses.get(
        ENDERECO, status=302, headers={"Location": "https://outro.exemplo.org/arquivo.parquet"}
    )
    responses.get("https://outro.exemplo.org/arquivo.parquet", body=b"x")

    with pytest.raises(
        ErroDeDownload, match=re.escape("outro.exemplo.org não está entre os domínios")
    ):
        baixar_arquivo(criar_sessao(), ENDERECO, tmp_path / "a.parquet", esperar=nao_esperar)

    assert list(tmp_path.iterdir()) == []


def test_endereco_sem_https_e_recusado_antes_de_qualquer_requisicao(tmp_path: Path) -> None:
    with pytest.raises(ErroDeDownload, match="https"):
        baixar_arquivo(criar_sessao(), "http://exemplo.test/arquivo.csv", tmp_path / "a.csv")


@responses.activate
def test_download_maior_que_o_teto_e_interrompido_sem_deixar_arquivo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cliente_http, "TAMANHO_MAXIMO_DE_UM_DOWNLOAD_EM_BYTES", 10)
    responses.get("https://exemplo.test/enorme.csv", body=b"x" * 50)

    with pytest.raises(ErroDeDownload, match="maior que o esperado"):
        baixar_arquivo(criar_sessao(), "https://exemplo.test/enorme.csv", tmp_path / "enorme.csv")

    assert list(tmp_path.iterdir()) == []
