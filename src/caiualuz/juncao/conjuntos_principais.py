"""Ligação entre municípios e conjuntos elétricos pelas interrupções registradas.

A ANEEL informa quais conjuntos atendem cada município, mas não quanto de cada
um. Os arquivos de interrupções a partir de 2026 trazem o município de cada
ocorrência; a parcela das interrupções de um município em cada conjunto é a
medida usada aqui para dizer quais conjuntos mais pesam para ele.
"""

from collections.abc import Collection

import pandas as pd

from caiualuz.esquemas import ESQUEMA_DAS_PARCELAS, validar


def calcular_parcela_de_cada_conjunto(interrupcoes: pd.DataFrame) -> pd.DataFrame:
    """Conta as interrupções por município e conjunto e a parcela dentro do município.

    Entram só as interrupções de 3 minutos ou mais que informam o município.
    """
    com_municipio = interrupcoes[
        interrupcoes["entra_na_contagem"] & interrupcoes["codigo_ibge_do_municipio"].notna()
    ]
    contagem = (
        com_municipio.groupby(["codigo_ibge_do_municipio", "codigo_do_conjunto"], observed=True)
        .size()
        .rename("interrupcoes")
        .reset_index()
    )
    total_do_municipio = contagem.groupby("codigo_ibge_do_municipio")["interrupcoes"].transform(
        "sum"
    )
    contagem["parcela"] = contagem["interrupcoes"] / total_do_municipio
    contagem = contagem.astype(
        {"codigo_ibge_do_municipio": "object", "codigo_do_conjunto": "int64", "parcela": "float64"}
    )
    return validar(contagem, ESQUEMA_DAS_PARCELAS)


def escolher_conjuntos_principais(
    parcelas: pd.DataFrame, parcela_minima: float
) -> dict[str, tuple[int, ...]]:
    """Devolve, por município, os conjuntos que juntos somam a parcela mínima.

    Os conjuntos entram do maior para o menor. Um conjunto entra enquanto os
    anteriores ainda não somaram a parcela mínima.
    """
    do_maior_para_o_menor = parcelas.sort_values(
        ["codigo_ibge_do_municipio", "parcela", "codigo_do_conjunto"],
        ascending=[True, False, True],
    )
    parcela_acumulada = do_maior_para_o_menor.groupby("codigo_ibge_do_municipio")[
        "parcela"
    ].cumsum()
    parcela_dos_anteriores = parcela_acumulada - do_maior_para_o_menor["parcela"]
    principais = do_maior_para_o_menor[parcela_dos_anteriores < parcela_minima]
    return {
        str(codigo_ibge): tuple(int(codigo) for codigo in conjuntos)
        for codigo_ibge, conjuntos in principais.groupby("codigo_ibge_do_municipio")[
            "codigo_do_conjunto"
        ]
    }


def escolher_municipio_sede_de_cada_conjunto(
    parcelas: pd.DataFrame, municipios_aceitos: Collection[str] | None = None
) -> dict[int, str]:
    """Devolve, por conjunto, o município onde ele teve mais interrupções.

    Com ``municipios_aceitos``, a escolha fica entre eles: um conjunto de
    divisa pode ter mais interrupções em um município de outro estado, que não
    tem estação meteorológica associada na análise.
    """
    if municipios_aceitos is not None:
        parcelas = parcelas[parcelas["codigo_ibge_do_municipio"].isin(list(municipios_aceitos))]
    do_maior_para_o_menor = parcelas.sort_values(
        ["codigo_do_conjunto", "interrupcoes", "codigo_ibge_do_municipio"],
        ascending=[True, False, True],
    )
    sedes = do_maior_para_o_menor.drop_duplicates("codigo_do_conjunto", keep="first")
    return {
        int(codigo_do_conjunto): str(codigo_ibge)
        for codigo_do_conjunto, codigo_ibge in zip(
            sedes["codigo_do_conjunto"], sedes["codigo_ibge_do_municipio"], strict=True
        )
    }
