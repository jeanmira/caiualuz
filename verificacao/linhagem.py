"""Contagem de linhas em cada etapa, do arquivo bruto ao número agregado.

As contagens dos arquivos inteiros (país todo) são feitas direto nos Parquet;
as do recorte usam as tabelas de ``verificacao.banco``.
"""

from pathlib import Path
from typing import Any

import duckdb

from verificacao.banco import (
    ARQUIVO_DE_LIMITES,
    listar_arquivos_de_indicadores,
    listar_arquivos_de_interrupcoes,
)
from verificacao.recorte import Recorte

SQL_DO_ARQUIVO_ANTIGO = """
SELECT
    count(*) AS linhas_no_arquivo,
    count(*) FILTER (WHERE list_contains($cnpjs, NumCPFCNPJ)) AS linhas_das_distribuidoras,
    count(*) FILTER (WHERE list_contains($cnpjs, NumCPFCNPJ) AND IdeConjuntoUnidadeConsumidora
        IN (SELECT codigo_do_conjunto FROM conjuntos_do_estado)) AS linhas_dos_conjuntos_do_estado,
    count(*) FILTER (WHERE NOT list_contains($cnpjs, NumCPFCNPJ) AND IdeConjuntoUnidadeConsumidora
        IN (SELECT codigo_do_conjunto FROM conjuntos_do_estado))
        AS linhas_de_outras_distribuidoras_em_conjuntos_do_estado,
    count(*) FILTER (WHERE DatInicioInterrupcao IS NULL OR DatFimInterrupcao IS NULL)
        AS linhas_com_data_ausente_no_pais
FROM read_parquet($arquivo)
"""

SQL_DO_ARQUIVO_NOVO = """
SELECT
    count(*) AS linhas_no_arquivo,
    count(*) FILTER (WHERE list_contains($cnpjs, TRY_CAST(NumCNPJDistribuidora AS BIGINT)))
        AS linhas_das_distribuidoras,
    count(*) FILTER (WHERE list_contains($cnpjs, TRY_CAST(NumCNPJDistribuidora AS BIGINT))
        AND TRY_CAST(CodConjUnidadeConsumidora AS BIGINT)
        IN (SELECT codigo_do_conjunto FROM conjuntos_do_estado)) AS linhas_dos_conjuntos_do_estado,
    count(*) FILTER (WHERE NOT list_contains($cnpjs, TRY_CAST(NumCNPJDistribuidora AS BIGINT))
        AND TRY_CAST(CodConjUnidadeConsumidora AS BIGINT)
        IN (SELECT codigo_do_conjunto FROM conjuntos_do_estado))
        AS linhas_de_outras_distribuidoras_em_conjuntos_do_estado,
    count(*) FILTER (WHERE try_strptime(DatInicioInterrupcao, '%Y-%m-%d %H:%M:%S') IS NULL
        OR try_strptime(DatFimInterrupcao, '%Y-%m-%d %H:%M:%S') IS NULL)
        AS linhas_com_data_ausente_no_pais
FROM read_parquet($arquivo)
"""

SQL_DO_RECORTE_POR_ANO = """
SELECT ano_do_arquivo AS ano,
    count(*) AS linhas_distintas,
    count(*) FILTER (WHERE inicio IS NULL OR fim IS NULL) AS linhas_com_data_ilegivel,
    count(*) FILTER (WHERE year(inicio) <> ano_do_arquivo) AS linhas_de_outro_ano,
    count(*) FILTER (WHERE NOT entra_na_contagem AND duracao_em_minutos = 0) AS duracao_zero,
    count(*) FILTER (WHERE NOT entra_na_contagem AND duracao_em_minutos > 0)
        AS duracao_entre_1_segundo_e_3_minutos,
    count(*) FILTER (WHERE duracao_em_minutos < 0) AS fim_antes_do_inicio,
    count(*) FILTER (WHERE entra_na_contagem) AS entram_na_contagem,
    count(*) FILTER (WHERE entra_na_contagem AND NOT programada) AS nao_programadas,
    count(*) FILTER (WHERE entra_na_contagem AND programada) AS programadas,
    count(*) FILTER (WHERE entra_na_contagem AND NOT sem_expurgo) AS com_expurgo_no_dec,
    count(*) FILTER (WHERE entra_na_contagem AND duracao_em_minutos > 30 * 24 * 60)
        AS mais_de_30_dias,
    count(DISTINCT codigo_do_conjunto) FILTER (WHERE entra_na_contagem) AS conjuntos
FROM interrupcoes GROUP BY ALL ORDER BY ALL
"""

