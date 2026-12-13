"""Conversão dos números em formato brasileiro que aparecem como texto nos CSV."""

import pandas as pd


def converter_texto_com_virgula_decimal(textos: pd.Series) -> pd.Series:
    """Converte textos como ``"1.234,56"`` em números (``1234.56``).

    Textos vazios, ausentes ou que não sejam números viram valor ausente, em
    vez de zero: "não informado" e "zero" são coisas diferentes.
    """
    textos_sem_espacos = textos.astype("string").str.strip()
    # O ponto só é separador de milhar quando o texto também tem vírgula.
    # Sem vírgula, "0.5" já está no formato internacional e fica como está.
    tem_virgula = textos_sem_espacos.str.contains(",", regex=False).fillna(False)
    convertidos_do_formato_brasileiro = textos_sem_espacos.str.replace(
        ".", "", regex=False
    ).str.replace(",", ".", regex=False)
    textos_no_formato_internacional = convertidos_do_formato_brasileiro.where(
        tem_virgula, textos_sem_espacos
    )
    return pd.to_numeric(textos_no_formato_internacional, errors="coerce").astype("float64")
