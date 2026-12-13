"""Limpeza dos autos de infração lavrados pela ANEEL e por agências conveniadas."""

import pandas as pd

from cadealuz.limpeza.numeros import converter_texto_com_virgula_decimal

TEXTO_PARA_CAMPO_VAZIO = "Não informado"


def padronizar_autos_de_infracao(tabela_bruta: pd.DataFrame, cnpj_numerico: int) -> pd.DataFrame:
    """Devolve os autos de infração de uma distribuidora, do mais antigo ao mais recente.

    O valor após recursos é o decidido pela diretoria da ANEEL quando existe;
    senão, o decidido em juízo de reconsideração; senão, fica ausente.
    """
    cnpj_de_cada_auto = pd.to_numeric(tabela_bruta["NumCPFCNPJAgenteFiscalizado"], errors="coerce")
    autos_da_distribuidora = tabela_bruta[cnpj_de_cada_auto == cnpj_numerico]

    valor_apos_diretoria = converter_texto_com_virgula_decimal(
        autos_da_distribuidora["VlrMultaAposDiretoria"]
    )
    valor_apos_reconsideracao = converter_texto_com_virgula_decimal(
        autos_da_distribuidora["VlrMultaAposJuizo"]
    )
    autos = pd.DataFrame(
        {
            "numero_do_auto": autos_da_distribuidora["NumAutoInfracao"].astype("object"),
            "data_da_lavratura": autos_da_distribuidora["DatLavraturaAutoInfracao"].astype(
                "object"
            ),
            "natureza_da_fiscalizacao": _preencher_campo_vazio(
                autos_da_distribuidora["NomNaturezaFiscalizacao"]
            ),
            "tipo_de_penalidade": _preencher_campo_vazio(
                autos_da_distribuidora["DscTipoPenalidade"]
            ),
            "valor_em_reais": converter_texto_com_virgula_decimal(
                autos_da_distribuidora["VlrPenalidade"]
            ),
            "valor_apos_recursos_em_reais": valor_apos_diretoria.fillna(valor_apos_reconsideracao),
            "enquadramento": _preencher_campo_vazio(autos_da_distribuidora["DscEnquadramentoAI"]),
        }
    )
    return autos.sort_values("data_da_lavratura").reset_index(drop=True)


def _preencher_campo_vazio(textos: pd.Series) -> pd.Series:
    """Remove espaços sobrando e troca campo vazio por um texto explícito."""
    textos_sem_espacos = textos.astype("string").str.strip()
    return textos_sem_espacos.mask(
        textos_sem_espacos.isna() | (textos_sem_espacos == ""), TEXTO_PARA_CAMPO_VAZIO
    ).astype("object")
