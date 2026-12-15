"""Comparação entre dias de clima severo e de tempo bom, por localidade.

Uma localidade é uma página de município (soma dos conjuntos da página,
antecessores incluídos) ou um conjunto elétrico (análise do estado, com o
clima do município-sede). Os meses ausentes do arquivo da distribuidora não
contam dias nem interrupções (``meses_ausentes.py``), e na comparação também não
os anos com poucos dias medidos (``cobertura.py``). As interrupções vêm da visão
``interrupcoes_da_analise``, que por padrão aponta para todas as do recorte e
pode ser trocada para refazer a conta com outra regra.
"""

from dataclasses import dataclass, replace
from datetime import date
from itertools import product

import duckdb
import pandas as pd

from verificacao import classificacao
from verificacao.classificacao import CLIMA_SEVERO, SEM_DADO, TEMPO_BOM, Limiares
from verificacao.cobertura import montar_cobertura_por_ano, retirar_anos_sem_cobertura
from verificacao.geografia import Estacao, escolher_estacoes
from verificacao.meses_ausentes import retirar_meses_ausentes
from verificacao.recorte import Recorte

TIPOS_DE_DIA = (CLIMA_SEVERO, TEMPO_BOM, SEM_DADO)

SQL_DA_FONTE_PADRAO = "CREATE OR REPLACE VIEW interrupcoes_da_analise AS SELECT * FROM interrupcoes"
# Junta as linhas com o mesmo identificador, conjunto, início e fim (ficam as
# unidades atingidas da linha maior): é a leitura "quase duplicata" dessas linhas.
SQL_DA_FONTE_SEM_QUASE_DUPLICATAS = """
CREATE OR REPLACE VIEW interrupcoes_da_analise AS
SELECT * FROM interrupcoes
QUALIFY row_number() OVER (
    PARTITION BY ano_do_arquivo, identificador, codigo_do_conjunto, inicio, fim
    ORDER BY unidades_consumidoras DESC
) = 1
"""

SQL_DAS_INTERRUPCOES_DAS_PAGINAS = """
CREATE OR REPLACE TABLE interrupcoes_das_localidades AS
SELECT p.codigo_do_municipio AS localidade, i.inicio, i.data_de_inicio AS data,
       i.duracao_em_minutos, i.unidades_consumidoras
FROM conjuntos_de_cada_pagina p
JOIN interrupcoes_da_analise i USING (codigo_do_conjunto)
WHERE i.entra_na_contagem AND NOT i.programada
"""

SQL_DAS_INTERRUPCOES_DOS_CONJUNTOS = """
CREATE OR REPLACE TABLE interrupcoes_das_localidades AS
SELECT CAST(i.codigo_do_conjunto AS VARCHAR) AS localidade, i.inicio, i.data_de_inicio AS data,
       i.duracao_em_minutos, i.unidades_consumidoras
FROM interrupcoes_da_analise i
WHERE i.entra_na_contagem AND NOT i.programada
  AND i.codigo_do_conjunto IN (SELECT codigo_do_conjunto FROM sede_na_analise_do_estado)
"""

SQL_DAS_INTERRUPCOES_POR_DIA = """
CREATE OR REPLACE TABLE interrupcoes_por_dia AS
SELECT localidade, data, count(*) AS interrupcoes,
       sum(unidades_consumidoras) AS unidades_consumidoras
FROM interrupcoes_das_localidades GROUP BY ALL
"""

# Dias e interrupções por localidade e tipo de dia (e por ano, se pedido). Uma
# interrupção conta no tipo do dia em que começou, se esse dia está no período
# da localidade.
SQL_DOS_DIAS_POR_TIPO = """
SELECT localidade, CASE WHEN $por_ano THEN year(data) END AS ano, tipo_de_dia,
       count(*) AS dias
FROM dias WHERE data <= CAST($fim AS DATE) GROUP BY ALL
"""

SQL_DAS_INTERRUPCOES_POR_TIPO = """
SELECT d.localidade, CASE WHEN $por_ano THEN year(d.data) END AS ano, d.tipo_de_dia,
       count(*) AS interrupcoes,
       sum(i.unidades_consumidoras) AS unidades_consumidoras,
       median(i.duracao_em_minutos) AS mediana_de_restabelecimento_em_minutos
FROM interrupcoes_das_localidades i
JOIN dias d USING (localidade, data)
WHERE d.data <= CAST($fim AS DATE)
GROUP BY ALL
"""

