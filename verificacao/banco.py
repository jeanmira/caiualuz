"""Tabelas de trabalho em DuckDB, montadas direto dos arquivos brutos da ANEEL.

Cada tabela guarda só o recorte (distribuidoras do arquivo de configuração e
conjuntos ligados ao estado), com as linhas inteiramente iguais removidas por
``SELECT DISTINCT`` sobre todas as colunas do arquivo. As consultas usam
parâmetros (``$nome``); nenhum valor externo é colado no texto do SQL.
"""

from pathlib import Path

import duckdb
import pandas as pd

from verificacao.caminhos import PASTA_DA_ANEEL
from verificacao.recorte import DURACAO_MINIMA_EM_SEGUNDOS, Recorte

PADRAO_DOS_ARQUIVOS_DE_INTERRUPCOES = "interrupcoes-energia-eletrica-*.parquet"
ARQUIVO_DE_INDICADORES = "indicadores-continuidade-coletivos-2020-2029.parquet"
ARQUIVO_DE_LIMITES = "indicadores-continuidade-coletivos-limite.csv"
ARQUIVO_DA_LIGACAO = "indqual-municipio.csv"

# A ANEEL publica parte dos CSV em UTF-8 e parte em Latin-1; o UTF-8 é tentado
# antes porque falha de forma explícita num arquivo Latin-1, e não o contrário.
CODIFICACOES_DOS_CSV_DA_ANEEL = ("utf-8-sig", "latin-1")

SQL_DA_LIGACAO = """
CREATE OR REPLACE TABLE ligacao AS
SELECT DISTINCT
    CAST(IdeConjUnidConsumidoras AS BIGINT) AS codigo_do_conjunto,
    CodMunicipio AS codigo_do_municipio,
    NomMunicipio AS nome_do_municipio,
    SigUF AS sigla_da_unidade_federativa
FROM ligacao_lida
"""

# Colunas usadas de cada formato, com o tipo do arquivo real: servem para criar
# a tabela vazia quando não há nenhum arquivo daquele formato (a pasta de
# amostra dos testes, por exemplo, pode não ter um deles).
COLUNAS_USADAS_POR_FORMATO = {
    "antigo": {
        "NumCPFCNPJ": "BIGINT",
        "IdeConjuntoUnidadeConsumidora": "BIGINT",
        "NumOrdemInterrupcao": "VARCHAR",
        "DatInicioInterrupcao": "TIMESTAMP",
        "DatFimInterrupcao": "TIMESTAMP",
        "DscTipoInterrupcao": "VARCHAR",
        "IdeMotivoInterrupcao": "BIGINT",
        "NumUnidadeConsumidora": "BIGINT",
    },
    "novo": {
        nome: "VARCHAR"
        for nome in (
            "NumCNPJDistribuidora", "CodConjUnidadeConsumidora", "CodMunicipioIBGE",
            "CodInterrupcao", "DatInicioInterrupcao", "DatFimInterrupcao",
            "DscFatoGeradorTipo", "DscMotivoExpurgo", "QtdConsumidoresAfetados",
        )
    },
}  # fmt: skip

SQL_DOS_CONJUNTOS_DO_ESTADO = """
CREATE OR REPLACE TABLE conjuntos_do_estado AS
SELECT DISTINCT codigo_do_conjunto FROM ligacao WHERE sigla_da_unidade_federativa = $uf
"""

# Formato até 2025: uma linha por interrupção e conjunto, sem município.
SQL_DO_RECORTE_ANTIGO = """
CREATE OR REPLACE TABLE recorte_antigo AS
SELECT DISTINCT
    CAST(regexp_extract(filename, '(\\d{4})\\.parquet$', 1) AS INTEGER) AS ano_do_arquivo,
    * EXCLUDE (filename)
FROM read_parquet($arquivos, filename = true)
WHERE list_contains($cnpjs, NumCPFCNPJ)
  AND IdeConjuntoUnidadeConsumidora IN (SELECT codigo_do_conjunto FROM conjuntos_do_estado)
"""

