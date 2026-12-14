"""Testes da limpeza de indicadores, limites, municípios e autos de infração."""

import json
from pathlib import Path

import pandas as pd
import pytest

import amostras
from caiualuz.limpeza.arquivos_da_aneel import (
    ler_csv_da_aneel,
    ler_parquet_das_distribuidoras,
)
from caiualuz.limpeza.indicadores import padronizar_indicadores
from caiualuz.limpeza.limites import padronizar_limites
from caiualuz.limpeza.municipios import (
    ler_populacao_dos_municipios,
    padronizar_ligacao_entre_conjuntos_e_municipios,
)
from caiualuz.limpeza.numeros import converter_texto_com_virgula_decimal
from caiualuz.limpeza.penalidades import padronizar_autos_de_infracao

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("texto", "numero_esperado"),
    [("12,34", 12.34), ("1.234,56", 1234.56), (",00", 0.0), ("8", 8.0)],
)
def test_converte_texto_com_virgula_decimal(texto: str, numero_esperado: float) -> None:
    resultado = converter_texto_com_virgula_decimal(pd.Series([texto]))

    assert resultado.iloc[0] == pytest.approx(numero_esperado)


def test_texto_vazio_ou_ausente_vira_valor_ausente() -> None:
    resultado = converter_texto_com_virgula_decimal(pd.Series(["", None, "  "]))

    assert resultado.isna().all()


def test_le_csv_da_aneel_em_utf8_e_em_latin1(tmp_path: Path) -> None:
    conteudo = '"NomMunicipio";"SigUF"\r\n"São Gonçalo";"BA"\r\n'
    arquivo_em_utf8 = tmp_path / "utf8.csv"
    arquivo_em_latin1 = tmp_path / "latin1.csv"
    arquivo_em_utf8.write_bytes(conteudo.encode("utf-8"))
    arquivo_em_latin1.write_bytes(conteudo.encode("latin-1"))

    nomes_lidos = [
        ler_csv_da_aneel(caminho)["NomMunicipio"].iloc[0]
        for caminho in (arquivo_em_utf8, arquivo_em_latin1)
    ]

    assert nomes_lidos == ["São Gonçalo", "São Gonçalo"]


def test_le_do_parquet_somente_as_linhas_da_distribuidora(tmp_path: Path) -> None:
    caminho = tmp_path / "indicadores.parquet"
    amostras.indicadores_brutos_de_duas_distribuidoras().to_parquet(caminho)

    tabela = ler_parquet_das_distribuidoras(caminho, "NumCNPJ", amostras.CNPJS_DAS_DISTRIBUIDORAS)

    assert set(tabela["NumCNPJ"]) == {amostras.CNPJ_DA_DISTRIBUIDORA}


def test_le_do_parquet_quando_o_cnpj_esta_em_texto_com_zero_inicial(tmp_path: Path) -> None:
    caminho = tmp_path / "interrupcoes.parquet"
    amostras.interrupcoes_brutas_a_partir_de_2026().to_parquet(caminho)

    tabela = ler_parquet_das_distribuidoras(
        caminho, "NumCNPJDistribuidora", amostras.CNPJS_DAS_DISTRIBUIDORAS
    )

    assert len(tabela) == 4


def test_indicadores_duplicados_viram_uma_linha_por_mes() -> None:
    indicadores = padronizar_indicadores(amostras.indicadores_brutos())

    dec_de_2024 = indicadores.query("indicador == 'DEC' and ano == 2024")
    assert len(dec_de_2024) == 12


def test_indicadores_padronizados_tem_nomes_e_tipos_claros() -> None:
    indicadores = padronizar_indicadores(amostras.indicadores_brutos())

    assert list(indicadores.columns) == [
        "cnpj_da_distribuidora",
        "codigo_do_conjunto",
        "nome_do_conjunto",
        "indicador",
        "ano",
        "mes",
        "valor",
        "data_de_geracao",
    ]
    assert indicadores["nome_do_conjunto"].iloc[0] == "Toledo"


