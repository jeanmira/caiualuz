"""DEC, FEC e limites por conjunto: oficiais, recalculados das interrupções e ranking.

O DEC e o FEC anuais do site são a soma dos valores mensais que a ANEEL publica
no arquivo de indicadores. Aqui a mesma soma é refeita em SQL e, por outro
caminho, o DEC e o FEC são recalculados a partir das interrupções, pela fórmula
do PRODIST (Módulo 8): soma de unidades atingidas x horas (DEC) ou de unidades
atingidas (FEC) no mês, dividida pelo número de unidades do conjunto no mês,
só com interrupções de 3 minutos ou mais e sem expurgo.
"""

import duckdb
import pandas as pd

MESES_DE_UM_ANO_COMPLETO = 12
FRACAO_MINIMA_DE_CONJUNTOS_COMPLETOS = 0.5
# Cada valor mensal oficial vem arredondado a 0,01; a soma de n meses pode se
# afastar do valor exato em até n x 0,005.
ERRO_MAXIMO_DE_ARREDONDAMENTO_POR_MES = 0.005
LIMITE_DE_DIFERENCA_RELATIVA = 0.02

SQL_DOS_INDICADORES_ANUAIS = """
CREATE OR REPLACE TABLE indicadores_anuais AS
WITH anos AS (
    SELECT DISTINCT codigo_do_conjunto, ano FROM indicadores WHERE indicador IN ('DEC', 'FEC')
), somas AS (
    SELECT codigo_do_conjunto, ano,
        round(sum(valor) FILTER (WHERE indicador = 'DEC'), 2) AS dec,
        round(sum(valor) FILTER (WHERE indicador = 'FEC'), 2) AS fec,
        count(DISTINCT mes) FILTER (WHERE indicador = 'DEC' AND valor IS NOT NULL)
            AS meses_com_dado
    FROM indicadores GROUP BY ALL
), consumidores AS (
    SELECT codigo_do_conjunto, ano, CAST(round(valor) AS BIGINT) AS consumidores
    FROM indicadores WHERE indicador = 'NumCon'
    QUALIFY row_number() OVER (PARTITION BY codigo_do_conjunto, ano ORDER BY mes DESC) = 1
), limites_do_ano AS (
    SELECT codigo_do_conjunto, ano,
        max(limite) FILTER (WHERE indicador = 'DEC') AS limite_de_dec,
        max(limite) FILTER (WHERE indicador = 'FEC') AS limite_de_fec
    FROM limites GROUP BY ALL
)
SELECT a.codigo_do_conjunto, a.ano, s.dec, s.fec, s.meses_com_dado,
    s.meses_com_dado = $meses_completos AS ano_completo,
    c.consumidores, l.limite_de_dec, l.limite_de_fec,
    CASE WHEN l.limite_de_dec > 0 THEN s.dec / l.limite_de_dec END AS razao_de_dec,
    CASE WHEN l.limite_de_fec > 0 THEN s.fec / l.limite_de_fec END AS razao_de_fec
FROM anos a
JOIN somas s USING (codigo_do_conjunto, ano)
LEFT JOIN consumidores c USING (codigo_do_conjunto, ano)
LEFT JOIN limites_do_ano l USING (codigo_do_conjunto, ano)
"""

SQL_DO_ANO_DE_REFERENCIA = """
SELECT max(ano) FROM (
    SELECT ano FROM indicadores_anuais GROUP BY ano
    HAVING avg(CAST(ano_completo AS INTEGER)) >= $fracao_minima
)
"""

SQL_DO_RANKING = """
SELECT codigo_do_conjunto, dec, limite_de_dec, razao_de_dec,
    CASE WHEN razao_de_dec IS NOT NULL THEN
        count(razao_de_dec) OVER (ORDER BY razao_de_dec DESC NULLS LAST, codigo_do_conjunto
                                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
    END AS posicao
FROM indicadores_anuais
WHERE ano = $ano AND ano_completo
ORDER BY razao_de_dec DESC NULLS LAST, codigo_do_conjunto
"""

SQL_DOS_ACIMA_DO_LIMITE = """
SELECT ano,
    count(*) AS conjuntos_com_limite,
    count(*) FILTER (WHERE dec > limite_de_dec) AS acima_do_limite_de_dec,
    count(*) FILTER (WHERE fec > limite_de_fec) AS acima_do_limite_de_fec,
    bool_and(ano_completo) AS ano_completo
FROM indicadores_anuais
WHERE razao_de_dec IS NOT NULL
GROUP BY ano ORDER BY ano
"""

