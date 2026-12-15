"""Contagens de interrupções: estado, conjunto, município e páginas do site.

Regras da metodologia aplicadas aqui:

- entram as interrupções de 3 minutos ou mais (``entra_na_contagem``);
- cada uma conta no ano e no dia em que começou;
- a página de um município usa os conjuntos com mais interrupções registradas
  nele a partir de 2026, do maior para o menor, até somarem a parcela mínima, e
  soma os conjuntos inteiros (inclusive a parte em municípios vizinhos).
"""

from collections.abc import Collection
from datetime import date

import duckdb
import pandas as pd

from verificacao.recorte import (
    FRACAO_MINIMA_DO_ESPERADO_NO_MES,
    MEDIANA_MINIMA_PARA_JULGAR_O_MES,
    PRIMEIRO_ANO_DO_FORMATO_NOVO,
    Recorte,
)

SQL_DA_SERIE_DO_ESTADO = """
SELECT ano,
       count(*) AS quantidade,
       count(*) FILTER (WHERE NOT programada) AS quantidade_nao_programada
FROM interrupcoes WHERE entra_na_contagem GROUP BY ano ORDER BY ano
"""

SQL_DAS_PARCELAS = """
CREATE OR REPLACE TABLE parcelas AS
WITH contagem AS (
    SELECT codigo_do_municipio, codigo_do_conjunto, count(*) AS interrupcoes
    FROM interrupcoes
    WHERE entra_na_contagem AND codigo_do_municipio IS NOT NULL AND ano >= $ano_do_formato_novo
    GROUP BY ALL
)
SELECT *, interrupcoes / sum(interrupcoes) OVER (PARTITION BY codigo_do_municipio) AS parcela
FROM contagem
"""

SQL_DOS_CONJUNTOS_DAS_PAGINAS = """
CREATE OR REPLACE TABLE conjuntos_das_paginas AS
WITH ordenados AS (
    SELECT *,
        sum(parcela) OVER (
            PARTITION BY codigo_do_municipio ORDER BY parcela DESC, codigo_do_conjunto
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) - parcela AS parcela_dos_anteriores,
        row_number() OVER (
            PARTITION BY codigo_do_municipio ORDER BY parcela DESC, codigo_do_conjunto
        ) AS ordem
    FROM parcelas
    WHERE list_contains($municipios_aceitos, codigo_do_municipio)
)
SELECT codigo_do_municipio, codigo_do_conjunto, parcela, ordem
FROM ordenados WHERE parcela_dos_anteriores < $parcela_minima
"""

# Cada conjunto fica com o município (entre os que têm página) em que teve mais
# interrupções; empate pelo menor código, para a escolha não variar.
SQL_DAS_SEDES = """
CREATE OR REPLACE TABLE sede_de_cada_conjunto AS
SELECT codigo_do_conjunto, codigo_do_municipio
FROM parcelas
WHERE codigo_do_municipio IN (SELECT DISTINCT codigo_do_municipio FROM conjuntos_das_paginas)
QUALIFY row_number() OVER (
    PARTITION BY codigo_do_conjunto ORDER BY interrupcoes DESC, codigo_do_municipio
) = 1
"""

SQL_DO_RESUMO_DAS_PAGINAS = """
SELECT p.codigo_do_municipio, i.ano,
       count(*) AS quantidade,
       count(*) FILTER (WHERE NOT i.programada) AS quantidade_nao_programada,
       median(i.duracao_em_minutos) FILTER (WHERE NOT i.programada)
           AS mediana_de_restabelecimento_em_minutos
FROM conjuntos_de_cada_pagina p
JOIN interrupcoes i USING (codigo_do_conjunto)
WHERE i.entra_na_contagem
GROUP BY ALL ORDER BY ALL
"""

# Interrupções de conjuntos que não são principais nem antecessores de nenhuma
# página: entram no total do estado e em nenhuma página.
SQL_DAS_INTERRUPCOES_FORA_DAS_PAGINAS = """
SELECT ano, count(*) AS interrupcoes,
    count(*) FILTER (WHERE codigo_do_conjunto NOT IN
        (SELECT codigo_do_conjunto FROM conjuntos_de_cada_pagina)) AS fora_das_paginas
FROM interrupcoes WHERE entra_na_contagem GROUP BY ALL ORDER BY ALL
"""

SQL_DA_CONTAGEM_POR_CONJUNTO = """
SELECT codigo_do_conjunto, ano, count(*) AS quantidade,
       count(*) FILTER (WHERE NOT programada) AS quantidade_nao_programada
FROM interrupcoes WHERE entra_na_contagem GROUP BY ALL ORDER BY ALL
"""

SQL_DA_CONTAGEM_POR_MUNICIPIO_REGISTRADO = """
SELECT codigo_do_municipio, ano, count(*) AS quantidade
FROM interrupcoes
WHERE entra_na_contagem AND codigo_do_municipio IS NOT NULL
GROUP BY ALL ORDER BY ALL
"""

