"""Leitura dos arquivos da ANEEL no formato em que são publicados.

Os arquivos trazem todas as distribuidoras do país. Os Parquet maiores passam
de 400 MB, então o filtro pela distribuidora é feito pelo DuckDB durante a
leitura, sem carregar o arquivo inteiro na memória.
"""

from pathlib import Path

import duckdb
import pandas as pd

# A ANEEL não usa a mesma codificação em todos os CSV: alguns estão em UTF-8 e
# outros em Latin-1. Tenta-se UTF-8 primeiro porque ele falha de forma explícita
# quando o arquivo está em Latin-1, enquanto o contrário produziria letras trocadas.
# "utf-8-sig" lê UTF-8 com ou sem a marca de ordem de bytes no início do arquivo.
CODIFICACOES_POSSIVEIS = ("utf-8-sig", "latin-1")


def ler_csv_da_aneel(caminho: Path) -> pd.DataFrame:
    """Lê um CSV da ANEEL mantendo todas as colunas como texto.

    Manter como texto preserva zeros à esquerda (CNPJ, código de município) e
    deixa a conversão de números para as funções de limpeza.
    """
    for codificacao in CODIFICACOES_POSSIVEIS:
        try:
            return pd.read_csv(
                caminho, sep=";", dtype="string", encoding=codificacao, keep_default_na=False
            )
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Não foi possível ler {caminho.name} em UTF-8 nem em Latin-1.")


def ler_parquet_da_distribuidora(
    caminho: Path,
    coluna_do_cnpj: str,
    cnpj_numerico: int,
    *,
    coluna_do_conjunto: str | None = None,
    codigos_dos_conjuntos: tuple[int, ...] = (),
) -> pd.DataFrame:
    """Lê de um Parquet da ANEEL somente as linhas de uma distribuidora.

    Args:
        caminho: arquivo Parquet.
        coluna_do_cnpj: nome da coluna com o CNPJ (muda de um arquivo para outro).
        cnpj_numerico: CNPJ como número, sem o zero inicial.
        coluna_do_conjunto: se informada junto com ``codigos_dos_conjuntos``,
            restringe também aos conjuntos elétricos pedidos.
        codigos_dos_conjuntos: códigos dos conjuntos elétricos de interesse.
    """
    # TRY_CAST aceita os dois formatos em que o CNPJ aparece: número
    # (4368898000106) ou texto com zero inicial ("04368898000106").
    condicoes = [f"TRY_CAST({_entre_aspas(coluna_do_cnpj)} AS BIGINT) = $cnpj"]
    parametros: dict[str, object] = {"caminho": str(caminho), "cnpj": cnpj_numerico}
    if coluna_do_conjunto is not None and codigos_dos_conjuntos:
        condicoes.append(
            f"list_contains($conjuntos, TRY_CAST({_entre_aspas(coluna_do_conjunto)} AS BIGINT))"
        )
        parametros["conjuntos"] = list(codigos_dos_conjuntos)

    # Os nomes de coluna vêm de constantes do próprio código e passam por
    # _entre_aspas; os valores vão como parâmetros. Nada digitado por terceiros
    # entra no texto da consulta.
    consulta = f"SELECT * FROM read_parquet($caminho) WHERE {' AND '.join(condicoes)}"  # noqa: S608  # nosec B608
    with duckdb.connect() as conexao:
        return conexao.execute(consulta, parametros).df()


def listar_colunas_do_parquet(caminho: Path) -> list[str]:
    """Devolve os nomes das colunas de um Parquet sem ler os dados."""
    with duckdb.connect() as conexao:
        descricao = conexao.execute(
            "DESCRIBE SELECT * FROM read_parquet($caminho)", {"caminho": str(caminho)}
        ).fetchall()
    return [linha[0] for linha in descricao]


def _entre_aspas(nome_da_coluna: str) -> str:
    """Escreve o nome de coluna como identificador SQL, escapando aspas internas."""
    return '"' + nome_da_coluna.replace('"', '""') + '"'


def ler_data_de_geracao_do_parquet(caminho: Path) -> str:
    """Devolve a data (``AAAA-MM-DD``) em que a ANEEL gerou o arquivo.

    Todos os arquivos trazem essa data na coluna ``DatGeracaoConjuntoDados``;
    é ela que o site mostra como "atualizado em".
    """
    consulta = "SELECT max(CAST(DatGeracaoConjuntoDados AS VARCHAR)) FROM read_parquet($caminho)"
    with duckdb.connect() as conexao:
        data_de_geracao = conexao.execute(consulta, {"caminho": str(caminho)}).fetchone()[0]
    return str(data_de_geracao)[: len("AAAA-MM-DD")]
