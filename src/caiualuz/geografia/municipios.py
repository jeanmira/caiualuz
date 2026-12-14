"""Centro de cada município e escolha das estações meteorológicas mais próximas."""

import json
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

from caiualuz.configuracao import EscolhaDeEstacoes
from caiualuz.limpeza.estacoes import EstacaoMeteorologica

RAIO_MEDIO_DA_TERRA_EM_QUILOMETROS = 6371.0

Anel = Sequence[Sequence[float]]


class Coordenadas(NamedTuple):
    """Ponto na superfície da Terra, em graus decimais."""

    latitude: float
    longitude: float


@dataclass(frozen=True)
class EstacaoProxima:
    """Estação usada por um município e a distância até o centro dele."""

    codigo_inmet: str
    nome: str
    distancia_em_quilometros: float
    sigla_da_unidade_federativa: str = ""


def ler_centros_dos_municipios(caminho_da_malha: Path) -> dict[str, Coordenadas]:
    """Lê a malha municipal do IBGE (GeoJSON) e devolve o centro de cada município.

    A chave é o código IBGE do município, que a malha traz em ``codarea``.
    """
    malha = json.loads(caminho_da_malha.read_text(encoding="utf-8"))
    return {
        str(municipio["properties"]["codarea"]): _calcular_centro(municipio["geometry"])
        for municipio in malha["features"]
    }


def calcular_distancia_em_quilometros(origem: Coordenadas, destino: Coordenadas) -> float:
    """Distância em linha reta sobre a superfície da Terra (fórmula de haversine)."""
    latitude_de_origem = math.radians(origem.latitude)
    latitude_de_destino = math.radians(destino.latitude)
    diferenca_de_latitude = latitude_de_destino - latitude_de_origem
    diferenca_de_longitude = math.radians(destino.longitude - origem.longitude)
    meio_seno_ao_quadrado = (
        math.sin(diferenca_de_latitude / 2) ** 2
        + math.cos(latitude_de_origem)
        * math.cos(latitude_de_destino)
        * math.sin(diferenca_de_longitude / 2) ** 2
    )
    return 2 * RAIO_MEDIO_DA_TERRA_EM_QUILOMETROS * math.asin(math.sqrt(meio_seno_ao_quadrado))


def escolher_estacoes_proximas(
    centro_do_municipio: Coordenadas,
    estacoes: Iterable[EstacaoMeteorologica],
    escolha: EscolhaDeEstacoes,
    codigos_definidos: tuple[str, ...] | None = None,
) -> tuple[EstacaoProxima, ...]:
    """Devolve as estações de um município, na ordem em que devem ser consultadas.

    Sem definição manual, valem as mais próximas dentro da distância máxima,
    até a quantidade máxima. A mais próxima entra sempre, mesmo além da
    distância máxima, para que nenhum município fique sem estação.

    Raises:
        ValueError: se um código definido à mão não for de uma estação conhecida.
    """
    estacoes_com_distancia = {
        estacao.codigo_inmet: EstacaoProxima(
            codigo_inmet=estacao.codigo_inmet,
            nome=estacao.nome,
            distancia_em_quilometros=calcular_distancia_em_quilometros(
                centro_do_municipio, Coordenadas(estacao.latitude, estacao.longitude)
            ),
            sigla_da_unidade_federativa=estacao.sigla_da_unidade_federativa,
        )
        for estacao in estacoes
    }
    if codigos_definidos is not None:
        return _buscar_estacoes_definidas(estacoes_com_distancia, codigos_definidos)

    da_mais_proxima_para_a_mais_distante = sorted(
        estacoes_com_distancia.values(), key=lambda estacao: estacao.distancia_em_quilometros
    )
    mais_proxima, *demais = da_mais_proxima_para_a_mais_distante
    alternativas = [
        estacao
        for estacao in demais
        if estacao.distancia_em_quilometros <= escolha.distancia_maxima_em_quilometros
    ]
    return (mais_proxima, *alternativas)[: escolha.quantidade_maxima_por_municipio]


def _buscar_estacoes_definidas(
    estacoes_com_distancia: dict[str, EstacaoProxima], codigos_definidos: tuple[str, ...]
) -> tuple[EstacaoProxima, ...]:
    codigos_desconhecidos = [
        codigo for codigo in codigos_definidos if codigo not in estacoes_com_distancia
    ]
    if codigos_desconhecidos:
        raise ValueError(
            "Estações definidas na configuração que não têm arquivo do INMET: "
            f"{', '.join(codigos_desconhecidos)}."
        )
    return tuple(estacoes_com_distancia[codigo] for codigo in codigos_definidos)


def _calcular_centro(geometria: dict) -> Coordenadas:
    """Centroide do maior polígono do município.

    Alguns municípios têm ilhas ou trechos separados; o maior polígono é onde
    fica quase toda a área, e o centro dele não cai no mar entre as partes.
    """
    if geometria["type"] == "Polygon":
        aneis_externos = [geometria["coordinates"][0]]
    else:
        aneis_externos = [poligono[0] for poligono in geometria["coordinates"]]
    maior_anel = max(aneis_externos, key=lambda anel: abs(_calcular_area_com_sinal(anel)))
    return _calcular_centroide(maior_anel)


def _calcular_area_com_sinal(anel: Anel) -> float:
    """Área pela fórmula do cadarço; o sinal indica o sentido dos vértices."""
    soma = 0.0
    for (x_atual, y_atual), (x_seguinte, y_seguinte) in pairwise(anel):
        soma += x_atual * y_seguinte - x_seguinte * y_atual
    return soma / 2


def _calcular_centroide(anel: Anel) -> Coordenadas:
    # Em graus, sem projeção: para um município, com dezenas de quilômetros, a
    # diferença é muito menor que a distância até qualquer estação.
    area = _calcular_area_com_sinal(anel)
    soma_x = soma_y = 0.0
    for (x_atual, y_atual), (x_seguinte, y_seguinte) in pairwise(anel):
        produto_cruzado = x_atual * y_seguinte - x_seguinte * y_atual
        soma_x += (x_atual + x_seguinte) * produto_cruzado
        soma_y += (y_atual + y_seguinte) * produto_cruzado
    return Coordenadas(latitude=soma_y / (6 * area), longitude=soma_x / (6 * area))
