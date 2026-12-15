"""Classificação dos dias em clima severo, tempo bom ou sem dado, e resumo das interrupções.

Regras declaradas na metodologia, aplicadas em SQL:

- em cada dia vale a primeira estação da ordem que mediu o mínimo de horas, ou
  que, mesmo com menos horas, registrou rajada ou chuva no limiar (o que foi
  medido perto vale); se nenhuma serve, o dia fica sem dado;
- clima severo: rajada no limiar ou acima, ou chuva no limiar ou acima;
- tempo bom: os demais dias com o mínimo de horas medidas.

Uma "localidade" é um município (páginas) ou um conjunto elétrico (análise do
estado). As tabelas ``localidades`` e ``interrupcoes_por_dia`` são trocadas a
cada análise.
"""

from dataclasses import dataclass
from datetime import date

import duckdb
import pandas as pd

CLIMA_SEVERO = "clima_severo"
TEMPO_BOM = "tempo_bom"
SEM_DADO = "sem_dado_meteorologico"


@dataclass(frozen=True)
class Limiares:
    """Limiares de um dia severo e mínimo de horas medidas."""

    chuva_em_milimetros: float
    rajada_em_quilometros_por_hora: float
    minimo_de_horas: int


SQL_DOS_DIAS = """
CREATE OR REPLACE TABLE dias AS
WITH calendario AS (
    SELECT CAST(dia AS DATE) AS data
    FROM generate_series(CAST($primeiro AS TIMESTAMP), CAST($ultimo AS TIMESTAMP),
                         INTERVAL 1 DAY) AS serie(dia)
), candidatas AS (
    SELECT l.localidade, c.data, c.estacao, l.ordem, c.horas_medidas,
        c.chuva_em_milimetros, c.rajada_em_quilometros_por_hora,
        coalesce(c.rajada_em_quilometros_por_hora >= $rajada_da_escolha, false)
            OR coalesce(c.chuva_em_milimetros >= $chuva_da_escolha, false)
            OR c.horas_medidas >= $minimo_de_horas AS serve,
        coalesce(c.rajada_em_quilometros_por_hora >= $rajada, false)
            OR coalesce(c.chuva_em_milimetros >= $chuva, false) AS severo
    FROM localidades l JOIN clima_diario c ON c.estacao = l.estacao
), escolhidas AS (
    SELECT * FROM candidatas
    QUALIFY row_number() OVER (
        PARTITION BY localidade, data
        ORDER BY serve DESC, CASE WHEN serve THEN 0 ELSE horas_medidas END DESC, ordem
    ) = 1
), periodo AS (
    SELECT localidade,
        greatest(CAST($primeiro AS DATE), coalesce(min(primeiro_dia), CAST($primeiro AS DATE)))
            AS primeiro_dia,
        least(CAST($ultimo AS DATE), coalesce(min(ultimo_dia), CAST($ultimo AS DATE)))
            AS ultimo_dia
    FROM localidades GROUP BY ALL
)
SELECT p.localidade, d.data, e.estacao, e.chuva_em_milimetros,
    e.rajada_em_quilometros_por_hora,
    CASE WHEN e.severo THEN 'clima_severo'
         WHEN e.horas_medidas >= $minimo_de_horas THEN 'tempo_bom'
         ELSE 'sem_dado_meteorologico' END AS tipo_de_dia
FROM periodo p
JOIN calendario d ON d.data BETWEEN p.primeiro_dia AND p.ultimo_dia
LEFT JOIN escolhidas e ON e.localidade = p.localidade AND e.data = d.data
"""

SQL_DO_RESUMO_POR_TIPO = """
SELECT d.tipo_de_dia,
       count(*) AS dias,
       coalesce(sum(i.interrupcoes), 0) AS interrupcoes,
       coalesce(sum(i.unidades_consumidoras), 0) AS unidades_consumidoras
FROM dias d
LEFT JOIN interrupcoes_por_dia i USING (localidade, data)
GROUP BY ALL
"""

SQL_DO_RESUMO_POR_LOCALIDADE_E_ANO = """
SELECT d.localidade, year(d.data) AS ano, d.tipo_de_dia,
       count(*) AS dias, coalesce(sum(i.interrupcoes), 0) AS interrupcoes
FROM dias d
LEFT JOIN interrupcoes_por_dia i USING (localidade, data)
GROUP BY ALL
"""


