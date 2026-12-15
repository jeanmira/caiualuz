"""Comparação das interrupções com o clima, nas páginas dos municípios e no estado.

Cada lugar analisado (uma página ou um conjunto elétrico) tem uma exposição: os
conjuntos, as estações, o período em que existe e os meses que ficam fora, por
faltarem no arquivo da ANEEL ou por serem de um ano que as estações quase não
mediram. Tudo o que depende do tempo parte dela.
"""

import logging
from dataclasses import dataclass, replace
from datetime import date
from typing import Any

import pandas as pd

from caiualuz.dados_de_entrada import DadosDeEntrada, listar_meses_ausentes_dos_conjuntos
from caiualuz.exportacao import converter_tabela_em_registros
from caiualuz.juncao.classificacao_do_dia import COLUNA_DA_ESTACAO, SEM_DADO_METEOROLOGICO
from caiualuz.juncao.conjuntos_principais import escolher_municipio_sede_de_cada_conjunto
from caiualuz.leitura import ClimaDeUmaEstacao
from caiualuz.limpeza.interrupcoes import PRIMEIRO_ANO_DO_FORMATO_NOVO, descompactar_interrupcoes
from caiualuz.metricas.clima import listar_dias_com_mais_interrupcoes, resumir_por_tipo_de_dia
from caiualuz.metricas.cobertura import listar_meses_sem_cobertura, medir_cobertura_por_ano
from caiualuz.metricas.meses_ausentes import Mes, retirar_meses
from caiualuz.metricas.sensibilidade import (
    LocalidadeAnalisada,
    analisar_sensibilidade,
    calcular_razao_por_metodo,
)
from caiualuz.municipios_atendidos import MunicipioAtendido

registro = logging.getLogger(__name__)


@dataclass(frozen=True)
class Exposicao:
    """Onde e quando um lugar é observado na comparação com o clima."""

    codigos_dos_conjuntos: tuple[int, ...]
    codigos_das_estacoes: tuple[str, ...]
    inicio: date
    fim: date
    meses_ausentes_no_arquivo: frozenset[Mes]
    cobertura_por_ano: pd.DataFrame

    @property
    def meses_fora(self) -> frozenset[Mes]:
        """Meses ausentes no arquivo e todos os dos anos sem cobertura mínima."""
        return self.meses_ausentes_no_arquivo | listar_meses_sem_cobertura(self.cobertura_por_ano)


def calcular_ultimo_dia_comparavel(ultimo_dia_com_dados: date) -> date:
    """Último dia das análises que juntam anos: 31/12 do último ano do formato antigo.

    A partir de 2026 o arquivo mudou a forma de registrar as interrupções, e a
    quantidade não é comparável à dos anos anteriores. Sem nenhum ano do formato
    novo, vale o último dia com dados.
    """
    ultimo_dia_do_formato_antigo = date(PRIMEIRO_ANO_DO_FORMATO_NOVO - 1, 12, 31)
    return min(ultimo_dia_com_dados, ultimo_dia_do_formato_antigo)


