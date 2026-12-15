"""Execução do pipeline: dos arquivos brutos aos arquivos JSON que o site lê.

Este módulo só organiza a ordem das etapas e o formato dos arquivos de saída.
A leitura fica em ``caiualuz.leitura``, as regras de limpeza em
``caiualuz.limpeza`` e os cálculos em ``caiualuz.metricas``.
"""

import logging
import shutil
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from caiualuz.clima_dos_municipios import ClimaDosMunicipios
from caiualuz.configuracao import Configuracao
from caiualuz.esquemas import ESQUEMA_DO_RANKING, validar
from caiualuz.exportacao import converter_tabela_em_registros, gravar_json
from caiualuz.geografia.municipios import ler_centros_dos_municipios
from caiualuz.juncao.classificacao_do_dia import (
    COLUNA_DA_ESTACAO,
    SEM_DADO_METEOROLOGICO,
)
from caiualuz.juncao.conjuntos_antecessores import encontrar_conjuntos_antecessores
from caiualuz.juncao.conjuntos_principais import (
    calcular_parcela_de_cada_conjunto,
    escolher_municipio_sede_de_cada_conjunto,
)
from caiualuz.leitura import (
    ClimaDeUmaEstacao,
    InterrupcoesDasDistribuidoras,
    TabelasDasDistribuidoras,
    ler_clima_de_todas_as_estacoes,
    ler_interrupcoes_de_todos_os_anos,
    ler_tabelas_das_distribuidoras,
)
from caiualuz.limpeza.interrupcoes import PRIMEIRO_ANO_DO_FORMATO_NOVO, descompactar_interrupcoes
from caiualuz.metricas.clima import listar_dias_com_mais_interrupcoes, resumir_por_tipo_de_dia
from caiualuz.metricas.compensacoes import somar_compensacoes_por_ano
from caiualuz.metricas.interrupcoes import (
    contar_interrupcoes_por_causa,
    distribuir_por_faixa_de_duracao,
    listar_meses_sem_interrupcoes,
    resumir_interrupcoes_por_ano,
)
from caiualuz.metricas.mapa import calcular_indicadores_do_mapa
from caiualuz.metricas.ranking import (
    contar_conjuntos_acima_do_limite_por_ano,
    montar_ranking,
    ultimo_ano_completo,
)
from caiualuz.metricas.sensibilidade import LocalidadeAnalisada, analisar_sensibilidade
from caiualuz.municipios_atendidos import MunicipioAtendido, descobrir_municipios_atendidos

registro = logging.getLogger(__name__)

ARQUIVO_DA_MALHA_DOS_MUNICIPIOS = "malha_dos_municipios.geojson"
# O site desenha o mapa a partir deste arquivo, repassado sem alteração.
ARQUIVO_DA_MALHA_PARA_O_SITE = "malha_dos_municipios.topojson"
ULTIMO_DIA_DE_UM_ANO = (12, 31)
QUANTIDADE_DE_MUNICIPIOS_ENTRE_AVISOS_DE_ANDAMENTO = 50

COLUNAS_DO_RANKING = [
    "posicao",
    "codigo_do_conjunto",
    "nome_do_conjunto",
    "dec",
    "limite_de_dec",
    "razao_de_dec",
    "fec",
    "limite_de_fec",
    "razao_de_fec",
    "consumidores",
]
COLUNAS_DA_SERIE_ANUAL = [
    "ano",
    "dec",
    "limite_de_dec",
    "razao_de_dec",
    "fec",
    "limite_de_fec",
    "razao_de_fec",
    "meses_com_dado",
    "ano_completo",
    "consumidores",
]


@dataclass(frozen=True)
class DadosDeEntrada:
    """Tudo o que foi lido dos arquivos brutos, pronto para montar as páginas."""

    configuracao: Configuracao
    tabelas: TabelasDasDistribuidoras
    interrupcoes: InterrupcoesDasDistribuidoras
    # Interrupções separadas por conjunto elétrico, para montar cada município
    # sem percorrer a tabela inteira de novo.
    interrupcoes_por_conjunto: dict[int, pd.DataFrame]
    parcelas_por_conjunto: pd.DataFrame
    clima_por_estacao: dict[str, ClimaDeUmaEstacao]
    clima: ClimaDosMunicipios
    municipios: tuple[MunicipioAtendido, ...]