SQL_DAS_DISTRIBUIDORAS_FORA_DO_ESTADO = """
SELECT ano_do_arquivo AS ano, sigla, count(*) AS linhas
FROM (
    SELECT CAST(regexp_extract(filename, '(\\d{4})\\.parquet$', 1) AS INTEGER) AS ano_do_arquivo,
           trim(SigAgente) AS sigla, IdeConjuntoUnidadeConsumidora AS conjunto
    FROM read_parquet($antigos, filename = true) WHERE list_contains($cnpjs, NumCPFCNPJ)
    UNION ALL
    SELECT CAST(regexp_extract(filename, '(\\d{4})\\.parquet$', 1) AS INTEGER),
           trim(SigAgente), TRY_CAST(CodConjUnidadeConsumidora AS BIGINT)
    FROM read_parquet($novos, filename = true)
    WHERE list_contains($cnpjs, TRY_CAST(NumCNPJDistribuidora AS BIGINT))
)
WHERE conjunto IS NULL OR conjunto NOT IN (SELECT codigo_do_conjunto FROM conjuntos_do_estado)
GROUP BY ALL ORDER BY ALL
"""

SQL_DOS_INDICADORES = """
SELECT
    count(*) AS linhas_no_arquivo,
    count(*) FILTER (WHERE list_contains($cnpjs, NumCNPJ) AND AnoIndice >= $primeiro_ano)
        AS linhas_das_distribuidoras_no_periodo,
    (SELECT count(*) FROM indicadores) AS linhas_distintas_do_recorte,
    (SELECT count(*) FROM (
        SELECT codigo_do_conjunto, indicador, ano, mes FROM indicadores
        GROUP BY ALL HAVING count(DISTINCT valor) > 1)) AS meses_com_valores_divergentes,
    (SELECT count(*) FROM indicadores_anuais) AS conjuntos_e_anos
FROM read_parquet($caminhos, union_by_name = true)
"""

SQL_DOS_LIMITES = """
SELECT
    count(*) AS linhas_no_arquivo,
    count(*) FILTER (WHERE list_contains($cnpjs, TRY_CAST(NumCNPJ AS BIGINT)))
        AS linhas_das_distribuidoras,
    (SELECT count(*) FROM limites) AS linhas_distintas,
    (SELECT count(*) FROM (SELECT codigo_do_conjunto, indicador, ano FROM limites
        GROUP BY ALL HAVING count(DISTINCT limite) > 1)) AS limites_divergentes
FROM read_csv($caminho, delim = ';', header = true, all_varchar = true)
"""

SQL_DO_INMET = """
SELECT ano_do_arquivo AS ano,
    count(*) AS linhas,
    count(*) FILTER (WHERE chuva_em_milimetros IS NOT NULL
        AND rajada_em_metros_por_segundo IS NOT NULL) AS horas_com_chuva_e_rajada,
    count(*) FILTER (WHERE chuva_em_milimetros IS NULL AND rajada_em_metros_por_segundo IS NULL)
        AS horas_sem_nenhuma_das_duas,
    count(DISTINCT estacao) AS estacoes
FROM medicoes_horarias GROUP BY ALL ORDER BY ALL
"""

SQL_DAS_HORAS_REPETIDAS_NO_INMET = """
SELECT count(*) AS instantes_repetidos,
       count(*) FILTER (WHERE valores > 1) AS instantes_com_valores_diferentes
FROM (
    SELECT estacao, instante_utc, count(*) AS vezes,
           count(DISTINCT (chuva_em_milimetros, rajada_em_metros_por_segundo)) AS valores
    FROM medicoes_horarias GROUP BY ALL HAVING count(*) > 1
)
"""


