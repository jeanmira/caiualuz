"""Meses ausentes do arquivo de interrupções, que ficam fora da comparação com o clima.

Num mês sem interrupções, ou com muito menos que o esperado, o que falta é
registro, e não luz sem cair: contar os dias dele diluiria a média por dia.
Regras declaradas:

- "mês ausente" é cada item de ``listar_meses_ausentes`` (distribuidora, ano e
  mês);
- a distribuidora de um conjunto é a do CNPJ gravado nos dados dele;
- na análise do estado, saem de cada conjunto os meses ausentes da distribuidora
  dele;
- na página de um município, saem os meses ausentes de qualquer distribuidora
  dos conjuntos da página, antecessores incluídos; as interrupções das outras
  distribuidoras nesses dias também ficam fora da comparação.

As contagens por ano, por mês e por hora e as medianas por ano não mudam.
"""

import duckdb
import pandas as pd

from verificacao.interrupcoes import (
    encontrar_ultimo_dia_com_interrupcao,
    listar_meses_ausentes,
)
from verificacao.recorte import Recorte

# As localidades dos dois tipos de análise ficam na mesma tabela: o código de
# município do IBGE tem sete dígitos e o de conjunto tem no máximo cinco.
SQL_DOS_MESES_FORA_DA_EXPOSICAO = """
CREATE OR REPLACE TABLE meses_fora_da_exposicao AS
WITH cnpj_de_cada_conjunto AS (
    SELECT codigo_do_conjunto, cnpj FROM indicadores
    UNION
    SELECT codigo_do_conjunto, cnpj FROM interrupcoes
), conjuntos_das_localidades AS (
    SELECT CAST(codigo_do_conjunto AS VARCHAR) AS localidade, codigo_do_conjunto
    FROM sede_na_analise_do_estado
    UNION
    SELECT codigo_do_municipio, codigo_do_conjunto FROM conjuntos_de_cada_pagina
)
SELECT DISTINCT l.localidade, m.ano, m.mes
FROM conjuntos_das_localidades l
JOIN cnpj_de_cada_conjunto c USING (codigo_do_conjunto)
JOIN meses_ausentes m USING (cnpj)
"""

SQL_QUE_RETIRA_OS_MESES_AUSENTES = """
DELETE FROM dias USING meses_fora_da_exposicao m
WHERE dias.localidade = m.localidade
  AND year(dias.data) = m.ano AND month(dias.data) = m.mes
"""


def montar_meses_fora_da_exposicao(conexao: duckdb.DuckDBPyConnection, recorte: Recorte) -> None:
    """Cria ``meses_ausentes`` (por CNPJ) e ``meses_fora_da_exposicao`` (por localidade).

    Precisa de ``interrupcoes``, ``indicadores``, ``conjuntos_de_cada_pagina`` e
    ``sede_na_analise_do_estado`` já montadas.
    """
    cnpj_por_sigla = {sigla: cnpj for cnpj, sigla in recorte.sigla_por_cnpj.items()}
    ausentes = listar_meses_ausentes(
        conexao, recorte, encontrar_ultimo_dia_com_interrupcao(conexao)
    )
    tabela = pd.DataFrame(
        [
            (cnpj_por_sigla[item["sigla_da_distribuidora"]], item["ano"], item["mes"])
            for item in ausentes
        ],
        columns=["cnpj", "ano", "mes"],
    ).astype("int64")
    conexao.register("meses_ausentes_lidos", tabela)
    conexao.execute("CREATE OR REPLACE TABLE meses_ausentes AS SELECT * FROM meses_ausentes_lidos")
    conexao.unregister("meses_ausentes_lidos")
    conexao.execute(SQL_DOS_MESES_FORA_DA_EXPOSICAO)


def retirar_meses_ausentes(conexao: duckdb.DuckDBPyConnection) -> None:
    """Tira da tabela ``dias`` os dias dos meses ausentes de cada localidade."""
    conexao.execute(SQL_QUE_RETIRA_OS_MESES_AUSENTES)
