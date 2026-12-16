"""Leitura de tudo o que o pipeline precisa, conferido antes de montar as páginas."""

import logging
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

import pandas as pd

from caiualuz.clima_dos_municipios import ClimaDosMunicipios
from caiualuz.configuracao import Configuracao
from caiualuz.geografia.municipios import ler_centros_dos_municipios
from caiualuz.juncao.conjuntos_antecessores import encontrar_conjuntos_antecessores
from caiualuz.juncao.conjuntos_principais import (
    calcular_parcela_de_cada_conjunto,
)
from caiualuz.leitura import (
    ClimaDeUmaEstacao,
    InterrupcoesDasDistribuidoras,
    TabelasDasDistribuidoras,
    ler_clima_de_todas_as_estacoes,
    ler_interrupcoes_de_todos_os_anos,
    ler_tabelas_das_distribuidoras,
)
from caiualuz.limpeza.volume_de_interrupcoes import exigir_volume_de_cada_distribuidora
from caiualuz.metricas.interrupcoes import (
    listar_meses_sem_interrupcoes,
)
from caiualuz.metricas.meses_ausentes import Mes, agrupar_meses_por_distribuidora
from caiualuz.municipios_atendidos import MunicipioAtendido, descobrir_municipios_atendidos
from caiualuz.referencia import localizar_pasta_do_ibge

registro = logging.getLogger(__name__)

ARQUIVO_DA_MALHA_DOS_MUNICIPIOS = "malha_dos_municipios.geojson"


@dataclass(frozen=True)
class DadosDeEntrada:
    """Tudo o que foi lido dos arquivos brutos, pronto para montar as páginas."""

    configuracao: Configuracao
    tabelas: TabelasDasDistribuidoras
    interrupcoes: InterrupcoesDasDistribuidoras
    # Interrupções separadas por conjunto elétrico, para montar cada município
    # sem percorrer a tabela inteira de novo.
    interrupcoes_por_conjunto: dict[int, pd.DataFrame]
    # Distribuidora de cada conjunto, inclusive dos que não têm indicadores publicados.
    sigla_por_conjunto: dict[int, str]
    meses_ausentes_por_distribuidora: dict[str, frozenset[Mes]]
    parcelas_por_conjunto: pd.DataFrame
    clima_por_estacao: dict[str, ClimaDeUmaEstacao]
    clima: ClimaDosMunicipios
    municipios: tuple[MunicipioAtendido, ...]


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
        ler_centros_dos_municipios(
            localizar_pasta_do_ibge(pasta_bruta) / ARQUIVO_DA_MALHA_DOS_MUNICIPIOS
        ),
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


def ler_dados_de_entrada(configuracao: Configuracao, pasta_bruta: Path) -> DadosDeEntrada:
    """Lê os arquivos brutos, confere o volume e liga municípios, conjuntos e estações."""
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
    clima = _preparar_clima(configuracao, clima_por_estacao, interrupcoes.tabela)
    exigir_volume_de_cada_distribuidora(
        interrupcoes.tabela, configuracao.sigla_por_cnpj_numerico, clima.ultimo_dia
    )
    sigla_por_conjunto = _identificar_distribuidora_de_cada_conjunto(
        interrupcoes.tabela, configuracao, tabelas
    )
    return DadosDeEntrada(
        sigla_por_conjunto=sigla_por_conjunto,
        meses_ausentes_por_distribuidora=agrupar_meses_por_distribuidora(
            listar_meses_sem_interrupcoes(interrupcoes.tabela, sigla_por_conjunto, clima.ultimo_dia)
        ),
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


def _preparar_clima(
    configuracao: Configuracao,
    clima_por_estacao: dict[str, ClimaDeUmaEstacao],
    interrupcoes: pd.DataFrame,
) -> ClimaDosMunicipios:
    """Clima do período: do primeiro dia configurado ao da última interrupção publicada.

    Depois desse dia não há como contar interrupções.
    """
    return ClimaDosMunicipios(
        {codigo: clima.clima_diario for codigo, clima in clima_por_estacao.items()},
        configuracao.limiares_de_clima,
        primeiro_dia=date(configuracao.primeiro_ano, 1, 1),
        ultimo_dia=_encontrar_ultimo_dia_com_interrupcao(interrupcoes),
    )


def _identificar_distribuidora_de_cada_conjunto(
    interrupcoes: pd.DataFrame, configuracao: Configuracao, tabelas: TabelasDasDistribuidoras
) -> dict[int, str]:
    """Sigla de cada conjunto: pelo CNPJ das interrupções e, se houver, pelo dos indicadores."""
    pares = interrupcoes[["codigo_do_conjunto", "cnpj_da_distribuidora"]].drop_duplicates()
    pelas_interrupcoes = {
        int(codigo): configuracao.sigla_por_cnpj_numerico[int(cnpj)]
        for codigo, cnpj in pares.itertuples(index=False)
    }
    return {**pelas_interrupcoes, **tabelas.sigla_da_distribuidora_por_conjunto}


def listar_meses_ausentes_dos_conjuntos(
    dados: DadosDeEntrada, codigos: tuple[int, ...]
) -> set[Mes]:
    """Meses em que falta no arquivo a distribuidora de ao menos um dos conjuntos."""
    siglas = {
        dados.sigla_por_conjunto[codigo] for codigo in codigos if codigo in dados.sigla_por_conjunto
    }
    vazio: frozenset[Mes] = frozenset()
    return set().union(
        *(dados.meses_ausentes_por_distribuidora.get(sigla, vazio) for sigla in siglas)
    )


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
