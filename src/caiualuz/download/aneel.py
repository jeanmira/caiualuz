"""Localização e download dos arquivos do portal de dados abertos da ANEEL.

O portal usa o CKAN: cada "conjunto de dados" tem uma lista de "recursos"
(arquivos). Os endereços dos arquivos contêm identificadores que podem mudar,
então o endereço é sempre descoberto pelo nome do recurso, na hora do download.
"""

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import requests

from caiualuz.download.cliente_http import baixar_arquivo, buscar_json

registro = logging.getLogger(__name__)

ENDERECO_DA_CONSULTA_DE_CONJUNTO = "https://dadosabertos.aneel.gov.br/api/3/action/package_show"

# O portal de dados abertos da ANEEL guarda a BDGD no ArcGIS; cada arquivo tem
# um identificador de 32 caracteres hexadecimais.
ENDERECO_DOS_ARQUIVOS_DA_BASE_GEOGRAFICA = "https://www.arcgis.com/sharing/rest/content/items"
FORMATO_DO_IDENTIFICADOR_DA_BASE_GEOGRAFICA = re.compile(r"[0-9a-f]{32}")
CONJUNTO_DE_INDICADORES = "indicadores-coletivos-de-continuidade-dec-e-fec"
CONJUNTO_DE_INTERRUPCOES = "interrupcoes-de-energia-eletrica-nas-redes-de-distribuicao"
CONJUNTO_DE_MUNICIPIOS = "indqual-municipio"
CONJUNTO_DE_AUTOS_DE_INFRACAO = "auto-de-infracao"

RECURSO_DE_LIMITES = "indicadores-continuidade-coletivos-limite"
RECURSO_DE_MUNICIPIOS = "indqual-municipio"
RECURSO_DE_AUTOS_DE_INFRACAO = "auto-infracao.csv"

ANOS_POR_ARQUIVO_DE_INDICADORES = 10


class RecursoNaoEncontrado(LookupError):
    """O conjunto de dados não tem um recurso com o nome procurado."""


@dataclass(frozen=True)
class RecursoRemoto:
    """Um arquivo publicado dentro de um conjunto de dados."""

    nome: str
    formato: str
    endereco: str


def listar_recursos(
    sessao: requests.Session, identificador_do_conjunto: str
) -> list[RecursoRemoto]:
    """Consulta o catálogo e devolve os arquivos de um conjunto de dados."""
    resposta = buscar_json(
        sessao, ENDERECO_DA_CONSULTA_DE_CONJUNTO, {"id": identificador_do_conjunto}
    )
    return [
        RecursoRemoto(nome=recurso["name"], formato=recurso["format"], endereco=recurso["url"])
        for recurso in resposta["result"]["resources"]
    ]


def escolher_recurso(recursos: list[RecursoRemoto], nome_procurado: str) -> RecursoRemoto:
    """Devolve o recurso com exatamente o nome procurado.

    Raises:
        RecursoNaoEncontrado: se nenhum recurso tiver esse nome. A mensagem
            lista os nomes existentes, o que ajuda a perceber uma renomeação.
    """
    for recurso in recursos:
        if recurso.nome == nome_procurado:
            return recurso
    nomes_existentes = ", ".join(recurso.nome for recurso in recursos)
    raise RecursoNaoEncontrado(
        f"Recurso {nome_procurado!r} não encontrado. Recursos publicados: {nomes_existentes}."
    )


def nome_do_recurso_de_interrupcoes(ano: int) -> str:
    """Nome do arquivo Parquet com as interrupções de um ano."""
    return f"interrupcoes-energia-eletrica-{ano}.parquet"


def nomes_dos_recursos_de_indicadores(anos: list[int], tipo: str) -> list[str]:
    """Nomes dos arquivos de indicadores que cobrem os anos pedidos.

    A ANEEL publica um arquivo por década (2020-2029, 2030-2039, ...).

    Args:
        anos: anos de interesse.
        tipo: ``""`` para os indicadores apurados ou ``"-compensacao"`` para
            as compensações.
    """
    primeiros_anos_das_decadas = sorted(
        {ano - ano % ANOS_POR_ARQUIVO_DE_INDICADORES for ano in anos}
    )
    return [
        f"indicadores-continuidade-coletivos{tipo}-{inicio}-"
        f"{inicio + ANOS_POR_ARQUIVO_DE_INDICADORES - 1}.parquet"
        for inicio in primeiros_anos_das_decadas
    ]