def processar(
    configuracao: Configuracao, pasta_bruta: Path, pasta_processada: Path, data_da_execucao: date
) -> list[Path]:
    """Lê os arquivos brutos, calcula as métricas e grava os JSON do site.

    Args:
        configuracao: escolhas do projeto (distribuidora, estado, limiares).
        pasta_bruta: pasta com os downloads (``data/raw``).
        pasta_processada: pasta de saída (``data/processed``).
        data_da_execucao: data registrada nos metadados como "gerado em".

    Returns:
        Os caminhos dos arquivos gravados.
    """
    dados = _ler_dados_de_entrada(configuracao, pasta_bruta)
    arquivos_gravados = [
        gravar_json(_montar_ranking(dados.tabelas), pasta_processada / "ranking_de_conjuntos.json"),
        gravar_json(
            _montar_dados_das_distribuidoras(
                configuracao, dados.tabelas, dados.interrupcoes.tabela, dados.clima.ultimo_dia
            ),
            pasta_processada / "distribuidoras.json",
        ),
        gravar_json(_montar_clima_do_estado(dados), pasta_processada / "clima_do_estado.json"),
    ]
    paginas = []
    for posicao, municipio in enumerate(dados.municipios, start=1):
        pagina = _montar_pagina_do_municipio(dados, municipio)
        destino = pasta_processada / "municipios" / f"{municipio.endereco_da_pagina}.json"
        arquivos_gravados.append(gravar_json(pagina, destino))
        paginas.append(pagina)
        if posicao % QUANTIDADE_DE_MUNICIPIOS_ENTRE_AVISOS_DE_ANDAMENTO == 0:
            registro.info("%d de %d municípios processados.", posicao, len(dados.municipios))

    arquivos_gravados.append(
        gravar_json(_montar_mapa(dados, paginas), pasta_processada / "mapa.json")
    )
    arquivos_gravados.append(
        gravar_json(_montar_metadados(dados, data_da_execucao), pasta_processada / "metadados.json")
    )
    arquivos_gravados.append(
        shutil.copyfile(
            pasta_bruta / "ibge" / ARQUIVO_DA_MALHA_PARA_O_SITE,
            pasta_processada / ARQUIVO_DA_MALHA_PARA_O_SITE,
        )
    )
    return arquivos_gravados


def _descobrir_municipios(
    configuracao: Configuracao,
    pasta_bruta: Path,
    tabelas: TabelasDasDistribuidoras,
    parcelas_por_conjunto: pd.DataFrame,
    clima_por_estacao: dict[str, ClimaDeUmaEstacao],
) -> tuple[MunicipioAtendido, ...]:
    municipios = descobrir_municipios_atendidos(
        configuracao,
        parcelas_por_conjunto,
        tabelas.nome_por_municipio,
        ler_centros_dos_municipios(pasta_bruta / "ibge" / ARQUIVO_DA_MALHA_DOS_MUNICIPIOS),
        tuple(clima.estacao for clima in clima_por_estacao.values()),
    )
    return _ligar_antecessores(municipios, tabelas)


def _ligar_antecessores(
    municipios: tuple[MunicipioAtendido, ...], tabelas: TabelasDasDistribuidoras
) -> tuple[MunicipioAtendido, ...]:
    """Acrescenta a cada município os conjuntos extintos que o atendiam antes dos atuais."""
    return tuple(
        replace(
            municipio,
            conjuntos_antecessores=encontrar_conjuntos_antecessores(
                municipio.codigo_ibge,
                municipio.codigos_dos_conjuntos,
                tabelas.codigos_ibge_por_conjunto,
                tabelas.inicio_de_cada_conjunto,
                tabelas.fim_de_cada_conjunto,
            ),
        )
        for municipio in municipios
    )


def _manter_estacoes_usadas(
    clima_por_estacao: dict[str, ClimaDeUmaEstacao], municipios: tuple[MunicipioAtendido, ...]
) -> dict[str, ClimaDeUmaEstacao]:
    """Entram estações do estado e dos vizinhos; ficam só as que algum município usa.

    Assim a lista publicada e as contas não carregam estações distantes.
    """
    codigos_usados = {
        codigo for municipio in municipios for codigo in municipio.codigos_das_estacoes
    }
    return {
        codigo: clima for codigo, clima in clima_por_estacao.items() if codigo in codigos_usados
    }


def _ler_dados_de_entrada(configuracao: Configuracao, pasta_bruta: Path) -> DadosDeEntrada:
    tabelas = ler_tabelas_das_distribuidoras(configuracao, pasta_bruta)
    interrupcoes = ler_interrupcoes_de_todos_os_anos(
        configuracao, pasta_bruta, tabelas.conjuntos_do_estado
    )
    clima_por_estacao = ler_clima_de_todas_as_estacoes(pasta_bruta / "inmet" / "estacoes")
    parcelas_por_conjunto = calcular_parcela_de_cada_conjunto(interrupcoes.tabela)
    if parcelas_por_conjunto.empty:
        raise ValueError(
            "Nenhum arquivo de interrupções informa o município (isso começa em 2026); "
            "sem eles não é possível ligar municípios a conjuntos elétricos."
        )
    municipios = _descobrir_municipios(
        configuracao, pasta_bruta, tabelas, parcelas_por_conjunto, clima_por_estacao
    )
    clima_por_estacao = _manter_estacoes_usadas(clima_por_estacao, municipios)
    # O período vai do primeiro dia do primeiro ano configurado até o dia da
    # última interrupção publicada: depois disso não há como contar interrupções.
    clima = ClimaDosMunicipios(
        {codigo: clima.clima_diario for codigo, clima in clima_por_estacao.items()},
        configuracao.limiares_de_clima,
        primeiro_dia=date(configuracao.primeiro_ano, 1, 1),
        ultimo_dia=_encontrar_ultimo_dia_com_interrupcao(interrupcoes.tabela),
    )
    return DadosDeEntrada(
        configuracao=configuracao,
        tabelas=tabelas,
        interrupcoes=interrupcoes,
        interrupcoes_por_conjunto={
            int(codigo): tabela
            for codigo, tabela in interrupcoes.tabela.groupby("codigo_do_conjunto")
        },
        parcelas_por_conjunto=parcelas_por_conjunto,
        clima_por_estacao=clima_por_estacao,
        clima=clima,
        municipios=municipios,
    )


