"""Limpeza dos limites anuais de DEC e FEC definidos pela ANEEL para cada conjunto."""

from collections.abc import Collection

import pandas as pd

from caiualuz.esquemas import ESQUEMA_DOS_LIMITES, ESQUEMA_DOS_LIMITES_BRUTOS, validar
from caiualuz.limpeza.numeros import converter_texto_com_virgula_decimal

COLUNAS_QUE_IDENTIFICAM_UM_LIMITE = ["codigo_do_conjunto", "indicador", "ano"]


def padronizar_limites(
    tabela_bruta: pd.DataFrame, cnpjs_numericos: Collection[int]
) -> pd.DataFrame:
    """Filtra as distribuidoras e devolve um limite por conjunto, indicador e ano.

    Args:
        tabela_bruta: CSV de limites lido como texto.
        cnpjs_numericos: CNPJs das distribuidoras como números.

    Raises:
        ValueError: se o arquivo não tiver nenhuma linha das distribuidoras.
    """
    validar(tabela_bruta, ESQUEMA_DOS_LIMITES_BRUTOS)
    cnpj_de_cada_linha = pd.to_numeric(tabela_bruta["NumCNPJ"], errors="coerce")
    linhas_da_distribuidora = tabela_bruta[cnpj_de_cada_linha.isin(list(cnpjs_numericos))]
    if linhas_da_distribuidora.empty:
        # Sem esta verificação, um CNPJ digitado errado produziria um site
        # inteiro "sem limite publicado", sem nenhum erro.
        raise ValueError(f"Nenhum limite encontrado para os CNPJs {sorted(cnpjs_numericos)}.")

    limites = pd.DataFrame(
        {
            "codigo_do_conjunto": linhas_da_distribuidora["IdeConjUndConsumidoras"].astype("int64"),
            "indicador": linhas_da_distribuidora["SigIndicador"].str.strip().astype("object"),
            "ano": linhas_da_distribuidora["AnoLimiteQualidade"].astype("int64"),
            "limite": converter_texto_com_virgula_decimal(linhas_da_distribuidora["VlrLimite"]),
        }
    )
    limites = (
        limites.drop_duplicates(COLUNAS_QUE_IDENTIFICAM_UM_LIMITE, keep="last")
        .sort_values(COLUNAS_QUE_IDENTIFICAM_UM_LIMITE)
        .reset_index(drop=True)
    )
    return validar(limites, ESQUEMA_DOS_LIMITES)
