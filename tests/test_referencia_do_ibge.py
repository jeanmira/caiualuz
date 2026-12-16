"""Testes da cópia local do IBGE: integridade, uso sem rede e renovação."""

import json
import re
import socket
from datetime import date
from pathlib import Path

import pytest
import responses

import amostras
from caiualuz.configuracao import carregar_configuracao
from caiualuz.download import ibge, inmet
from caiualuz.download.cliente_http import criar_sessao
from caiualuz.download.todas_as_fontes import baixar_todas_as_fontes
from caiualuz.limpeza.municipios import ler_nomes_dos_municipios
from caiualuz.linha_de_comando import executar
from caiualuz.referencia import NOME_DO_REGISTRO_DA_FONTE, calcular_sha256, localizar_pasta_do_ibge

RAIZ = Path(__file__).resolve().parent.parent
COPIA_DO_IBGE = RAIZ / "data" / "referencia" / "ibge"
LINHA_DE_ARQUIVO = re.compile(r"^\| `([^`]+)` \| <https://[^>]+> \| `([0-9a-f]{64})` \|$", re.M)
MUNICIPIOS_DO_PARANA = 399
TAMANHO_MAXIMO_DA_COPIA_EM_BYTES = 20 * 1000 * 1000


def ler_hashes_do_registro(pasta: Path) -> dict[str, str]:
    registro = (pasta / NOME_DO_REGISTRO_DA_FONTE).read_text(encoding="utf-8")
    return dict(LINHA_DE_ARQUIVO.findall(registro))


@pytest.mark.unit
def test_cada_arquivo_da_copia_tem_o_hash_registrado_no_fonte_md() -> None:
    arquivos = [a for a in COPIA_DO_IBGE.iterdir() if a.name != NOME_DO_REGISTRO_DA_FONTE]

    assert len(arquivos) == 3
    assert ler_hashes_do_registro(COPIA_DO_IBGE) == {a.name: calcular_sha256(a) for a in arquivos}
    assert sum(a.stat().st_size for a in arquivos) < TAMANHO_MAXIMO_DA_COPIA_EM_BYTES


@pytest.mark.unit
def test_a_copia_tem_os_399_municipios_na_lista_e_na_malha() -> None:
    codigos = set(ler_nomes_dos_municipios(COPIA_DO_IBGE / ibge.NOME_DO_ARQUIVO_DE_POPULACAO))
    malha = json.loads((COPIA_DO_IBGE / ibge.NOME_DA_MALHA_EM_GEOJSON).read_text(encoding="utf-8"))

    assert len(codigos) == MUNICIPIOS_DO_PARANA
    assert {forma["properties"]["codarea"] for forma in malha["features"]} == codigos


@responses.activate
@pytest.mark.unit
def test_baixar_as_fontes_nao_pede_nada_ao_ibge(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    configuracao = carregar_configuracao(caminho_da_configuracao_do_projeto)
    monkeypatch.setattr(inmet, "baixar_arquivo_anual", lambda *_args: tmp_path / "x.zip")
    monkeypatch.setattr(inmet, "extrair_arquivos_das_estacoes_do_estado", lambda *_args: [])
    monkeypatch.setattr("caiualuz.download.aneel.baixar_fontes_da_aneel", lambda *_args: [])

    # Sem nenhuma resposta simulada, qualquer pedido ao IBGE falharia aqui.
    baixar_todas_as_fontes(criar_sessao(), configuracao, tmp_path / "raw", ultimo_ano=2020)

    assert len(responses.calls) == 0


@pytest.mark.integration
def test_pipeline_processa_sem_acesso_a_internet(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")

    def sem_rede(*_args: object, **_kwargs: object) -> None:
        raise OSError("sem acesso à internet")

    monkeypatch.setattr(socket.socket, "connect", sem_rede)

    codigo = executar(
        [
            "processar",
            "--configuracao",
            str(caminho_da_configuracao_do_projeto),
            "--pasta-de-dados",
            str(tmp_path),
        ]
    )

    assert codigo == 0
    assert (tmp_path / "processed" / ibge.NOME_DA_MALHA_EM_TOPOJSON).exists()


@responses.activate
@pytest.mark.unit
def test_comando_de_atualizar_renova_os_arquivos_e_o_registro(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path
) -> None:
    responses.get(ibge.ENDERECO_DA_POPULACAO_DO_CENSO_2022, json=[])
    responses.get(ibge.endereco_da_malha_dos_municipios("41"), json={"type": "qualquer"})

    codigo = executar(
        [
            "atualizar-ibge",
            "--configuracao",
            str(caminho_da_configuracao_do_projeto),
            "--pasta-de-dados",
            str(tmp_path),
        ]
    )

    pasta = localizar_pasta_do_ibge(tmp_path / "raw")
    registrados = ler_hashes_do_registro(pasta)
    assert codigo == 0
    assert len(registrados) == 3
    assert all(calcular_sha256(pasta / nome) == resumo for nome, resumo in registrados.items())
    assert f"{date.today():%d/%m/%Y}" in (pasta / NOME_DO_REGISTRO_DA_FONTE).read_text("utf-8")