def selecionar_interrupcoes_dos_conjuntos(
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


def montar_exposicao(
    dados: DadosDeEntrada,
    codigos_dos_conjuntos: tuple[int, ...],
    codigos_das_estacoes: tuple[str, ...],
    fim: date,
    cobertura_minima: float | None = None,
) -> Exposicao:
    """Exposição de um lugar; sem cobertura mínima informada, vale a da configuração."""
    if cobertura_minima is None:
        cobertura_minima = dados.configuracao.limiares_de_clima.cobertura_minima_por_ano
    inicio = _inicio_da_exposicao(dados, codigos_dos_conjuntos)
    ausentes = frozenset(listar_meses_ausentes_dos_conjuntos(dados, codigos_dos_conjuntos))
    datas = pd.Series(pd.date_range(inicio, fim).date, name="data")
    considerados = retirar_meses(datas.to_frame(), datas, ausentes)["data"]
    return Exposicao(
        codigos_dos_conjuntos=codigos_dos_conjuntos,
        codigos_das_estacoes=codigos_das_estacoes,
        inicio=inicio,
        fim=fim,
        meses_ausentes_no_arquivo=ausentes,
        cobertura_por_ano=medir_cobertura_por_ano(
            considerados, dados.clima.listar_dias_medidos(codigos_das_estacoes), cobertura_minima
        ),
    )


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


def _listar_dias(
    dados: DadosDeEntrada, exposicao: Exposicao, codigos_das_estacoes: tuple[str, ...]
) -> pd.DataFrame:
    """Dias classificados da exposição, ainda com os anos sem cobertura mínima."""
    dias = dados.clima.classificar(codigos_das_estacoes)
    dias = dias[(dias["data"] >= exposicao.inicio) & (dias["data"] <= exposicao.fim)]
    return retirar_meses(dias, dias["data"], exposicao.meses_ausentes_no_arquivo).reset_index(
        drop=True
    )


def _recortar_dias(dias: pd.DataFrame, ultimo_dia: date) -> pd.DataFrame:
    return dias[dias["data"] <= ultimo_dia]


def _recortar_interrupcoes(interrupcoes: pd.DataFrame, ultimo_dia: date) -> pd.DataFrame:
    return interrupcoes[interrupcoes["inicio"].dt.date <= ultimo_dia]


def _contar_dias_sem_dado_so_com_a_mais_proxima(
    dados: DadosDeEntrada, exposicao: Exposicao, ultimo_dia: date
) -> int:
    """Dias sem dado no período comparável se só a estação mais próxima valesse."""
    dias = _listar_dias(dados, exposicao, exposicao.codigos_das_estacoes[:1])
    dias = retirar_meses(dias, dias["data"], exposicao.meses_fora)
    dias = _recortar_dias(dias, ultimo_dia)
    return int((dias["tipo_de_dia"] == SEM_DADO_METEOROLOGICO).sum())


def montar_clima_da_pagina(
    dados: DadosDeEntrada, municipio: MunicipioAtendido, interrupcoes: pd.DataFrame
) -> dict[str, Any]:
    """Resume as interrupções por tipo de dia e mostra o efeito das escolhas feitas.

    O resumo por ano cobre todos os anos com cobertura mínima. As análises que
    juntam anos param no último dia do formato antigo do arquivo de interrupções;
    ver ``calcular_ultimo_dia_comparavel``. A lista dos dias com mais interrupções
    olha o período inteiro: ela conta interrupções, e não mede o tempo.
    """
    exposicao = montar_exposicao(
        dados,
        municipio.codigos_com_antecessores,
        municipio.codigos_das_estacoes,
        dados.clima.ultimo_dia,
    )
    ultimo_dia = calcular_ultimo_dia_comparavel(dados.clima.ultimo_dia)
    todos_os_dias = _listar_dias(dados, exposicao, exposicao.codigos_das_estacoes)
    com_arquivo = retirar_meses(
        interrupcoes, interrupcoes["inicio"], exposicao.meses_ausentes_no_arquivo
    )
    dias = retirar_meses(todos_os_dias, todos_os_dias["data"], exposicao.meses_fora)
    consideradas = retirar_meses(com_arquivo, com_arquivo["inicio"], exposicao.meses_fora)
    return {
        "periodo": {"inicio": exposicao.inicio.isoformat(), "fim": ultimo_dia.isoformat()},
        "cobertura_por_ano": converter_tabela_em_registros(exposicao.cobertura_por_ano),
        "resumo": converter_tabela_em_registros(
            resumir_por_tipo_de_dia(
                _recortar_interrupcoes(consideradas, ultimo_dia), _recortar_dias(dias, ultimo_dia)
            )
        ),
        "resumo_por_ano": _resumir_clima_de_cada_ano(consideradas, dias),
        "dias_sem_dado_so_com_a_estacao_mais_proxima": (
            _contar_dias_sem_dado_so_com_a_mais_proxima(dados, exposicao, ultimo_dia)
        ),
        "dias_com_mais_interrupcoes": converter_tabela_em_registros(
            listar_dias_com_mais_interrupcoes(
                _recortar_interrupcoes(com_arquivo, ultimo_dia),
                _recortar_dias(todos_os_dias, ultimo_dia),
            )
        ),
        "sensibilidade": converter_tabela_em_registros(
            _analisar_sensibilidade_da_pagina(dados, exposicao, interrupcoes)
        ),
    }


def contar_dias_usados_de_cada_estacao(
    dados: DadosDeEntrada, municipio: MunicipioAtendido
) -> dict[str, int]:
    """Em quantos dias da comparação o clima da página veio de cada estação."""
    ultimo_dia = calcular_ultimo_dia_comparavel(dados.clima.ultimo_dia)
    exposicao = montar_exposicao(
        dados,
        municipio.codigos_com_antecessores,
        municipio.codigos_das_estacoes,
        dados.clima.ultimo_dia,
    )
    dias = _listar_dias(dados, exposicao, exposicao.codigos_das_estacoes)
    dias = _recortar_dias(retirar_meses(dias, dias["data"], exposicao.meses_fora), ultimo_dia)
    com_dado = dias[dias["tipo_de_dia"] != SEM_DADO_METEOROLOGICO]
    return {
        str(codigo): int(quantidade)
        for codigo, quantidade in com_dado.groupby(COLUNA_DA_ESTACAO).size().items()
    }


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
    dados: DadosDeEntrada, exposicao: Exposicao, interrupcoes: pd.DataFrame
) -> LocalidadeAnalisada:
    nao_programadas = interrupcoes[interrupcoes["entra_na_contagem"] & ~interrupcoes["programada"]]
    por_dia = nao_programadas.groupby(nao_programadas["inicio"].dt.date)["inicio"]
    return LocalidadeAnalisada(
        clima_por_estacao=tuple(
            (codigo, dados.clima_por_estacao[codigo].clima_diario)
            for codigo in exposicao.codigos_das_estacoes
        ),
        interrupcoes_por_dia=por_dia.size(),
        instantes_por_dia=por_dia.nunique(),
        primeiro_dia=exposicao.inicio,
        ultimo_dia=exposicao.fim,
        meses_fora=exposicao.meses_fora,
    )


