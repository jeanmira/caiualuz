"""Limpeza dos autos de infração lavrados pela ANEEL e por agências conveniadas."""

from collections.abc import Collection, Mapping

import pandas as pd

from caiualuz.limpeza.numeros import converter_texto_com_virgula_decimal

TEXTO_PARA_CAMPO_VAZIO = "Não informado"
COLUNA_DO_AGENTE_FISCALIZADOR = "SigAgenteFiscalizador"


def _lavrado_por_agente_aceito(
    tabela_bruta: pd.DataFrame, agentes_fiscalizadores_aceitos: Collection[str]
) -> pd.Series:
    """Marca os autos lavrados por um dos órgãos aceitos.

    Raises:
        ValueError: se o arquivo não tiver a coluna do órgão fiscalizador.
    """
    if COLUNA_DO_AGENTE_FISCALIZADOR not in tabela_bruta.columns:
        raise ValueError(
            f"O arquivo de autos de infração não tem a coluna {COLUNA_DO_AGENTE_FISCALIZADOR}; "
            "o formato publicado pela ANEEL pode ter mudado."
        )
    # Os dois lados são comparados sem espaços e em maiúsculas: "Aneel " e
    # "ANEEL" são o mesmo órgão.
    siglas_aceitas = [sigla.strip().upper() for sigla in agentes_fiscalizadores_aceitos]
    return (
        tabela_bruta[COLUNA_DO_AGENTE_FISCALIZADOR]
        .astype("string")
        .str.strip()
        .str.upper()
        .isin(siglas_aceitas)
        .fillna(False)
        .astype(bool)
    )


def padronizar_autos_de_infracao(
    tabela_bruta: pd.DataFrame,
    sigla_por_cnpj_numerico: Mapping[int, str],
    agentes_fiscalizadores_aceitos: Collection[str],
) -> pd.DataFrame:
    """Devolve os autos de infração das distribuidoras, do mais antigo ao mais recente.

    Args:
        tabela_bruta: CSV de autos de infração lido como texto.
        sigla_por_cnpj_numerico: distribuidoras de interesse; a sigla vai para
            a coluna ``sigla_da_distribuidora``.
        agentes_fiscalizadores_aceitos: órgãos cujos autos entram (coluna
            ``SigAgenteFiscalizador``). Agências estaduais conveniadas fiscalizam
            só o seu estado: um auto da ARSESP, por exemplo, trata de fatos em
            São Paulo.

    O valor após recursos é o decidido pela diretoria da ANEEL quando existe;
    senão, o decidido em juízo de reconsideração; senão, fica ausente.
    """
    cnpj_de_cada_auto = pd.to_numeric(tabela_bruta["NumCPFCNPJAgenteFiscalizado"], errors="coerce")
    das_distribuidoras = cnpj_de_cada_auto.isin(
        list(sigla_por_cnpj_numerico)
    ) & _lavrado_por_agente_aceito(tabela_bruta, agentes_fiscalizadores_aceitos)
    autos_da_distribuidora = tabela_bruta[das_distribuidoras]

    valor_apos_diretoria = converter_texto_com_virgula_decimal(
        autos_da_distribuidora["VlrMultaAposDiretoria"]
    )
    valor_apos_reconsideracao = converter_texto_com_virgula_decimal(
        autos_da_distribuidora["VlrMultaAposJuizo"]
    )
    autos = pd.DataFrame(
        {
            "sigla_da_distribuidora": cnpj_de_cada_auto[das_distribuidoras]
            .map(sigla_por_cnpj_numerico)
            .astype("object"),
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