SQL_DO_DEC_A_PARTIR_DAS_INTERRUPCOES = """
WITH mensal AS (
    SELECT codigo_do_conjunto, ano, month(inicio) AS mes,
        sum(unidades_consumidoras * duracao_em_minutos / 60) FILTER (WHERE sem_expurgo) AS chi,
        sum(unidades_consumidoras) FILTER (WHERE sem_expurgo) AS ci,
        sum(unidades_consumidoras * duracao_em_minutos / 60) AS chi_com_expurgos
    FROM interrupcoes WHERE entra_na_contagem GROUP BY ALL
), oficial AS (
    SELECT codigo_do_conjunto, ano, mes,
        max(valor) FILTER (WHERE indicador = 'DEC') AS dec,
        max(valor) FILTER (WHERE indicador = 'FEC') AS fec,
        max(valor) FILTER (WHERE indicador = 'NumCon') AS consumidores
    FROM indicadores GROUP BY ALL
), meses_da_distribuidora AS (
    SELECT DISTINCT cnpj, ano, month(inicio) AS mes FROM interrupcoes
), cnpj_do_conjunto AS (
    SELECT codigo_do_conjunto, any_value(cnpj) AS cnpj FROM indicadores GROUP BY ALL
)
SELECT o.codigo_do_conjunto, o.ano,
    sum(o.dec) AS dec_oficial, sum(o.fec) AS fec_oficial,
    count(o.dec) AS meses_oficiais,
    sum(o.dec) FILTER (WHERE d.mes IS NOT NULL) AS dec_oficial_nos_meses_do_arquivo,
    sum(o.fec) FILTER (WHERE d.mes IS NOT NULL) AS fec_oficial_nos_meses_do_arquivo,
    count(d.mes) AS meses_no_arquivo_de_interrupcoes,
    sum(coalesce(m.chi, 0) / o.consumidores) FILTER (WHERE d.mes IS NOT NULL) AS dec_recalculado,
    sum(coalesce(m.ci, 0) / o.consumidores) FILTER (WHERE d.mes IS NOT NULL) AS fec_recalculado,
    sum(coalesce(m.chi_com_expurgos, 0) / o.consumidores) FILTER (WHERE d.mes IS NOT NULL)
        AS dec_recalculado_com_expurgos
FROM oficial o
JOIN cnpj_do_conjunto c USING (codigo_do_conjunto)
LEFT JOIN mensal m USING (codigo_do_conjunto, ano, mes)
LEFT JOIN meses_da_distribuidora d ON d.cnpj = c.cnpj AND d.ano = o.ano AND d.mes = o.mes
WHERE o.dec IS NOT NULL AND o.consumidores > 0
GROUP BY ALL ORDER BY ALL
"""


def montar_indicadores_anuais(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Cria e devolve ``indicadores_anuais``: uma linha por conjunto e ano."""
    conexao.execute(SQL_DOS_INDICADORES_ANUAIS, {"meses_completos": MESES_DE_UM_ANO_COMPLETO})
    return conexao.execute("SELECT * FROM indicadores_anuais ORDER BY ALL").df()


def encontrar_ano_de_referencia(conexao: duckdb.DuckDBPyConnection) -> int:
    """Último ano em que ao menos metade dos conjuntos tem os 12 meses publicados."""
    parametros = {"fracao_minima": FRACAO_MINIMA_DE_CONJUNTOS_COMPLETOS}
    return int(conexao.execute(SQL_DO_ANO_DE_REFERENCIA, parametros).fetchone()[0])


def montar_ranking(conexao: duckdb.DuckDBPyConnection, ano: int) -> pd.DataFrame:
    """Conjuntos completos do ano, da maior razão DEC/limite para a menor."""
    return conexao.execute(SQL_DO_RANKING, {"ano": ano}).df()


def contar_acima_do_limite(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Conjuntos com limite publicado e quantos passaram do limite de DEC e de FEC, por ano."""
    return conexao.execute(SQL_DOS_ACIMA_DO_LIMITE).df()


def recalcular_dec_e_fec_das_interrupcoes(conexao: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """DEC e FEC por conjunto e ano refeitos a partir das interrupções, ao lado do oficial.

    Só entram os meses em que a distribuidora tem alguma interrupção no arquivo;
    o oficial é somado nos mesmos meses (``*_nos_meses_do_arquivo``), para que
    um mês ausente do arquivo de interrupções não pareça erro de cálculo.
    """
    tabela = conexao.execute(SQL_DO_DEC_A_PARTIR_DAS_INTERRUPCOES).df()
    return tabela.assign(
        explicacao_do_dec=tabela.apply(_explicar_diferenca, axis=1, args=("dec",)),
        explicacao_do_fec=tabela.apply(_explicar_diferenca, axis=1, args=("fec",)),
    )


def _explicar_diferenca(linha: pd.Series, indicador: str) -> str:
    """Classifica a diferença entre o recalculado e o oficial de um conjunto e ano."""
    oficial = linha[f"{indicador}_oficial"]
    nos_meses = linha[f"{indicador}_oficial_nos_meses_do_arquivo"]
    recalculado = linha[f"{indicador}_recalculado"]
    tolerancia = ERRO_MAXIMO_DE_ARREDONDAMENTO_POR_MES * linha["meses_oficiais"]
    if pd.isna(recalculado) or pd.isna(nos_meses):
        return "sem_interrupcoes_no_arquivo"
    diferenca_no_ano = abs(recalculado - oficial)
    if diferenca_no_ano <= max(tolerancia, LIMITE_DE_DIFERENCA_RELATIVA * oficial):
        return "dentro_de_2_por_cento_ou_do_arredondamento"
    diferenca_nos_meses = abs(recalculado - nos_meses)
    falta_mes = linha["meses_no_arquivo_de_interrupcoes"] < linha["meses_oficiais"]
    if falta_mes and diferenca_nos_meses <= max(
        tolerancia, LIMITE_DE_DIFERENCA_RELATIVA * nos_meses
    ):
        return "mes_ausente_no_arquivo_de_interrupcoes"
    return "sem_explicacao"