def test_valor_corrigido_substitui_o_valor_antigo_do_mesmo_mes() -> None:
    tabela_bruta = amostras.indicadores_brutos()
    linha_corrigida = tabela_bruta.iloc[[0]].assign(VlrIndiceEnviado=0.75)
    linha_corrigida["DatGeracaoConjuntoDados"] = pd.Timestamp("2027-01-05").date()

    indicadores = padronizar_indicadores(pd.concat([tabela_bruta, linha_corrigida]))

    dec_de_janeiro = indicadores.query("indicador == 'DEC' and ano == 2024 and mes == 1")
    assert dec_de_janeiro["valor"].tolist() == [0.75]


def test_limites_convertem_virgula_decimal_e_filtram_a_distribuidora() -> None:
    limites = padronizar_limites(amostras.limites_brutos(), amostras.CNPJS_DAS_DISTRIBUIDORAS)

    assert limites.to_dict("records") == [
        {"codigo_do_conjunto": 15928, "indicador": "DEC", "ano": 2024, "limite": 8.0},
        {"codigo_do_conjunto": 15928, "indicador": "FEC", "ano": 2024, "limite": 6.5},
    ]


def test_ligacao_entre_conjuntos_e_municipios() -> None:
    tabela_bruta = pd.DataFrame(
        {
            "DatGeracaoConjuntoDados": ["2026-12-05", "2026-12-05"],
            "IdeConjUnidConsumidoras": ["15928", "15928"],
            "CodMunicipio": ["4127700", "4117453"],
            "NomMunicipio": ["Toledo", "Ouro Verde do Oeste"],
            "SigUF": ["PR", "PR"],
        }
    )

    ligacao = padronizar_ligacao_entre_conjuntos_e_municipios(tabela_bruta)

    assert ligacao.to_dict("records")[0] == {
        "codigo_do_conjunto": 15928,
        "codigo_ibge_do_municipio": "4127700",
        "nome_do_municipio": "Toledo",
        "sigla_da_unidade_federativa": "PR",
    }


def test_le_a_populacao_por_codigo_do_municipio(tmp_path: Path) -> None:
    resposta_do_ibge = [
        {
            "id": "93",
            "resultados": [
                {
                    "series": [
                        {"localidade": {"id": "4127700"}, "serie": {"2022": "150470"}},
                        {"localidade": {"id": "4104808"}, "serie": {"2022": "348051"}},
                    ]
                }
            ],
        }
    ]
    caminho = tmp_path / "populacao.json"
    caminho.write_text(json.dumps(resposta_do_ibge), encoding="utf-8")

    populacao = ler_populacao_dos_municipios(caminho)

    assert populacao["4127700"] == 150470


def test_autos_de_infracao_ficam_restritos_a_distribuidora() -> None:
    autos = padronizar_autos_de_infracao(
        amostras.autos_de_infracao_brutos(), amostras.SIGLA_POR_CNPJ, ("ANEEL",)
    )

    assert autos["numero_do_auto"].tolist() == ["0023/2020-SFE", "0055/2025-SFT"]


def test_auto_lavrado_por_agencia_de_outro_estado_fica_de_fora() -> None:
    autos = padronizar_autos_de_infracao(
        amostras.autos_de_infracao_brutos(), amostras.SIGLA_POR_CNPJ, ("ANEEL",)
    )

    assert not autos["numero_do_auto"].str.contains("ARSESP").any()


def test_auto_de_infracao_traz_valor_inicial_e_valor_apos_recursos() -> None:
    autos = padronizar_autos_de_infracao(
        amostras.autos_de_infracao_brutos(), amostras.SIGLA_POR_CNPJ, ("ANEEL",)
    )

    primeiro_auto = autos.iloc[0]
    assert primeiro_auto["tipo_de_penalidade"] == "Multa"
    assert primeiro_auto["valor_em_reais"] == pytest.approx(1911211.81)
    assert primeiro_auto["valor_apos_recursos_em_reais"] == pytest.approx(1500000.00)