def _montar_ranking(tabelas: TabelasDasDistribuidoras) -> dict[str, Any]:
    ano_de_referencia = ultimo_ano_completo(tabelas.indicadores_anuais)
    ranking = validar(
        montar_ranking(tabelas.indicadores_anuais, ano_de_referencia), ESQUEMA_DO_RANKING
    )
    conjuntos = converter_tabela_em_registros(ranking[COLUNAS_DO_RANKING])
    for conjunto in conjuntos:
        codigo_do_conjunto = conjunto["codigo_do_conjunto"]
        conjunto["municipios_atendidos"] = tabelas.municipios_por_conjunto.get(
            codigo_do_conjunto, []
        )
        conjunto["sigla_da_distribuidora"] = tabelas.sigla_da_distribuidora_por_conjunto[
            codigo_do_conjunto
        ]
    return {"ano_de_referencia": ano_de_referencia, "conjuntos": conjuntos}


def _montar_dados_das_distribuidoras(
    configuracao: Configuracao,
    tabelas: TabelasDasDistribuidoras,
    interrupcoes: pd.DataFrame,
    ultimo_dia: date,
) -> dict[str, Any]:
    """Números somados de todos os conjuntos do estado e a lista das distribuidoras.

    As interrupções são contadas uma vez por conjunto: somar as páginas dos
    municípios contaria várias vezes o conjunto que atende mais de um. Um
    conjunto de divisa entra inteiro, inclusive a parte em outro estado, como
    no DEC e no FEC publicados pela ANEEL.
    """
    siglas_dos_conjuntos = list(tabelas.sigla_da_distribuidora_por_conjunto.values())
    return {
        "distribuidoras": [
            {
                "sigla": distribuidora.sigla,
                "nome": distribuidora.nome,
                "quantidade_de_conjuntos": siglas_dos_conjuntos.count(distribuidora.sigla),
            }
            for distribuidora in configuracao.distribuidoras
        ],
        "conjuntos_acima_do_limite_por_ano": converter_tabela_em_registros(
            contar_conjuntos_acima_do_limite_por_ano(tabelas.indicadores_anuais)
        ),
        "compensacoes_por_ano": converter_tabela_em_registros(
            somar_compensacoes_por_ano(tabelas.compensacoes)
        ),
        "autos_de_infracao": converter_tabela_em_registros(tabelas.autos_de_infracao),
        "interrupcoes_por_ano": converter_tabela_em_registros(
            resumir_interrupcoes_por_ano(interrupcoes)[
                ["ano", "quantidade", "quantidade_nao_programada"]
            ]
        ),
        "meses_sem_interrupcoes_no_arquivo": listar_meses_sem_interrupcoes(
            interrupcoes, tabelas.sigla_da_distribuidora_por_conjunto, ultimo_dia
        ),
    }


def _selecionar_interrupcoes_dos_conjuntos(
    dados: DadosDeEntrada, codigos_dos_conjuntos: tuple[int, ...]
) -> pd.DataFrame:
    """Junta as interrupções dos conjuntos pedidos em todos os anos.

    Entram todas as interrupções dos conjuntos, inclusive as registradas em
    municípios vizinhos atendidos pelo mesmo conjunto. Só os arquivos a partir
    de 2026 informam o município de cada interrupção; filtrar apenas esses anos
    quebraria a série, e o DEC e o FEC também são do conjunto inteiro.
    """
    tabelas = [
        dados.interrupcoes_por_conjunto[codigo]
        for codigo in codigos_dos_conjuntos
        if codigo in dados.interrupcoes_por_conjunto
    ]
    return descompactar_interrupcoes(pd.concat(tabelas, ignore_index=True))


