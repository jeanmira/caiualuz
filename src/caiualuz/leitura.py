"""Leitura dos arquivos brutos em tabelas limpas, uma vez só para o estado inteiro."""

import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from caiualuz.configuracao import Configuracao
from caiualuz.esquemas import (
    ler_data_de_geracao,
    montar_esquema_das_interrupcoes_do_periodo,
    validar,
)
from caiualuz.limpeza.arquivos_da_aneel import ler_csv_da_aneel, ler_data_de_geracao_do_parquet
from caiualuz.limpeza.clima import ler_medicoes_horarias_do_inmet, resumir_clima_por_dia
from caiualuz.limpeza.estacoes import EstacaoMeteorologica, ler_identificacao_da_estacao
from caiualuz.limpeza.indicadores import ler_indicadores_das_distribuidoras
from caiualuz.limpeza.interrupcoes import ler_interrupcoes_das_distribuidoras
from caiualuz.limpeza.limites import padronizar_limites
from caiualuz.limpeza.municipios import (
    ler_nomes_dos_municipios,
    ler_populacao_dos_municipios,
    padronizar_ligacao_entre_conjuntos_e_municipios,
)
from caiualuz.limpeza.penalidades import padronizar_autos_de_infracao
from caiualuz.metricas.indicadores_anuais import (
    calcular_indicadores_anuais,
    encontrar_fim_de_cada_conjunto,
    encontrar_inicio_de_cada_conjunto,
)
from caiualuz.referencia import localizar_pasta_do_ibge

registro = logging.getLogger(__name__)

PADRAO_DOS_ARQUIVOS_DE_INDICADORES = "indicadores-continuidade-coletivos-[0-9]*.parquet"
PADRAO_DOS_ARQUIVOS_DE_COMPENSACOES = "indicadores-continuidade-coletivos-compensacao-*.parquet"
PADRAO_DOS_ARQUIVOS_DE_INTERRUPCOES = "interrupcoes-energia-eletrica-*.parquet"
ARQUIVO_DE_LIMITES = "indicadores-continuidade-coletivos-limite.csv"
ARQUIVO_DE_MUNICIPIOS = "indqual-municipio.csv"
ARQUIVO_DE_AUTOS_DE_INFRACAO = "auto-infracao.csv"
ARQUIVO_DE_POPULACAO = "populacao_censo_2022.json"
COLUNA_DA_DATA_DE_GERACAO = "DatGeracaoConjuntoDados"


@dataclass(frozen=True)
class TabelasDasDistribuidoras:
    """Tabelas já limpas dos conjuntos elétricos que atendem o estado."""

    indicadores_anuais: pd.DataFrame
    compensacoes: pd.DataFrame
    autos_de_infracao: pd.DataFrame
    municipios_por_conjunto: dict[int, list[str]]
    sigla_da_distribuidora_por_conjunto: dict[int, str]
    conjuntos_do_estado: frozenset[int]
    populacao_por_municipio: dict[str, int]
    nome_por_municipio: dict[str, str]
    # Primeiro dia do primeiro mês com DEC publicado: a criação do conjunto.
    inicio_de_cada_conjunto: dict[int, date]
    # Último dia do último mês com DEC publicado: depois disso o conjunto não existe.
    fim_de_cada_conjunto: dict[int, date]
    # Ligação oficial da ANEEL: códigos IBGE dos municípios de cada conjunto.
    codigos_ibge_por_conjunto: dict[int, frozenset[str]]
    data_dos_indicadores: date
    data_da_ligacao_com_municipios: str | None
    data_dos_autos_de_infracao: str | None


@dataclass(frozen=True)
class InterrupcoesDasDistribuidoras:
    """Todas as interrupções do período e a data em que a ANEEL gerou os arquivos."""

    tabela: pd.DataFrame
    data_de_geracao: str | None