SQL_DAS_LOCALIDADES_REGISTRADAS = """
SELECT DISTINCT localidade, CAST(NULL AS BIGINT) AS ano FROM localidades
"""

SQL_DAS_PAGINAS_COM_INICIO = "SELECT codigo_do_municipio, primeiro_dia FROM inicio_de_cada_pagina"

SQL_DAS_SEDES_COM_PERIODO = """
SELECT CAST(s.codigo_do_conjunto AS VARCHAR) AS conjunto, s.codigo_do_municipio,
       e.primeiro_dia, e.ultimo_dia
FROM sede_na_analise_do_estado s
LEFT JOIN periodo_de_cada_conjunto e USING (codigo_do_conjunto)
"""


@dataclass(frozen=True)
class Contexto:
    """O que toda análise de clima precisa: conexão, recorte, estações e centros."""

    conexao: duckdb.DuckDBPyConnection
    recorte: Recorte
    estacoes: list[Estacao]
    centros: dict[str, tuple[float, float]]

    @property
    def limiares_em_uso(self) -> Limiares:
        """Limiares do arquivo de configuração."""
        return Limiares(
            chuva_em_milimetros=self.recorte.chuva_em_milimetros,
            rajada_em_quilometros_por_hora=self.recorte.rajada_em_quilometros_por_hora,
            minimo_de_horas=self.recorte.minimo_de_horas_medidas,
        )


def usar_fonte(conexao: duckdb.DuckDBPyConnection, sem_quase_duplicatas: bool = False) -> None:
    """Escolhe as interrupções usadas nas análises de clima."""
    conexao.execute(
        SQL_DA_FONTE_SEM_QUASE_DUPLICATAS if sem_quase_duplicatas else SQL_DA_FONTE_PADRAO
    )


def estacoes_de_um_municipio(
    contexto: Contexto, codigo_do_municipio: str
) -> list[tuple[Estacao, float]]:
    """Estações do município pela regra declarada (mais próxima e alternativas até 100 km)."""
    return escolher_estacoes(
        contexto.centros[codigo_do_municipio],
        contexto.estacoes,
        contexto.recorte.quantidade_maxima_de_estacoes,
        contexto.recorte.distancia_maxima_das_estacoes_em_quilometros,
    )


def _estacoes_em_linhas(contexto: Contexto, municipio: str, so_a_mais_proxima: bool) -> list[dict]:
    estacoes = estacoes_de_um_municipio(contexto, municipio)
    escolhidas = estacoes[:1] if so_a_mais_proxima else estacoes
    return [
        {"estacao": estacao.codigo, "ordem": ordem} for ordem, (estacao, _) in enumerate(escolhidas)
    ]


def montar_localidades_das_paginas(
    contexto: Contexto, so_a_mais_proxima: bool = False
) -> pd.DataFrame:
    """Uma linha por página e estação, com o início da página (conjunto mais antigo)."""
    linhas = [
        {"localidade": municipio, "primeiro_dia": primeiro_dia, **estacao}
        for municipio, primeiro_dia in contexto.conexao.execute(
            SQL_DAS_PAGINAS_COM_INICIO
        ).fetchall()
        for estacao in _estacoes_em_linhas(contexto, municipio, so_a_mais_proxima)
    ]
    return pd.DataFrame(linhas)


def montar_localidades_do_estado(
    contexto: Contexto, so_a_mais_proxima: bool = False
) -> pd.DataFrame:
    """Cada conjunto com as estações do seu município-sede e o período em que existiu."""
    linhas = [
        {"localidade": conjunto, "primeiro_dia": primeiro, "ultimo_dia": ultimo, **estacao}
        for conjunto, municipio, primeiro, ultimo in contexto.conexao.execute(
            SQL_DAS_SEDES_COM_PERIODO
        ).fetchall()
        for estacao in _estacoes_em_linhas(contexto, municipio, so_a_mais_proxima)
    ]
    return pd.DataFrame(linhas)


def montar_interrupcoes_das_localidades(contexto: Contexto, do_estado: bool) -> None:
    """Interrupções não programadas de 3 minutos ou mais de cada página ou de cada conjunto."""
    sql = SQL_DAS_INTERRUPCOES_DOS_CONJUNTOS if do_estado else SQL_DAS_INTERRUPCOES_DAS_PAGINAS
    contexto.conexao.execute(sql)
    contexto.conexao.execute(SQL_DAS_INTERRUPCOES_POR_DIA)


