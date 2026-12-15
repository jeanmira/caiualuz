"""Precisão com que o site e o recálculo gravam os números reais."""

from typing import Any

import pandas as pd

CASAS_DECIMAIS = 4


def arredondar(valor: Any) -> Any:
    """Número real com 4 casas (a precisão publicada); ausente vira ``None``."""
    if valor is None or valor is pd.NA or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if hasattr(valor, "item"):
        valor = valor.item()
    if isinstance(valor, bool | int | str):
        return valor
    return round(float(valor), CASAS_DECIMAIS)