def test_auto_de_infracao_sem_penalidade_definida_fica_com_valor_ausente() -> None:
    autos = padronizar_autos_de_infracao(
        amostras.autos_de_infracao_brutos(), amostras.SIGLA_POR_CNPJ, ("ANEEL",)
    )

    segundo_auto = autos.iloc[1]
    assert segundo_auto["tipo_de_penalidade"] == "Não informado"
    assert pd.isna(segundo_auto["valor_em_reais"])


@pytest.mark.parametrize(
    ("texto", "numero_esperado"),
    [("0.5", 0.5), ("1234.56", 1234.56), ("-3,5", -3.5)],
)
def test_numero_sem_virgula_mantem_o_ponto_como_separador_decimal(
    texto: str, numero_esperado: float
) -> None:
    resultado = converter_texto_com_virgula_decimal(pd.Series([texto]))

    assert resultado.iloc[0] == pytest.approx(numero_esperado)


def test_le_csv_da_aneel_que_comeca_com_marca_de_ordem_de_bytes(tmp_path: Path) -> None:
    caminho = tmp_path / "com_marca.csv"
    caminho.write_bytes('"NumCNPJ";"SigUF"\r\n"1";"PR"\r\n'.encode("utf-8-sig"))

    tabela = ler_csv_da_aneel(caminho)

    assert list(tabela.columns) == ["NumCNPJ", "SigUF"]


def test_indicador_com_nome_de_conjunto_ausente_nao_interrompe_a_limpeza() -> None:
    tabela_bruta = amostras.indicadores_brutos()
    tabela_bruta["DscConjUndConsumidoras"] = None

    indicadores = padronizar_indicadores(tabela_bruta)

    assert indicadores["nome_do_conjunto"].isna().all()


def test_limites_sem_nenhuma_linha_da_distribuidora_geram_erro() -> None:
    cnpj_que_nao_esta_no_arquivo = 11111111000111

    with pytest.raises(ValueError, match="11111111000111"):
        padronizar_limites(amostras.limites_brutos(), (cnpj_que_nao_esta_no_arquivo,))


def test_le_do_parquet_as_linhas_de_mais_de_uma_distribuidora(tmp_path: Path) -> None:
    caminho = tmp_path / "indicadores.parquet"
    amostras.indicadores_brutos_de_duas_distribuidoras().to_parquet(caminho)

    tabela = ler_parquet_das_distribuidoras(
        caminho, "NumCNPJ", (amostras.CNPJ_DA_DISTRIBUIDORA, amostras.CNPJ_DE_OUTRA_DISTRIBUIDORA)
    )

    assert set(tabela["NumCNPJ"]) == {
        amostras.CNPJ_DA_DISTRIBUIDORA,
        amostras.CNPJ_DE_OUTRA_DISTRIBUIDORA,
    }


def test_autos_de_infracao_trazem_a_sigla_da_distribuidora() -> None:
    autos = padronizar_autos_de_infracao(
        amostras.autos_de_infracao_brutos(), amostras.SIGLA_POR_CNPJ, ("ANEEL",)
    )

    assert set(autos["sigla_da_distribuidora"]) == {"COPEL-DIS"}


def test_sigla_do_orgao_fiscalizador_com_espacos_ou_minusculas_ainda_e_aceita() -> None:
    autos_brutos = amostras.autos_de_infracao_brutos()
    autos_brutos["SigAgenteFiscalizador"] = [" Aneel", "ANEEL ", "ANEEL", "ARSESP"]

    autos = padronizar_autos_de_infracao(autos_brutos, amostras.SIGLA_POR_CNPJ, ("ANEEL",))

    assert autos["numero_do_auto"].tolist() == ["0023/2020-SFE", "0055/2025-SFT"]


def test_arquivo_de_autos_sem_a_coluna_do_orgao_fiscalizador_da_erro_claro() -> None:
    autos_brutos = amostras.autos_de_infracao_brutos().drop(columns=["SigAgenteFiscalizador"])

    with pytest.raises(ValueError, match="SigAgenteFiscalizador"):
        padronizar_autos_de_infracao(autos_brutos, amostras.SIGLA_POR_CNPJ, ("ANEEL",))
