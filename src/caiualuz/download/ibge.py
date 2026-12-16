"""Download da população e da malha dos municípios pelo serviço de dados do IBGE."""

import json
import re
from pathlib import Path

import requests

from caiualuz.download.cliente_http import buscar_json

# Agregado 4709 = população residente do Censo 2022; variável 93 = pessoas.
ENDERECO_DA_POPULACAO_DO_CENSO_2022 = (
    "https://servicodados.ibge.gov.br/api/v3/agregados/4709/periodos/2022/variaveis/93"
)
NOME_DO_ARQUIVO_DE_POPULACAO = "populacao_censo_2022.json"
ENDERECO_DAS_MALHAS_DOS_ESTADOS = "https://servicodados.ibge.gov.br/api/v4/malhas/estados"
NOME_DA_MALHA_EM_GEOJSON = "malha_dos_municipios.geojson"
NOME_DA_MALHA_EM_TOPOJSON = "malha_dos_municipios.topojson"
# O GeoJSON serve para calcular o centro de cada município; o TopoJSON, que
# guarda cada divisa uma vez só, é o que o site usa para desenhar o mapa.
FORMATO_DE_CADA_ARQUIVO_DA_MALHA = {
    NOME_DA_MALHA_EM_GEOJSON: "application/vnd.geo+json",
    NOME_DA_MALHA_EM_TOPOJSON: "application/json",
}
# "minima" é a malha mais simplificada do IBGE: suficiente para um mapa do
# estado inteiro na tela e cerca de dez vezes menor que a original.
QUALIDADE_DA_MALHA = "minima"
FORMATO_DO_CODIGO_DE_UNIDADE_FEDERATIVA = re.compile(r"\d{2}")


def baixar_populacao_dos_municipios(
    sessao: requests.Session, codigo_da_unidade_federativa: str, pasta_de_destino: Path
) -> Path:
    """Grava a população de todos os municípios de um estado, como o IBGE devolve.

    Args:
        sessao: sessão HTTP.
        codigo_da_unidade_federativa: código do IBGE para o estado (Paraná = "41").
        pasta_de_destino: pasta onde o arquivo JSON é gravado.

    Raises:
        ValueError: se o código do estado não tiver dois dígitos.
    """
    _exigir_codigo_de_estado_valido(codigo_da_unidade_federativa)
    # N6 = nível município; N3 = nível estado. "N6[N3[41]]" pede todos os
    # municípios que pertencem ao estado 41.
    localidades = f"N6[N3[{codigo_da_unidade_federativa}]]"
    resposta = buscar_json(
        sessao, ENDERECO_DA_POPULACAO_DO_CENSO_2022, {"localidades": localidades}
    )
    pasta_de_destino.mkdir(parents=True, exist_ok=True)
    destino = pasta_de_destino / NOME_DO_ARQUIVO_DE_POPULACAO
    destino.write_text(json.dumps(resposta, ensure_ascii=False), encoding="utf-8")
    return destino


def endereco_da_malha_dos_municipios(codigo_da_unidade_federativa: str) -> str:
    """Endereço da malha de um estado dividida em municípios."""
    _exigir_codigo_de_estado_valido(codigo_da_unidade_federativa)
    return f"{ENDERECO_DAS_MALHAS_DOS_ESTADOS}/{codigo_da_unidade_federativa}"


def descrever_origem_de_cada_arquivo(codigo_da_unidade_federativa: str) -> dict[str, str]:
    """Endereço completo, com os parâmetros, de cada arquivo gravado por este módulo."""
    malha = endereco_da_malha_dos_municipios(codigo_da_unidade_federativa)
    origens = {
        nome: f"{malha}?formato={formato}&qualidade={QUALIDADE_DA_MALHA}&intrarregiao=municipio"
        for nome, formato in FORMATO_DE_CADA_ARQUIVO_DA_MALHA.items()
    }
    origens[NOME_DO_ARQUIVO_DE_POPULACAO] = (
        f"{ENDERECO_DA_POPULACAO_DO_CENSO_2022}"
        f"?localidades=N6%5BN3%5B{codigo_da_unidade_federativa}%5D%5D"
    )
    return origens


def baixar_malha_dos_municipios(
    sessao: requests.Session, codigo_da_unidade_federativa: str, pasta_de_destino: Path
) -> list[Path]:
    """Grava o contorno dos municípios de um estado em GeoJSON e em TopoJSON.

    Raises:
        ValueError: se o código do estado não tiver dois dígitos.
    """
    endereco = endereco_da_malha_dos_municipios(codigo_da_unidade_federativa)
    pasta_de_destino.mkdir(parents=True, exist_ok=True)
    arquivos_gravados = []
    for nome_do_arquivo, formato in FORMATO_DE_CADA_ARQUIVO_DA_MALHA.items():
        malha = buscar_json(
            sessao,
            endereco,
            {"formato": formato, "qualidade": QUALIDADE_DA_MALHA, "intrarregiao": "municipio"},
        )
        destino = pasta_de_destino / nome_do_arquivo
        destino.write_text(json.dumps(malha, ensure_ascii=False), encoding="utf-8")
        arquivos_gravados.append(destino)
    return arquivos_gravados


def _exigir_codigo_de_estado_valido(codigo_da_unidade_federativa: str) -> None:
    if not FORMATO_DO_CODIGO_DE_UNIDADE_FEDERATIVA.fullmatch(codigo_da_unidade_federativa):
        raise ValueError(
            "O código da unidade federativa deve ter dois dígitos; "
            f"valor recebido: {codigo_da_unidade_federativa!r}."
        )