@dataclass(frozen=True)
class ClimaDeUmaEstacao:
    """Identificação de uma estação e o clima que ela mediu em cada dia."""

    estacao: EstacaoMeteorologica
    clima_diario: pd.DataFrame


def ler_tabelas_das_distribuidoras(
    configuracao: Configuracao, pasta_bruta: Path
) -> TabelasDasDistribuidoras:
    """Lê indicadores, limites, compensações, autos de infração e dados dos municípios.

    Algumas distribuidoras atuam em mais de um estado. Ficam só os conjuntos
    elétricos que a ANEEL liga a algum município do estado analisado.
    """
    pasta_da_aneel = pasta_bruta / "aneel"
    cnpj = configuracao.cnpjs_numericos
    ligacao_bruta = ler_csv_da_aneel(pasta_da_aneel / ARQUIVO_DE_MUNICIPIOS)
    ligacao = padronizar_ligacao_entre_conjuntos_e_municipios(ligacao_bruta)
    conjuntos_do_estado = _listar_conjuntos_do_estado(
        ligacao, configuracao.abrangencia.sigla_da_unidade_federativa
    )

    indicadores, compensacoes = (
        _ler_do_estado(pasta_da_aneel, padrao, configuracao, conjuntos_do_estado)
        for padrao in (PADRAO_DOS_ARQUIVOS_DE_INDICADORES, PADRAO_DOS_ARQUIVOS_DE_COMPENSACOES)
    )
    limites = padronizar_limites(ler_csv_da_aneel(pasta_da_aneel / ARQUIVO_DE_LIMITES), cnpj)
    autos_brutos = ler_csv_da_aneel(pasta_da_aneel / ARQUIVO_DE_AUTOS_DE_INFRACAO)
    arquivo_de_populacao = localizar_pasta_do_ibge(pasta_bruta) / ARQUIVO_DE_POPULACAO
    return TabelasDasDistribuidoras(
        indicadores_anuais=calcular_indicadores_anuais(indicadores, limites),
        compensacoes=compensacoes,
        autos_de_infracao=padronizar_autos_de_infracao(
            autos_brutos,
            configuracao.sigla_por_cnpj_dos_autos_do_estado,
            configuracao.agentes_fiscalizadores_dos_autos,
        ),
        municipios_por_conjunto=_agrupar_municipios_por_conjunto(ligacao),
        conjuntos_do_estado=conjuntos_do_estado,
        sigla_da_distribuidora_por_conjunto=_identificar_distribuidora_de_cada_conjunto(
            indicadores, configuracao.sigla_por_cnpj_numerico
        ),
        populacao_por_municipio=ler_populacao_dos_municipios(arquivo_de_populacao),
        inicio_de_cada_conjunto=encontrar_inicio_de_cada_conjunto(indicadores),
        fim_de_cada_conjunto=encontrar_fim_de_cada_conjunto(indicadores),
        codigos_ibge_por_conjunto=_agrupar_codigos_ibge_por_conjunto(ligacao),
        nome_por_municipio=ler_nomes_dos_municipios(arquivo_de_populacao),
        data_dos_indicadores=indicadores["data_de_geracao"].max(),
        data_da_ligacao_com_municipios=_ler_data_de_geracao_do_csv(ligacao_bruta),
        data_dos_autos_de_infracao=_ler_data_de_geracao_do_csv(autos_brutos),
    )