def _registros(conexao: duckdb.DuckDBPyConnection, sql: str, parametros: dict) -> list[dict]:
    resultado = conexao.execute(sql, parametros)
    nomes = [coluna[0] for coluna in resultado.description]
    return [dict(zip(nomes, linha, strict=True)) for linha in resultado.fetchall()]


def contar_arquivos_de_interrupcoes(
    conexao: duckdb.DuckDBPyConnection, recorte: Recorte, pasta_da_aneel: Path
) -> dict[str, dict[str, Any]]:
    """Etapas por ano: arquivo inteiro, distribuidoras, conjuntos do estado e recorte limpo."""
    arquivos = listar_arquivos_de_interrupcoes(pasta_da_aneel)
    por_ano: dict[str, dict[str, Any]] = {}
    for formato, sql in (("antigo", SQL_DO_ARQUIVO_ANTIGO), ("novo", SQL_DO_ARQUIVO_NOVO)):
        for arquivo in arquivos[formato]:
            ano = arquivo[-12:-8]
            parametros = {"arquivo": arquivo, "cnpjs": list(recorte.cnpjs)}
            por_ano[ano] = _registros(conexao, sql, parametros)[0]
    for linha in _registros(conexao, SQL_DO_RECORTE_POR_ANO, {}):
        ano = str(linha.pop("ano"))
        por_ano[ano].update(linha)
        por_ano[ano]["removidas_por_duplicata_exata"] = (
            por_ano[ano]["linhas_dos_conjuntos_do_estado"] - linha["linhas_distintas"]
        )
    return por_ano


def contar_distribuidoras_fora_do_estado(
    conexao: duckdb.DuckDBPyConnection, recorte: Recorte, pasta_da_aneel: Path
) -> list[dict]:
    """Linhas das distribuidoras do recorte em conjuntos fora do estado ou sem conjunto."""
    arquivos = listar_arquivos_de_interrupcoes(pasta_da_aneel)
    parametros = {
        "antigos": arquivos["antigo"],
        "novos": arquivos["novo"],
        "cnpjs": list(recorte.cnpjs),
    }
    return _registros(conexao, SQL_DAS_DISTRIBUIDORAS_FORA_DO_ESTADO, parametros)


def contar_indicadores_e_limites(
    conexao: duckdb.DuckDBPyConnection, recorte: Recorte, pasta_da_aneel: Path
) -> dict[str, Any]:
    """Etapas dos arquivos de indicadores e de limites."""
    cnpjs = list(recorte.cnpjs)
    return {
        "indicadores": _registros(
            conexao,
            SQL_DOS_INDICADORES,
            {
                "caminhos": listar_arquivos_de_indicadores(pasta_da_aneel),
                "cnpjs": cnpjs,
                "primeiro_ano": recorte.primeiro_ano,
            },
        )[0],
        "limites": _registros(
            conexao,
            SQL_DOS_LIMITES,
            {"caminho": str(pasta_da_aneel / ARQUIVO_DE_LIMITES), "cnpjs": cnpjs},
        )[0],
    }


def contar_clima(conexao: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Linhas horárias do INMET por ano e instantes repetidos entre arquivos."""
    return {
        "por_ano": _registros(conexao, SQL_DO_INMET, {}),
        "repeticoes": _registros(conexao, SQL_DAS_HORAS_REPETIDAS_NO_INMET, {})[0],
        "dias_por_estacao": conexao.execute("SELECT count(*) FROM clima_diario").fetchone()[0],
    }


def montar_linhagem(
    conexao: duckdb.DuckDBPyConnection, recorte: Recorte, pasta_bruta: Path
) -> dict[str, Any]:
    """Todas as contagens de etapa, prontas para gravar em JSON."""
    pasta_da_aneel = pasta_bruta / "aneel"
    return {
        "interrupcoes_por_ano": contar_arquivos_de_interrupcoes(conexao, recorte, pasta_da_aneel),
        "distribuidoras_do_recorte_fora_do_estado": contar_distribuidoras_fora_do_estado(
            conexao, recorte, pasta_da_aneel
        ),
        **contar_indicadores_e_limites(conexao, recorte, pasta_da_aneel),
        "clima": contar_clima(conexao),
    }
