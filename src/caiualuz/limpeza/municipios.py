"""Limpeza das tabelas que descrevem municípios: ligação com conjuntos e população."""

import json
from pathlib import Path

import pandas as pd

from caiualuz.esquemas import ESQUEMA_DA_LIGACAO, validar


def padronizar_ligacao_entre_conjuntos_e_municipios(tabela_bruta: pd.DataFrame) -> pd.DataFrame:
    """Devolve, para cada conjunto elétrico, os municípios que ele atende.

    Um conjunto pode atender vários municípios e um município pode ser atendido
    por vários conjuntos; por isso a tabela tem uma linha por par.
    """
    ligacao = pd.DataFrame(
        {
            "codigo_do_conjunto": tabela_bruta["IdeConjUnidConsumidoras"].astype("int64"),
            "codigo_ibge_do_municipio": tabela_bruta["CodMunicipio"].astype("object"),
            "nome_do_municipio": tabela_bruta["NomMunicipio"].astype("object"),
            "sigla_da_unidade_federativa": tabela_bruta["SigUF"].astype("object"),
        }
    )
    return validar(ligacao.drop_duplicates().reset_index(drop=True), ESQUEMA_DA_LIGACAO)


def ler_populacao_dos_municipios(caminho: Path) -> dict[str, int]:
    """Lê a resposta do IBGE e devolve a população por código de município."""
    resposta_do_ibge = json.loads(caminho.read_text(encoding="utf-8"))
    series_por_municipio = resposta_do_ibge[0]["resultados"][0]["series"]
    return {
        serie["localidade"]["id"]: int(next(iter(serie["serie"].values())))
        for serie in series_por_municipio
    }


def ler_nomes_dos_municipios(caminho: Path) -> dict[str, str]:
    """Lê a mesma resposta do IBGE e devolve o nome por código de município.

    O IBGE escreve ``"Toledo - PR"``; a sigla do estado é retirada.
    """
    resposta_do_ibge = json.loads(caminho.read_text(encoding="utf-8"))
    series_por_municipio = resposta_do_ibge[0]["resultados"][0]["series"]
    return {
        serie["localidade"]["id"]: serie["localidade"]["nome"].rsplit(" - ", maxsplit=1)[0]
        for serie in series_por_municipio
    }
