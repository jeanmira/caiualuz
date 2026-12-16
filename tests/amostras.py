"""Amostras sintéticas com as mesmas colunas dos arquivos reais.

Os testes nunca acessam a rede. Cada função abaixo monta uma tabela pequena,
no formato em que a fonte publica os dados, incluindo os defeitos conhecidos
(linhas duplicadas, espaços sobrando, vírgula decimal).
"""

import csv
import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from caiualuz.referencia import localizar_pasta_do_ibge

CNPJ_DA_DISTRIBUIDORA = 4368898000106
CNPJS_DAS_DISTRIBUIDORAS = (CNPJ_DA_DISTRIBUIDORA,)
SIGLA_POR_CNPJ = {CNPJ_DA_DISTRIBUIDORA: "COPEL-DIS"}
CNPJ_DE_OUTRA_DISTRIBUIDORA = 28152650000171
SIGLA_COM_ESPACOS_SOBRANDO = "COPEL-DIS           "


def indicadores_brutos() -> pd.DataFrame:
    """Indicadores mensais de 2024 (12 meses) e 2025 (9 meses) do conjunto 15928.

    Cada mês tem DEC 0,50 e FEC 0,25. Todas as linhas aparecem duas vezes, como
    no arquivo real.
    """
    linhas = [
        _linha_de_indicador(ano, mes, indicador, valor)
        for ano, quantidade_de_meses in ((2024, 12), (2025, 9))
        for mes in range(1, quantidade_de_meses + 1)
        for indicador, valor in (("DEC", 0.50), ("FEC", 0.25), ("NumCon", 37000.0))
    ]
    return pd.DataFrame([*linhas, *linhas])


def indicadores_brutos_de_duas_distribuidoras() -> pd.DataFrame:
    """Os mesmos indicadores, mais uma linha de outra distribuidora."""
    linha_de_outra_distribuidora = {
        **_linha_de_indicador(2024, 1, "DEC", 9.99),
        "NumCNPJ": CNPJ_DE_OUTRA_DISTRIBUIDORA,
        "SigAgente": "EDP ES              ",
        "IdeConjUndConsumidoras": 15394,
        "DscConjUndConsumidoras": "GUACUI",
    }
    return pd.concat(
        [indicadores_brutos(), pd.DataFrame([linha_de_outra_distribuidora])], ignore_index=True
    )


def _linha_de_indicador(ano: int, mes: int, indicador: str, valor: float) -> dict:
    return {
        "DatGeracaoConjuntoDados": date(2026, 12, 5),
        "IdeConjUndConsumidoras": 15928,
        "DscConjUndConsumidoras": "TOLEDO",
        "SigAgente": SIGLA_COM_ESPACOS_SOBRANDO,
        "NumCNPJ": CNPJ_DA_DISTRIBUIDORA,
        "SigIndicador": indicador,
        "AnoIndice": ano,
        "NumPeriodoIndice": mes,
        "VlrIndiceEnviado": valor,
    }


def limites_brutos() -> pd.DataFrame:
    """Limites em texto, como no CSV: vírgula decimal e uma linha repetida."""
    colunas = [
        "DatGeracaoConjuntoDados",
        "SigAgente",
        "NumCNPJ",
        "IdeConjUndConsumidoras",
        "DscConjUndConsumidoras",
        "SigIndicador",
        "AnoLimiteQualidade",
        "VlrLimite",
    ]
    linhas = [
        [
            "2026-12-05",
            SIGLA_COM_ESPACOS_SOBRANDO,
            "04368898000106",
            "15928",
            "TOLEDO",
            "DEC",
            "2024",
            "8,00",
        ],
        [
            "2026-12-05",
            SIGLA_COM_ESPACOS_SOBRANDO,
            "04368898000106",
            "15928",
            "TOLEDO",
            "DEC",
            "2024",
            "8,00",
        ],
        [
            "2026-12-05",
            SIGLA_COM_ESPACOS_SOBRANDO,
            "04368898000106",
            "15928",
            "TOLEDO",
            "FEC",
            "2024",
            "6,50",
        ],
        [
            "2026-12-05",
            "EDP ES              ",
            "28152650000171",
            "15394",
            "GUACUI",
            "FEC",
            "2024",
            "8,00",
        ],
    ]
    return pd.DataFrame(linhas, columns=colunas)


