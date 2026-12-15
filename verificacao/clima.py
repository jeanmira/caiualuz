"""Leitura das medições horárias do INMET direto dos arquivos ZIP anuais.

O pipeline extrai os CSV das estações para ``data/raw/inmet/estacoes``; aqui a
leitura parte dos ZIP baixados do INMET, que são o arquivo bruto original (a
pasta extraída só é lida quando não há ZIP). Os números são convertidos e
resumidos por dia em SQL (DuckDB).

Convenção da hora (metodologia): a linha das H UTC vale para a hora que termina
em H, de H-1 a H UTC; o dia é o do início dessa hora no horário de Brasília.

Anemômetro parado: num dia em que todas as rajadas medidas valem zero, a rajada
do dia é ausente e nenhuma hora conta como medida. A chuva do dia continua valendo.
"""

import re
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

from verificacao.geografia import Estacao
from verificacao.recorte import DESLOCAMENTO_DO_INICIO_DA_HORA_MEDIDA_EM_HORAS

LINHAS_DE_IDENTIFICACAO = 8
FORMATO_DO_NOME_DO_ARQUIVO = re.compile(
    r"INMET_[A-Z]{1,2}_(?P<uf>[A-Z]{2})_(?P<codigo>[A-Z]\d{3})_.*\.CSV", re.IGNORECASE
)
INICIO_DAS_COLUNAS = {
    "chuva": "PRECIPITA",
    "rajada": "VENTO, RAJADA",
    "temperatura": "TEMPERATURA DO AR",
}

# Valores negativos marcam medição ausente (o INMET já usou -9999); nenhuma
# chuva, rajada ou temperatura do Paraná chega a -50 °C, então a temperatura
# usa um corte próprio.
SQL_DAS_MEDICOES_HORARIAS = """
CREATE OR REPLACE TABLE medicoes_horarias AS
WITH convertidas AS (
    SELECT
        estacao,
        ano_do_arquivo,
        strptime(replace(data, '/', '-'), '%Y-%m-%d')
            + to_hours(CAST(substr(replace(hora, ':', ''), 1, 2) AS INTEGER)) AS instante_utc,
        TRY_CAST(replace(chuva, ',', '.') AS DOUBLE) AS chuva_bruta,
        TRY_CAST(replace(rajada, ',', '.') AS DOUBLE) AS rajada_bruta,
        TRY_CAST(replace(temperatura, ',', '.') AS DOUBLE) AS temperatura_bruta
    FROM linhas_do_inmet
    WHERE trim(coalesce(data, '')) <> '' AND trim(coalesce(hora, '')) <> ''
)
SELECT
    estacao, ano_do_arquivo, instante_utc,
    CASE WHEN chuva_bruta >= 0 THEN chuva_bruta END AS chuva_em_milimetros,
    CASE WHEN rajada_bruta >= 0 THEN rajada_bruta END AS rajada_em_metros_por_segundo,
    CASE WHEN temperatura_bruta > -50 THEN temperatura_bruta END AS temperatura
FROM convertidas
"""

# A soma da chuva é arredondada a 0,1 mm (a resolução do pluviômetro é 0,2 mm):
# sem isso, um dia com 50,0 mm poderia virar 49,999999 pela ordem da soma.
# O dia de anemômetro parado continua na tabela mesmo sem chuva medida: a estação
# gravou dados nele, e "dias com medição" de cada estação conta essas linhas.
SQL_DO_CLIMA_DIARIO = """
CREATE OR REPLACE TABLE clima_diario AS
WITH unicas AS (
    SELECT * FROM medicoes_horarias
    QUALIFY row_number() OVER (PARTITION BY estacao, instante_utc ORDER BY ano_do_arquivo) = 1
), por_dia AS (
    SELECT
        estacao,
        CAST(instante_utc + to_hours($deslocamento) AS DATE) AS data,
        round(sum(chuva_em_milimetros), 1) AS chuva_em_milimetros,
        max(rajada_em_metros_por_segundo) AS rajada_maxima,
        count(*) FILTER (
            WHERE chuva_em_milimetros IS NOT NULL AND rajada_em_metros_por_segundo IS NOT NULL
        ) AS horas_medidas
    FROM unicas
    GROUP BY ALL
)
SELECT
    estacao, data, chuva_em_milimetros,
    nullif(rajada_maxima, 0) * 3.6 AS rajada_em_quilometros_por_hora,
    CASE WHEN rajada_maxima = 0 THEN 0 ELSE horas_medidas END AS horas_medidas
FROM por_dia
WHERE chuva_em_milimetros IS NOT NULL OR rajada_maxima IS NOT NULL
"""


@dataclass(frozen=True)
class ArquivoDeEstacao:
    """Texto do CSV de uma estação em um ano, já lido do ZIP ou da pasta extraída."""

    ano: int
    texto: str


def listar_arquivos_anuais(pasta_do_inmet: Path) -> list[Path]:
    """ZIP anuais do INMET, em ordem de ano."""
    return sorted(pasta_do_inmet.glob("[0-9][0-9][0-9][0-9].zip"))