def ler_interrupcoes_de_todos_os_anos(
    configuracao: Configuracao, pasta_bruta: Path, conjuntos_do_estado: frozenset[int]
) -> InterrupcoesDasDistribuidoras:
    """Lê cada arquivo anual de interrupções uma única vez e junta todos.

    Ficam só as interrupções dos conjuntos elétricos que atendem o estado.

    As páginas de todos os municípios são montadas a partir desta tabela; ler
    os arquivos de novo para cada município levaria horas com o estado inteiro.
    """
    arquivos = _listar_arquivos(pasta_bruta / "aneel", PADRAO_DOS_ARQUIVOS_DE_INTERRUPCOES)
    tabelas_anuais = []
    for arquivo in arquivos:
        registro.info("Lendo %s.", arquivo.name)
        tabelas_anuais.append(
            ler_interrupcoes_das_distribuidoras(arquivo, configuracao.cnpjs_numericos)
        )
    # union_categoricals é feito pelo concat só quando as categorias coincidem;
    # como cada ano tem as suas, as colunas voltam a ser categoria depois.
    tabela = pd.concat(tabelas_anuais, ignore_index=True)
    colunas_de_texto = tabela.select_dtypes(include="object").columns
    tabela = tabela.astype(dict.fromkeys(colunas_de_texto, "category"))
    tabela = tabela[
        (tabela["inicio"].dt.year >= configuracao.primeiro_ano)
        & tabela["codigo_do_conjunto"].isin(conjuntos_do_estado)
    ]
    data_de_geracao = max(ler_data_de_geracao_do_parquet(arquivo) for arquivo in arquivos)
    tabela = tabela.reset_index(drop=True)
    validar(
        tabela,
        montar_esquema_das_interrupcoes_do_periodo(
            date(configuracao.primeiro_ano, 1, 1), ler_data_de_geracao(data_de_geracao)
        ),
    )
    return InterrupcoesDasDistribuidoras(tabela=tabela, data_de_geracao=data_de_geracao)


def ler_clima_de_todas_as_estacoes(pasta_das_estacoes: Path) -> dict[str, ClimaDeUmaEstacao]:
    """Lê os arquivos de todas as estações extraídas e resume o clima por dia.

    Os anos de uma estação são juntados antes do resumo porque o arquivo está
    em UTC: as últimas horas de 31 de dezembro, no horário local, estão no
    arquivo do ano seguinte.
    """
    arquivos_por_estacao: dict[str, list[Path]] = {}
    for arquivo in sorted(pasta_das_estacoes.glob("*_*.csv")):
        codigo_da_estacao = arquivo.stem.split("_")[0]
        arquivos_por_estacao.setdefault(codigo_da_estacao, []).append(arquivo)
    if not arquivos_por_estacao:
        raise FileNotFoundError(
            f"Nenhum arquivo de estação em {pasta_das_estacoes}. "
            "Execute antes o download: python -m caiualuz baixar"
        )
    return {
        codigo: _ler_clima_de_uma_estacao(arquivos)
        for codigo, arquivos in arquivos_por_estacao.items()
    }


def _ler_clima_de_uma_estacao(arquivos_da_estacao: list[Path]) -> ClimaDeUmaEstacao:
    medicoes = pd.concat(
        [ler_medicoes_horarias_do_inmet(arquivo) for arquivo in arquivos_da_estacao],
        ignore_index=True,
    )
    clima_diario = resumir_clima_por_dia(medicoes)
    # Fica todo dia com alguma medição, mesmo sem nenhuma hora completa (chuva e
    # rajada): um registro severo de um sensor só ainda classifica o dia.
    tem_alguma_medicao = (
        clima_diario["chuva_em_milimetros"].notna()
        | clima_diario["rajada_maxima_em_quilometros_por_hora"].notna()
    )
    return ClimaDeUmaEstacao(
        # O arquivo mais recente tem a posição atual da estação.
        estacao=ler_identificacao_da_estacao(arquivos_da_estacao[-1]),
        clima_diario=clima_diario[tem_alguma_medicao].reset_index(drop=True),
    )


def _ler_do_estado(
    pasta_da_aneel: Path,
    padrao_dos_arquivos: str,
    configuracao: Configuracao,
    conjuntos_do_estado: frozenset[int],
) -> pd.DataFrame:
    """Indicadores ou compensações das distribuidoras, só dos conjuntos do estado."""
    tabela = _ler_e_juntar_indicadores(
        pasta_da_aneel, padrao_dos_arquivos, configuracao.cnpjs_numericos, configuracao.primeiro_ano
    )
    return tabela[tabela["codigo_do_conjunto"].isin(conjuntos_do_estado)]


