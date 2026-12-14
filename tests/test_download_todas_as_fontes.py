"""Testes da sequência completa de downloads."""

import io
import zipfile
from pathlib import Path

import pytest
import responses

from caiualuz.configuracao import Configuracao, carregar_configuracao
from caiualuz.download import aneel, ibge, inmet
from caiualuz.download.cliente_http import ErroDeDownload, criar_sessao
from caiualuz.download.todas_as_fontes import baixar_todas_as_fontes

# Os testes usam o domínio fictício exemplo.test, aceito só aqui.
pytestmark = [pytest.mark.unit, pytest.mark.usefixtures("aceitar_o_dominio_de_teste")]


@pytest.fixture
def configuracao(caminho_da_configuracao_do_projeto: Path) -> Configuracao:
    return carregar_configuracao(caminho_da_configuracao_do_projeto)


def conteudo_do_arquivo_anual_do_inmet(ano: int) -> bytes:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as arquivo_compactado:
        for estacao in ("S_PR_A820", "S_PR_A807", "SE_SP_A701", "SE_RJ_A652"):
            arquivo_compactado.writestr(f"INMET_{estacao}_NOME_01-01-{ano}_A_31-12-{ano}.CSV", "x")
    return memoria.getvalue()


def simular_ibge_e_aneel(anos_com_interrupcoes_publicadas: list[int]) -> None:
    """Registra respostas para o IBGE e para o catálogo e os arquivos da ANEEL."""
    responses.get(ibge.ENDERECO_DA_POPULACAO_DO_CENSO_2022, json=[])
    responses.get(ibge.endereco_da_malha_dos_municipios("41"), json={})
    nomes_dos_recursos = [
        "indicadores-continuidade-coletivos-2020-2029.parquet",
        "indicadores-continuidade-coletivos-compensacao-2020-2029.parquet",
        aneel.RECURSO_DE_LIMITES,
        aneel.RECURSO_DE_MUNICIPIOS,
        aneel.RECURSO_DE_AUTOS_DE_INFRACAO,
        *[aneel.nome_do_recurso_de_interrupcoes(ano) for ano in anos_com_interrupcoes_publicadas],
    ]
    recursos = [
        {"name": nome, "format": "X", "url": f"https://exemplo.test/arquivo-{posicao}.dat"}
        for posicao, nome in enumerate(nomes_dos_recursos)
    ]
    responses.get(
        aneel.ENDERECO_DA_CONSULTA_DE_CONJUNTO,
        json={"success": True, "result": {"resources": recursos}},
    )
    for recurso in recursos:
        responses.get(recurso["url"], body=b"conteudo")


@responses.activate
def test_baixa_as_tres_fontes_e_extrai_as_estacoes_do_estado_e_dos_vizinhos(
    tmp_path: Path, configuracao: Configuracao
) -> None:
    """A estação mais próxima de um município de fronteira pode ficar em SC, SP ou MS."""
    simular_ibge_e_aneel(anos_com_interrupcoes_publicadas=[2020, 2021])
    for ano in (2020, 2021):
        responses.get(
            inmet.endereco_do_arquivo_anual(ano), body=conteudo_do_arquivo_anual_do_inmet(ano)
        )

    baixar_todas_as_fontes(criar_sessao(), configuracao, tmp_path, ultimo_ano=2021)

    assert (tmp_path / "ibge" / ibge.NOME_DO_ARQUIVO_DE_POPULACAO).exists()
    assert (tmp_path / "ibge" / ibge.NOME_DA_MALHA_EM_TOPOJSON).exists()
    # A701 é de SP (vizinho); A652, do RJ, fica de fora.
    assert sorted(arquivo.name for arquivo in (tmp_path / "inmet" / "estacoes").iterdir()) == [
        "A701_2020.csv",
        "A701_2021.csv",
        "A807_2020.csv",
        "A807_2021.csv",
        "A820_2020.csv",
        "A820_2021.csv",
    ]
    assert len(list((tmp_path / "aneel").iterdir())) == 7


@responses.activate
def test_ano_em_curso_ainda_nao_publicado_nao_interrompe_o_download(
    tmp_path: Path, configuracao: Configuracao
) -> None:
    simular_ibge_e_aneel(anos_com_interrupcoes_publicadas=[2020])
    responses.get(
        inmet.endereco_do_arquivo_anual(2020), body=conteudo_do_arquivo_anual_do_inmet(2020)
    )
    responses.get(inmet.endereco_do_arquivo_anual(2021), status=404)

    baixar_todas_as_fontes(criar_sessao(), configuracao, tmp_path, ultimo_ano=2021)

    assert sorted(arquivo.name for arquivo in (tmp_path / "inmet" / "estacoes").iterdir()) == [
        "A701_2020.csv",
        "A807_2020.csv",
        "A820_2020.csv",
    ]


@responses.activate
def test_ano_antigo_ausente_interrompe_o_download(
    tmp_path: Path, configuracao: Configuracao
) -> None:
    simular_ibge_e_aneel(anos_com_interrupcoes_publicadas=[2020, 2021])
    responses.get(inmet.endereco_do_arquivo_anual(2020), status=404)

    with pytest.raises(ErroDeDownload):
        baixar_todas_as_fontes(criar_sessao(), configuracao, tmp_path, ultimo_ano=2021)


@responses.activate
def test_falha_do_servidor_no_ano_em_curso_interrompe_o_download(
    tmp_path: Path, configuracao: Configuracao, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Só "ainda não publicado" é tolerado; servidor fora do ar não pode virar dado faltante."""
    simular_ibge_e_aneel(anos_com_interrupcoes_publicadas=[2020])

    def falhar_por_servidor_fora_do_ar(sessao: object, ano: int, pasta: Path) -> Path:
        raise ErroDeDownload("Não foi possível baixar depois de 5 tentativas.")

    monkeypatch.setattr(inmet, "baixar_arquivo_anual", falhar_por_servidor_fora_do_ar)

    with pytest.raises(ErroDeDownload):
        baixar_todas_as_fontes(criar_sessao(), configuracao, tmp_path, ultimo_ano=2020)
