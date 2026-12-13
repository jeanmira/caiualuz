"""Conversão dos números em formato brasileiro que aparecem como texto nos CSV."""

import pandas as pd


def converter_texto_com_virgula_decimal(textos: pd.Series) -> pd.Series:
    """Converte textos como ``"1.234,56"`` em números (``1234.56``).

    Textos vazios, ausentes ou que não sejam números viram valor ausente, em
    vez de zero: "não informado" e "zero" são coisas diferentes.
    """
    textos_no_formato_internacional = (
        textos.astype("string")
        .str.strip()
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(textos_no_formato_internacional, errors="coerce").astype("float64")
