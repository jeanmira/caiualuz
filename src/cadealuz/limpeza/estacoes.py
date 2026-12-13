"""Leitura da identificação de uma estação no início do arquivo do INMET.

As primeiras linhas de cada CSV trazem, no formato ``RÓTULO:;valor``, o nome,
o código e as coordenadas da estação. É delas que o projeto tira onde cada
estação fica, sem depender de um cadastro à parte.
"""

from dataclasses import dataclass
from pathlib import Path

from cadealuz.limpeza.clima import LINHAS_DE_IDENTIFICACAO_DA_ESTACAO
from cadealuz.limpeza.textos import padronizar_nome_proprio

ROTULO_DO_NOME = "ESTACAO"
ROTULO_DO_CODIGO = "CODIGO (WMO)"
ROTULO_DA_LATITUDE = "LATITUDE"
ROTULO_DA_LONGITUDE = "LONGITUDE"


@dataclass(frozen=True)
class EstacaoMeteorologica:
    """Estação automática do INMET e sua posição em graus decimais."""

    codigo_inmet: str
    nome: str
    latitude: float
    longitude: float


def ler_identificacao_da_estacao(caminho: Path) -> EstacaoMeteorologica:
    """Lê nome, código e coordenadas da estação.

    Raises:
        ValueError: se faltar algum desses campos no início do arquivo.
    """
    campos = _ler_campos_de_identificacao(caminho)
    try:
        return EstacaoMeteorologica(
            codigo_inmet=campos[ROTULO_DO_CODIGO],
            nome=padronizar_nome_proprio(campos[ROTULO_DO_NOME]),
            latitude=_converter_coordenada(campos[ROTULO_DA_LATITUDE]),
            longitude=_converter_coordenada(campos[ROTULO_DA_LONGITUDE]),
        )
    except (KeyError, ValueError) as falha:
        raise ValueError(
            f"Não foi possível ler a identificação da estação em {caminho.name}."
        ) from falha


def _ler_campos_de_identificacao(caminho: Path) -> dict[str, str]:
    campos = {}
    with caminho.open(encoding="latin-1") as arquivo:
        for _, linha in zip(range(LINHAS_DE_IDENTIFICACAO_DA_ESTACAO), arquivo, strict=False):
            rotulo, separador, valor = linha.strip().partition(":;")
            if separador:
                campos[rotulo.strip().upper()] = valor.strip()
    return campos


def _converter_coordenada(texto: str) -> float:
    return float(texto.replace(",", "."))