# Formato a partir de 2026: tudo como texto e com o município de cada linha.
SQL_DO_RECORTE_NOVO = """
CREATE OR REPLACE TABLE recorte_novo AS
SELECT DISTINCT
    CAST(regexp_extract(filename, '(\\d{4})\\.parquet$', 1) AS INTEGER) AS ano_do_arquivo,
    * EXCLUDE (filename)
FROM read_parquet($arquivos, filename = true)
WHERE list_contains($cnpjs, TRY_CAST(NumCNPJDistribuidora AS BIGINT))
  AND TRY_CAST(CodConjUnidadeConsumidora AS BIGINT)
      IN (SELECT codigo_do_conjunto FROM conjuntos_do_estado)
"""

SQL_DAS_INTERRUPCOES = """
CREATE OR REPLACE TABLE interrupcoes AS
WITH antigas AS (
    SELECT
        ano_do_arquivo,
        NumCPFCNPJ AS cnpj,
        IdeConjuntoUnidadeConsumidora AS codigo_do_conjunto,
        CAST(NULL AS VARCHAR) AS codigo_do_municipio,
        NumOrdemInterrupcao AS identificador,
        DatInicioInterrupcao AS inicio,
        DatFimInterrupcao AS fim,
        upper(strip_accents(trim(DscTipoInterrupcao))) = 'PROGRAMADA' AS programada,
        IdeMotivoInterrupcao = 0 AS sem_expurgo,
        coalesce(NumUnidadeConsumidora, 0) AS unidades_consumidoras
    FROM recorte_antigo
), novas AS (
    SELECT
        ano_do_arquivo,
        CAST(NumCNPJDistribuidora AS BIGINT),
        CAST(CodConjUnidadeConsumidora AS BIGINT),
        CodMunicipioIBGE,
        CodInterrupcao,
        try_strptime(DatInicioInterrupcao, '%Y-%m-%d %H:%M:%S'),
        try_strptime(DatFimInterrupcao, '%Y-%m-%d %H:%M:%S'),
        upper(strip_accents(trim(DscFatoGeradorTipo))) = 'PROGRAMADA',
        upper(strip_accents(trim(DscMotivoExpurgo))) LIKE 'NAO HOUVE%',
        coalesce(TRY_CAST(QtdConsumidoresAfetados AS BIGINT), 0)
    FROM recorte_novo
)
SELECT
    *,
    year(inicio) AS ano,
    CAST(inicio AS DATE) AS data_de_inicio,
    date_diff('second', inicio, fim) / 60.0 AS duracao_em_minutos,
    coalesce(date_diff('second', inicio, fim) >= $duracao_minima, false) AS entra_na_contagem
FROM (SELECT * FROM antigas UNION ALL SELECT * FROM novas)
WHERE year(inicio) >= $primeiro_ano
"""

SQL_DOS_INDICADORES = """
CREATE OR REPLACE TABLE indicadores AS
SELECT DISTINCT
    NumCNPJ AS cnpj,
    IdeConjUndConsumidoras AS codigo_do_conjunto,
    trim(SigIndicador) AS indicador,
    AnoIndice AS ano,
    NumPeriodoIndice AS mes,
    VlrIndiceEnviado AS valor
FROM read_parquet($caminho)
WHERE list_contains($cnpjs, NumCNPJ)
  AND IdeConjUndConsumidoras IN (SELECT codigo_do_conjunto FROM conjuntos_do_estado)
  AND AnoIndice >= $primeiro_ano
"""

# Sigla da distribuidora de cada conjunto, pelo registro mais recente dele.
SQL_DA_DISTRIBUIDORA_DE_CADA_CONJUNTO = """
CREATE OR REPLACE TABLE distribuidora_de_cada_conjunto AS
SELECT IdeConjUndConsumidoras AS codigo_do_conjunto, trim(SigAgente) AS sigla_da_distribuidora
FROM read_parquet($caminho)
WHERE list_contains($cnpjs, NumCNPJ) AND AnoIndice >= $primeiro_ano
QUALIFY row_number() OVER (
    PARTITION BY IdeConjUndConsumidoras ORDER BY AnoIndice DESC, NumPeriodoIndice DESC
) = 1
"""