def _montar_pagina_do_municipio(
    dados: DadosDeEntrada, municipio: MunicipioAtendido
) -> dict[str, Any]:
    interrupcoes = _selecionar_interrupcoes_dos_conjuntos(dados, municipio.codigos_com_antecessores)
    inicio = _inicio_da_exposicao(dados, municipio.codigos_com_antecessores)
    dias = _dias_desde(dados.clima.classificar(municipio.codigos_das_estacoes), inicio)
    interrupcoes_por_ano = resumir_interrupcoes_por_ano(interrupcoes)
    clima = _montar_resumo_do_clima(dados, municipio, interrupcoes, dias)
    indicadores_do_mapa = calcular_indicadores_do_mapa(
        interrupcoes_por_ano,
        _somar_consumidores_por_ano(dados.tabelas, municipio.codigos_com_antecessores),
        pd.DataFrame(clima["resumo_por_ano"]),
    )
    return {
        "municipio": {
            "nome": municipio.nome,
            "sigla_da_unidade_federativa": municipio.sigla_da_unidade_federativa,
            "endereco_da_pagina": municipio.endereco_da_pagina,
            "codigo_ibge": municipio.codigo_ibge,
            "populacao": dados.tabelas.populacao_por_municipio.get(municipio.codigo_ibge),
        },
        # Os dias usados são os do mesmo período da comparação com o clima (até 2025).
        "estacoes_meteorologicas": _montar_estacoes_do_municipio(
            municipio, _recortar_dias(dias, _ultimo_dia_comparavel(dados))
        ),
        "conjuntos": _montar_conjuntos_do_municipio(municipio, dados.tabelas),
        "conjuntos_antecessores": _montar_conjuntos_antecessores(municipio, dados.tabelas),
        "interrupcoes": {
            "por_ano": converter_tabela_em_registros(interrupcoes_por_ano),
            "por_faixa_de_duracao": converter_tabela_em_registros(
                distribuir_por_faixa_de_duracao(interrupcoes)
            ),
            "por_causa": converter_tabela_em_registros(contar_interrupcoes_por_causa(interrupcoes)),
        },
        "clima": clima,
        "indicadores_do_mapa": converter_tabela_em_registros(indicadores_do_mapa),
    }


def _somar_consumidores_por_ano(
    tabelas: TabelasDasDistribuidoras, codigos_dos_conjuntos: tuple[int, ...]
) -> pd.Series:
    """Unidades consumidoras dos conjuntos em cada ano, com o ano como índice."""
    indicadores = tabelas.indicadores_anuais
    dos_conjuntos = indicadores[indicadores["codigo_do_conjunto"].isin(codigos_dos_conjuntos)]
    return dos_conjuntos.groupby("ano")["consumidores"].sum(min_count=1)


def _montar_estacoes_do_municipio(
    municipio: MunicipioAtendido, dias: pd.DataFrame
) -> list[dict[str, Any]]:
    """Estações do município, com a distância e em quantos dias cada uma foi usada."""
    dias_com_dado = dias[dias["tipo_de_dia"] != SEM_DADO_METEOROLOGICO]
    dias_por_estacao = dias_com_dado.groupby(COLUNA_DA_ESTACAO).size()
    return [
        {
            "codigo_inmet": estacao.codigo_inmet,
            "nome": estacao.nome,
            "sigla_da_unidade_federativa": estacao.sigla_da_unidade_federativa,
            "distancia_em_quilometros": round(estacao.distancia_em_quilometros),
            "dias_usados": int(dias_por_estacao.get(estacao.codigo_inmet, 0)),
        }
        for estacao in municipio.estacoes
    ]


def _montar_conjuntos_do_municipio(
    municipio: MunicipioAtendido, tabelas: TabelasDasDistribuidoras
) -> list[dict[str, Any]]:
    """Série anual e compensações de cada conjunto principal que tem indicadores."""
    conjuntos = []
    for conjunto in municipio.conjuntos_principais:
        descricao = _descrever_conjunto(conjunto.codigo_do_conjunto, tabelas)
        if descricao is not None:
            parcela = round(conjunto.parcela_das_interrupcoes, 4)
            conjuntos.append({**descricao, "parcela_das_interrupcoes": parcela})
    return conjuntos


def _montar_conjuntos_antecessores(
    municipio: MunicipioAtendido, tabelas: TabelasDasDistribuidoras
) -> list[dict[str, Any]]:
    """Conjuntos extintos que contam o período anterior aos principais, com o último mês."""
    antecessores = []
    for codigo in municipio.conjuntos_antecessores:
        descricao = _descrever_conjunto(codigo, tabelas)
        if descricao is not None:
            fim = tabelas.fim_de_cada_conjunto[codigo]
            antecessores.append({**descricao, "ultimo_dia_com_dados": fim.isoformat()})
    return antecessores


def _descrever_conjunto(codigo: int, tabelas: TabelasDasDistribuidoras) -> dict[str, Any] | None:
    serie_anual = tabelas.indicadores_anuais[
        tabelas.indicadores_anuais["codigo_do_conjunto"] == codigo
    ]
    if serie_anual.empty:
        registro.warning("Conjunto %d sem indicadores publicados.", codigo)
        return None
    compensacoes = tabelas.compensacoes[tabelas.compensacoes["codigo_do_conjunto"] == codigo]
    return {
        "codigo_do_conjunto": codigo,
        "nome_do_conjunto": serie_anual["nome_do_conjunto"].iloc[-1],
        "sigla_da_distribuidora": tabelas.sigla_da_distribuidora_por_conjunto[codigo],
        "municipios_atendidos": tabelas.municipios_por_conjunto.get(codigo, []),
        "indicadores_por_ano": converter_tabela_em_registros(serie_anual[COLUNAS_DA_SERIE_ANUAL]),
        "compensacoes_por_ano": converter_tabela_em_registros(
            somar_compensacoes_por_ano(compensacoes)
        ),
    }


