"""Limpeza dos limites anuais de DEC e FEC definidos pela ANEEL para cada conjunto."""

import pandas as pd

from cadealuz.limpeza.numeros import converter_texto_com_virgula_decimal

COLUNAS_QUE_IDENTIFICAM_UM_LIMITE = ["codigo_do_conjunto", "indicador", "ano"]


def padronizar_limites(tabela_bruta: pd.DataFrame, cnpj_numerico: int) -> pd.DataFrame:
    """Filtra a distribuidora e devolve um limite por conjunto, indicador e ano.

    Args:
        tabela_bruta: CSV de limites lido como texto.
        cnpj_numerico: CNPJ da distribuidora como número.

    Raises:
        ValueError: se o arquivo não tiver nenhuma linha da distribuidora.
    """
    cnpj_de_cada_linha = pd.to_numeric(tabela_bruta["NumCNPJ"], errors="coerce")
    linhas_da_distribuidora = tabela_bruta[cnpj_de_cada_linha == cnpj_numerico]
    if linhas_da_distribuidora.empty:
        # Sem esta verificação, um CNPJ digitado errado produziria um site
        # inteiro "sem limite publicado", sem nenhum erro.
        raise ValueError(f"Nenhum limite encontrado para o CNPJ {cnpj_numerico}.")

    limites = pd.DataFrame(
        {
            "codigo_do_conjunto": linhas_da_distribuidora["IdeConjUndConsumidoras"].astype("int64"),
            "indicador": linhas_da_distribuidora["SigIndicador"].str.strip().astype("object"),
            "ano": linhas_da_distribuidora["AnoLimiteQualidade"].astype("int64"),
            "limite": converter_texto_com_virgula_decimal(linhas_da_distribuidora["VlrLimite"]),
        }
    )
    return (
        limites.drop_duplicates(COLUNAS_QUE_IDENTIFICAM_UM_LIMITE, keep="last")
        .sort_values(COLUNAS_QUE_IDENTIFICAM_UM_LIMITE)
        .reset_index(drop=True)
    )
