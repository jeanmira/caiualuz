"""Análises que o site não publica, mas que testam se as escolhas mudam os números.

Cada função refaz uma conta publicada com uma regra alternativa e devolve o
número da regra em uso ao lado do alternativo. Cada análise devolve o banco ao
estado padrão ao terminar.
"""

from datetime import date
from typing import Any

from verificacao import indicadores
from verificacao.analise_de_clima import (
    Contexto,
    classificar_para_comparar,
    medir_cobertura,
    montar_interrupcoes_das_localidades,
    montar_localidades_das_paginas,
    montar_localidades_do_estado,
    resumir_localidades,
    somar_por_tipo,
    usar_fonte,
)
from verificacao.arredondamento import arredondar
from verificacao.classificacao import calcular_razao_e_percentual
from verificacao.clima import SQL_DO_CLIMA_DIARIO
from verificacao.publicados import CODIGO_IBGE_DE_TOLEDO
from verificacao.recorte import (
    DESLOCAMENTO_DO_HORARIO_LOCAL_EM_HORAS,
    DESLOCAMENTO_DO_INICIO_DA_HORA_MEDIDA_EM_HORAS,
)

SQL_DAS_QUASE_DUPLICATAS = """
WITH grupos AS (
    SELECT ano_do_arquivo, identificador, codigo_do_conjunto, inicio, fim,
        count(*) AS linhas,
        bool_and(entra_na_contagem) AS entram,
        count(DISTINCT unidades_consumidoras) > 1 AS unidades_diferentes,
        count(DISTINCT sem_expurgo) > 1 AS expurgo_diferente,
        count(DISTINCT programada) > 1 AS tipo_diferente
    FROM interrupcoes GROUP BY ALL HAVING count(*) > 1
)
SELECT ano_do_arquivo AS ano, count(*) AS grupos, sum(linhas) AS linhas,
    sum(linhas) - count(*) AS linhas_a_mais,
    sum(linhas - 1) FILTER (WHERE entram) AS linhas_a_mais_com_3_minutos_ou_mais,
    count(*) FILTER (WHERE unidades_diferentes) AS grupos_com_unidades_diferentes,
    count(*) FILTER (WHERE expurgo_diferente) AS grupos_com_expurgo_diferente,
    count(*) FILTER (WHERE tipo_diferente) AS grupos_com_tipo_diferente
FROM grupos GROUP BY ALL ORDER BY ALL
"""

SQL_DAS_COLUNAS_BRUTAS_DAS_QUASE_DUPLICATAS = """
WITH grupos AS (
    SELECT ano_do_arquivo, NumOrdemInterrupcao, IdeConjuntoUnidadeConsumidora,
        DatInicioInterrupcao, DatFimInterrupcao,
        count(DISTINCT NumUnidadeConsumidora) > 1 AS unidades,
        count(DISTINCT DscAlimentadorSubestacao) > 1 AS alimentador,
        count(DISTINCT DscSubestacaoDistribuicao) > 1 AS subestacao,
        count(DISTINCT NumNivelTensao) > 1 AS tensao,
        count(DISTINCT IdeMotivoInterrupcao) > 1 AS motivo,
        count(DISTINCT DscFatoGeradorInterrupcao) > 1 AS fato_gerador
    FROM recorte_antigo GROUP BY ALL HAVING count(*) > 1
)
SELECT ano_do_arquivo AS ano, count(*) AS grupos,
    count(*) FILTER (WHERE unidades) AS unidades_consumidoras,
    count(*) FILTER (WHERE alimentador) AS alimentador,
    count(*) FILTER (WHERE subestacao) AS subestacao,
    count(*) FILTER (WHERE tensao) AS nivel_de_tensao,
    count(*) FILTER (WHERE motivo) AS motivo_de_expurgo,
    count(*) FILTER (WHERE fato_gerador) AS fato_gerador
FROM grupos GROUP BY ALL ORDER BY ALL
"""

SQL_DOS_LIMITES_SOB_OUTRO_CNPJ = """
SELECT a.codigo_do_conjunto, a.ano, count(*) AS limites_sob_outro_cnpj
FROM indicadores_anuais a
JOIN read_csv($caminho, delim = ';', header = true, all_varchar = true) l
  ON CAST(l.IdeConjUndConsumidoras AS BIGINT) = a.codigo_do_conjunto
 AND CAST(l.AnoLimiteQualidade AS INTEGER) = a.ano
WHERE a.limite_de_dec IS NULL
GROUP BY ALL ORDER BY ALL
"""