def _percorrer_zips(pasta_do_inmet: Path) -> Iterator[ArquivoDeEstacao]:
    for arquivo_anual in listar_arquivos_anuais(pasta_do_inmet):
        with zipfile.ZipFile(arquivo_anual) as pacote:
            for nome in pacote.namelist():
                if FORMATO_DO_NOME_DO_ARQUIVO.fullmatch(Path(nome).name):
                    texto = pacote.read(nome).decode("latin-1")
                    yield ArquivoDeEstacao(int(arquivo_anual.stem), texto)


def _percorrer_pasta_extraida(pasta_do_inmet: Path) -> Iterator[ArquivoDeEstacao]:
    for caminho in sorted((pasta_do_inmet / "estacoes").glob("*_*.csv")):
        yield ArquivoDeEstacao(int(caminho.stem.split("_")[1]), caminho.read_text("latin-1"))


def percorrer_arquivos_das_estacoes(pasta_do_inmet: Path) -> Iterator[ArquivoDeEstacao]:
    """Arquivos de estação dos ZIP anuais; sem ZIP, os CSV já extraídos em ``estacoes``.

    Os ZIP são o arquivo original do INMET e têm preferência. A pasta extraída
    só é usada quando não há ZIP (é o caso da pasta de amostra dos testes).
    """
    if listar_arquivos_anuais(pasta_do_inmet):
        yield from _percorrer_zips(pasta_do_inmet)
    else:
        yield from _percorrer_pasta_extraida(pasta_do_inmet)


def ler_cabecalho(linhas: list[str]) -> dict[str, str]:
    """Campos ``RÓTULO:;valor`` das linhas de identificação da estação."""
    campos = {}
    for linha in linhas[:LINHAS_DE_IDENTIFICACAO]:
        rotulo, separador, valor = linha.strip().partition(":;")
        if separador:
            campos[rotulo.strip().upper()] = valor.strip().rstrip(";")
    return campos


def montar_estacao(campos: dict[str, str]) -> Estacao:
    """Estação a partir do cabeçalho do arquivo."""
    return Estacao(
        codigo=campos["CODIGO (WMO)"],
        nome=campos["ESTACAO"],
        sigla_da_unidade_federativa=campos["UF"],
        latitude=float(campos["LATITUDE"].replace(",", ".")),
        longitude=float(campos["LONGITUDE"].replace(",", ".")),
    )


def _ler_linhas_de_uma_estacao(texto: str, codigo: str, ano: int) -> pd.DataFrame:
    linhas = texto.splitlines()
    nomes = [nome.strip().upper() for nome in linhas[LINHAS_DE_IDENTIFICACAO].split(";")]
    campos = [linha.split(";") for linha in linhas[LINHAS_DE_IDENTIFICACAO + 1 :] if linha]
    colunas = {"data": [campo[0] for campo in campos], "hora": [campo[1] for campo in campos]}
    for chave, inicio in INICIO_DAS_COLUNAS.items():
        posicao = next((i for i, nome in enumerate(nomes) if nome.startswith(inicio)), None)
        # A temperatura só serve à conferência do fuso; um arquivo sem ela vale igual.
        colunas[chave] = [campo[posicao] if posicao is not None else "" for campo in campos]
    return pd.DataFrame(colunas).assign(estacao=codigo, ano_do_arquivo=ano)


def ler_estacoes(
    pasta_do_inmet: Path, unidades_federativas: tuple[str, ...]
) -> tuple[dict[str, Estacao], pd.DataFrame]:
    """Estações dos estados pedidos (posição do arquivo mais recente) e linhas horárias em texto.

    O estado vem do cabeçalho de cada arquivo (``UF:``), e não do nome.
    """
    estacoes: dict[str, Estacao] = {}
    tabelas = []
    for arquivo in percorrer_arquivos_das_estacoes(pasta_do_inmet):
        estacao = montar_estacao(ler_cabecalho(arquivo.texto.splitlines()))
        if estacao.sigla_da_unidade_federativa not in unidades_federativas:
            continue
        estacoes[estacao.codigo] = estacao
        tabelas.append(_ler_linhas_de_uma_estacao(arquivo.texto, estacao.codigo, arquivo.ano))
    return estacoes, pd.concat(tabelas, ignore_index=True)


def montar_clima_diario(
    conexao: duckdb.DuckDBPyConnection,
    linhas_do_inmet: pd.DataFrame,
    deslocamento: int = DESLOCAMENTO_DO_INICIO_DA_HORA_MEDIDA_EM_HORAS,
) -> None:
    """Cria ``medicoes_horarias`` e ``clima_diario`` (por estação e dia no horário local).

    ``deslocamento`` leva o rótulo UTC da linha ao instante local que decide o
    dia: pela metodologia, o início da hora medida no horário de Brasília.
    """
    conexao.register("linhas_do_inmet", linhas_do_inmet)
    conexao.execute(SQL_DAS_MEDICOES_HORARIAS)
    conexao.execute(SQL_DO_CLIMA_DIARIO, {"deslocamento": deslocamento})
    conexao.unregister("linhas_do_inmet")