def interrupcoes_brutas_ate_2025() -> pd.DataFrame:
    """Quatro interrupções no formato publicado até 2025, com uma linha repetida."""
    colunas = [
        "DatGeracaoConjuntoDados",
        "IdeConjuntoUnidadeConsumidora",
        "DscConjuntoUnidadeConsumidora",
        "DscAlimentadorSubestacao",
        "DscSubestacaoDistribuicao",
        "NumOrdemInterrupcao",
        "DscTipoInterrupcao",
        "IdeMotivoInterrupcao",
        "DatInicioInterrupcao",
        "DatFimInterrupcao",
        "DscFatoGeradorInterrupcao",
        "NumNivelTensao",
        "NumUnidadeConsumidora",
        "NumConsumidorConjunto",
        "NumAno",
        "NomAgenteRegulado",
        "SigAgente",
        "NumCPFCNPJ",
    ]

    def linha(conjunto, nome, ordem, tipo, motivo, inicio, fim, fato_gerador, unidades):
        return [
            date(2026, 9, 21), conjunto, nome, "729300391-BALSAMO", "72930-Toledo(OES)", ordem,
            tipo, motivo, inicio, fim, fato_gerador, 13800, unidades, 37269, 2024,
            "COPEL DISTRIBUICAO S.A.", SIGLA_COM_ESPACOS_SOBRANDO, CNPJ_DA_DISTRIBUIDORA,
        ]  # fmt: skip

    vento = linha(
        15928, "Toledo", "1-15928", "Não Programada", 0,
        datetime(2024, 3, 10, 14, 0), datetime(2024, 3, 10, 16, 30),
        "INTERNA-NAO PROGRAMADA-MEIO AMBIENTE-VENTO", 120,
    )  # fmt: skip
    manutencao = linha(
        15928, "Toledo", "2-15928", "Programada", 0,
        datetime(2024, 3, 10, 23, 50), datetime(2024, 3, 11, 0, 10),
        "INTERNA-PROGRAMADA-MANUTENCAO-PREVENTIVA", 10,
    )  # fmt: skip
    curta_demais = linha(
        15968, "Concordia", "3-15968", "Não Programada", 3,
        datetime(2024, 3, 11, 8, 0, 0), datetime(2024, 3, 11, 8, 2, 59),
        "INTERNA-NAO PROGRAMADA-PROPRIAS DO SISTEMA-NAO IDENTIFICADA", 5,
    )  # fmt: skip
    exatamente_tres_minutos = linha(
        15968, "Concordia", "4-15968", "Não Programada", 6,
        datetime(2024, 3, 12, 9, 0), datetime(2024, 3, 12, 9, 3),
        "INTERNA-NAO PROGRAMADA-TERCEIROS-ABALROAMENTO", 1,
    )  # fmt: skip
    return pd.DataFrame(
        [vento, vento, manutencao, curta_demais, exatamente_tres_minutos], columns=colunas
    )


