"""Recálculo dos valores publicados, no formato de ``publicados.py``.

O resultado tem duas partes: a principal (estado, conjuntos e séries de cada
página) e o clima de cada página, gravadas em arquivos separados para que
cada um continue legível.
"""

from datetime import date
from typing import Any

import duckdb
import pandas as pd

from verificacao import indicadores
from verificacao import interrupcoes as contagens
from verificacao.analise_de_clima import (
    Contexto,
    classificar_para_comparar,
    combinacoes_de_limiares,
    estacoes_de_um_municipio,
    medir_cobertura,
    montar_interrupcoes_das_localidades,
    montar_localidades_das_paginas,
    montar_localidades_do_estado,
    resumir_localidades,
    somar_por_tipo,
)
from verificacao.arredondamento import arredondar
from verificacao.classificacao import calcular_razao_e_percentual
from verificacao.cobertura import contar_localidades, contar_pares_que_entram
from verificacao.paginas import (
    calcular_sensibilidade_das_paginas,
    contar_dias_sem_dado_so_com_a_mais_proxima,
    linha_de_sensibilidade,
    montar_clima_das_paginas,
    montar_series_das_paginas,
)
from verificacao.publicados import chave_da_combinacao
from verificacao.razao_ajustada import (
    POR_CONJUNTO,
    REGISTRO,
    calcular_razao,
    calcular_razao_por_metodo,
)
from verificacao.recorte import ULTIMO_DIA_DA_ANALISE_DE_CLIMA

CASAS_DO_PERCENTUAL_FORA_DAS_PAGINAS = 1
CAMPOS_DA_SERIE = (
    "quantidade",
    "quantidade_nao_programada",
    "mediana_de_restabelecimento_em_minutos",
    "interrupcoes_por_mil_unidades_consumidoras",
    "percentual_em_tempo_bom",
)


def periodo_da_comparacao(ultimo_dia: date, primeiro_ano: int) -> tuple[date, date]:
    """Período das análises que juntam anos: do primeiro ano a 31/12/2025."""
    return date(primeiro_ano, 1, 1), min(ultimo_dia, ULTIMO_DIA_DA_ANALISE_DE_CLIMA)


def montar_valores_das_distribuidoras(
    conexao: duckdb.DuckDBPyConnection, contexto: Contexto, ultimo_dia: date
) -> dict[str, Any]:
    """Série do estado, meses ausentes, acima do limite e fora das páginas."""
    serie = contagens.contar_serie_do_estado(conexao)
    acima = indicadores.contar_acima_do_limite(conexao)
    fora = contagens.contar_interrupcoes_fora_das_paginas(conexao)
    return {
        "interrupcoes_por_ano": {
            str(linha.ano): [int(linha.quantidade), int(linha.quantidade_nao_programada)]
            for linha in serie.itertuples()
        },
        "meses_sem_interrupcoes_no_arquivo": contagens.listar_meses_ausentes(
            conexao, contexto.recorte, ultimo_dia
        ),
        "conjuntos_acima_do_limite_por_ano": {
            str(linha.ano): [
                int(linha.conjuntos_com_limite),
                int(linha.acima_do_limite_de_dec),
                int(linha.acima_do_limite_de_fec),
                bool(linha.ano_completo),
            ]
            for linha in acima.itertuples()
        },
        "interrupcoes_fora_das_paginas_por_ano": {
            str(linha.ano): [
                int(linha.interrupcoes),
                int(linha.fora_das_paginas),
                round(
                    100 * linha.fora_das_paginas / linha.interrupcoes,
                    CASAS_DO_PERCENTUAL_FORA_DAS_PAGINAS,
                ),
            ]
            for linha in fora.itertuples()
        },
    }


