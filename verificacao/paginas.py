"""Números de cada página de município: série anual, mapa e clima.

Regras declaradas:

- a página soma os conjuntos principais e, quando houver, os antecessores;
- interrupções por mil unidades consumidoras: interrupções de 3 minutos ou
  mais do ano nos conjuntos da página, divididas pelas unidades consumidoras
  desses conjuntos (último mês publicado do ano) e multiplicadas por mil;
- tempo para a luz voltar: mediana da duração das não programadas do ano;
- quedas em tempo bom: percentual das não programadas que começaram em dia de
  tempo bom, entre as que começaram em dias com dado meteorológico;
- clima: dias a partir do conjunto mais antigo da página; o resumo, a
  sensibilidade e os dias com mais interrupções param em 31/12/2025;
- os meses ausentes do arquivo de alguma distribuidora da página não contam em
  nada que venha da classificação dos dias (``meses_ausentes.py``);
- os anos com cobertura abaixo do mínimo também não contam (``cobertura.py``),
  menos na lista dos dias com mais interrupções, que olha o período inteiro.
"""

from datetime import date
from typing import Any

import pandas as pd

from verificacao.analise_de_clima import (
    TIPOS_DE_DIA,
    Contexto,
    classificar_para_comparar,
    combinacoes_de_limiares,
    estacoes_de_um_municipio,
    medir_cobertura,
    montar_interrupcoes_das_localidades,
    montar_localidades_das_paginas,
    resumir_localidades,
)
from verificacao.arredondamento import arredondar
from verificacao.classificacao import CLIMA_SEVERO, SEM_DADO, TEMPO_BOM, calcular_razao_e_percentual
from verificacao.cobertura import listar_cobertura_por_ano, retirar_anos_sem_cobertura
from verificacao.interrupcoes import resumir_paginas_por_ano
from verificacao.publicados import chave_da_combinacao
from verificacao.razao_ajustada import calcular_razao_ajustada_das_paginas

UNIDADES_DE_REFERENCIA = 1000
QUANTIDADE_DE_DIAS_COM_MAIS_INTERRUPCOES = 10
CAMPOS_DO_RESUMO = (
    "dias",
    "interrupcoes",
    "unidades_consumidoras",
    "mediana_de_restabelecimento_em_minutos",
    "interrupcoes_por_dia",
    "unidades_consumidoras_por_dia",
)

SQL_DOS_CONSUMIDORES_DAS_PAGINAS = """
SELECT p.codigo_do_municipio, a.ano, sum(a.consumidores) AS consumidores
FROM conjuntos_de_cada_pagina p JOIN indicadores_anuais a USING (codigo_do_conjunto)
WHERE a.consumidores IS NOT NULL
GROUP BY ALL
"""

SQL_DOS_DIAS_COM_MAIS_INTERRUPCOES = """
SELECT d.localidade, d.data, d.tipo_de_dia, c.interrupcoes, d.chuva_em_milimetros,
       d.rajada_em_quilometros_por_hora, d.estacao
FROM dias d
JOIN interrupcoes_por_dia c USING (localidade, data)
WHERE d.data <= CAST($fim AS DATE)
QUALIFY row_number() OVER (PARTITION BY d.localidade ORDER BY c.interrupcoes DESC, d.data)
    <= $quantidade
ORDER BY d.localidade, c.interrupcoes DESC, d.data
"""

# "Usada em N dias" está na seção da comparação com o clima, que vai até o fim
# do período comparável (31/12/2025): os dias contados param ali.
SQL_DOS_DIAS_USADOS = """
SELECT localidade, estacao, count(*) AS dias
FROM dias WHERE tipo_de_dia <> 'sem_dado_meteorologico' AND data <= $fim GROUP BY ALL
"""


