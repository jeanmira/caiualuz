"""Cobertura das medições do tempo: que anos de cada localidade entram na comparação.

Com poucos dias medidos, os classificados de um ano são quase só os severos
(uma rajada ou chuva no limiar vale mesmo com a estação incompleta). Regras
declaradas:

- dias considerados: os dias do ano dentro da exposição da localidade, já sem os
  meses ausentes do arquivo (a tabela ``dias``);
- dias com medição: os considerados em que alguma das estações da localidade
  mediu ao menos o mínimo de horas; não depende dos limiares de chuva e rajada;
- cobertura: com medição sobre considerados; o ano com cobertura abaixo do
  mínimo sai inteiro, com os dias e as interrupções dele.

Um ano sem nenhum dia considerado não tem cobertura e não aparece na tabela.
"""

from typing import Any

import duckdb

from verificacao.arredondamento import arredondar

# Lê ``localidades`` e ``dias`` da análise em curso. As estações precisam ser
# todas as da localidade, mesmo quando a conta seguinte usa só a mais próxima.
SQL_DA_COBERTURA_POR_ANO = """
CREATE OR REPLACE TABLE cobertura_por_ano AS
WITH medidos AS (
    SELECT DISTINCT l.localidade, c.data
    FROM localidades l JOIN clima_diario c ON c.estacao = l.estacao
    WHERE c.horas_medidas >= $minimo_de_horas
)
SELECT d.localidade, year(d.data) AS ano,
       count(*) AS dias_considerados,
       count(m.data) AS dias_com_medicao,
       count(m.data) / count(*) AS cobertura
FROM dias d LEFT JOIN medidos m ON m.localidade = d.localidade AND m.data = d.data
GROUP BY ALL
"""

SQL_QUE_RETIRA_OS_ANOS_SEM_COBERTURA = """
DELETE FROM dias USING cobertura_por_ano c
WHERE dias.localidade = c.localidade AND year(dias.data) = c.ano
  AND c.cobertura < CAST($minimo AS DOUBLE)
"""

SQL_DOS_ANOS_DE_CADA_LOCALIDADE = """
SELECT localidade, ano, dias_considerados, dias_com_medicao, cobertura,
       cobertura >= CAST($minimo AS DOUBLE) AS entra_na_comparacao
FROM cobertura_por_ano ORDER BY localidade, ano
"""

SQL_DOS_PARES_QUE_ENTRAM = """
SELECT count(*) FROM cobertura_por_ano WHERE cobertura >= CAST($minimo AS DOUBLE)
"""


def montar_cobertura_por_ano(conexao: duckdb.DuckDBPyConnection, minimo_de_horas: int) -> None:
    """Cria ``cobertura_por_ano`` (localidade e ano) a partir de ``dias`` e ``localidades``."""
    conexao.execute(SQL_DA_COBERTURA_POR_ANO, {"minimo_de_horas": minimo_de_horas})


def retirar_anos_sem_cobertura(conexao: duckdb.DuckDBPyConnection, minimo: float) -> None:
    """Tira de ``dias`` os anos de cada localidade com cobertura abaixo do mínimo."""
    conexao.execute(SQL_QUE_RETIRA_OS_ANOS_SEM_COBERTURA, {"minimo": minimo})


def contar_pares_que_entram(conexao: duckdb.DuckDBPyConnection, minimo: float) -> int:
    """Pares de localidade e ano com a cobertura mínima."""
    ((pares,),) = conexao.execute(SQL_DOS_PARES_QUE_ENTRAM, {"minimo": minimo}).fetchall()
    return int(pares)


def contar_localidades(conexao: duckdb.DuckDBPyConnection) -> int:
    """Localidades com algum dia considerado, com ou sem a cobertura mínima."""
    consulta = "SELECT count(DISTINCT localidade) FROM cobertura_por_ano"
    ((localidades,),) = conexao.execute(consulta).fetchall()
    return int(localidades)


def listar_cobertura_por_ano(
    conexao: duckdb.DuckDBPyConnection, minimo: float
) -> dict[str, dict[str, list[Any]]]:
    """De cada localidade e ano: considerados, com medição, cobertura e se entra."""
    anos: dict[str, dict[str, list[Any]]] = {}
    for localidade, ano, *valores in conexao.execute(
        SQL_DOS_ANOS_DE_CADA_LOCALIDADE, {"minimo": minimo}
    ).fetchall():
        anos.setdefault(localidade, {})[str(ano)] = [arredondar(valor) for valor in valores]
    return anos