def interrupcoes_brutas_a_partir_de_2026() -> pd.DataFrame:
    """As mesmas quatro interrupções no formato de 2026: tudo em texto."""
    colunas = [
        "DatGeracaoConjuntoDados",
        "NumCNPJDistribuidora",
        "NomAgente",
        "SigAgente",
        "CodMunicipioIBGE",
        "CodInterrupcao",
        "CodEvento",
        "CodOcorrencia",
        "CodConjUnidadeConsumidora",
        "DscConjuntoUnidadeConsumidora",
        "CodAlimentador",
        "CodSubestacao",
        "AnoCompetencia",
        "MesCompetencia",
        "DscLocalizacaoInterrupcao",
        "DscMotivoExpurgo",
        "DatInicioInterrupcao",
        "DatFimInterrupcao",
        "DscFatoGeradorOrigem",
        "DscFatoGeradorTipo",
        "DscFatoGeradorCausa",
        "DscFatoGeradorDetalhe",
        "NumNivelTensao",
        "QtdConsumidoresAfetados",
        "QtdConsumidoresAtivos",
        "DscTipoElementoInterrompido",
    ]

    def linha(conjunto, nome, codigo, expurgo, inicio, fim, tipo, causa, detalhe, afetados):
        return [
            "2026-11-12", "04368898000106", "COPEL DISTRIBUICAO S.A.", SIGLA_COM_ESPACOS_SOBRANDO,
            "4127700", codigo, "NA", "OES-1", conjunto, nome, "891800007", "72930", "2024", "3",
            "Área Urbana", expurgo, inicio, fim, "Interna", tipo, causa, detalhe, "13800",
            afetados, "37269", "Religador",
        ]  # fmt: skip

    return pd.DataFrame(
        [
            linha("15928", "Toledo", "1", "Não houve Expurgo",
                  "2024-03-10 14:00:00", "2024-03-10 16:30:00",
                  "Não Programada", "Meio Ambiente", "Vento", "120"),
            linha("15928", "Toledo", "2", "Não houve Expurgo",
                  "2024-03-10 23:50:00", "2024-03-11 00:10:00",
                  "Programada", "Manutenção", "Preventiva", "10"),
            linha("15968", "Concordia", "3",
                  "Interrupção em Situação de Emergência (ISE) por meio de CHI",
                  "2024-03-11 08:00:00", "2024-03-11 08:02:59",
                  "Não Programada", "Próprias do Sistema", "Não identificada", "5"),
            linha("15968", "Concordia", "4", "Interrupção ocorrida em Dia Crítico",
                  "2024-03-12 09:00:00", "2024-03-12 09:03:00",
                  "Não Programada", "Terceiros", "Abalroamento", "1"),
        ],
        columns=colunas,
    )  # fmt: skip


CABECALHO_DO_ARQUIVO_DO_INMET = (
    "REGIAO:;S\n"
    "UF:;PR\n"
    "ESTACAO:;MAL. CANDIDO RONDON\n"
    "CODIGO (WMO):;A820\n"
    "LATITUDE:;-24,53333333\n"
    "LONGITUDE:;-54,01916666\n"
    "ALTITUDE:;392,07\n"
    "DATA DE FUNDACAO:;18/11/06\n"
    "Data;Hora UTC;PRECIPITAÇÃO TOTAL, HORÁRIO (mm);"
    "PRESSAO ATMOSFERICA AO NIVEL DA ESTACAO, HORARIA (mB);"
    "VENTO, DIREÇÃO HORARIA (gr) (° (gr));VENTO, RAJADA MAXIMA (m/s);"
    "VENTO, VELOCIDADE HORARIA (m/s);\n"
)


CABECALHO_DO_ARQUIVO_DE_OUTRA_ESTACAO = (
    CABECALHO_DO_ARQUIVO_DO_INMET.replace("MAL. CANDIDO RONDON", "CASCAVEL")
    .replace("A820", "A999")
    .replace("-24,53333333", "-24,88")
    .replace("-54,01916666", "-53,55")
)


def gravar_arquivo_do_inmet(
    caminho: Path, linhas_de_medicao: list[str], cabecalho: str = CABECALHO_DO_ARQUIVO_DO_INMET
) -> Path:
    """Grava um CSV de estação no formato do INMET (Latin-1, cabeçalho de 8 linhas).

    Cada linha de medição tem a forma ``data;hora;chuva;pressão;direção;rajada;velocidade;``.
    """
    conteudo = cabecalho + "\n".join(linhas_de_medicao) + "\n"
    caminho.write_bytes(conteudo.encode("latin-1"))
    return caminho


