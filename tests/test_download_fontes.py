"""Testes da localização e do download dos arquivos de ANEEL, INMET e IBGE."""

import json
import zipfile
from pathlib import Path

import pytest
import responses

from caiualuz.download import aneel, ibge, inmet
from caiualuz.download.cliente_http import ErroDeDownload, criar_sessao

# Os testes usam o domínio fictício exemplo.test, aceito só aqui.
pytestmark = [pytest.mark.unit, pytest.mark.usefixtures("aceitar_o_dominio_de_teste")]

RESPOSTA_DO_CATALOGO = {
    "success": True,
    "result": {
        "resources": [
            {
                "name": "Dicionário de dados",
                "format": "PDF",
                "url": "https://exemplo.test/dicionario.pdf",
            },
            {
                "name": "interrupcoes-energia-eletrica-2024.parquet",
                "format": "PARQUET",
                "url": "https://exemplo.test/interrupcoes-2024.parquet",
            },
        ]
    },
}


@responses.activate
def test_lista_os_recursos_de_um_conjunto_de_dados() -> None:
    responses.get(aneel.ENDERECO_DA_CONSULTA_DE_CONJUNTO, json=RESPOSTA_DO_CATALOGO)

    recursos = aneel.listar_recursos(criar_sessao(), "interrupcoes")

    assert [recurso.nome for recurso in recursos] == [
        "Dicionário de dados",
        "interrupcoes-energia-eletrica-2024.parquet",
    ]
    assert recursos[1].endereco == "https://exemplo.test/interrupcoes-2024.parquet"


@responses.activate
def test_escolhe_o_recurso_pelo_nome() -> None:
    responses.get(aneel.ENDERECO_DA_CONSULTA_DE_CONJUNTO, json=RESPOSTA_DO_CATALOGO)
    recursos = aneel.listar_recursos(criar_sessao(), "interrupcoes")

    recurso = aneel.escolher_recurso(recursos, "interrupcoes-energia-eletrica-2024.parquet")

    assert recurso.formato == "PARQUET"


@responses.activate
def test_recurso_inexistente_gera_erro_que_cita_o_nome_procurado() -> None:
    responses.get(aneel.ENDERECO_DA_CONSULTA_DE_CONJUNTO, json=RESPOSTA_DO_CATALOGO)
    recursos = aneel.listar_recursos(criar_sessao(), "interrupcoes")

    with pytest.raises(aneel.RecursoNaoEncontrado, match="interrupcoes-energia-eletrica-2031"):
        aneel.escolher_recurso(recursos, "interrupcoes-energia-eletrica-2031.parquet")


def test_nome_do_recurso_de_interrupcoes_inclui_o_ano() -> None:
    assert (
        aneel.nome_do_recurso_de_interrupcoes(2024) == "interrupcoes-energia-eletrica-2024.parquet"
    )


def criar_arquivo_anual_do_inmet(caminho: Path, nomes_dos_arquivos: list[str]) -> Path:
    with zipfile.ZipFile(caminho, "w") as arquivo_compactado:
        for nome in nomes_dos_arquivos:
            arquivo_compactado.writestr(nome, f"conteudo de {nome}")
    return caminho


def test_extrai_o_arquivo_da_estacao_com_nome_fixo(tmp_path: Path) -> None:
    arquivo_anual = criar_arquivo_anual_do_inmet(
        tmp_path / "2024.zip",
        [
            "INMET_S_PR_A820_MAL. CANDIDO RONDON_01-01-2024_A_31-12-2024.CSV",
            "INMET_SE_SP_A701_SAO PAULO_01-01-2024_A_31-12-2024.CSV",
        ],
    )

    [caminho] = inmet.extrair_arquivos_das_estacoes_do_estado(
        arquivo_anual, "PR", 2024, tmp_path / "estacoes"
    )

    assert caminho == tmp_path / "estacoes" / "A820_2024.csv"
    assert "CANDIDO RONDON" in caminho.read_text(encoding="utf-8")


def test_encontra_a_estacao_dentro_de_uma_subpasta_do_arquivo_anual(tmp_path: Path) -> None:
    arquivo_anual = criar_arquivo_anual_do_inmet(
        tmp_path / "2020.zip",
        ["2020/INMET_S_PR_A820_MAL. CANDIDO RONDON_01-01-2020_A_31-12-2020.CSV"],
    )

    [caminho] = inmet.extrair_arquivos_das_estacoes_do_estado(
        arquivo_anual, "PR", 2020, tmp_path / "estacoes"
    )

    assert caminho.exists()


def test_nome_malicioso_dentro_do_arquivo_nao_escapa_da_pasta_de_destino(tmp_path: Path) -> None:
    arquivo_anual = criar_arquivo_anual_do_inmet(
        tmp_path / "2024.zip", ["../../INMET_S_PR_A820_FORA_DA_PASTA.CSV"]
    )
    pasta_de_destino = tmp_path / "interna" / "estacoes"

    [caminho] = inmet.extrair_arquivos_das_estacoes_do_estado(
        arquivo_anual, "PR", 2024, pasta_de_destino
    )

    assert caminho.parent == pasta_de_destino
    assert [arquivo.name for arquivo in tmp_path.iterdir() if arquivo.is_file()] == ["2024.zip"]


def test_arquivo_anual_sem_estacoes_do_estado_nao_extrai_nada(tmp_path: Path) -> None:
    arquivo_anual = criar_arquivo_anual_do_inmet(
        tmp_path / "2024.zip", ["INMET_SE_SP_A701_SAO PAULO_01-01-2024_A_31-12-2024.CSV"]
    )

    extraidos = inmet.extrair_arquivos_das_estacoes_do_estado(
        arquivo_anual, "PR", 2024, tmp_path / "estacoes"
    )

    assert extraidos == []