def _montar_resumo_do_clima(
    dados: DadosDeEntrada,
    municipio: MunicipioAtendido,
    interrupcoes: pd.DataFrame,
    dias: pd.DataFrame,
) -> dict[str, Any]:
    """Resume as interrupções por tipo de dia e mostra o efeito das escolhas feitas.

    O resumo por ano cobre todos os anos. As análises que juntam anos (resumo do
    período, dias com mais interrupções e sensibilidade) param no último dia do
    formato antigo do arquivo de interrupções; ver ``_ultimo_dia_comparavel``.
    """
    ultimo_dia = _ultimo_dia_comparavel(dados)
    interrupcoes_comparaveis = _recortar_interrupcoes(interrupcoes, ultimo_dia)
    dias_comparaveis = _recortar_dias(dias, ultimo_dia)
    inicio = _inicio_da_exposicao(dados, municipio.codigos_com_antecessores)
    dias_sem_dado_so_com_a_mais_proxima = _contar_dias_sem_dado_so_com_a_mais_proxima(
        dados, municipio.codigos_das_estacoes, inicio, ultimo_dia
    )
    sensibilidade = _analisar_sensibilidade(
        dados,
        [
            _montar_localidade(
                dados, municipio.codigos_das_estacoes, interrupcoes_comparaveis, inicio
            )
        ],
    )
    return {
        "periodo": {"inicio": inicio.isoformat(), "fim": ultimo_dia.isoformat()},
        "resumo": converter_tabela_em_registros(
            resumir_por_tipo_de_dia(interrupcoes_comparaveis, dias_comparaveis)
        ),
        "resumo_por_ano": _resumir_clima_de_cada_ano(interrupcoes, dias),
        "dias_sem_dado_so_com_a_estacao_mais_proxima": dias_sem_dado_so_com_a_mais_proxima,
        "dias_com_mais_interrupcoes": converter_tabela_em_registros(
            listar_dias_com_mais_interrupcoes(interrupcoes_comparaveis, dias_comparaveis)
        ),
        "sensibilidade": converter_tabela_em_registros(sensibilidade),
    }


def _ultimo_dia_comparavel(dados: DadosDeEntrada) -> date:
    return calcular_ultimo_dia_comparavel(dados.clima.ultimo_dia)


def calcular_ultimo_dia_comparavel(ultimo_dia_com_dados: date) -> date:
    """Último dia das análises que juntam anos: 31/12 do último ano do formato antigo.

    A partir de 2026 o arquivo de interrupções registra um mesmo evento uma vez
    por município atingido e muda a granularidade; somar esses anos aos
    anteriores inflaria os dias recentes. Sem nenhum ano do formato novo, vale o
    último dia com dados.
    """
    ultimo_dia_do_formato_antigo = date(PRIMEIRO_ANO_DO_FORMATO_NOVO - 1, 12, 31)
    return min(ultimo_dia_com_dados, ultimo_dia_do_formato_antigo)


def _recortar_interrupcoes(interrupcoes: pd.DataFrame, ultimo_dia: date) -> pd.DataFrame:
    return interrupcoes[interrupcoes["inicio"].dt.date <= ultimo_dia]


def _recortar_dias(dias: pd.DataFrame, ultimo_dia: date) -> pd.DataFrame:
    return dias[pd.to_datetime(dias["data"]).dt.date <= ultimo_dia]


def _contar_dias_sem_dado_so_com_a_mais_proxima(
    dados: DadosDeEntrada, codigos_das_estacoes: tuple[str, ...], inicio: date, ultimo_dia: date
) -> int:
    """Dias sem dado no período comparável se só a estação mais próxima valesse."""
    dias = _dias_desde(dados.clima.classificar(codigos_das_estacoes[:1]), inicio)
    return _contar_dias_sem_dado(_recortar_dias(dias, ultimo_dia))


def _inicio_da_exposicao(dados: DadosDeEntrada, codigos_dos_conjuntos: tuple[int, ...]) -> date:
    """Primeiro dia que conta para um município ou conjunto: o do conjunto mais antigo.

    Um conjunto criado depois do início do período não tem interrupções antes de
    existir; contar esses dias como dias sem interrupção baixaria as
    interrupções por dia. Conjunto sem DEC publicado conta desde o início.
    """
    inicios = [
        dados.tabelas.inicio_de_cada_conjunto[codigo]
        for codigo in codigos_dos_conjuntos
        if codigo in dados.tabelas.inicio_de_cada_conjunto
    ]
    if len(inicios) < len(codigos_dos_conjuntos):
        return dados.clima.primeiro_dia
    return max(dados.clima.primeiro_dia, min(inicios, default=dados.clima.primeiro_dia))


def _dias_desde(dias: pd.DataFrame, inicio: date) -> pd.DataFrame:
    return dias[dias["data"] >= inicio].reset_index(drop=True)


def _contar_dias_sem_dado(dias: pd.DataFrame) -> int:
    return int((dias["tipo_de_dia"] == SEM_DADO_METEOROLOGICO).sum())


