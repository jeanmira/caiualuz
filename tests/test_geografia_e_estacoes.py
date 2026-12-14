"""Testes da localização dos municípios e da escolha das estações meteorológicas."""

import json
import zipfile
from pathlib import Path

import pytest

from caiualuz.configuracao import EscolhaDeEstacoes
from caiualuz.download import inmet
from caiualuz.geografia.municipios import (
    Coordenadas,
    calcular_distancia_em_quilometros,
    escolher_estacoes_proximas,
    ler_centros_dos_municipios,
)
from caiualuz.limpeza.estacoes import EstacaoMeteorologica, ler_identificacao_da_estacao
from caiualuz.limpeza.textos import montar_endereco_da_pagina

pytestmark = pytest.mark.unit

CENTRO_DE_TOLEDO = Coordenadas(latitude=-24.72, longitude=-53.74)
ESTACOES = (
    EstacaoMeteorologica("A820", "Marechal Cândido Rondon", -24.53, -54.02),
    EstacaoMeteorologica("A825", "Goioerê", -24.16, -53.03),
    EstacaoMeteorologica("A807", "Curitiba", -25.45, -49.23),
)


def escolha(quantidade_maxima: int = 3, distancia_maxima: float = 100.0) -> EscolhaDeEstacoes:
    return EscolhaDeEstacoes(
        unidades_federativas=("PR", "SC", "SP", "MS"),
        quantidade_maxima_por_municipio=quantidade_maxima,
        distancia_maxima_em_quilometros=distancia_maxima,
        definidas_por_municipio={},
    )


def test_le_a_identificacao_da_estacao_no_inicio_do_arquivo(tmp_path: Path) -> None:
    caminho = tmp_path / "A820_2024.csv"
    caminho.write_text(
        "REGIAO:;S\nUF:;PR\nESTACAO:;MAL. CANDIDO RONDON\nCODIGO (WMO):;A820\n"
        "LATITUDE:;-24,53333333\nLONGITUDE:;-54,01916666\nALTITUDE:;392,42\n"
        "DATA DE FUNDACAO:;13/11/06\nData;Hora UTC;PRECIPITACAO\n",
        encoding="latin-1",
    )

    estacao = ler_identificacao_da_estacao(caminho)

    assert estacao.codigo_inmet == "A820"
    assert estacao.nome == "Mal. Candido Rondon"
    # Estações de SC, SP e MS também entram; a página mostra o estado de cada uma.
    assert estacao.sigla_da_unidade_federativa == "PR"
    assert estacao.latitude == pytest.approx(-24.5333, abs=1e-4)
    assert estacao.longitude == pytest.approx(-54.0192, abs=1e-4)


def test_arquivo_sem_coordenadas_e_recusado_com_o_nome_do_arquivo(tmp_path: Path) -> None:
    caminho = tmp_path / "A999_2024.csv"
    caminho.write_text("REGIAO:;S\nUF:;PR\nESTACAO:;X\nCODIGO (WMO):;A999\n", encoding="latin-1")

    with pytest.raises(ValueError, match="A999_2024"):
        ler_identificacao_da_estacao(caminho)


def test_extrai_todas_as_estacoes_do_estado_e_so_elas(tmp_path: Path) -> None:
    arquivo_anual = tmp_path / "2024.zip"
    with zipfile.ZipFile(arquivo_anual, "w") as arquivo_compactado:
        for nome in (
            "2024/INMET_S_PR_A820_MAL. CANDIDO RONDON_01-01-2024_A_31-12-2024.CSV",
            "2024/INMET_S_PR_A807_CURITIBA_01-01-2024_A_31-12-2024.CSV",
            "2024/INMET_S_SC_A806_FLORIANOPOLIS_01-01-2024_A_31-12-2024.CSV",
        ):
            arquivo_compactado.writestr(nome, "conteudo")

    extraidos = inmet.extrair_arquivos_das_estacoes_do_estado(
        arquivo_anual, "PR", 2024, tmp_path / "estacoes"
    )

    assert sorted(caminho.name for caminho in extraidos) == ["A807_2024.csv", "A820_2024.csv"]


def test_centro_do_municipio_fica_dentro_do_poligono(tmp_path: Path) -> None:
    quadrado = [[[-54.0, -25.0], [-53.0, -25.0], [-53.0, -24.0], [-54.0, -24.0], [-54.0, -25.0]]]
    malha = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"codarea": "4127700"},
                "geometry": {"type": "Polygon", "coordinates": quadrado},
            }
        ],
    }
    caminho = tmp_path / "malha.geojson"
    caminho.write_text(json.dumps(malha), encoding="utf-8")

    centros = ler_centros_dos_municipios(caminho)

    assert centros["4127700"].latitude == pytest.approx(-24.5)
    assert centros["4127700"].longitude == pytest.approx(-53.5)


def test_distancia_entre_toledo_e_a_estacao_de_rondon_e_de_cerca_de_35_quilometros() -> None:
    estacao = ESTACOES[0]

    distancia = calcular_distancia_em_quilometros(
        CENTRO_DE_TOLEDO, Coordenadas(estacao.latitude, estacao.longitude)
    )

    assert distancia == pytest.approx(35, abs=3)


def test_estacoes_vem_da_mais_proxima_para_a_mais_distante_dentro_do_raio() -> None:
    proximas = escolher_estacoes_proximas(CENTRO_DE_TOLEDO, ESTACOES, escolha())

    # Curitiba fica a mais de 400 km e não serve de alternativa.
    assert [estacao.codigo_inmet for estacao in proximas] == ["A820", "A825"]
    assert proximas[0].distancia_em_quilometros < proximas[1].distancia_em_quilometros


def test_a_estacao_mais_proxima_entra_mesmo_alem_da_distancia_maxima() -> None:
    proximas = escolher_estacoes_proximas(CENTRO_DE_TOLEDO, ESTACOES, escolha(distancia_maxima=10))

    assert [estacao.codigo_inmet for estacao in proximas] == ["A820"]


def test_quantidade_maxima_limita_as_alternativas() -> None:
    proximas = escolher_estacoes_proximas(
        CENTRO_DE_TOLEDO, ESTACOES, escolha(quantidade_maxima=1, distancia_maxima=1000)
    )

    assert [estacao.codigo_inmet for estacao in proximas] == ["A820"]


def test_estacoes_definidas_a_mao_valem_na_ordem_informada() -> None:
    proximas = escolher_estacoes_proximas(
        CENTRO_DE_TOLEDO, ESTACOES, escolha(), codigos_definidos=("A807", "A820")
    )

    assert [estacao.codigo_inmet for estacao in proximas] == ["A807", "A820"]


def test_estacao_definida_a_mao_que_nao_existe_e_recusada() -> None:
    with pytest.raises(ValueError, match="A111"):
        escolher_estacoes_proximas(
            CENTRO_DE_TOLEDO, ESTACOES, escolha(), codigos_definidos=("A111",)
        )


@pytest.mark.parametrize(
    ("nome", "endereco_esperado"),
    [
        ("Toledo", "toledo"),
        ("São José dos Pinhais", "sao-jose-dos-pinhais"),
        ("Diamante D'Oeste", "diamante-d-oeste"),
        ("Pérola d'Oeste", "perola-d-oeste"),
    ],
)
def test_endereco_da_pagina_usa_so_minusculas_numeros_e_hifen(
    nome: str, endereco_esperado: str
) -> None:
    assert montar_endereco_da_pagina(nome) == endereco_esperado