def _analisar_sensibilidade_da_pagina(
    dados: DadosDeEntrada, exposicao: Exposicao, interrupcoes: pd.DataFrame
) -> pd.DataFrame:
    """Sensibilidade da página inteira, com a razão que compara cada conjunto com ele mesmo.

    Quando a rede de um município é redividida, os conjuntos de antes e de depois
    têm tamanhos diferentes; somá-los atribuiria ao tempo uma diferença que é da
    rede.
    """
    da_pagina = _analisar_sensibilidade(dados, [_montar_localidade(dados, exposicao, interrupcoes)])
    if len(exposicao.codigos_dos_conjuntos) == 1:
        return da_pagina
    dos_conjuntos = []
    for codigo in exposicao.codigos_dos_conjuntos:
        if codigo not in dados.interrupcoes_por_conjunto:
            continue
        do_conjunto = replace(
            exposicao,
            codigos_dos_conjuntos=(codigo,),
            inicio=_inicio_da_exposicao(dados, (codigo,)),
            fim=_fim_da_exposicao(dados, codigo, exposicao.fim),
        )
        dos_conjuntos.append(
            _montar_localidade(
                dados, do_conjunto, selecionar_interrupcoes_dos_conjuntos(dados, (codigo,))
            )
        )
    ajustada = _analisar_sensibilidade(dados, dos_conjuntos)["razao_ajustada"]
    return da_pagina.assign(razao_ajustada=ajustada)


def _fim_da_exposicao(dados: DadosDeEntrada, codigo_do_conjunto: int, ultimo_dia: date) -> date:
    """Um conjunto extinto para de contar no último mês com DEC publicado."""
    return min(ultimo_dia, dados.tabelas.fim_de_cada_conjunto.get(codigo_do_conjunto, ultimo_dia))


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
        calcular_ultimo_dia_comparavel(dados.clima.ultimo_dia),
    )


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


@dataclass(frozen=True)
class ConjuntoDoEstado:
    """Um conjunto elétrico na análise do estado, com o clima do município-sede."""

    codigo: int
    codigos_das_estacoes: tuple[str, ...]
    interrupcoes: pd.DataFrame
    fim: date


def _listar_conjuntos_do_estado(dados: DadosDeEntrada, ultimo_dia: date) -> list[ConjuntoDoEstado]:
    municipio_por_codigo = {municipio.codigo_ibge: municipio for municipio in dados.municipios}
    return [
        ConjuntoDoEstado(
            codigo=codigo,
            codigos_das_estacoes=municipio_por_codigo[codigo_ibge].codigos_das_estacoes,
            interrupcoes=selecionar_interrupcoes_dos_conjuntos(dados, (codigo,)),
            fim=_fim_da_exposicao(dados, codigo, ultimo_dia),
        )
        for codigo, codigo_ibge in sorted(
            _escolher_sede_de_cada_conjunto(dados, municipio_por_codigo).items()
        )
    ]


