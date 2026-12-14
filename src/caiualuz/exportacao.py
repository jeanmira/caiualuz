"""Gravação dos resultados em arquivos JSON pequenos, lidos pelo site.

Os arquivos são versionados no git. Para que o histórico mostre apenas mudanças
reais nos dados, a gravação é determinística: mesmas entradas, mesmos bytes.
"""

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# Quatro casas bastam para todas as grandezas exibidas (horas, reais, razões) e
# evitam que diferenças de arredondamento de ponto flutuante alterem o arquivo.
CASAS_DECIMAIS = 4


def converter_tabela_em_registros(tabela: pd.DataFrame) -> list[dict[str, Any]]:
    """Converte uma tabela em lista de dicionários com tipos aceitos pelo JSON.

    Valores ausentes viram ``None`` (``null`` no arquivo), datas viram texto no
    formato ``AAAA-MM-DD`` e números são arredondados.
    """
    return [
        {nome_da_coluna: converter_valor(valor) for nome_da_coluna, valor in linha.items()}
        for linha in tabela.to_dict("records")
    ]


def converter_valor(valor: Any) -> Any:
    """Converte um valor do pandas ou do numpy para um tipo simples do Python."""
    if isinstance(valor, list | tuple):
        return [converter_valor(item) for item in valor]
    if pd.isna(valor):
        return None
    if isinstance(valor, datetime):
        return valor.isoformat(sep=" ")
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, bool | np.bool_):
        return bool(valor)
    if isinstance(valor, int | np.integer):
        return int(valor)
    if isinstance(valor, float | np.floating):
        return round(float(valor), CASAS_DECIMAIS)
    return valor


def gravar_json(dados: dict[str, Any], caminho: Path) -> Path:
    """Grava ``dados`` em ``caminho`` e devolve o caminho.

    ``allow_nan=False`` faz a gravação falhar se sobrar algum NaN: é melhor um
    erro aqui do que um arquivo que o navegador não consegue ler.
    """
    caminho.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(dados, ensure_ascii=False, sort_keys=True, indent=1, allow_nan=False)
    caminho.write_text(texto + "\n", encoding="utf-8")
    return caminho
