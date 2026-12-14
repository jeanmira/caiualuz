"""Testes da extração do contorno dos conjuntos elétricos da base geográfica (BDGD)."""

import json
import shutil
from pathlib import Path

import numpy as np
import pyogrio.raw
import pytest
import shapely

from caiualuz.configuracao import carregar_configuracao
from caiualuz.download import aneel
from caiualuz.geografia import conjuntos
from caiualuz.geografia.conjuntos import extrair_malha_dos_conjuntos
from caiualuz.linha_de_comando import executar

pytestmark = pytest.mark.integration

NOME_DA_BASE = "Distribuidora_2025-12-31.gdb"


def gravar_base_geografica(pasta: Path) -> Path:
    """Grava uma base no formato da BDGD com dois conjuntos na camada ``CONJ``."""
    poligonos = [
        shapely.MultiPolygon([shapely.box(-53.81234567, -24.8, -53.6, -24.6)]),
        shapely.MultiPolygon([shapely.box(-53.6, -24.8, -53.4, -24.6)]),
    ]
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / NOME_DA_BASE
    pyogrio.raw.write(
        caminho,
        geometry=shapely.to_wkb(np.array(poligonos)),
        field_data=[
            np.array(["15928", "15968"]),
            np.array(["TOLEDO", "CONCORDIA"]),
        ],
        fields=["COD_ID", "NOME"],
        layer="CONJ",
        driver="OpenFileGDB",
        geometry_type="MultiPolygon",
        crs="EPSG:4674",
    )
    return caminho


def compactar_base_geografica(pasta: Path) -> Path:
    gravar_base_geografica(pasta / "origem")
    return Path(shutil.make_archive(str(pasta / "base"), "zip", pasta / "origem"))


def test_extrai_um_poligono_por_conjunto_com_codigo_e_nome(tmp_path: Path) -> None:
    arquivo_compactado = compactar_base_geografica(tmp_path)

    destino = extrair_malha_dos_conjuntos(
        [arquivo_compactado], tmp_path / "saida" / "malha_dos_conjuntos.geojson"
    )

    malha = json.loads(destino.read_text(encoding="utf-8"))
    propriedades = [conjunto["properties"] for conjunto in malha["features"]]
    assert propriedades == [
        {"codigo_do_conjunto": 15928, "nome_do_conjunto": "Toledo"},
        {"codigo_do_conjunto": 15968, "nome_do_conjunto": "Concordia"},
    ]
    assert {conjunto["geometry"]["type"] for conjunto in malha["features"]} == {"MultiPolygon"}


def test_coordenadas_sao_arredondadas_para_o_arquivo_ficar_pequeno(tmp_path: Path) -> None:
    arquivo_compactado = compactar_base_geografica(tmp_path)

    destino = extrair_malha_dos_conjuntos([arquivo_compactado], tmp_path / "malha.geojson")

    malha = json.loads(destino.read_text(encoding="utf-8"))
    longitudes = {ponto[0] for ponto in malha["features"][0]["geometry"]["coordinates"][0][0]}
    assert min(longitudes) == -53.8123


def test_junta_os_conjuntos_de_varias_bases_sem_repetir(tmp_path: Path) -> None:
    primeira_base = compactar_base_geografica(tmp_path / "primeira")
    segunda_base = compactar_base_geografica(tmp_path / "segunda")

    destino = extrair_malha_dos_conjuntos(
        [primeira_base, segunda_base], tmp_path / "malha.geojson", codigos_de_interesse={15968}
    )

    malha = json.loads(destino.read_text(encoding="utf-8"))
    assert [c["properties"]["codigo_do_conjunto"] for c in malha["features"]] == [15968]


def test_arquivo_que_nao_e_uma_base_geografica_gera_erro_claro(tmp_path: Path) -> None:
    arquivo_invalido = tmp_path / "base.zip"
    arquivo_invalido.write_bytes(b"isto nao e um zip")

    with pytest.raises(ValueError, match=r"base\.zip"):
        extrair_malha_dos_conjuntos([arquivo_invalido], tmp_path / "malha.geojson")


def test_configuracao_informa_qual_base_geografica_baixar(
    caminho_da_configuracao_do_projeto: Path,
) -> None:
    configuracao = carregar_configuracao(caminho_da_configuracao_do_projeto)

    base = configuracao.bases_geograficas[0]
    assert base.sigla_da_distribuidora == "COPEL-DIS"
    assert base.data_base.isoformat() == "2025-12-31"
    assert len(configuracao.bases_geograficas) == len(configuracao.distribuidoras)
    assert aneel.endereco_da_base_geografica(base.identificador_do_arquivo).endswith(
        f"/content/items/{base.identificador_do_arquivo}/data"
    )


def test_identificador_fora_do_formato_nao_vira_endereco() -> None:
    with pytest.raises(ValueError, match="identificador"):
        aneel.endereco_da_base_geografica("../outro/arquivo")


def test_comando_conjuntos_baixa_a_base_e_grava_a_malha(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    arquivo_compactado = compactar_base_geografica(tmp_path / "preparo")

    def copiar_em_vez_de_baixar(sessao: object, endereco: str, destino: Path) -> Path:
        destino.parent.mkdir(parents=True, exist_ok=True)
        return Path(shutil.copy(arquivo_compactado, destino))

    monkeypatch.setattr(aneel, "baixar_arquivo", copiar_em_vez_de_baixar)

    codigo_de_saida = executar(
        [
            "conjuntos",
            "--configuracao",
            str(caminho_da_configuracao_do_projeto),
            "--pasta-de-dados",
            str(tmp_path),
        ]
    )

    assert codigo_de_saida == 0
    malha = json.loads(
        (tmp_path / "processed" / "malha_dos_conjuntos.geojson").read_text(encoding="utf-8")
    )
    assert malha["data_base"] == "2025-12-31"
    # As cinco bases da configuração recebem a mesma cópia; conjunto repetido entra uma vez.
    assert [c["properties"]["codigo_do_conjunto"] for c in malha["features"]] == [15928, 15968]


def test_base_que_descompactada_passa_do_teto_e_recusada(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    arquivo_compactado = compactar_base_geografica(tmp_path)
    monkeypatch.setattr(conjuntos, "TAMANHO_MAXIMO_DA_BASE_DESCOMPACTADA_EM_BYTES", 10)

    with pytest.raises(ValueError, match="descompactad"):
        extrair_malha_dos_conjuntos([arquivo_compactado], tmp_path / "malha.geojson")


def test_contorno_que_some_na_simplificacao_fica_de_fora_sem_derrubar_a_extracao() -> None:
    contorno_vazio = shapely.Polygon()
    contorno_normal = shapely.box(-53.8, -24.8, -53.6, -24.6)

    conjuntos_extraidos = conjuntos.montar_conjuntos(
        codigos=[1, 2, 3],
        nomes=["VAZIO", "SEM CONTORNO", "TOLEDO"],
        contornos=[contorno_vazio, None, contorno_normal],
    )

    assert [conjunto["properties"]["codigo_do_conjunto"] for conjunto in conjuntos_extraidos] == [3]
