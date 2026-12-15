"""Pastas e arquivos lidos e gravados pela verificação."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_BRUTA = RAIZ / "data" / "raw"
PASTA_DA_ANEEL = PASTA_BRUTA / "aneel"
PASTA_DO_INMET = PASTA_BRUTA / "inmet"
PASTA_DO_IBGE = PASTA_BRUTA / "ibge"
PASTA_PROCESSADA = RAIZ / "data" / "processed"
PASTA_DA_VERIFICACAO = RAIZ / "docs" / "verificacao"
PASTA_DE_RESULTADOS = PASTA_DA_VERIFICACAO / "resultados"
ARQUIVO_DE_CONFIGURACAO = RAIZ / "config" / "projeto.toml"

ARQUIVO_DO_RECALCULO = PASTA_DE_RESULTADOS / "recalculo_independente.json"
ARQUIVO_DAS_ANALISES_COMPLEMENTARES = PASTA_DE_RESULTADOS / "analises_complementares.json"
ARQUIVO_DA_LINHAGEM = PASTA_DE_RESULTADOS / "linhagem.json"
ARQUIVO_DAS_DIVERGENCIAS = PASTA_DE_RESULTADOS / "divergencias.json"

ARQUIVO_DO_RECALCULO_DO_CLIMA = PASTA_DE_RESULTADOS / "recalculo_independente_clima.json"

# Arquivos que só existem com os dados brutos baixados; sem eles a verificação
# local não roda (na integração contínua, por exemplo). O de 2025 só existe nos
# brutos reais, e não na pasta de amostra dos testes.
ARQUIVOS_BRUTOS_INDISPENSAVEIS = (
    "aneel/indicadores-continuidade-coletivos-2020-2029.parquet",
    "aneel/indicadores-continuidade-coletivos-limite.csv",
    "aneel/indqual-municipio.csv",
    "aneel/interrupcoes-energia-eletrica-2025.parquet",
    "ibge/malha_dos_municipios.geojson",
    "ibge/populacao_censo_2022.json",
)


def dados_brutos_disponiveis(pasta_bruta: Path = PASTA_BRUTA) -> bool:
    """Diz se os arquivos brutos reais necessários estão no disco."""
    return all((pasta_bruta / caminho).exists() for caminho in ARQUIVOS_BRUTOS_INDISPENSAVEIS)