def registrar_localidades(conexao: duckdb.DuckDBPyConnection, localidades: pd.DataFrame) -> None:
    """Grava as localidades: ``localidade``, ``estacao``, ``ordem`` e, se houver, o período.

    ``primeiro_dia`` e ``ultimo_dia`` limitam os dias contados da localidade
    (existência do conjunto); ausentes, vale o período inteiro da análise.
    """
    tabela = localidades.copy()
    for coluna in ("primeiro_dia", "ultimo_dia"):
        if coluna not in tabela.columns:
            tabela[coluna] = pd.NaT
        tabela[coluna] = pd.to_datetime(tabela[coluna])
    conexao.register("localidades_novas", tabela)
    conexao.execute(
        "CREATE OR REPLACE TABLE localidades AS SELECT CAST(localidade AS VARCHAR) AS localidade, "
        "estacao, ordem, CAST(primeiro_dia AS DATE) AS primeiro_dia, "
        "CAST(ultimo_dia AS DATE) AS ultimo_dia FROM localidades_novas"
    )
    conexao.unregister("localidades_novas")


def classificar_dias(
    conexao: duckdb.DuckDBPyConnection,
    periodo: tuple[date, date],
    limiares: Limiares,
    limiares_da_escolha: Limiares | None = None,
) -> None:
    """Cria a tabela ``dias`` para todas as localidades registradas.

    ``limiares_da_escolha`` permite escolher a estação do dia com outros
    limiares (o pipeline escolhe sempre com os limiares em uso); sem ele, a
    escolha usa os mesmos limiares da classificação, como diz a metodologia.
    """
    escolha = limiares_da_escolha or limiares
    conexao.execute(
        SQL_DOS_DIAS,
        {
            "primeiro": periodo[0],
            "ultimo": periodo[1],
            "chuva": limiares.chuva_em_milimetros,
            "rajada": limiares.rajada_em_quilometros_por_hora,
            "chuva_da_escolha": escolha.chuva_em_milimetros,
            "rajada_da_escolha": escolha.rajada_em_quilometros_por_hora,
            "minimo_de_horas": limiares.minimo_de_horas,
        },
    )


def resumir_por_tipo_de_dia(conexao: duckdb.DuckDBPyConnection) -> dict[str, dict[str, int]]:
    """Dias, interrupções e unidades atingidas por tipo de dia, somando as localidades."""
    resumo = {
        tipo: {"dias": 0, "interrupcoes": 0, "unidades_consumidoras": 0}
        for tipo in (CLIMA_SEVERO, TEMPO_BOM, SEM_DADO)
    }
    for tipo, dias, interrupcoes, unidades in conexao.execute(SQL_DO_RESUMO_POR_TIPO).fetchall():
        resumo[tipo] = {
            "dias": int(dias),
            "interrupcoes": int(interrupcoes),
            "unidades_consumidoras": int(unidades),
        }
    return resumo


def resumir_por_localidade_e_ano(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Dias e interrupções por localidade, ano e tipo de dia."""
    return conexao.execute(SQL_DO_RESUMO_POR_LOCALIDADE_E_ANO).df()


def calcular_razao_e_percentual(resumo: dict[str, dict[str, int]]) -> dict[str, float | None]:
    """Razão entre interrupções por dia (severo / bom) e percentual em tempo bom.

    O percentual usa só as interrupções em dias classificados (severo ou bom),
    como declara a metodologia.
    """
    severo, bom = resumo[CLIMA_SEVERO], resumo[TEMPO_BOM]
    por_dia_severo = severo["interrupcoes"] / severo["dias"] if severo["dias"] else None
    por_dia_bom = bom["interrupcoes"] / bom["dias"] if bom["dias"] else None
    classificadas = severo["interrupcoes"] + bom["interrupcoes"]
    razao = por_dia_severo / por_dia_bom if por_dia_severo is not None and por_dia_bom else None
    return {
        "interrupcoes_por_dia_em_clima_severo": por_dia_severo,
        "interrupcoes_por_dia_em_tempo_bom": por_dia_bom,
        "razao_entre_clima_severo_e_tempo_bom": razao,
        "percentual_em_tempo_bom": 100 * bom["interrupcoes"] / classificadas
        if classificadas
        else None,
    }