def classificar(
    contexto: Contexto, localidades: pd.DataFrame, periodo: tuple[date, date], limiares: Limiares
) -> None:
    """Registra as localidades e cria ``dias``, sem os meses ausentes de cada localidade.

    A estação de cada dia é escolhida com os mesmos limiares da classificação.
    """
    classificacao.registrar_localidades(contexto.conexao, localidades)
    classificacao.classificar_dias(contexto.conexao, periodo, limiares)
    retirar_meses_ausentes(contexto.conexao)


def medir_cobertura(
    contexto: Contexto, localidades: pd.DataFrame, periodo: tuple[date, date]
) -> None:
    """Cria ``cobertura_por_ano``; ``localidades`` traz todas as estações de cada uma.

    Deixa em ``dias`` a classificação com os limiares em uso, ainda com todos os anos.
    """
    classificar(contexto, localidades, periodo, contexto.limiares_em_uso)
    montar_cobertura_por_ano(contexto.conexao, contexto.recorte.minimo_de_horas_medidas)


def classificar_para_comparar(
    contexto: Contexto,
    localidades: pd.DataFrame,
    periodo: tuple[date, date],
    limiares: Limiares,
    cobertura_minima: float | None = None,
) -> None:
    """Cria ``dias`` só com os anos de cobertura suficiente (por padrão, o mínimo em uso).

    Precisa de ``medir_cobertura`` feita antes para as mesmas localidades.
    """
    classificar(contexto, localidades, periodo, limiares)
    minimo = contexto.recorte.cobertura_minima_por_ano
    retirar_anos_sem_cobertura(
        contexto.conexao, minimo if cobertura_minima is None else cobertura_minima
    )


def resumir_localidades(contexto: Contexto, fim: date, por_ano: bool) -> pd.DataFrame:
    """Dias, interrupções, unidades e mediana por localidade e tipo de dia (todos os tipos).

    Sem separar por ano, toda localidade aparece, com zeros se nenhum ano dela entrou.
    """
    parametros = {"fim": fim, "por_ano": por_ano}
    dias = contexto.conexao.execute(SQL_DOS_DIAS_POR_TIPO, parametros).df()
    interrupcoes = contexto.conexao.execute(SQL_DAS_INTERRUPCOES_POR_TIPO, parametros).df()
    chaves = dias[["localidade", "ano"]].drop_duplicates()
    if not por_ano:
        chaves = contexto.conexao.execute(SQL_DAS_LOCALIDADES_REGISTRADAS).df()
    todos_os_tipos = chaves.merge(pd.DataFrame({"tipo_de_dia": TIPOS_DE_DIA}), how="cross")
    resumo = todos_os_tipos.merge(dias, how="left", on=["localidade", "ano", "tipo_de_dia"])
    resumo = resumo.merge(interrupcoes, how="left", on=["localidade", "ano", "tipo_de_dia"])
    contagens = ["dias", "interrupcoes", "unidades_consumidoras"]
    resumo[contagens] = resumo[contagens].fillna(0).astype("int64")
    dias_ou_ausente = resumo["dias"].where(resumo["dias"] > 0)
    resumo["interrupcoes_por_dia"] = resumo["interrupcoes"] / dias_ou_ausente
    resumo["unidades_consumidoras_por_dia"] = resumo["unidades_consumidoras"] / dias_ou_ausente
    return resumo


def somar_por_tipo(resumo: pd.DataFrame) -> dict[str, dict[str, int]]:
    """Soma dias, interrupções e unidades de todas as localidades, por tipo de dia."""
    somas = resumo.groupby("tipo_de_dia")[["dias", "interrupcoes", "unidades_consumidoras"]].sum()
    return {
        tipo: {
            coluna: int(somas.loc[tipo, coluna]) if tipo in somas.index else 0 for coluna in somas
        }
        for tipo in TIPOS_DE_DIA
    }


def combinacoes_de_limiares(contexto: Contexto) -> list[Limiares]:
    """As combinações da análise de sensibilidade, na ordem do arquivo de configuração."""
    return [
        replace(
            contexto.limiares_em_uso,
            chuva_em_milimetros=chuva,
            rajada_em_quilometros_por_hora=rajada,
        )
        for chuva, rajada in product(
            contexto.recorte.chuvas_da_sensibilidade, contexto.recorte.rajadas_da_sensibilidade
        )
    ]