def _resumir_clima_de_cada_ano(
    interrupcoes: pd.DataFrame, dias: pd.DataFrame
) -> list[dict[str, Any]]:
    ano_de_cada_dia = pd.to_datetime(dias["data"]).dt.year
    ano_de_cada_interrupcao = interrupcoes["inicio"].dt.year
    resumos = []
    for ano in sorted(ano_de_cada_dia.unique()):
        resumo_do_ano = resumir_por_tipo_de_dia(
            interrupcoes[ano_de_cada_interrupcao == ano], dias[ano_de_cada_dia == ano]
        )
        resumos.extend(converter_tabela_em_registros(resumo_do_ano.assign(ano=int(ano))))
    return resumos


def _montar_localidade(
    dados: DadosDeEntrada,
    codigos_das_estacoes: tuple[str, ...],
    interrupcoes: pd.DataFrame,
    inicio: date,
    fim: date | None = None,
) -> LocalidadeAnalisada:
    nao_programadas = interrupcoes[interrupcoes["entra_na_contagem"] & ~interrupcoes["programada"]]
    return LocalidadeAnalisada(
        clima_por_estacao=tuple(
            (codigo, dados.clima_por_estacao[codigo].clima_diario)
            for codigo in codigos_das_estacoes
        ),
        interrupcoes_por_dia=nao_programadas.groupby(nao_programadas["inicio"].dt.date).size(),
        primeiro_dia=inicio,
        ultimo_dia=fim,
    )


def _analisar_sensibilidade(
    dados: DadosDeEntrada, localidades: list[LocalidadeAnalisada]
) -> pd.DataFrame:
    sensibilidade = dados.configuracao.analise_de_sensibilidade
    return analisar_sensibilidade(
        localidades,
        dados.configuracao.limiares_de_clima,
        sensibilidade.limiares_de_chuva_em_milimetros_por_dia,
        sensibilidade.limiares_de_rajada_em_quilometros_por_hora,
        dados.clima.primeiro_dia,
        _ultimo_dia_comparavel(dados),
    )


def _formatar_cnpj(cnpj: str) -> str:
    """CNPJ no formato 00.000.000/0000-00, como aparece em documentos.

    O site identifica cada distribuidora pelo CNPJ dos arquivos da ANEEL, para
    que nenhum número seja atribuído a outra empresa do mesmo grupo.
    """
    numeros = cnpj.zfill(14)
    return f"{numeros[:2]}.{numeros[2:5]}.{numeros[5:8]}/{numeros[8:12]}-{numeros[12:]}"


def _encontrar_ultimo_dia_com_interrupcao(interrupcoes: pd.DataFrame) -> date:
    """Dia da última interrupção publicada, sem aceitar datas no futuro.

    Uma data digitada errada no arquivo (um ano como 2206) esticaria o período
    analisado por séculos, todos classificados como dias sem dado.
    """
    hoje = date.today()
    ultimo_dia = interrupcoes["inicio"].max().date()
    if ultimo_dia > hoje:
        registro.warning(
            "Há interrupção com início em %s, no futuro; o período vai até hoje.", ultimo_dia
        )
        return hoje
    return ultimo_dia


def _descrever_estacao(
    clima: ClimaDeUmaEstacao, primeiro_dia: date, ultimo_dia: date
) -> dict[str, Any]:
    """Estação usada na análise do estado; os dias com medição são os do período da análise."""
    dias = clima.clima_diario["data"]
    return {
        "codigo_inmet": clima.estacao.codigo_inmet,
        "nome": clima.estacao.nome,
        "sigla_da_unidade_federativa": clima.estacao.sigla_da_unidade_federativa,
        "latitude": clima.estacao.latitude,
        "longitude": clima.estacao.longitude,
        "dias_com_medicao": int(((dias >= primeiro_dia) & (dias <= ultimo_dia)).sum()),
    }


def _escolher_sede_de_cada_conjunto(
    dados: DadosDeEntrada, municipio_por_codigo: dict[str, MunicipioAtendido]
) -> dict[int, str]:
    """Município cujo clima vale para cada conjunto na análise do estado.

    A sede é o município em que o conjunto teve mais interrupções no arquivo
    de 2026, o primeiro a informar o município. Um conjunto extinto antes de
    2026 não aparece nesse arquivo: a sede dele sai da ligação oficial da ANEEL
    entre conjunto e município, e entre os municípios ligados vale o mais
    populoso, onde está a maior parte das unidades consumidoras.
    """
    sede_por_conjunto = escolher_municipio_sede_de_cada_conjunto(
        dados.parcelas_por_conjunto, municipios_aceitos=municipio_por_codigo.keys()
    )
    populacao = dados.tabelas.populacao_por_municipio
    for codigo in sorted(set(dados.interrupcoes_por_conjunto) - set(sede_por_conjunto)):
        ligados = sorted(dados.tabelas.codigos_ibge_por_conjunto.get(codigo, ()))
        com_pagina = [ibge for ibge in ligados if ibge in municipio_por_codigo]
        if com_pagina:
            sede_por_conjunto[codigo] = max(com_pagina, key=lambda ibge: populacao.get(ibge, 0))
        else:
            registro.warning("Conjunto %d sem município com página: fora do estado.", codigo)
    return {
        codigo: ibge for codigo, ibge in sede_por_conjunto.items() if ibge in municipio_por_codigo
    }