def _resumir_em_uso(contexto: Contexto, periodo: tuple[date, date], do_estado: bool) -> dict:
    montar_interrupcoes_das_localidades(contexto, do_estado=do_estado)
    if do_estado:
        localidades = montar_localidades_do_estado(contexto)
    else:
        localidades = montar_localidades_das_paginas(contexto)
        localidades = localidades[localidades["localidade"] == CODIGO_IBGE_DE_TOLEDO]
    medir_cobertura(contexto, localidades, periodo)
    classificar_para_comparar(contexto, localidades, periodo, contexto.limiares_em_uso)
    por_tipo = somar_por_tipo(resumir_localidades(contexto, periodo[1], por_ano=False))
    indicadores_do_resumo = calcular_razao_e_percentual(por_tipo)
    return {
        "por_tipo_de_dia": por_tipo,
        "razao": arredondar(indicadores_do_resumo["razao_entre_clima_severo_e_tempo_bom"]),
        "percentual_em_tempo_bom": arredondar(indicadores_do_resumo["percentual_em_tempo_bom"]),
    }


def resumir_toledo_e_estado(contexto: Contexto, periodo: tuple[date, date]) -> dict:
    """Resumo com os limiares em uso para Toledo e para o estado (soma dos conjuntos)."""
    return {
        "toledo": _resumir_em_uso(contexto, periodo, do_estado=False),
        "estado": _resumir_em_uso(contexto, periodo, do_estado=True),
    }


def analisar_quase_duplicatas(contexto: Contexto, periodo: tuple[date, date]) -> dict[str, Any]:
    """Linhas com mesmo identificador, conjunto, início e fim.

    Conta quantas são, em que colunas diferem e quanto mudam Toledo e o estado se
    cada grupo contar uma vez só.
    """
    conexao = contexto.conexao
    resultado = {
        "por_ano": conexao.execute(SQL_DAS_QUASE_DUPLICATAS).df().to_dict("records"),
        "colunas_que_diferem_ate_2025": conexao.execute(SQL_DAS_COLUNAS_BRUTAS_DAS_QUASE_DUPLICATAS)
        .df()
        .to_dict("records"),
        "com_todas_as_linhas": resumir_toledo_e_estado(contexto, periodo),
    }
    usar_fonte(conexao, sem_quase_duplicatas=True)
    resultado["juntando_quase_duplicatas"] = resumir_toledo_e_estado(contexto, periodo)
    usar_fonte(conexao)
    return resultado


def analisar_convencao_da_hora_do_inmet(contexto: Contexto, periodo: tuple[date, date]) -> dict:
    """Efeito da convenção da hora: a declarada (hora anterior) contra a hora que começa em H."""
    conexao = contexto.conexao
    resultado = {"hora_anterior_em_uso": resumir_toledo_e_estado(contexto, periodo)}
    conexao.execute(SQL_DO_CLIMA_DIARIO, {"deslocamento": DESLOCAMENTO_DO_HORARIO_LOCAL_EM_HORAS})
    resultado["hora_comecando_em_h"] = resumir_toledo_e_estado(contexto, periodo)
    conexao.execute(
        SQL_DO_CLIMA_DIARIO, {"deslocamento": DESLOCAMENTO_DO_INICIO_DA_HORA_MEDIDA_EM_HORAS}
    )
    return resultado


def resumir_dec_recalculado(contexto: Contexto) -> dict[str, Any]:
    """DEC e FEC refeitos das interrupções: contagem por explicação e casos sem explicação."""
    tabela = indicadores.recalcular_dec_e_fec_das_interrupcoes(contexto.conexao)
    contagem = {
        indicador: tabela.groupby(["ano", f"explicacao_do_{indicador}"])
        .size()
        .unstack(fill_value=0)
        .to_dict("index")
        for indicador in ("dec", "fec")
    }
    sem_explicacao = tabela[
        (tabela["explicacao_do_dec"] == "sem_explicacao")
        | (tabela["explicacao_do_fec"] == "sem_explicacao")
    ]
    return {
        "contagem_por_explicacao": contagem,
        "sem_explicacao": [
            {chave: arredondar(valor) for chave, valor in linha.items()}
            for linha in sem_explicacao.to_dict("records")
        ],
    }


def listar_limites_sob_outro_cnpj(contexto: Contexto, caminho_dos_limites: str) -> list[dict]:
    """Conjunto e ano sem limite no recorte, mas com limite publicado sob outro CNPJ."""
    return (
        contexto.conexao.execute(SQL_DOS_LIMITES_SOB_OUTRO_CNPJ, {"caminho": caminho_dos_limites})
        .df()
        .to_dict("records")
    )