@responses.activate
def test_baixa_a_malha_dos_municipios_nos_dois_formatos(tmp_path: Path) -> None:
    responses.get(ibge.endereco_da_malha_dos_municipios("41"), json={"type": "qualquer"})

    caminhos = ibge.baixar_malha_dos_municipios(criar_sessao(), "41", tmp_path)

    assert [caminho.name for caminho in caminhos] == [
        ibge.NOME_DA_MALHA_EM_GEOJSON,
        ibge.NOME_DA_MALHA_EM_TOPOJSON,
    ]
    formatos_pedidos = [chamada.request.params["formato"] for chamada in responses.calls]
    assert formatos_pedidos == ["application/vnd.geo+json", "application/json"]


def test_endereco_do_arquivo_anual_do_inmet() -> None:
    assert inmet.endereco_do_arquivo_anual(2024).endswith("/dadoshistoricos/2024.zip")


@responses.activate
def test_baixa_a_populacao_dos_municipios_do_estado(tmp_path: Path) -> None:
    resposta_do_ibge = [{"id": "93", "resultados": []}]
    responses.get(ibge.ENDERECO_DA_POPULACAO_DO_CENSO_2022, json=resposta_do_ibge)

    caminho = ibge.baixar_populacao_dos_municipios(criar_sessao(), "41", tmp_path)

    assert json.loads(caminho.read_text(encoding="utf-8")) == resposta_do_ibge
    assert "N6[N3[41]]" in responses.calls[0].request.params["localidades"]


@responses.activate
def test_baixa_cada_fonte_da_aneel_com_o_nome_do_arquivo_publicado(tmp_path: Path) -> None:
    nomes_dos_recursos = [
        "indicadores-continuidade-coletivos-2020-2029.parquet",
        "indicadores-continuidade-coletivos-compensacao-2020-2029.parquet",
        aneel.RECURSO_DE_LIMITES,
        aneel.RECURSO_DE_MUNICIPIOS,
        aneel.RECURSO_DE_AUTOS_DE_INFRACAO,
        "interrupcoes-energia-eletrica-2024.parquet",
    ]
    recursos = [
        {"name": nome, "format": "X", "url": f"https://exemplo.test/pasta/arquivo-{posicao}.dat"}
        for posicao, nome in enumerate(nomes_dos_recursos)
    ]
    responses.get(
        aneel.ENDERECO_DA_CONSULTA_DE_CONJUNTO,
        json={"success": True, "result": {"resources": recursos}},
    )
    for recurso in recursos:
        responses.get(recurso["url"], body=b"conteudo")

    caminhos = aneel.baixar_fontes_da_aneel(criar_sessao(), tmp_path, anos=[2024])

    assert sorted(caminho.name for caminho in caminhos) == [
        f"arquivo-{posicao}.dat" for posicao in range(6)
    ]


@responses.activate
def test_baixa_o_arquivo_anual_do_inmet(tmp_path: Path) -> None:
    responses.get(inmet.endereco_do_arquivo_anual(2024), body=b"zip")

    caminho = inmet.baixar_arquivo_anual(criar_sessao(), 2024, tmp_path)

    assert caminho == tmp_path / "2024.zip"


@responses.activate
def test_endereco_que_nao_termina_em_nome_de_arquivo_e_recusado(tmp_path: Path) -> None:
    recursos = [
        {"name": nome, "format": "X", "url": "https://exemplo.test/pasta/.."}
        for nome in (
            "indicadores-continuidade-coletivos-2020-2029.parquet",
            "indicadores-continuidade-coletivos-compensacao-2020-2029.parquet",
            aneel.RECURSO_DE_LIMITES,
        )
    ]
    responses.get(
        aneel.ENDERECO_DA_CONSULTA_DE_CONJUNTO,
        json={"success": True, "result": {"resources": recursos}},
    )

    with pytest.raises(ValueError, match="nome de arquivo"):
        aneel.baixar_fontes_da_aneel(criar_sessao(), tmp_path / "aneel", anos=[2024])


def test_arquivo_anual_corrompido_e_apagado_para_ser_baixado_de_novo(tmp_path: Path) -> None:
    arquivo_corrompido = tmp_path / "2024.zip"
    arquivo_corrompido.write_bytes(b"<html>pagina de erro</html>")

    with pytest.raises(ErroDeDownload, match=r"2024\.zip"):
        inmet.extrair_arquivos_das_estacoes_do_estado(
            arquivo_corrompido, "PR", 2024, tmp_path / "estacoes"
        )

    assert not arquivo_corrompido.exists()


def test_codigo_de_estado_invalido_e_recusado(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="dois dígitos"):
        ibge.baixar_populacao_dos_municipios(criar_sessao(), "41]|N6[35", tmp_path)


def test_arquivo_da_estacao_maior_que_o_teto_nao_e_extraido(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    arquivo_anual = criar_arquivo_anual_do_inmet(
        tmp_path / "2024.zip", ["INMET_S_PR_A820_ESTACAO_01-01-2024_A_31-12-2024.CSV"]
    )
    monkeypatch.setattr(inmet, "TAMANHO_MAXIMO_DO_ARQUIVO_DA_ESTACAO_EM_BYTES", 5)

    with pytest.raises(ErroDeDownload, match="maior que o esperado"):
        inmet.extrair_arquivos_das_estacoes_do_estado(
            arquivo_anual, "PR", 2024, tmp_path / "estacoes"
        )

    assert not (tmp_path / "estacoes" / "A820_2024.csv").exists()