def _ler_data_de_geracao_do_csv(tabela_bruta: pd.DataFrame) -> str | None:
    """Data (``AAAA-MM-DD``) em que a ANEEL gerou o arquivo, ou ``None`` se ele não informa."""
    if COLUNA_DA_DATA_DE_GERACAO not in tabela_bruta.columns or tabela_bruta.empty:
        return None
    return str(tabela_bruta[COLUNA_DA_DATA_DE_GERACAO].max())[: len("AAAA-MM-DD")]


def _ler_e_juntar_indicadores(
    pasta: Path, padrao_dos_arquivos: str, cnpjs_numericos: tuple[int, ...], primeiro_ano: int
) -> pd.DataFrame:
    """Lê todos os arquivos de década que casam com o padrão e junta em uma tabela."""
    arquivos = _listar_arquivos(pasta, padrao_dos_arquivos)
    tabela = pd.concat(
        [ler_indicadores_das_distribuidoras(arquivo, cnpjs_numericos) for arquivo in arquivos],
        ignore_index=True,
    )
    return tabela[tabela["ano"] >= primeiro_ano]


def _listar_arquivos(pasta: Path, padrao_dos_arquivos: str) -> list[Path]:
    arquivos = sorted(pasta.glob(padrao_dos_arquivos))
    if not arquivos:
        raise FileNotFoundError(
            f"Nenhum arquivo {padrao_dos_arquivos!r} em {pasta}. "
            "Execute antes o download: python -m caiualuz baixar"
        )
    return arquivos


def _agrupar_codigos_ibge_por_conjunto(ligacao: pd.DataFrame) -> dict[int, frozenset[str]]:
    return {
        int(codigo): frozenset(grupo["codigo_ibge_do_municipio"].astype(str))
        for codigo, grupo in ligacao.groupby("codigo_do_conjunto")
    }


def _agrupar_municipios_por_conjunto(ligacao: pd.DataFrame) -> dict[int, list[str]]:
    """Para cada conjunto elétrico, os nomes dos municípios atendidos, em ordem alfabética."""
    nomes_por_conjunto = ligacao.groupby("codigo_do_conjunto")["nome_do_municipio"]
    return {int(codigo): sorted(set(nomes)) for codigo, nomes in nomes_por_conjunto}


def _listar_conjuntos_do_estado(ligacao: pd.DataFrame, sigla_do_estado: str) -> frozenset[int]:
    """Conjuntos elétricos com ao menos um município no estado analisado."""
    do_estado = ligacao[ligacao["sigla_da_unidade_federativa"] == sigla_do_estado]
    return frozenset(int(codigo) for codigo in do_estado["codigo_do_conjunto"])


def _identificar_distribuidora_de_cada_conjunto(
    indicadores: pd.DataFrame, sigla_por_cnpj_numerico: dict[int, str]
) -> dict[int, str]:
    """Sigla da distribuidora de cada conjunto, pelo registro mais recente dele."""
    distribuidoras_de_cada_conjunto = indicadores.groupby("codigo_do_conjunto")[
        "cnpj_da_distribuidora"
    ].nunique()
    for codigo in distribuidoras_de_cada_conjunto[distribuidoras_de_cada_conjunto > 1].index:
        # Os indicadores são guardados por conjunto: dois donos se misturariam.
        registro.warning("Conjunto %d aparece em mais de uma distribuidora.", int(codigo))
    mais_recentes = indicadores.sort_values(["ano", "mes"]).drop_duplicates(
        "codigo_do_conjunto", keep="last"
    )
    return {
        int(codigo): sigla_por_cnpj_numerico[int(cnpj)]
        for codigo, cnpj in zip(
            mais_recentes["codigo_do_conjunto"], mais_recentes["cnpj_da_distribuidora"], strict=True
        )
    }