def montar_valores_dos_indicadores(conexao: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Indicadores anuais por conjunto e ranking do ano de referência."""
    anuais = indicadores.montar_indicadores_anuais(conexao)
    campos = ["dec", "fec", "limite_de_dec", "limite_de_fec", "meses_com_dado", "consumidores"]
    por_conjunto: dict[str, dict[str, list[Any]]] = {}
    for linha in anuais.to_dict("records"):
        por_conjunto.setdefault(str(linha["codigo_do_conjunto"]), {})[str(linha["ano"])] = [
            arredondar(linha[campo]) for campo in campos
        ]
    ano = indicadores.encontrar_ano_de_referencia(conexao)
    ranking = indicadores.montar_ranking(conexao, ano)
    campos_do_ranking = ["codigo_do_conjunto", "posicao", "dec", "limite_de_dec", "razao_de_dec"]
    return {
        "indicadores_por_conjunto": por_conjunto,
        "ranking": {
            "ano_de_referencia": ano,
            "conjuntos": [
                [arredondar(linha[campo]) for campo in campos_do_ranking]
                for linha in ranking.to_dict("records")
            ],
        },
    }


def _listas_de_conjuntos(conexao: duckdb.DuckDBPyConnection) -> tuple[dict, dict]:
    principais = dict(
        conexao.execute(
            # A página só lista os conjuntos com indicadores publicados; as
            # interrupções dos demais continuam somadas na série.
            "SELECT codigo_do_municipio, list(codigo_do_conjunto ORDER BY ordem) "
            "FROM conjuntos_das_paginas WHERE codigo_do_conjunto IN "
            "(SELECT codigo_do_conjunto FROM indicadores_anuais) GROUP BY ALL"
        ).fetchall()
    )
    antecessores = dict(
        conexao.execute(
            "SELECT codigo_do_municipio, list(codigo_do_conjunto ORDER BY codigo_do_conjunto) "
            "FROM conjuntos_antecessores GROUP BY ALL"
        ).fetchall()
    )
    return principais, antecessores


def montar_valores_dos_municipios(contexto: Contexto, series: pd.DataFrame) -> dict[str, Any]:
    """Conjuntos (principais e antecessores), estações e série anual de cada página."""
    principais, antecessores = _listas_de_conjuntos(contexto.conexao)
    municipios: dict[str, Any] = {
        codigo: {
            "conjuntos": list(lista),
            "conjuntos_antecessores": list(antecessores.get(codigo, [])),
            "estacoes": [
                estacao.codigo for estacao, _ in estacoes_de_um_municipio(contexto, codigo)
            ],
            "por_ano": {},
        }
        for codigo, lista in principais.items()
    }
    for linha in series.to_dict("records"):
        municipios[linha["codigo_do_municipio"]]["por_ano"][str(linha["ano"])] = [
            arredondar(linha[campo]) for campo in CAMPOS_DA_SERIE
        ]
    return municipios


def _sensibilidade_do_estado(
    contexto: Contexto, localidades: pd.DataFrame, periodo: tuple[date, date]
) -> dict[str, list[Any]]:
    linhas = {}
    for limiares in combinacoes_de_limiares(contexto):
        classificar_para_comparar(contexto, localidades, periodo, limiares)
        por_tipo = somar_por_tipo(resumir_localidades(contexto, periodo[1], por_ano=False))
        chave = chave_da_combinacao(
            limiares.chuva_em_milimetros, limiares.rajada_em_quilometros_por_hora
        )
        razao_ajustada = calcular_razao(contexto.conexao, REGISTRO, POR_CONJUNTO)
        linhas[chave] = linha_de_sensibilidade(por_tipo, razao_ajustada)
    return linhas


def _razao_do_estado_por_metodo(
    contexto: Contexto, localidades: pd.DataFrame, periodo: tuple[date, date]
) -> dict[str, float | None]:
    """As seis razões do estado, só com os limiares em uso."""
    classificar_para_comparar(contexto, localidades, periodo, contexto.limiares_em_uso)
    return calcular_razao_por_metodo(contexto.conexao)


def _contar_pares_de_municipio_e_ano(
    contexto: Contexto, periodo: tuple[date, date]
) -> dict[float, int]:
    """Pares de página e ano que entram com cada cobertura mínima da sensibilidade."""
    medir_cobertura(contexto, montar_localidades_das_paginas(contexto), periodo)
    return {
        minimo: contar_pares_que_entram(contexto.conexao, minimo)
        for minimo in contexto.recorte.coberturas_minimas_da_sensibilidade
    }


def _sensibilidade_da_cobertura(
    contexto: Contexto, localidades: pd.DataFrame, periodo: tuple[date, date]
) -> dict[str, list[Any]]:
    """Razões do estado com os limiares em uso e cada cobertura mínima."""
    pares_de_municipio = _contar_pares_de_municipio_e_ano(contexto, periodo)
    medir_cobertura(contexto, localidades, periodo)
    linhas = {}
    for minimo, pares in pares_de_municipio.items():
        classificar_para_comparar(contexto, localidades, periodo, contexto.limiares_em_uso, minimo)
        resumo = resumir_localidades(contexto, periodo[1], por_ano=False)
        indicadores_do_resumo = calcular_razao_e_percentual(somar_por_tipo(resumo))
        linhas[f"{minimo:g}"] = [
            pares,
            contar_pares_que_entram(contexto.conexao, minimo),
            arredondar(indicadores_do_resumo["razao_entre_clima_severo_e_tempo_bom"]),
            arredondar(calcular_razao(contexto.conexao, REGISTRO, POR_CONJUNTO)),
            arredondar(indicadores_do_resumo["percentual_em_tempo_bom"]),
        ]
    return linhas


def _estacoes_do_estado(contexto: Contexto, periodo: tuple[date, date]) -> dict[str, list[Any]]:
    """Estado e dias com medição das estações que valem para algum município."""
    usadas = {
        estacao.codigo: estacao.sigla_da_unidade_federativa
        for municipio in contexto.conexao.execute(
            "SELECT codigo_do_municipio FROM inicio_de_cada_pagina"
        ).fetchall()
        for estacao, _ in estacoes_de_um_municipio(contexto, municipio[0])
    }
    dias_com_medicao = dict(
        contexto.conexao.execute(
            # "Dias com medição no período": o período da análise do estado, sem
            # descontar os meses ausentes, que são da distribuidora e não da estação.
            "SELECT estacao, count(*) FROM clima_diario WHERE data BETWEEN $inicio AND $fim "
            # Dia de anemômetro parado e sem chuva medida não tem nenhuma medição válida.
            "AND (chuva_em_milimetros IS NOT NULL OR rajada_em_quilometros_por_hora IS NOT NULL) "
            "GROUP BY ALL",
            {"inicio": periodo[0], "fim": periodo[1]},
        ).fetchall()
    )
    return {codigo: [uf, int(dias_com_medicao.get(codigo, 0))] for codigo, uf in usadas.items()}


def montar_valores_do_estado(contexto: Contexto, periodo: tuple[date, date]) -> dict[str, Any]:
    """Sensibilidade somando os conjuntos, cada um com o clima do seu município-sede."""
    montar_interrupcoes_das_localidades(contexto, do_estado=True)
    localidades = montar_localidades_do_estado(contexto)
    medir_cobertura(contexto, localidades, periodo)
    # Conta todos os conjuntos com exposição, inclusive os que ficam sem nenhum ano.
    quantidade_de_conjuntos = contar_localidades(contexto.conexao)
    sem_dado = contar_dias_sem_dado_so_com_a_mais_proxima(
        contexto, montar_localidades_do_estado(contexto, so_a_mais_proxima=True), periodo
    )
    return {
        "periodo": [periodo[0].isoformat(), periodo[1].isoformat()],
        "quantidade_de_conjuntos": quantidade_de_conjuntos,
        "dias_sem_dado_so_com_a_estacao_mais_proxima": sum(sem_dado.values()),
        "sensibilidade": _sensibilidade_do_estado(contexto, localidades, periodo),
        "razao_por_metodo": _razao_do_estado_por_metodo(contexto, localidades, periodo),
        "sensibilidade_da_cobertura": _sensibilidade_da_cobertura(contexto, localidades, periodo),
        "estacoes": _estacoes_do_estado(contexto, periodo),
    }


def _completar_clima_das_paginas(
    contexto: Contexto, clima: dict[str, dict[str, Any]], periodo: tuple[date, date]
) -> None:
    """Acrescenta a sensibilidade e os dias sem dado só com a estação mais próxima."""
    sensibilidade = calcular_sensibilidade_das_paginas(contexto, periodo)
    sem_dado = contar_dias_sem_dado_so_com_a_mais_proxima(
        contexto, montar_localidades_das_paginas(contexto, so_a_mais_proxima=True), periodo
    )
    for municipio, valores in clima.items():
        valores["sensibilidade"] = sensibilidade.get(municipio, {})
        valores["dias_sem_dado_so_com_a_estacao_mais_proxima"] = sem_dado.get(municipio, 0)


def recalcular(contexto: Contexto) -> tuple[dict[str, Any], dict[str, Any]]:
    """Valores principais e clima de cada página, refeitos a partir dos arquivos brutos."""
    conexao = contexto.conexao
    ultimo_dia = contagens.encontrar_ultimo_dia_com_interrupcao(conexao)
    periodo = periodo_da_comparacao(ultimo_dia, contexto.recorte.primeiro_ano)
    clima, resumo_por_ano = montar_clima_das_paginas(contexto, (periodo[0], ultimo_dia), periodo[1])
    _completar_clima_das_paginas(contexto, clima, periodo)
    maior_distancia = max(
        round(estacoes_de_um_municipio(contexto, municipio)[0][1]) for municipio in clima
    )
    valores = {
        **montar_valores_dos_indicadores(conexao),
        **montar_valores_das_distribuidoras(conexao, contexto, ultimo_dia),
        "ultimo_dia_com_interrupcoes": ultimo_dia.isoformat(),
        "municipios": montar_valores_dos_municipios(
            contexto, montar_series_das_paginas(contexto, resumo_por_ano)
        ),
        "clima_do_estado": {
            **montar_valores_do_estado(contexto, periodo),
            "maior_distancia_da_estacao_mais_proxima_em_quilometros": maior_distancia,
        },
    }
    return valores, {"clima_das_paginas": clima}