def montar_series_das_paginas(contexto: Contexto, resumo_por_ano: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por município e ano, com tudo o que a página e o mapa mostram por ano."""
    series = resumir_paginas_por_ano(contexto.conexao)
    consumidores = contexto.conexao.execute(SQL_DOS_CONSUMIDORES_DAS_PAGINAS).df()
    series = series.merge(consumidores, on=["codigo_do_municipio", "ano"], how="left")
    series["interrupcoes_por_mil_unidades_consumidoras"] = (
        series["quantidade"]
        * UNIDADES_DE_REFERENCIA
        / series["consumidores"].where(series["consumidores"] > 0)
    )
    por_tipo = resumo_por_ano.pivot_table(
        index=["localidade", "ano"], columns="tipo_de_dia", values="interrupcoes", aggfunc="sum"
    ).reindex(columns=TIPOS_DE_DIA)
    classificadas = por_tipo[TEMPO_BOM] + por_tipo[CLIMA_SEVERO]
    percentual = (100 * por_tipo[TEMPO_BOM] / classificadas.where(classificadas > 0)).rename(
        "percentual_em_tempo_bom"
    )
    percentual = percentual.reset_index().rename(columns={"localidade": "codigo_do_municipio"})
    percentual["ano"] = percentual["ano"].astype("int64")
    return series.merge(percentual, on=["codigo_do_municipio", "ano"], how="left")


def _linhas_do_resumo(resumo: pd.DataFrame) -> dict[str, list[Any]]:
    return {
        linha["tipo_de_dia"]: [arredondar(linha[campo]) for campo in CAMPOS_DO_RESUMO]
        for linha in resumo.to_dict("records")
    }


def linha_de_sensibilidade(
    por_tipo: dict[str, dict[str, int]], razao_ajustada: float | None
) -> list[Any]:
    """Linha publicada da sensibilidade: totais por tipo de dia, razões e percentual."""
    indicadores = calcular_razao_e_percentual(por_tipo)
    return [
        por_tipo[CLIMA_SEVERO]["dias"],
        por_tipo[TEMPO_BOM]["dias"],
        por_tipo[SEM_DADO]["dias"],
        por_tipo[CLIMA_SEVERO]["interrupcoes"],
        por_tipo[TEMPO_BOM]["interrupcoes"],
        arredondar(indicadores["interrupcoes_por_dia_em_clima_severo"]),
        arredondar(indicadores["interrupcoes_por_dia_em_tempo_bom"]),
        arredondar(indicadores["razao_entre_clima_severo_e_tempo_bom"]),
        arredondar(indicadores["percentual_em_tempo_bom"]),
        arredondar(razao_ajustada),
    ]


def _por_tipo_de_cada_localidade(resumo: pd.DataFrame) -> dict[str, dict[str, dict[str, int]]]:
    totais: dict[str, dict[str, dict[str, int]]] = {}
    for linha in resumo.to_dict("records"):
        totais.setdefault(linha["localidade"], {})[linha["tipo_de_dia"]] = {
            "dias": int(linha["dias"]),
            "interrupcoes": int(linha["interrupcoes"]),
        }
    return totais


def calcular_sensibilidade_das_paginas(
    contexto: Contexto, periodo: tuple[date, date]
) -> dict[str, dict[str, list[Any]]]:
    """Sensibilidade de cada página; cada cenário escolhe a estação com os próprios limiares."""
    localidades = montar_localidades_das_paginas(contexto)
    medir_cobertura(contexto, localidades, periodo)
    sensibilidade: dict[str, dict[str, list[Any]]] = {}
    for limiares in combinacoes_de_limiares(contexto):
        classificar_para_comparar(contexto, localidades, periodo, limiares)
        ajustadas = calcular_razao_ajustada_das_paginas(contexto.conexao)
        chave = chave_da_combinacao(
            limiares.chuva_em_milimetros, limiares.rajada_em_quilometros_por_hora
        )
        for localidade, por_tipo in _por_tipo_de_cada_localidade(
            resumir_localidades(contexto, periodo[1], por_ano=False)
        ).items():
            sensibilidade.setdefault(localidade, {})[chave] = linha_de_sensibilidade(
                por_tipo, ajustadas.get(localidade)
            )
    return sensibilidade


def contar_dias_sem_dado_so_com_a_mais_proxima(
    contexto: Contexto, localidades: pd.DataFrame, periodo: tuple[date, date]
) -> dict[str, int]:
    """Dias sem dado de cada localidade se só a estação mais próxima valesse.

    Os anos são os que entram na comparação com todas as estações: a cobertura
    precisa ter sido medida antes (``medir_cobertura``).
    """
    classificar_para_comparar(contexto, localidades, periodo, contexto.limiares_em_uso)
    linhas = contexto.conexao.execute(
        "SELECT localidade, count(*) FILTER (WHERE tipo_de_dia = 'sem_dado_meteorologico') "
        "FROM dias GROUP BY ALL"
    ).fetchall()
    return {localidade: int(dias) for localidade, dias in linhas}


def _dias_com_mais_interrupcoes(contexto: Contexto, fim: date) -> dict[str, list[list[Any]]]:
    parametros = {"fim": fim, "quantidade": QUANTIDADE_DE_DIAS_COM_MAIS_INTERRUPCOES}
    dias: dict[str, list[list[Any]]] = {}
    for linha in contexto.conexao.execute(
        SQL_DOS_DIAS_COM_MAIS_INTERRUPCOES, parametros
    ).fetchall():
        localidade, data, tipo, interrupcoes, chuva, rajada, estacao = linha
        dias.setdefault(localidade, []).append(
            [
                data.isoformat(),
                tipo,
                int(interrupcoes),
                arredondar(chuva),
                arredondar(rajada),
                estacao,
            ]
        )
    return dias


def _estacoes_com_dias_usados(contexto: Contexto, municipio: str, usados: dict) -> list[list[Any]]:
    return [
        [
            estacao.codigo,
            estacao.sigla_da_unidade_federativa,
            round(distancia),
            usados.get((municipio, estacao.codigo), 0),
        ]
        for estacao, distancia in estacoes_de_um_municipio(contexto, municipio)
    ]


def _resumos_por_ano_da_pagina(resumo_por_ano: pd.DataFrame) -> dict[str, dict[str, list[Any]]]:
    return {str(int(ano)): _linhas_do_resumo(grupo) for ano, grupo in resumo_por_ano.groupby("ano")}


def _contar_dias_usados(contexto: Contexto, fim: date) -> dict[tuple[str, str], int]:
    linhas = contexto.conexao.execute(SQL_DOS_DIAS_USADOS, {"fim": fim}).fetchall()
    return {(localidade, estacao): int(dias) for localidade, estacao, dias in linhas}


def montar_clima_das_paginas(
    contexto: Contexto, periodo_completo: tuple[date, date], fim_comparavel: date
) -> tuple[dict[str, dict[str, Any]], pd.DataFrame]:
    """Clima publicado em cada página e o resumo por ano (usado também no mapa)."""
    conexao, minimo = contexto.conexao, contexto.recorte.cobertura_minima_por_ano
    montar_interrupcoes_das_localidades(contexto, do_estado=False)
    medir_cobertura(contexto, montar_localidades_das_paginas(contexto), periodo_completo)
    cobertura = listar_cobertura_por_ano(conexao, minimo)
    # A lista dos dias com mais interrupções olha todos os anos; o resto, só os que entram.
    dias_com_mais = _dias_com_mais_interrupcoes(contexto, fim_comparavel)
    retirar_anos_sem_cobertura(conexao, minimo)
    resumo = resumir_localidades(contexto, fim_comparavel, por_ano=False)
    resumo_por_ano = resumir_localidades(contexto, periodo_completo[1], por_ano=True)
    usados = _contar_dias_usados(contexto, fim_comparavel)
    inicios = dict(conexao.execute("SELECT * FROM inicio_de_cada_pagina").fetchall())
    clima = {
        municipio: {
            "periodo": [inicio.isoformat(), fim_comparavel.isoformat()],
            "cobertura_por_ano": cobertura.get(municipio, {}),
            "resumo": _linhas_do_resumo(resumo[resumo["localidade"] == municipio]),
            "resumo_por_ano": _resumos_por_ano_da_pagina(
                resumo_por_ano[resumo_por_ano["localidade"] == municipio]
            ),
            "dias_com_mais_interrupcoes": dias_com_mais.get(municipio, []),
            "estacoes": _estacoes_com_dias_usados(contexto, municipio, usados),
        }
        for municipio, inicio in inicios.items()
    }
    return clima, resumo_por_ano