SQL_DOS_LIMITES = """
CREATE OR REPLACE TABLE limites AS
SELECT DISTINCT
    CAST(IdeConjUndConsumidoras AS BIGINT) AS codigo_do_conjunto,
    trim(SigIndicador) AS indicador,
    CAST(AnoLimiteQualidade AS INTEGER) AS ano,
    CAST(replace(VlrLimite, ',', '.') AS DOUBLE) AS limite
FROM read_csv($caminho, delim = ';', header = true, all_varchar = true)
WHERE list_contains($cnpjs, TRY_CAST(NumCNPJ AS BIGINT))
"""


def listar_arquivos_de_interrupcoes(pasta: Path = PASTA_DA_ANEEL) -> dict[str, list[str]]:
    """Separa os arquivos anuais pelo formato, que se reconhece pelo nome de uma coluna."""
    arquivos: dict[str, list[str]] = {"antigo": [], "novo": []}
    with duckdb.connect() as conexao:
        for caminho in sorted(pasta.glob(PADRAO_DOS_ARQUIVOS_DE_INTERRUPCOES)):
            colunas = {
                linha[0]
                for linha in conexao.execute(
                    "DESCRIBE SELECT * FROM read_parquet($caminho)", {"caminho": str(caminho)}
                ).fetchall()
            }
            formato = "antigo" if "IdeConjuntoUnidadeConsumidora" in colunas else "novo"
            arquivos[formato].append(str(caminho))
    return arquivos


def ler_csv_da_aneel(caminho: Path) -> pd.DataFrame:
    """CSV da ANEEL com todas as colunas como texto, na codificação em que veio."""
    for codificacao in CODIFICACOES_DOS_CSV_DA_ANEEL:
        try:
            return pd.read_csv(caminho, sep=";", dtype=str, encoding=codificacao)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"{caminho.name} não está em UTF-8 nem em Latin-1.")


def _criar_recorte_de_um_formato(
    conexao: duckdb.DuckDBPyConnection, formato: str, arquivos: list[str], cnpjs: list[int]
) -> None:
    if arquivos:
        sql = SQL_DO_RECORTE_ANTIGO if formato == "antigo" else SQL_DO_RECORTE_NOVO
        conexao.execute(sql, {"arquivos": arquivos, "cnpjs": cnpjs})
        return
    colunas = ", ".join(
        f"{nome} {tipo}" for nome, tipo in COLUNAS_USADAS_POR_FORMATO[formato].items()
    )
    # Nomes e tipos vêm das constantes acima, não de dados externos.
    conexao.execute(
        f"CREATE OR REPLACE TABLE recorte_{formato} (ano_do_arquivo INTEGER, {colunas})"
    )


def abrir_banco(recorte: Recorte, pasta: Path = PASTA_DA_ANEEL) -> duckdb.DuckDBPyConnection:
    """Cria as tabelas do recorte em um banco DuckDB na memória."""
    conexao = duckdb.connect()
    cnpjs = list(recorte.cnpjs)
    conexao.register("ligacao_lida", ler_csv_da_aneel(pasta / ARQUIVO_DA_LIGACAO))
    conexao.execute(SQL_DA_LIGACAO)
    conexao.unregister("ligacao_lida")
    conexao.execute(SQL_DOS_CONJUNTOS_DO_ESTADO, {"uf": recorte.sigla_da_unidade_federativa})
    arquivos = listar_arquivos_de_interrupcoes(pasta)
    for formato in ("antigo", "novo"):
        _criar_recorte_de_um_formato(conexao, formato, arquivos[formato], cnpjs)
    conexao.execute(
        SQL_DAS_INTERRUPCOES,
        {"duracao_minima": DURACAO_MINIMA_EM_SEGUNDOS, "primeiro_ano": recorte.primeiro_ano},
    )
    parametros = {"cnpjs": cnpjs, "primeiro_ano": recorte.primeiro_ano}
    caminho_dos_indicadores = str(pasta / ARQUIVO_DE_INDICADORES)
    conexao.execute(SQL_DOS_INDICADORES, {**parametros, "caminho": caminho_dos_indicadores})
    conexao.execute(
        SQL_DA_DISTRIBUIDORA_DE_CADA_CONJUNTO, {**parametros, "caminho": caminho_dos_indicadores}
    )
    conexao.execute(SQL_DOS_LIMITES, {"cnpjs": cnpjs, "caminho": str(pasta / ARQUIVO_DE_LIMITES)})
    return conexao
