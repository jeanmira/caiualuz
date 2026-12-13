"""Amostras sintéticas com as mesmas colunas dos arquivos reais.

Os testes nunca acessam a rede. Cada função abaixo monta uma tabela pequena,
no formato em que a fonte publica os dados, incluindo os defeitos conhecidos
(linhas duplicadas, espaços sobrando, vírgula decimal).
"""

from datetime import date, datetime
from pathlib import Path

import pandas as pd

CNPJ_DA_DISTRIBUIDORA = 4368898000106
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


def gravar_arquivo_do_inmet(caminho: Path, linhas_de_medicao: list[str]) -> Path:
    """Grava um CSV de estação no formato do INMET (Latin-1, cabeçalho de 8 linhas).

    Cada linha de medição tem a forma ``data;hora;chuva;pressão;direção;rajada;velocidade;``.
    """
    conteudo = CABECALHO_DO_ARQUIVO_DO_INMET + "\n".join(linhas_de_medicao) + "\n"
    caminho.write_bytes(conteudo.encode("latin-1"))
    return caminho