def _montar_clima_do_estado(dados: DadosDeEntrada) -> dict[str, Any]:
    """Análise de sensibilidade com todos os conjuntos elétricos e lista das estações.

    Cada conjunto entra uma vez, com o clima do município em que ele teve mais
    interrupções. Somar por município contaria várias vezes o conjunto que
    atende mais de um.
    """
    municipio_por_codigo = {municipio.codigo_ibge: municipio for municipio in dados.municipios}
    ultimo_dia = _ultimo_dia_comparavel(dados)
    localidades = []
    dias_sem_dado_so_com_a_mais_proxima = 0
    for codigo_do_conjunto, codigo_ibge in sorted(
        _escolher_sede_de_cada_conjunto(dados, municipio_por_codigo).items()
    ):
        estacoes = municipio_por_codigo[codigo_ibge].codigos_das_estacoes
        interrupcoes = _recortar_interrupcoes(
            _selecionar_interrupcoes_dos_conjuntos(dados, (codigo_do_conjunto,)), ultimo_dia
        )
        inicio = _inicio_da_exposicao(dados, (codigo_do_conjunto,))
        # Um conjunto extinto para de contar no último mês com DEC publicado.
        fim = min(
            ultimo_dia, dados.tabelas.fim_de_cada_conjunto.get(codigo_do_conjunto, ultimo_dia)
        )
        localidades.append(_montar_localidade(dados, estacoes, interrupcoes, inicio, fim))
        dias_sem_dado_so_com_a_mais_proxima += _contar_dias_sem_dado_so_com_a_mais_proxima(
            dados, estacoes, inicio, fim
        )
    return {
        "periodo": {"inicio": dados.clima.primeiro_dia.isoformat(), "fim": ultimo_dia.isoformat()},
        "quantidade_de_conjuntos": len(localidades),
        "dias_sem_dado_so_com_a_estacao_mais_proxima": dias_sem_dado_so_com_a_mais_proxima,
        "sensibilidade": converter_tabela_em_registros(_analisar_sensibilidade(dados, localidades)),
        "estacoes": [
            _descrever_estacao(clima, dados.clima.primeiro_dia, ultimo_dia)
            for clima in dados.clima_por_estacao.values()
        ],
        "maior_distancia_da_estacao_mais_proxima_em_quilometros": max(
            round(municipio.estacoes[0].distancia_em_quilometros) for municipio in dados.municipios
        ),
    }


def _montar_mapa(dados: DadosDeEntrada, paginas: list[dict[str, Any]]) -> dict[str, Any]:
    """Resumo de todos os municípios, com os indicadores que colorem o mapa."""
    anos = sorted({linha["ano"] for pagina in paginas for linha in pagina["indicadores_do_mapa"]})
    ultimo_dia = dados.clima.ultimo_dia
    ultimo_ano_esta_incompleto = (ultimo_dia.month, ultimo_dia.day) != ULTIMO_DIA_DE_UM_ANO
    return {
        "anos": anos,
        # No ano em curso as contagens ainda vão crescer; o site avisa.
        "anos_incompletos": [ultimo_dia.year] if ultimo_ano_esta_incompleto else [],
        "ultimo_dia_com_interrupcoes": ultimo_dia.isoformat(),
        "conjuntos": _montar_conjuntos_do_mapa(dados.tabelas),
        "municipios_sem_dados": _listar_municipios_sem_dados(dados),
        "interrupcoes_fora_das_paginas_por_ano": _contar_interrupcoes_fora_das_paginas(dados),
        "municipios": [
            {
                "codigo_ibge": pagina["municipio"]["codigo_ibge"],
                "nome": pagina["municipio"]["nome"],
                "endereco_da_pagina": pagina["municipio"]["endereco_da_pagina"],
                "populacao": pagina["municipio"]["populacao"],
                "conjuntos": [conjunto["nome_do_conjunto"] for conjunto in pagina["conjuntos"]],
                "distribuidoras": sorted(
                    {conjunto["sigla_da_distribuidora"] for conjunto in pagina["conjuntos"]}
                ),
                "indicadores_por_ano": pagina["indicadores_do_mapa"],
            }
            for pagina in paginas
        ],
    }


def _contar_interrupcoes_fora_das_paginas(dados: DadosDeEntrada) -> list[dict[str, Any]]:
    """Interrupções do estado que não estão na página de nenhum município, por ano.

    Elas entram nos totais do estado. Ficam fora das páginas as dos conjuntos
    que não são principais de nenhum município (nenhum município tem 80% das
    suas interrupções neles) nem antecessores de um conjunto principal.
    """
    nas_paginas = {
        codigo for municipio in dados.municipios for codigo in municipio.codigos_com_antecessores
    }
    contadas = dados.interrupcoes.tabela[dados.interrupcoes.tabela["entra_na_contagem"]]
    por_ano = contadas.groupby(contadas["inicio"].dt.year)
    linhas = []
    for ano, tabela in por_ano:
        fora = int((~tabela["codigo_do_conjunto"].isin(nas_paginas)).sum())
        linhas.append(
            {
                "ano": int(ano),
                "interrupcoes": len(tabela),
                "fora_das_paginas": fora,
                "percentual_fora_das_paginas": round(100 * fora / len(tabela), 1),
            }
        )
    return linhas


