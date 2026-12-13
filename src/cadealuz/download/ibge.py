"""Download da população dos municípios pelo serviço de dados do IBGE."""

import json
import re
from pathlib import Path

import requests

from cadealuz.download.cliente_http import buscar_json

# Agregado 4709 = população residente do Censo 2022; variável 93 = pessoas.
ENDERECO_DA_POPULACAO_DO_CENSO_2022 = (
    "https://servicodados.ibge.gov.br/api/v3/agregados/4709/periodos/2022/variaveis/93"
)
NOME_DO_ARQUIVO_DE_POPULACAO = "populacao_censo_2022.json"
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
    if not FORMATO_DO_CODIGO_DE_UNIDADE_FEDERATIVA.fullmatch(codigo_da_unidade_federativa):
        raise ValueError(
            "O código da unidade federativa deve ter dois dígitos; "
            f"valor recebido: {codigo_da_unidade_federativa!r}."
        )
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
