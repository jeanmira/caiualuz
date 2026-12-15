"""Período de existência dos conjuntos, conjuntos antecessores e localidades do estado.

Regras declaradas (metodologia e registro de decisões):

- cada conjunto conta dias a partir do primeiro mês com DEC publicado; um
  conjunto extinto para no último mês com DEC. "Extinto", aqui, é o conjunto
  cujo último DEC é anterior ao último mês publicado pela mesma distribuidora
  (o texto não define; é a leitura mais literal de "deixou de ter dados");
- conjunto sem nenhum DEC publicado conta o período inteiro (sem data de
  criação conhecida, não há como encurtar);
- num município cujos conjuntos principais foram todos criados depois do
  início do período, os anos anteriores vêm dos conjuntos que a ligação da
  ANEEL associa ao município e que terminaram antes do início do mais antigo
  dos principais; cada antecessor entra inteiro;
- a página de um município conta a partir do conjunto mais antigo que a
  atende, antecessores incluídos;
- na análise do estado, conjunto sem sede no arquivo de 2026 usa o clima do
  município mais populoso da ligação que tem página.
"""

from datetime import date

import duckdb
import pandas as pd

SQL_DO_PERIODO_DE_CADA_CONJUNTO = """
CREATE OR REPLACE TABLE periodo_de_cada_conjunto AS
WITH meses AS (
    SELECT codigo_do_conjunto, cnpj, make_date(ano, mes, 1) AS mes
    FROM indicadores WHERE indicador = 'DEC' AND valor IS NOT NULL
), por_conjunto AS (
    SELECT codigo_do_conjunto, any_value(cnpj) AS cnpj,
           min(mes) AS primeiro_mes, max(mes) AS ultimo_mes
    FROM meses GROUP BY ALL
), por_distribuidora AS (
    SELECT cnpj, max(mes) AS ultimo_mes_da_distribuidora FROM meses GROUP BY ALL
)
SELECT c.codigo_do_conjunto, c.primeiro_mes AS primeiro_dia,
    CASE WHEN c.ultimo_mes < d.ultimo_mes_da_distribuidora THEN last_day(c.ultimo_mes) END
        AS ultimo_dia
FROM por_conjunto c JOIN por_distribuidora d USING (cnpj)
"""

SQL_DOS_ANTECESSORES = """
CREATE OR REPLACE TABLE conjuntos_antecessores AS
WITH inicio_dos_principais AS (
    SELECT p.codigo_do_municipio,
           min(coalesce(e.primeiro_dia, CAST($inicio AS DATE))) AS inicio_do_mais_antigo
    FROM conjuntos_das_paginas p
    LEFT JOIN periodo_de_cada_conjunto e USING (codigo_do_conjunto)
    GROUP BY ALL
)
SELECT DISTINCT l.codigo_do_municipio, l.codigo_do_conjunto
FROM inicio_dos_principais p
JOIN ligacao l USING (codigo_do_municipio)
JOIN periodo_de_cada_conjunto e ON e.codigo_do_conjunto = l.codigo_do_conjunto
WHERE p.inicio_do_mais_antigo > CAST($inicio AS DATE)
  AND e.ultimo_dia IS NOT NULL
  AND e.ultimo_dia < p.inicio_do_mais_antigo
"""

SQL_DOS_CONJUNTOS_DE_CADA_PAGINA = """
CREATE OR REPLACE TABLE conjuntos_de_cada_pagina AS
SELECT codigo_do_municipio, codigo_do_conjunto FROM conjuntos_das_paginas
UNION
SELECT codigo_do_municipio, codigo_do_conjunto FROM conjuntos_antecessores
"""

SQL_DO_INICIO_DE_CADA_PAGINA = """
CREATE OR REPLACE TABLE inicio_de_cada_pagina AS
SELECT p.codigo_do_municipio,
       greatest(CAST($inicio AS DATE),
                min(coalesce(e.primeiro_dia, CAST($inicio AS DATE)))) AS primeiro_dia
FROM conjuntos_de_cada_pagina p
LEFT JOIN periodo_de_cada_conjunto e USING (codigo_do_conjunto)
GROUP BY ALL
"""

# Conjuntos da análise do estado: todos os do recorte com indicadores ou com
# alguma interrupção contada (um conjunto sem DEC publicado continua sendo do
# estado). A sede vem do arquivo de 2026; sem ela, o município mais populoso da
# ligação entre os que têm página.
SQL_DAS_SEDES_DO_ESTADO = """
CREATE OR REPLACE TABLE sede_na_analise_do_estado AS
WITH conjuntos AS (
    SELECT codigo_do_conjunto FROM indicadores_anuais
    UNION
    SELECT codigo_do_conjunto FROM interrupcoes WHERE entra_na_contagem
), pela_populacao AS (
    SELECT l.codigo_do_conjunto, l.codigo_do_municipio
    FROM ligacao l JOIN populacao p USING (codigo_do_municipio)
    WHERE l.codigo_do_municipio IN (SELECT codigo_do_municipio FROM inicio_de_cada_pagina)
    QUALIFY row_number() OVER (
        PARTITION BY l.codigo_do_conjunto ORDER BY p.populacao DESC, l.codigo_do_municipio
    ) = 1
)
SELECT c.codigo_do_conjunto,
       coalesce(s.codigo_do_municipio, p.codigo_do_municipio) AS codigo_do_municipio,
       s.codigo_do_municipio IS NULL AS sede_pela_populacao
FROM conjuntos c
LEFT JOIN sede_de_cada_conjunto s USING (codigo_do_conjunto)
LEFT JOIN pela_populacao p USING (codigo_do_conjunto)
WHERE coalesce(s.codigo_do_municipio, p.codigo_do_municipio) IS NOT NULL
"""


def montar_exposicao(
    conexao: duckdb.DuckDBPyConnection, inicio: date, populacao: dict[str, int]
) -> None:
    """Cria as tabelas de período, antecessores, conjuntos de cada página e sedes do estado.

    Precisa de ``conjuntos_das_paginas``, ``sede_de_cada_conjunto``,
    ``indicadores`` e ``indicadores_anuais`` já montadas.
    """
    conexao.execute(SQL_DO_PERIODO_DE_CADA_CONJUNTO)
    conexao.execute(SQL_DOS_ANTECESSORES, {"inicio": inicio})
    conexao.execute(SQL_DOS_CONJUNTOS_DE_CADA_PAGINA)
    conexao.execute(SQL_DO_INICIO_DE_CADA_PAGINA, {"inicio": inicio})
    tabela_de_populacao = pd.DataFrame(
        {"codigo_do_municipio": list(populacao), "populacao": list(populacao.values())}
    )
    conexao.register("populacao_lida", tabela_de_populacao)
    conexao.execute("CREATE OR REPLACE TABLE populacao AS SELECT * FROM populacao_lida")
    conexao.unregister("populacao_lida")
    conexao.execute(SQL_DAS_SEDES_DO_ESTADO)