def _listar_municipios_sem_dados(dados: DadosDeEntrada) -> list[dict[str, str]]:
    """Municípios do estado sem interrupções registradas pela distribuidora analisada.

    São os atendidos por outra distribuidora. O mapa precisa do nome deles
    para dizer por que estão sem cor.
    """
    codigos_com_pagina = {municipio.codigo_ibge for municipio in dados.municipios}
    codigo_do_estado = dados.configuracao.abrangencia.codigo_ibge_da_unidade_federativa
    return [
        {"codigo_ibge": codigo_ibge, "nome": nome}
        for codigo_ibge, nome in sorted(dados.tabelas.nome_por_municipio.items())
        if codigo_ibge.startswith(codigo_do_estado) and codigo_ibge not in codigos_com_pagina
    ]


def _montar_conjuntos_do_mapa(tabelas: TabelasDasDistribuidoras) -> list[dict[str, Any]]:
    """Série anual de DEC e FEC de cada conjunto, para a camada de conjuntos do mapa."""
    return [
        {
            "codigo_do_conjunto": int(codigo_do_conjunto),
            "nome_do_conjunto": serie_anual["nome_do_conjunto"].iloc[-1],
            "sigla_da_distribuidora": tabelas.sigla_da_distribuidora_por_conjunto[
                int(codigo_do_conjunto)
            ],
            "municipios_atendidos": tabelas.municipios_por_conjunto.get(
                int(codigo_do_conjunto), []
            ),
            "indicadores_por_ano": converter_tabela_em_registros(
                serie_anual[COLUNAS_DA_SERIE_ANUAL]
            ),
        }
        for codigo_do_conjunto, serie_anual in tabelas.indicadores_anuais.groupby(
            "codigo_do_conjunto"
        )
    ]


def _montar_metadados(dados: DadosDeEntrada, data_da_execucao: date) -> dict[str, Any]:
    """Registra quando os arquivos foram gerados, com quais escolhas e de quando é cada fonte.

    O site mostra essas datas junto de cada gráfico.
    """
    configuracao = dados.configuracao
    return {
        "gerado_em": data_da_execucao.isoformat(),
        "primeiro_ano": configuracao.primeiro_ano,
        "sigla_da_unidade_federativa": configuracao.abrangencia.sigla_da_unidade_federativa,
        "distribuidoras": [
            {
                "sigla": distribuidora.sigla,
                "nome": distribuidora.nome,
                "cnpj": _formatar_cnpj(distribuidora.cnpj),
            }
            for distribuidora in configuracao.distribuidoras
        ],
        "quantidade_de_municipios": len(dados.municipios),
        **_montar_escolhas_do_metodo(configuracao),
        "fontes": _montar_datas_das_fontes(dados),
    }


def _montar_escolhas_do_metodo(configuracao: Configuracao) -> dict[str, Any]:
    """Limiares de clima e regras de escolha de conjuntos e estações, que a metodologia cita."""
    limiares = configuracao.limiares_de_clima
    return {
        "limiares_de_clima": {
            "rajada_em_quilometros_por_hora": limiares.rajada_em_quilometros_por_hora,
            "chuva_em_milimetros_por_dia": limiares.chuva_em_milimetros_por_dia,
            "minimo_de_horas_medidas_por_dia": limiares.minimo_de_horas_medidas_por_dia,
        },
        "escolha_de_conjuntos": {
            "parcela_minima_das_interrupcoes": (
                configuracao.escolha_de_conjuntos.parcela_minima_das_interrupcoes
            ),
        },
        "escolha_de_estacoes": {
            "unidades_federativas": list(configuracao.escolha_de_estacoes.unidades_federativas),
            "quantidade_maxima_por_municipio": (
                configuracao.escolha_de_estacoes.quantidade_maxima_por_municipio
            ),
            "distancia_maxima_em_quilometros": (
                configuracao.escolha_de_estacoes.distancia_maxima_em_quilometros
            ),
        },
    }


def _montar_datas_das_fontes(dados: DadosDeEntrada) -> dict[str, dict[str, str]]:
    """Data de atualização de cada fonte, mostrada junto de cada gráfico."""
    tabelas = dados.tabelas
    ultimo_dia_de_clima = max(
        clima.clima_diario["data"].max()
        for clima in dados.clima_por_estacao.values()
        if not clima.clima_diario.empty
    )
    return {
        "indicadores": {"atualizado_em": tabelas.data_dos_indicadores.isoformat()},
        "municipios_dos_conjuntos": {"atualizado_em": tabelas.data_da_ligacao_com_municipios},
        "autos_de_infracao": {"atualizado_em": tabelas.data_dos_autos_de_infracao},
        "interrupcoes": {"atualizado_em": dados.interrupcoes.data_de_geracao},
        "clima": {"atualizado_em": ultimo_dia_de_clima.isoformat()},
    }
