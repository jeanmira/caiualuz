"""Cópia local dos arquivos do IBGE, versionada no repositório.

A malha e a população do Censo quase não mudam, e o servidor do IBGE recusa o
acesso de alguns provedores, como o da atualização semanal. Por isso o pipeline
lê a cópia de ``data/referencia/ibge`` e nunca pede nada ao IBGE: quem quiser
renovar a cópia roda ``python -m caiualuz atualizar-ibge``.

``FONTE.md``, na mesma pasta, registra a origem, a data e o SHA-256 de cada
arquivo; um teste confere os dois.
"""

import hashlib
from datetime import date
from pathlib import Path

import requests

from caiualuz.configuracao import Configuracao
from caiualuz.download import ibge

NOME_DO_REGISTRO_DA_FONTE = "FONTE.md"

TEXTO_DO_REGISTRO = """\
# Arquivos do IBGE

Cópia local usada pelo pipeline no lugar do download. Só o estado analisado.
Gerado por `python -m caiualuz atualizar-ibge`, que baixa os arquivos de novo e
reescreve esta página.

- **Data do download:** {data}
- **Conteúdo:** o JSON devolvido pelo serviço de dados do IBGE, regravado sem
  mudança nos valores.

| Arquivo | Origem | SHA-256 |
|---|---|---|
{linhas}

`populacao_censo_2022.json` traz também a lista, os nomes e os códigos dos
municípios.

## Crédito

> Fonte: IBGE, Instituto Brasileiro de Geografia e Estatística. Malha Municipal
> Digital e Censo Demográfico 2022 (tabela 4709).

- **Malha:** o IBGE publica a Malha Municipal Digital e os produtos derivados dela
  "sob licença compatível com 'Creative Commons BY 4.0'"
  (<https://creativecommons.org/licenses/by/4.0/>), com atribuição dos créditos.
  Está na página 10 de
  [Malha Municipal Digital e Áreas Territoriais 2024](https://biblioteca.ibge.gov.br/visualizacao/livros/liv102169.pdf),
  consultada em 15/12/2026. O IBGE informa no mesmo documento que não responde por
  efeitos do uso dos dados.
- **População:** dados públicos do Censo Demográfico 2022
  (<https://sidra.ibge.gov.br/tabela/4709>), usados com crédito à fonte.
"""


def localizar_pasta_do_ibge(pasta_bruta: Path) -> Path:
    """Pasta da cópia local, ao lado de ``raw`` na pasta de dados."""
    return pasta_bruta.parent / "referencia" / "ibge"


def atualizar_copia_do_ibge(
    sessao: requests.Session, configuracao: Configuracao, pasta: Path, hoje: date
) -> None:
    """Baixa de novo os arquivos do IBGE e reescreve o registro da fonte."""
    codigo_do_estado = configuracao.abrangencia.codigo_ibge_da_unidade_federativa
    arquivos = [
        *ibge.baixar_malha_dos_municipios(sessao, codigo_do_estado, pasta),
        ibge.baixar_populacao_dos_municipios(sessao, codigo_do_estado, pasta),
    ]
    escrever_registro_da_fonte(pasta, arquivos, codigo_do_estado, hoje)


def escrever_registro_da_fonte(
    pasta: Path, arquivos: list[Path], codigo_do_estado: str, data_do_download: date
) -> Path:
    """Grava ``FONTE.md`` com a origem, a data e o SHA-256 de cada arquivo."""
    origens = ibge.descrever_origem_de_cada_arquivo(codigo_do_estado)
    linhas = "\n".join(
        f"| `{arquivo.name}` | <{origens[arquivo.name]}> | `{calcular_sha256(arquivo)}` |"
        for arquivo in sorted(arquivos)
    )
    destino = pasta / NOME_DO_REGISTRO_DA_FONTE
    destino.write_text(
        TEXTO_DO_REGISTRO.format(data=f"{data_do_download:%d/%m/%Y}", linhas=linhas),
        encoding="utf-8",
    )
    return destino


def calcular_sha256(arquivo: Path) -> str:
    """Resumo SHA-256 do arquivo."""
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()