# Meses de cada distribuidora e ano, do primeiro com alguma interrupção até
# dezembro (no ano do último dia, até o mês dele), com a quantidade de cada um. A
# mediana é a dos meses com ao menos uma; o último mês do período só é esperado
# na proporção dos dias que já passaram.
SQL_DOS_MESES_AUSENTES = """
WITH por_mes AS (
    SELECT cnpj, ano, month(inicio) AS mes, count(*) AS interrupcoes
    FROM interrupcoes WHERE entra_na_contagem GROUP BY ALL
), por_ano AS (
    SELECT cnpj, ano, min(mes) AS primeiro_mes, median(interrupcoes) AS mediana
    FROM por_mes GROUP BY ALL
), calendario AS (
    SELECT a.cnpj, a.ano, a.mediana, CAST(m.mes AS INTEGER) AS mes,
        make_date(a.ano, CAST(m.mes AS INTEGER), 1) AS inicio_do_mes
    FROM por_ano a JOIN range(1, 13) AS m(mes) ON m.mes >= a.primeiro_mes
), esperados AS (
    SELECT c.cnpj, c.ano, c.mes, c.mediana, coalesce(p.interrupcoes, 0) AS interrupcoes,
        CASE WHEN c.inicio_do_mes = date_trunc('month', CAST($ultimo_dia AS DATE))
             THEN c.mediana * day(CAST($ultimo_dia AS DATE)) / day(last_day(c.inicio_do_mes))
             ELSE c.mediana END AS esperado
    FROM calendario c LEFT JOIN por_mes p USING (cnpj, ano, mes)
    WHERE c.inicio_do_mes <= CAST($ultimo_dia AS DATE)
)
SELECT cnpj, ano, mes, interrupcoes FROM esperados
WHERE interrupcoes = 0
   OR (mediana >= $mediana_minima
       AND interrupcoes < CAST($fracao_minima AS DOUBLE) * esperado)
"""


def contar_serie_do_estado(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Interrupções por ano somando todos os conjuntos do recorte, cada um uma vez."""
    return conexao.execute(SQL_DA_SERIE_DO_ESTADO).df()


def montar_conjuntos_das_paginas(
    conexao: duckdb.DuckDBPyConnection, recorte: Recorte, municipios_conhecidos: Collection[str]
) -> None:
    """Cria as tabelas de parcelas, conjuntos de cada página e sede de cada conjunto.

    Ganha página o município do estado que aparece nas interrupções com
    município e que o IBGE conhece (nome e malha).
    """
    conexao.execute(SQL_DAS_PARCELAS, {"ano_do_formato_novo": PRIMEIRO_ANO_DO_FORMATO_NOVO})
    aceitos = sorted(
        codigo
        for codigo in municipios_conhecidos
        if codigo.startswith(recorte.codigo_da_unidade_federativa)
    )
    conexao.execute(
        SQL_DOS_CONJUNTOS_DAS_PAGINAS,
        {"municipios_aceitos": aceitos, "parcela_minima": recorte.parcela_minima_dos_conjuntos},
    )
    conexao.execute(SQL_DAS_SEDES)


def contar_interrupcoes_fora_das_paginas(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Por ano: interrupções do estado e quantas não estão em nenhuma página."""
    return conexao.execute(SQL_DAS_INTERRUPCOES_FORA_DAS_PAGINAS).df()


def resumir_paginas_por_ano(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Quantidade, não programadas e mediana de restabelecimento por página e ano."""
    return conexao.execute(SQL_DO_RESUMO_DAS_PAGINAS).df()


def contar_por_conjunto_e_ano(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Contagem intermediária por conjunto elétrico (o site não a publica sozinha)."""
    return conexao.execute(SQL_DA_CONTAGEM_POR_CONJUNTO).df()


def contar_por_municipio_registrado(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Interrupções pelo município gravado na linha (só existe a partir de 2026)."""
    return conexao.execute(SQL_DA_CONTAGEM_POR_MUNICIPIO_REGISTRADO).df()


def listar_meses_ausentes(
    conexao: duckdb.DuckDBPyConnection, recorte: Recorte, ultimo_dia: date
) -> list[dict[str, int | str]]:
    """Meses sem interrupções, ou com muito menos que o esperado, de cada distribuidora e ano.

    A distribuidora é a do CNPJ gravado na própria linha de interrupção.
    """
    parametros = {
        "ultimo_dia": ultimo_dia,
        "mediana_minima": MEDIANA_MINIMA_PARA_JULGAR_O_MES,
        "fracao_minima": FRACAO_MINIMA_DO_ESPERADO_NO_MES,
    }
    ausentes = [
        {
            "sigla_da_distribuidora": recorte.sigla_por_cnpj[cnpj],
            "ano": ano,
            "mes": mes,
            "interrupcoes": interrupcoes,
        }
        for cnpj, ano, mes, interrupcoes in conexao.execute(
            SQL_DOS_MESES_AUSENTES, parametros
        ).fetchall()
    ]
    return sorted(
        ausentes, key=lambda item: (item["ano"], item["mes"], item["sigla_da_distribuidora"])
    )


def encontrar_ultimo_dia_com_interrupcao(conexao: duckdb.DuckDBPyConnection) -> date:
    """Dia da última interrupção publicada no recorte."""
    return conexao.execute("SELECT max(data_de_inicio) FROM interrupcoes").fetchone()[0]
