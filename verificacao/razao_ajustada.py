"""Razão entre clima severo e tempo bom, por unidade de contagem e comparação.

No estado, a razão agregada soma todos os conjuntos antes de dividir; nela, conjuntos com
muitas interrupções e muitos dias severos pesam dos dois lados. A razão
ajustada compara cada estrato com ele mesmo:

    soma das interrupções em dias severos
    / soma, sobre os estratos, de (dias severos x interrupções por dia de tempo bom)

O estrato é o conjunto, ou o conjunto em cada mês do ano (janeiro a dezembro,
juntando os anos). Estrato sem nenhum dia de tempo bom sai dos dois lados da
divisão. Com um estrato só, a fórmula é a da razão agregada.

Unidade "registro": cada interrupção não programada contada. Unidade "instante":
as do mesmo conjunto com o mesmo instante de início contam uma vez.

Na página de um município, o estrato é cada conjunto dela (principais e
antecessores), com os dias da página em que o conjunto existia.
"""

from itertools import product

import duckdb

from verificacao.arredondamento import arredondar
from verificacao.publicados import chave_do_metodo

REGISTRO = "registro"
INSTANTE = "instante"
AGREGADA = "agregada"
POR_CONJUNTO = "conjunto"
POR_CONJUNTO_E_MES = "conjunto_e_mes"
UNIDADES = (REGISTRO, INSTANTE)
COMPARACOES = (AGREGADA, POR_CONJUNTO, POR_CONJUNTO_E_MES)

# Lê ``dias`` e ``interrupcoes_das_localidades`` da análise do estado, em que
# cada localidade é um conjunto.
SQL_DA_RAZAO = """
WITH contadas AS (
    SELECT localidade, data,
        CASE WHEN $unidade = 'instante' THEN count(DISTINCT inicio) ELSE count(*) END
            AS interrupcoes
    FROM interrupcoes_das_localidades GROUP BY localidade, data
), estratos AS (
    SELECT
        CASE WHEN $comparacao <> 'agregada' THEN d.localidade END AS conjunto,
        CASE WHEN $comparacao = 'conjunto_e_mes' THEN month(d.data) END AS mes,
        count(*) FILTER (WHERE d.tipo_de_dia = 'clima_severo') AS dias_severos,
        count(*) FILTER (WHERE d.tipo_de_dia = 'tempo_bom') AS dias_bons,
        coalesce(sum(c.interrupcoes) FILTER (WHERE d.tipo_de_dia = 'clima_severo'), 0)
            AS em_dias_severos,
        coalesce(sum(c.interrupcoes) FILTER (WHERE d.tipo_de_dia = 'tempo_bom'), 0)
            AS em_dias_bons
    FROM dias d LEFT JOIN contadas c USING (localidade, data)
    GROUP BY ALL
)
SELECT sum(em_dias_severos) / nullif(sum(dias_severos * (em_dias_bons / dias_bons)), 0)
FROM estratos WHERE dias_bons > 0
"""


# Lê ``dias`` da análise das páginas. Um conjunto sem DEC publicado não tem data
# de criação conhecida e conta o período inteiro, como na análise do estado.
SQL_DA_RAZAO_DE_CADA_PAGINA = """
WITH contadas AS (
    SELECT codigo_do_conjunto, data_de_inicio AS data, count(*) AS interrupcoes
    FROM interrupcoes_da_analise WHERE entra_na_contagem AND NOT programada GROUP BY ALL
), estratos AS (
    SELECT d.localidade, p.codigo_do_conjunto,
        count(*) FILTER (WHERE d.tipo_de_dia = 'clima_severo') AS dias_severos,
        count(*) FILTER (WHERE d.tipo_de_dia = 'tempo_bom') AS dias_bons,
        coalesce(sum(c.interrupcoes) FILTER (WHERE d.tipo_de_dia = 'clima_severo'), 0)
            AS em_dias_severos,
        coalesce(sum(c.interrupcoes) FILTER (WHERE d.tipo_de_dia = 'tempo_bom'), 0)
            AS em_dias_bons
    FROM dias d
    JOIN conjuntos_de_cada_pagina p ON p.codigo_do_municipio = d.localidade
    LEFT JOIN periodo_de_cada_conjunto e ON e.codigo_do_conjunto = p.codigo_do_conjunto
    LEFT JOIN contadas c ON c.codigo_do_conjunto = p.codigo_do_conjunto AND c.data = d.data
    WHERE d.data >= coalesce(e.primeiro_dia, d.data) AND d.data <= coalesce(e.ultimo_dia, d.data)
    GROUP BY ALL
)
SELECT localidade,
    sum(em_dias_severos) / nullif(sum(dias_severos * (em_dias_bons / dias_bons)), 0) AS razao
FROM estratos WHERE dias_bons > 0 GROUP BY ALL
"""


def calcular_razao(
    conexao: duckdb.DuckDBPyConnection, unidade: str, comparacao: str
) -> float | None:
    """Razão com os dias já classificados em ``dias``; sem base de comparação, ``None``."""
    parametros = {"unidade": unidade, "comparacao": comparacao}
    ((razao,),) = conexao.execute(SQL_DA_RAZAO, parametros).fetchall()
    return razao


def calcular_razao_por_metodo(conexao: duckdb.DuckDBPyConnection) -> dict[str, float | None]:
    """As seis razões (unidade x comparação), com a chave ``unidade/comparacao``."""
    return {
        chave_do_metodo(unidade, comparacao): arredondar(
            calcular_razao(conexao, unidade, comparacao)
        )
        for unidade, comparacao in product(UNIDADES, COMPARACOES)
    }


def calcular_razao_ajustada_das_paginas(
    conexao: duckdb.DuckDBPyConnection,
) -> dict[str, float | None]:
    """Razão ajustada de cada página; a página sem nenhum dia de tempo bom não aparece."""
    return dict(conexao.execute(SQL_DA_RAZAO_DE_CADA_PAGINA).fetchall())
