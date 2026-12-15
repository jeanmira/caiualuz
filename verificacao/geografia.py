"""Municípios do IBGE, centro de cada um e escolha das estações meteorológicas.

O centro é o centroide de área do município inteiro (todos os polígonos,
descontados os buracos), calculado em graus. É uma definição independente da
do pipeline, que usa só o maior polígono; a escolha das estações só muda se
os dois centros ficarem em lados diferentes de uma distância de corte.
"""

import json
import math
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

RAIO_MEDIO_DA_TERRA_EM_QUILOMETROS = 6371.0


@dataclass(frozen=True)
class Estacao:
    """Estação automática do INMET com a posição do arquivo mais recente."""

    codigo: str
    nome: str
    sigla_da_unidade_federativa: str
    latitude: float
    longitude: float


def ler_nomes_dos_municipios(caminho_da_populacao: Path) -> dict[str, str]:
    """Nome de cada município (sem a sigla do estado) pela resposta do Censo 2022."""
    resposta = json.loads(caminho_da_populacao.read_text(encoding="utf-8"))
    series = resposta[0]["resultados"][0]["series"]
    return {
        serie["localidade"]["id"]: serie["localidade"]["nome"].rsplit(" - ", 1)[0]
        for serie in series
    }


def ler_populacao_dos_municipios(caminho_da_populacao: Path) -> dict[str, int]:
    """População do Censo 2022 de cada município."""
    resposta = json.loads(caminho_da_populacao.read_text(encoding="utf-8"))
    series = resposta[0]["resultados"][0]["series"]
    return {serie["localidade"]["id"]: int(next(iter(serie["serie"].values()))) for serie in series}


def ler_centros_dos_municipios(caminho_da_malha: Path) -> dict[str, tuple[float, float]]:
    """Centro (latitude, longitude) de cada município da malha do IBGE."""
    malha = json.loads(caminho_da_malha.read_text(encoding="utf-8"))
    return {
        str(municipio["properties"]["codarea"]): calcular_centroide(municipio["geometry"])
        for municipio in malha["features"]
    }


def calcular_centroide(geometria: dict) -> tuple[float, float]:
    """Centroide de área de um Polygon ou MultiPolygon do GeoJSON."""
    poligonos = (
        [geometria["coordinates"]] if geometria["type"] == "Polygon" else geometria["coordinates"]
    )
    area_total = soma_x = soma_y = 0.0
    for poligono in poligonos:
        for anel in poligono:
            area, momento_x, momento_y = _area_e_momentos(anel)
            area_total += area
            soma_x += momento_x
            soma_y += momento_y
    return soma_y / (6 * area_total), soma_x / (6 * area_total)


def _area_e_momentos(anel: list[list[float]]) -> tuple[float, float, float]:
    """Área com sinal e momentos de um anel; buracos têm sentido oposto e sinal oposto."""
    area = momento_x = momento_y = 0.0
    for (x_atual, y_atual), (x_seguinte, y_seguinte) in pairwise(anel):
        produto = x_atual * y_seguinte - x_seguinte * y_atual
        area += produto / 2
        momento_x += (x_atual + x_seguinte) * produto
        momento_y += (y_atual + y_seguinte) * produto
    return area, momento_x, momento_y


def calcular_distancia_em_quilometros(
    origem: tuple[float, float], destino: tuple[float, float]
) -> float:
    """Distância sobre a esfera (haversine) entre dois pontos (latitude, longitude)."""
    latitude_1, longitude_1 = (math.radians(valor) for valor in origem)
    latitude_2, longitude_2 = (math.radians(valor) for valor in destino)
    termo = (
        math.sin((latitude_2 - latitude_1) / 2) ** 2
        + math.cos(latitude_1)
        * math.cos(latitude_2)
        * math.sin((longitude_2 - longitude_1) / 2) ** 2
    )
    return 2 * RAIO_MEDIO_DA_TERRA_EM_QUILOMETROS * math.asin(math.sqrt(termo))


def ordenar_estacoes(
    centro: tuple[float, float], estacoes: list[Estacao]
) -> list[tuple[Estacao, float]]:
    """Estações com a distância até o centro, da mais próxima para a mais distante."""
    com_distancia = [
        (estacao, calcular_distancia_em_quilometros(centro, (estacao.latitude, estacao.longitude)))
        for estacao in estacoes
    ]
    return sorted(com_distancia, key=lambda par: par[1])


def escolher_estacoes(
    centro: tuple[float, float],
    estacoes: list[Estacao],
    quantidade_maxima: int,
    distancia_maxima: float,
) -> list[tuple[Estacao, float]]:
    """Regra declarada: a mais próxima sempre; as seguintes só até a distância máxima."""
    mais_proxima, *demais = ordenar_estacoes(centro, estacoes)
    alternativas = [par for par in demais if par[1] <= distancia_maxima]
    return [mais_proxima, *alternativas][:quantidade_maxima]