def montar_clima_do_estado(dados: DadosDeEntrada) -> dict[str, Any]:
    """Análise de sensibilidade com todos os conjuntos elétricos e lista das estações.

    Cada conjunto entra uma vez, com o clima do município em que ele teve mais
    interrupções. Somar por município contaria várias vezes o conjunto que
    atende mais de um.
    """
    ultimo_dia = calcular_ultimo_dia_comparavel(dados.clima.ultimo_dia)
    conjuntos = _listar_conjuntos_do_estado(dados, ultimo_dia)
    exposicoes = [_expor_conjunto(dados, conjunto) for conjunto in conjuntos]
    localidades = [
        _montar_localidade(dados, exposicao, conjunto.interrupcoes)
        for exposicao, conjunto in zip(exposicoes, conjuntos, strict=True)
    ]
    limiares, primeiro_dia = dados.configuracao.limiares_de_clima, dados.clima.primeiro_dia
    return {
        "periodo": {"inicio": primeiro_dia.isoformat(), "fim": ultimo_dia.isoformat()},
        "quantidade_de_conjuntos": len(conjuntos),
        "dias_sem_dado_so_com_a_estacao_mais_proxima": sum(
            _contar_dias_sem_dado_so_com_a_mais_proxima(dados, exposicao, ultimo_dia)
            for exposicao in exposicoes
        ),
        "sensibilidade": converter_tabela_em_registros(_analisar_sensibilidade(dados, localidades)),
        "razao_por_metodo": converter_tabela_em_registros(
            calcular_razao_por_metodo(localidades, limiares, primeiro_dia, ultimo_dia)
        ),
        "sensibilidade_da_cobertura": _analisar_coberturas(dados, conjuntos, ultimo_dia),
        "estacoes": [
            _descrever_estacao(clima, primeiro_dia, ultimo_dia)
            for clima in dados.clima_por_estacao.values()
        ],
        "maior_distancia_da_estacao_mais_proxima_em_quilometros": max(
            round(municipio.estacoes[0].distancia_em_quilometros) for municipio in dados.municipios
        ),
    }


def _expor_conjunto(
    dados: DadosDeEntrada, conjunto: ConjuntoDoEstado, cobertura_minima: float | None = None
) -> Exposicao:
    return montar_exposicao(
        dados, (conjunto.codigo,), conjunto.codigos_das_estacoes, conjunto.fim, cobertura_minima
    )


def _analisar_coberturas(
    dados: DadosDeEntrada, conjuntos: list[ConjuntoDoEstado], ultimo_dia: date
) -> list[dict[str, Any]]:
    """Razões do estado e pares de lugar e ano que entram com cada cobertura mínima."""
    limiares = dados.configuracao.limiares_de_clima
    das_paginas = pd.concat(
        montar_exposicao(
            dados, municipio.codigos_com_antecessores, municipio.codigos_das_estacoes, ultimo_dia
        ).cobertura_por_ano
        for municipio in dados.municipios
    )
    linhas = []
    for minimo in dados.configuracao.analise_de_sensibilidade.coberturas_minimas_por_ano:
        exposicoes = [_expor_conjunto(dados, conjunto, minimo) for conjunto in conjuntos]
        linha = analisar_sensibilidade(
            [
                _montar_localidade(dados, exposicao, conjunto.interrupcoes)
                for exposicao, conjunto in zip(exposicoes, conjuntos, strict=True)
            ],
            limiares,
            [limiares.chuva_em_milimetros_por_dia],
            [limiares.rajada_em_quilometros_por_hora],
            dados.clima.primeiro_dia,
            ultimo_dia,
        )
        linhas.append(
            linha[
                [
                    "razao_entre_clima_severo_e_tempo_bom",
                    "razao_ajustada",
                    "percentual_em_tempo_bom",
                ]
            ].assign(
                cobertura_minima=minimo,
                pares_de_municipio_e_ano=int((das_paginas["cobertura"] >= minimo).sum()),
                pares_de_conjunto_e_ano=sum(
                    int(exposicao.cobertura_por_ano["entra_na_comparacao"].sum())
                    for exposicao in exposicoes
                ),
            )
        )
    return converter_tabela_em_registros(pd.concat(linhas, ignore_index=True))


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
