"""Linhagem dos arquivos brutos: origem, data do download, tamanho e SHA-256.

Os endereços vêm das constantes de ``src/caiualuz/download`` (lidas no código,
não importadas). Para a ANEEL o pipeline guarda só o conjunto de dados e o nome
do recurso: o endereço final do arquivo é descoberto no catálogo (CKAN) na hora
do download e não fica registrado em lugar nenhum.
"""

import csv
import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from verificacao.caminhos import PASTA_BRUTA, RAIZ, localizar_pasta_do_ibge

TAMANHO_DO_BLOCO_DE_LEITURA = 8 * 1024 * 1024
CATALOGO_DA_ANEEL = "https://dadosabertos.aneel.gov.br/api/3/action/package_show?id="
PAGINA_DO_CONJUNTO_DA_ANEEL = "https://dadosabertos.aneel.gov.br/dataset/"
CONJUNTO_DE_CADA_ARQUIVO_DA_ANEEL = (
    (
        re.compile(r"interrupcoes-energia-eletrica-\d{4}\.parquet"),
        "interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao",
    ),
    (
        re.compile(r"indicadores-continuidade-coletivos.*"),
        "indicadores-coletivos-de-continuidade-dec-e-fec",
    ),
    (re.compile(r"indqual-municipio\.csv"), "indqual-municipio"),
    (re.compile(r"auto-infracao\.csv"), "auto-de-infracao"),
)
ENDERECO_DO_INMET = "https://portal.inmet.gov.br/uploads/dadoshistoricos/{ano}.zip"
ENDERECO_DA_BDGD = "https://www.arcgis.com/sharing/rest/content/items/{identificador}/data"
ENDERECOS_DO_IBGE = {
    "populacao_censo_2022.json": (
        "https://servicodados.ibge.gov.br/api/v3/agregados/4709/periodos/2022/variaveis/93"
        "?localidades=N6[N3[41]]"
    ),
    "malha_dos_municipios.geojson": (
        "https://servicodados.ibge.gov.br/api/v4/malhas/estados/41"
        "?formato=application/vnd.geo+json&qualidade=minima&intrarregiao=municipio"
    ),
    "malha_dos_municipios.topojson": (
        "https://servicodados.ibge.gov.br/api/v4/malhas/estados/41"
        "?formato=application/json&qualidade=minima&intrarregiao=municipio"
    ),
}


def calcular_sha256(caminho: Path) -> str:
    """Resumo SHA-256 do arquivo, lido em blocos."""
    resumo = hashlib.sha256()
    with caminho.open("rb") as arquivo:
        while bloco := arquivo.read(TAMANHO_DO_BLOCO_DE_LEITURA):
            resumo.update(bloco)
    return resumo.hexdigest()


def descrever_origem(caminho: Path) -> str:
    """Endereço de origem de um arquivo bruto, pela pasta e pelo nome."""
    nome = caminho.name
    pasta = caminho.parent.name
    if pasta == "inmet":
        return ENDERECO_DO_INMET.format(ano=caminho.stem)
    if pasta == "estacoes":
        return f"extraído de {ENDERECO_DO_INMET.format(ano=caminho.stem.split('_')[1])}"
    if pasta == "bdgd":
        return ENDERECO_DA_BDGD.format(identificador=nome.split(".")[0])
    if pasta == "ibge":
        return ENDERECOS_DO_IBGE.get(nome, "desconhecida")
    for formato, conjunto in CONJUNTO_DE_CADA_ARQUIVO_DA_ANEEL:
        if formato.fullmatch(nome):
            return f"{CATALOGO_DA_ANEEL}{conjunto} (recurso `{nome}`)"
    return "desconhecida"


def ler_data_de_geracao(caminho: Path) -> str | None:
    """Maior ``DatGeracaoConjuntoDados`` de um arquivo da ANEEL (Parquet ou CSV)."""
    if caminho.parent.name != "aneel":
        return None
    if caminho.suffix == ".parquet":
        consulta = (
            "SELECT max(CAST(DatGeracaoConjuntoDados AS VARCHAR)) FROM read_parquet($caminho)"
        )
        with duckdb.connect() as conexao:
            valor = conexao.execute(consulta, {"caminho": str(caminho)}).fetchone()[0]
        return str(valor)[:10] if valor else None
    # Os CSV da ANEEL vêm ora em UTF-8, ora em Latin-1; a data só tem dígitos e
    # hífens, então ler como Latin-1 (que nunca falha) basta.
    with caminho.open(encoding="latin-1", newline="") as arquivo:
        linhas = csv.reader(arquivo, delimiter=";")
        posicao = next(linhas).index("DatGeracaoConjuntoDados")
        datas = [linha[posicao][:10] for linha in linhas if len(linha) > posicao]
    return max(datas) if datas else None


def descrever_arquivo(caminho: Path) -> dict[str, Any]:
    """Origem, data de modificação, tamanho, SHA-256 e data de geração declarada no arquivo."""
    estado = caminho.stat()
    modificado_em = datetime.fromtimestamp(estado.st_mtime, tz=UTC)
    return {
        "arquivo": str(caminho.relative_to(RAIZ)),
        "origem": descrever_origem(caminho),
        "modificado_em_utc": modificado_em.isoformat(timespec="seconds"),
        "tamanho_em_bytes": estado.st_size,
        "sha256": calcular_sha256(caminho),
        "data_de_geracao_no_arquivo": ler_data_de_geracao(caminho),
    }


def descrever_fontes(pasta_bruta: Path = PASTA_BRUTA) -> list[dict[str, Any]]:
    """Todos os arquivos de ``data/raw`` e a cópia do IBGE, em ordem de caminho."""
    arquivos = sorted(
        caminho
        for pasta in (pasta_bruta, localizar_pasta_do_ibge(pasta_bruta))
        for caminho in pasta.rglob("*")
        if caminho.is_file() and caminho.suffix != ".md"
    )
    return [descrever_arquivo(caminho) for caminho in arquivos]
