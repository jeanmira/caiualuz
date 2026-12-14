"""Limpeza dos indicadores mensais por conjunto elétrico.

O mesmo formato de arquivo é usado pela ANEEL para os indicadores apurados
(DEC, FEC e suas parcelas) e para as compensações pagas; por isso as funções
deste módulo servem aos dois.
"""

from collections.abc import Collection
from pathlib import Path

import pandas as pd

from caiualuz.esquemas import (
    ESQUEMA_DOS_INDICADORES_BRUTOS,
    ESQUEMA_DOS_INDICADORES_MENSAIS,
    validar,
)
from caiualuz.limpeza.arquivos_da_aneel import ler_parquet_das_distribuidoras
from caiualuz.limpeza.textos import padronizar_nome_proprio

COLUNA_DO_CNPJ = "NumCNPJ"

NOMES_PADRONIZADOS_DAS_COLUNAS = {
    COLUNA_DO_CNPJ: "cnpj_da_distribuidora",
    "IdeConjUndConsumidoras": "codigo_do_conjunto",
    "DscConjUndConsumidoras": "nome_do_conjunto",
    "SigIndicador": "indicador",
    "AnoIndice": "ano",
    "NumPeriodoIndice": "mes",
    "VlrIndiceEnviado": "valor",
    "DatGeracaoConjuntoDados": "data_de_geracao",
}

# Um valor mensal é identificado por conjunto, indicador, ano e mês.
COLUNAS_QUE_IDENTIFICAM_UM_VALOR = ["codigo_do_conjunto", "indicador", "ano", "mes"]


def ler_indicadores_das_distribuidoras(
    caminho: Path, cnpjs_numericos: Collection[int]
) -> pd.DataFrame:
    """Lê e padroniza os indicadores mensais das distribuidoras pedidas."""
    tabela_bruta = ler_parquet_das_distribuidoras(caminho, COLUNA_DO_CNPJ, cnpjs_numericos)
    validar(tabela_bruta, ESQUEMA_DOS_INDICADORES_BRUTOS)
    return validar(padronizar_indicadores(tabela_bruta), ESQUEMA_DOS_INDICADORES_MENSAIS)


def padronizar_indicadores(tabela_bruta: pd.DataFrame) -> pd.DataFrame:
    """Renomeia as colunas, acerta os tipos e deixa um valor por mês.

    O arquivo publicado repete linhas. Quando o mesmo mês aparece com valores
    diferentes, fica o da geração mais recente, que é a versão corrigida; se a
    data de geração também for igual, fica a última linha do arquivo.
    """
    tabela = tabela_bruta[list(NOMES_PADRONIZADOS_DAS_COLUNAS)].rename(
        columns=NOMES_PADRONIZADOS_DAS_COLUNAS
    )
    tabela = tabela.astype(
        {
            "cnpj_da_distribuidora": "int64",
            "codigo_do_conjunto": "int64",
            "ano": "int64",
            "mes": "int64",
            "valor": "float64",
        }
    )
    tabela["indicador"] = tabela["indicador"].str.strip()
    tabela["nome_do_conjunto"] = tabela["nome_do_conjunto"].map(
        padronizar_nome_proprio, na_action="ignore"
    )
    tabela["data_de_geracao"] = pd.to_datetime(tabela["data_de_geracao"]).dt.date
    return (
        tabela.sort_values([*COLUNAS_QUE_IDENTIFICAM_UM_VALOR, "data_de_geracao"], kind="stable")
        .drop_duplicates(COLUNAS_QUE_IDENTIFICAM_UM_VALOR, keep="last")
        .reset_index(drop=True)
    )