def baixar_fontes_da_aneel(
    sessao: requests.Session, pasta_de_destino: Path, anos: list[int]
) -> list[Path]:
    """Baixa todos os arquivos da ANEEL usados pelo projeto para os anos pedidos."""
    recursos_por_conjunto = {
        CONJUNTO_DE_INDICADORES: [
            *nomes_dos_recursos_de_indicadores(anos, tipo=""),
            *nomes_dos_recursos_de_indicadores(anos, tipo="-compensacao"),
            RECURSO_DE_LIMITES,
        ],
        CONJUNTO_DE_MUNICIPIOS: [RECURSO_DE_MUNICIPIOS],
        CONJUNTO_DE_AUTOS_DE_INFRACAO: [RECURSO_DE_AUTOS_DE_INFRACAO],
        CONJUNTO_DE_INTERRUPCOES: [nome_do_recurso_de_interrupcoes(ano) for ano in anos],
    }
    caminhos_baixados: list[Path] = []
    for identificador_do_conjunto, nomes_dos_recursos in recursos_por_conjunto.items():
        recursos_publicados = listar_recursos(sessao, identificador_do_conjunto)
        if identificador_do_conjunto == CONJUNTO_DE_INTERRUPCOES:
            nomes_dos_recursos = _descartar_ano_em_curso_ainda_nao_publicado(
                nomes_dos_recursos, recursos_publicados
            )
        for nome_do_recurso in nomes_dos_recursos:
            recurso = escolher_recurso(recursos_publicados, nome_do_recurso)
            destino = pasta_de_destino / _nome_do_arquivo_local(recurso)
            caminhos_baixados.append(baixar_arquivo(sessao, recurso.endereco, destino))
    return caminhos_baixados


def _descartar_ano_em_curso_ainda_nao_publicado(
    nomes_dos_recursos: list[str], recursos_publicados: list[RecursoRemoto]
) -> list[str]:
    """Retira da lista o arquivo do último ano, se a ANEEL ainda não o publicou.

    No início de cada ano o arquivo de interrupções do ano corrente ainda não
    existe. Isso é esperado e não deve interromper a atualização; já a falta de
    um ano anterior continua sendo erro.
    """
    nomes_publicados = {recurso.nome for recurso in recursos_publicados}
    if nomes_dos_recursos and nomes_dos_recursos[-1] not in nomes_publicados:
        registro.warning("Ainda não publicado, seguindo sem ele: %s", nomes_dos_recursos[-1])
        return nomes_dos_recursos[:-1]
    return nomes_dos_recursos


def _nome_do_arquivo_local(recurso: RecursoRemoto) -> str:
    """Usa o último trecho do endereço, que sempre traz a extensão do arquivo.

    ``Path(...).name`` descarta qualquer diretório, então um endereço inesperado
    não consegue gravar fora da pasta de destino.

    Raises:
        ValueError: se o endereço não terminar em um nome de arquivo.
    """
    nome_do_arquivo = Path(urlparse(recurso.endereco).path).name
    if nome_do_arquivo in ("", ".", ".."):
        raise ValueError(
            f"O endereço do recurso {recurso.nome!r} não termina em um nome de arquivo: "
            f"{recurso.endereco}"
        )
    return nome_do_arquivo


def endereco_da_base_geografica(identificador_do_arquivo: str) -> str:
    """Endereço do arquivo da BDGD de uma distribuidora no portal de dados abertos da ANEEL.

    Raises:
        ValueError: se o identificador não tiver o formato usado pelo portal.
    """
    if not FORMATO_DO_IDENTIFICADOR_DA_BASE_GEOGRAFICA.fullmatch(identificador_do_arquivo):
        raise ValueError(
            "O identificador da base geográfica deve ter 32 caracteres hexadecimais; "
            f"valor recebido: {identificador_do_arquivo!r}."
        )
    return f"{ENDERECO_DOS_ARQUIVOS_DA_BASE_GEOGRAFICA}/{identificador_do_arquivo}/data"


def baixar_base_geografica(
    sessao: requests.Session, identificador_do_arquivo: str, pasta_de_destino: Path
) -> Path:
    """Baixa o arquivo compactado da BDGD (mais de 1 GB) e devolve o caminho local."""
    return baixar_arquivo(
        sessao,
        endereco_da_base_geografica(identificador_do_arquivo),
        pasta_de_destino / f"{identificador_do_arquivo}.gdb.zip",
    )