def autos_de_infracao_brutos() -> pd.DataFrame:
    colunas = {
        "DatGeracaoConjuntoDados": ["2026-12-01"] * 4,
        "SigAgenteFiscalizador": ["ANEEL", "ANEEL", "ANEEL", "ARSESP"],
        "NumAutoInfracao": [
            "0023/2020-SFE",
            "0055/2025-SFT",
            "0001/2024-X",
            "0002/2019-ARSESP-SFE",
        ],
        "DatLavraturaAutoInfracao": ["2020-06-09", "2025-05-28", "2024-04-04", "2019-03-13"],
        "NomNaturezaFiscalizacao": ["Indicadores de Continuidade"] * 4,
        "NumCPFCNPJAgenteFiscalizado": [
            "04368898000106",
            "04368898000106",
            "04370282000170",
            "04368898000106",
        ],
        "DscTipoPenalidade": [" Multa", "", "Multa", "Multa"],
        "VlrPenalidade": ["1911211,81", "", "10,00", "5,00"],
        "VlrMultaAposJuizo": ["1911211,81", "", "", ""],
        "VlrMultaAposDiretoria": ["1500000,00", "", "", ""],
        "DscEnquadramentoAI": [" Multa do Grupo III Art. 6º", "", "", ""],
    }
    return pd.DataFrame(colunas)


def compensacoes_brutas() -> pd.DataFrame:
    """Compensações de 2024 do conjunto 15928: R$ 150,00 pagos em 5 compensações."""
    valores = [
        ("PGUCBTU", 1, 100.0),
        ("PGUCMTU", 2, 50.0),
        ("QTUCBTU", 1, 4.0),
        ("QTUCMTU", 2, 1.0),
    ]
    return pd.DataFrame(
        [_linha_de_indicador(2024, mes, indicador, valor) for indicador, mes, valor in valores]
    )


def ligacao_bruta_entre_conjuntos_e_municipios() -> pd.DataFrame:
    """Ligação conjunto-município como no CSV ``indqual-municipio``."""
    return pd.DataFrame(
        {
            "DatGeracaoConjuntoDados": ["2026-12-05"] * 3,
            "IdeConjUnidConsumidoras": ["15928", "15928", "15968"],
            "CodMunicipio": ["4127700", "4117453", "4127700"],
            "NomMunicipio": ["Toledo", "Ouro Verde do Oeste", "Toledo"],
            "SigUF": ["PR", "PR", "PR"],
        }
    )


CODIGO_IBGE_DE_TOLEDO = "4127700"
CODIGO_IBGE_DE_OURO_VERDE_DO_OESTE = "4117453"

RESPOSTA_DO_IBGE_COM_A_POPULACAO = [
    {
        "id": "93",
        "resultados": [
            {
                "series": [
                    {
                        "localidade": {"id": CODIGO_IBGE_DE_TOLEDO, "nome": "Toledo - PR"},
                        "serie": {"2022": "150470"},
                    },
                    {
                        "localidade": {
                            "id": CODIGO_IBGE_DE_OURO_VERDE_DO_OESTE,
                            "nome": "Ouro Verde do Oeste - PR",
                        },
                        "serie": {"2022": "6000"},
                    },
                ]
            }
        ],
    }
]


def malha_dos_municipios() -> dict:
    """Malha em GeoJSON com dois quadrados vizinhos: Ouro Verde do Oeste e Toledo."""

    def quadrado(codigo_ibge: str, longitude_a_oeste: float) -> dict:
        longitude_a_leste = longitude_a_oeste + 0.2
        contorno = [
            [longitude_a_oeste, -24.8],
            [longitude_a_leste, -24.8],
            [longitude_a_leste, -24.6],
            [longitude_a_oeste, -24.6],
            [longitude_a_oeste, -24.8],
        ]
        return {
            "type": "Feature",
            "properties": {"codarea": codigo_ibge},
            "geometry": {"type": "Polygon", "coordinates": [contorno]},
        }

    return {
        "type": "FeatureCollection",
        "features": [
            quadrado(CODIGO_IBGE_DE_OURO_VERDE_DO_OESTE, -54.0),
            quadrado(CODIGO_IBGE_DE_TOLEDO, -53.8),
        ],
    }


def interrupcoes_de_2026_em_dois_municipios() -> pd.DataFrame:
    """As quatro interrupções da amostra, em 2026 e em Toledo, e mais uma no município vizinho.

    Só os arquivos a partir de 2026 dizem em que município foi cada
    interrupção; é deles que o pipeline tira os conjuntos de cada município.
    """
    em_toledo = interrupcoes_brutas_a_partir_de_2026()
    for coluna_de_data in ("DatInicioInterrupcao", "DatFimInterrupcao"):
        em_toledo[coluna_de_data] = em_toledo[coluna_de_data].str.replace("2024-", "2026-")
    no_municipio_vizinho = em_toledo.iloc[[0]].assign(
        CodMunicipioIBGE=CODIGO_IBGE_DE_OURO_VERDE_DO_OESTE, CodInterrupcao="5"
    )
    return pd.concat([em_toledo, no_municipio_vizinho], ignore_index=True)


def gravar_csv_no_formato_da_aneel(tabela: pd.DataFrame, caminho: Path) -> None:
    """Grava com ponto e vírgula e todos os campos entre aspas, como a ANEEL publica."""
    tabela.to_csv(caminho, sep=";", index=False, quoting=csv.QUOTE_ALL, lineterminator="\r\n")


def montar_pasta_de_dados_brutos(pasta: Path) -> Path:
    """Cria uma pasta ``raw`` completa e pequena, com a mesma estrutura da real.

    A estação mais próxima (A820) só mediu em 10/03/2024, com uma rajada de
    20 m/s (72 km/h) à tarde: é o dia em que começa a interrupção por vento.
    A estação alternativa (A999) só mediu em 11/03/2024, um dia calmo.
    """
    pasta_da_aneel = pasta / "aneel"
    pasta_das_estacoes = pasta / "inmet" / "estacoes"
    pasta_do_ibge = localizar_pasta_do_ibge(pasta)
    for pasta_nova in (pasta_da_aneel, pasta_das_estacoes, pasta_do_ibge):
        pasta_nova.mkdir(parents=True)

    indicadores_brutos_de_duas_distribuidoras().to_parquet(
        pasta_da_aneel / "indicadores-continuidade-coletivos-2020-2029.parquet"
    )
    compensacoes_brutas().to_parquet(
        pasta_da_aneel / "indicadores-continuidade-coletivos-compensacao-2020-2029.parquet"
    )
    interrupcoes_brutas_ate_2025().to_parquet(
        pasta_da_aneel / "interrupcoes-energia-eletrica-2024.parquet"
    )
    interrupcoes_de_2026_em_dois_municipios().to_parquet(
        pasta_da_aneel / "interrupcoes-energia-eletrica-2026.parquet"
    )
    gravar_csv_no_formato_da_aneel(
        limites_brutos(), pasta_da_aneel / "indicadores-continuidade-coletivos-limite.csv"
    )
    gravar_csv_no_formato_da_aneel(
        ligacao_bruta_entre_conjuntos_e_municipios(), pasta_da_aneel / "indqual-municipio.csv"
    )
    gravar_csv_no_formato_da_aneel(autos_de_infracao_brutos(), pasta_da_aneel / "auto-infracao.csv")
    gravar_arquivo_do_inmet(
        pasta_das_estacoes / "A820_2024.csv",
        [
            f"2024/03/10;{hora:02d}00 UTC;0;970,9;130;{'20' if hora == 18 else '3'};2;"
            for hora in range(3, 24)
        ],
    )
    gravar_arquivo_do_inmet(
        pasta_das_estacoes / "A999_2024.csv",
        [f"2024/03/11;{hora:02d}00 UTC;0;970,9;130;3;2;" for hora in range(3, 24)],
        CABECALHO_DO_ARQUIVO_DE_OUTRA_ESTACAO,
    )
    (pasta_do_ibge / "malha_dos_municipios.geojson").write_text(
        json.dumps(malha_dos_municipios()), encoding="utf-8"
    )
    # O pipeline só repassa o TopoJSON ao site; o conteúdo não é interpretado.
    (pasta_do_ibge / "malha_dos_municipios.topojson").write_text(
        json.dumps({"type": "Topology", "objects": {}, "arcs": []}), encoding="utf-8"
    )
    (pasta_do_ibge / "populacao_censo_2022.json").write_text(
        json.dumps(RESPOSTA_DO_IBGE_COM_A_POPULACAO), encoding="utf-8"
    )
    return pasta
