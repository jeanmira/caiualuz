"""Gera o dicionário de dados e os diagramas a partir do que o pipeline usa de verdade.

Uso, na raiz do repositório::

    python -m scripts.dicionario_de_dados

Colunas, tipos, faixas e nulos das tabelas validadas vêm dos esquemas Pandera; as
entidades que não são tabelas vêm dos campos das classes; e as colunas dos JSON,
dos arquivos publicados. ``docs/dados/descricoes.toml`` traz só os textos. Um
teste refaz tudo e falha se a documentação ficar diferente.
"""

import dataclasses
import importlib
import json
import tomllib
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import pandera.pandas as pa

from caiualuz import esquemas

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "docs" / "dados"
DESCRICOES = PASTA / "descricoes.toml"
PASTA_PROCESSADA = RAIZ / "data" / "processed"
INICIO_DO_DIAGRAMA = "<!-- diagrama gerado: início -->"
FIM_DO_DIAGRAMA = "<!-- diagrama gerado: fim -->"
CABECALHO_DAS_COLUNAS = [
    "| Coluna | Descrição | Tipo | Unidade | Faixa válida | Aceita nulo |",
    "|---|---|---|---|---|---|",
]
TIPO_DE_CADA_DTYPE = {
    "int64": "inteiro",
    "Int64": "inteiro",
    "float64": "decimal",
    "bool": "sim ou não",
}
TIPO_DE_CADA_ANOTACAO = {str: "texto", int: "inteiro", float: "decimal", bool: "sim ou não"}
# No Mermaid o tipo é uma palavra só.
TIPO_NO_DIAGRAMA = {"sim ou não": "booleano", "data e hora": "data_hora"}
VERIFICACOES_DE_TIPO = ("coluna de data e hora", "data e hora em UTC")


@dataclasses.dataclass(frozen=True)
class Coluna:
    """Uma linha da tabela de colunas do dicionário."""

    nome: str
    descricao: str
    tipo: str
    unidade: str
    faixa: str
    aceita_nulo: bool

    def em_markdown(self) -> str:
        """Linha da tabela, com traço no que não se aplica."""
        nulo = "sim" if self.aceita_nulo else "não"
        return (
            f"| `{self.nome}` | {self.descricao} | {self.tipo} | {self.unidade or '—'} "
            f"| {self.faixa or '—'} | {nulo} |"
        )


def ler_descricoes() -> dict[str, Any]:
    """Textos das tabelas, das colunas e das relações."""
    return tomllib.loads(DESCRICOES.read_text(encoding="utf-8"))


def obter_esquema(nome: str) -> pa.DataFrameSchema:
    """Esquema pelo nome em ``caiualuz.esquemas``; o do período é montado com datas quaisquer."""
    esquema = getattr(esquemas, nome)
    if isinstance(esquema, pa.DataFrameSchema):
        return esquema
    return esquema(date(2020, 1, 1), date(2020, 12, 31))


def _descrever_verificacao(verificacao: pa.Check) -> str:
    limites = verificacao.statistics or {}
    if verificacao.name == "in_range":
        if isinstance(limites["min_value"], pd.Timestamp):
            return "dentro do período analisado"
        return f"de {limites['min_value']} a {limites['max_value']}"
    if verificacao.name == "greater_than_or_equal_to":
        return f"{limites['min_value']} ou mais"
    if verificacao.name == "greater_than":
        return f"maior que {limites['min_value']}"
    return str(verificacao.error).removeprefix("precisa ser ")


def _colunas_do_esquema(esquema: pa.DataFrameSchema, textos: dict) -> list[Coluna]:
    colunas = []
    for nome, regra in esquema.columns.items():
        texto = textos[nome]
        descritas = [_descrever_verificacao(v) for v in regra.checks]
        # O nome do tipo de texto muda com a versão do pandas ("str", "string[pyarrow]").
        tipo = TIPO_DE_CADA_DTYPE.get(str(regra.dtype), "texto") if regra.dtype else texto["tipo"]
        colunas.append(
            Coluna(
                nome=nome,
                descricao=texto["descricao"],
                tipo=tipo,
                unidade=texto.get("unidade", ""),
                faixa="; ".join(d for d in descritas if d not in VERIFICACOES_DE_TIPO),
                aceita_nulo=regra.nullable,
            )
        )
    return colunas


def _coluna_dos_textos(nome: str, textos: dict, tipo: str | None = None) -> Coluna:
    texto = textos[nome]
    return Coluna(
        nome=nome,
        descricao=texto["descricao"],
        tipo=tipo or texto["tipo"],
        unidade=texto.get("unidade", ""),
        faixa=texto.get("faixa", ""),
        aceita_nulo=texto.get("nulo", False),
    )


def _colunas_da_classe(caminho: str, textos: dict) -> list[Coluna]:
    modulo, nome_da_classe = caminho.split(":")
    classe = getattr(importlib.import_module(modulo), nome_da_classe)
    return [
        _coluna_dos_textos(campo.name, textos, TIPO_DE_CADA_ANOTACAO.get(campo.type))
        for campo in dataclasses.fields(classe)
    ]


def listar_colunas(tabela: dict, textos: dict) -> list[Coluna]:
    """Colunas de uma tabela, do esquema, da classe ou da lista declarada."""
    if "esquema" in tabela:
        return _colunas_do_esquema(obter_esquema(tabela["esquema"]), textos)
    if "classe" in tabela:
        return _colunas_da_classe(tabela["classe"], textos)
    return [_coluna_dos_textos(nome, textos) for nome in tabela["colunas"]]


# ---------- JSON publicados ----------


def _percorrer(conteudo: dict, caminho: str) -> Iterator[tuple[str, dict]]:
    """Cada objeto do JSON com o caminho dele; listas de objetos contam item a item."""
    simples = {}
    for nome, valor in conteudo.items():
        filhos = valor if isinstance(valor, list) else [valor]
        if filhos and all(isinstance(filho, dict) for filho in filhos):
            for filho in filhos:
                yield from _percorrer(filho, f"{caminho}/{nome}")
        else:
            simples[nome] = valor
    if simples:
        yield caminho, simples


def ler_estrutura_dos_json() -> dict[str, dict[str, set[str]]]:
    """Campos de cada tabela dos JSON publicados, com os tipos encontrados."""
    estrutura: dict[str, dict[str, set[str]]] = {}
    for arquivo in sorted(PASTA_PROCESSADA.rglob("*.json")):
        nome = "municipios/*" if arquivo.parent.name == "municipios" else arquivo.stem
        conteudo = json.loads(arquivo.read_text(encoding="utf-8"))
        for caminho, campos in _percorrer(conteudo, nome):
            caminho = "metadados/fontes/*" if caminho.startswith("metadados/fontes/") else caminho
            tabela = estrutura.setdefault(caminho, {})
            for campo, valor in campos.items():
                tabela.setdefault(campo, set()).add(type(valor).__name__)
    # Uma lista vazia em alguns arquivos e cheia em outros é a tabela filha, e não um campo.
    sem_filhas = {
        caminho: {c: t for c, t in campos.items() if f"{caminho}/{c}" not in estrutura}
        for caminho, campos in estrutura.items()
    }
    return {caminho: campos for caminho, campos in sem_filhas.items() if campos}


# ---------- Texto ----------


def _escrever_tabela(tabela: dict, descricoes: dict) -> list[str]:
    esquema = obter_esquema(tabela["esquema"]) if "esquema" in tabela else None
    unica = ", ".join(f"`{coluna}`" for coluna in (esquema.unique or [])) if esquema else ""
    origem = " e ".join(descricoes["fontes"][fonte] for fonte in tabela["fontes"])
    if "arquivo" in tabela:
        origem = f"{tabela['arquivo']}. {origem}"
    linhas = [
        f"### {tabela['titulo']}",
        "",
        tabela["descricao"],
        "",
        f"- **Granularidade:** {tabela['linha']}",
        f"- **Chave única:** {tabela.get('chave') or unica}",
        f"- **Origem:** {origem}",
        f"- **Validação:** {'esquema Pandera' if esquema else 'sem esquema próprio'}",
    ]
    regras = [str(v.error) for v in esquema.checks] if esquema else []
    if regras:
        linhas.append(f"- **Regras entre colunas:** {'; '.join(regras)}")
    colunas = [c.em_markdown() for c in listar_colunas(tabela, descricoes["colunas"])]
    return [*linhas, "", *CABECALHO_DAS_COLUNAS, *colunas, ""]


def _escrever_json(tabela: dict, campos: list[str], textos: dict) -> list[str]:
    arquivo, *resto = tabela["caminho"].replace("municipios/*", "municipios/<município>").split("/")
    if arquivo == "municipios":
        arquivo, *resto = f"municipios/{resto[0]}", *resto[1:]
    local = f", em `{'` / `'.join(resto)}`" if resto else ""
    linhas = [f"### `{arquivo}.json`{local}", "", f"- **Granularidade:** {tabela['linha']}"]
    if "chave" in tabela:
        linhas.append(f"- **Chave única:** {tabela['chave']}")
    textos = textos | tabela.get("colunas", {})
    colunas = [_coluna_dos_textos(nome, textos).em_markdown() for nome in campos]
    return [*linhas, "", *CABECALHO_DAS_COLUNAS, *colunas, ""]


def montar_dicionario() -> str:
    """Texto completo de ``docs/dados/dicionario.md``."""
    descricoes = ler_descricoes()
    estrutura = ler_estrutura_dos_json()
    linhas = [
        "# Dicionário de dados",
        "",
        "Gerado por `python -m scripts.dicionario_de_dados`: não edite à mão. Nomes, tipos,",
        "faixas e nulos das tabelas validadas vêm dos esquemas Pandera de",
        "[`src/caiualuz/esquemas.py`](../../src/caiualuz/esquemas.py). Os textos ficam em",
        "[`descricoes.toml`](descricoes.toml). Um teste falha se esta página ficar diferente dos",
        "esquemas ou dos arquivos publicados.",
        "",
        "Veja também o [modelo](modelo.md) e o [fluxo](fluxo.md).",
        "",
    ]
    for etapa in dict.fromkeys(tabela["etapa"] for tabela in descricoes["tabelas"]):
        linhas += [f"## {etapa}", ""]
        for tabela in descricoes["tabelas"]:
            if tabela["etapa"] == etapa:
                linhas += _escrever_tabela(tabela, descricoes)
    linhas += [
        "## JSON do site",
        "",
        "Arquivos de `data/processed`, calculados a partir das tabelas acima. Cada lista de",
        "objetos dentro de um arquivo aparece como uma tabela. As malhas (`.geojson` e",
        "`.topojson`) seguem o formato delas e não entram aqui.",
        "",
    ]
    for tabela in descricoes["json"]:
        linhas += _escrever_json(
            tabela, sorted(estrutura[tabela["caminho"]]), descricoes["colunas"]
        )
    return "\n".join(linhas).rstrip() + "\n"


def montar_diagrama(parte: str | None = None) -> str:
    """Diagrama entidade-relacionamento em Mermaid, com as colunas reais de cada tabela.

    Sem ``parte``, sai o resumo: só as entidades principais e as chaves delas.
    """
    descricoes = ler_descricoes()
    so_principais = parte is None
    entidades = [
        e
        for e in descricoes["entidades"]
        if (e.get("principal") if so_principais else parte in e["partes"])
    ]
    nomes = {entidade["nome"] for entidade in entidades}
    linhas = ["```mermaid", "erDiagram"]
    for relacao in descricoes["relacoes"]:
        if {relacao["de"], relacao["para"]} <= nomes:
            linhas.append(
                f"    {relacao['de']} {relacao['cardinalidade']} {relacao['para']} "
                f': "{relacao["texto"]}"'
            )
    for entidade in entidades:
        linhas += _escrever_entidade(entidade, descricoes, so_principais)
    return "\n".join([*linhas, "```"])


def _escrever_entidade(entidade: dict, descricoes: dict, so_chaves: bool) -> list[str]:
    tabela = next((t for t in descricoes["tabelas"] if t["id"] == entidade["tabela"]), None)
    if tabela:
        tipos = {c.nome: c.tipo for c in listar_colunas(tabela, descricoes["colunas"])}
    else:
        campos = ler_estrutura_dos_json()[entidade["tabela"]]
        tipos = {campo: descricoes["colunas"][campo]["tipo"] for campo in campos}
    linhas = [f"    {entidade['nome']} {{"]
    for item in entidade.get("fora_da_tabela", []):
        linhas.append(f"        texto {item}")
    for item in entidade["colunas"]:
        nome, *chaves = item.split(" ")
        if so_chaves and not chaves:
            continue
        tipo = TIPO_NO_DIAGRAMA.get(tipos[nome], tipos[nome])
        linhas.append(f"        {tipo} {item}")
    return [*linhas, "    }"]


def montar_modelo() -> str:
    """Os diagramas de ``modelo.md``, um por parte: juntos eles não caberiam na página."""
    return "\n\n".join(
        f"### {parte['titulo']}\n\n{montar_diagrama(parte['id'])}"
        for parte in ler_descricoes()["partes"]
    )


def atualizar_diagrama(texto: str, diagrama: str) -> str:
    """Troca o trecho entre as marcas pelo diagrama gerado."""
    antes, _, resto = texto.partition(INICIO_DO_DIAGRAMA)
    _, marca, depois = resto.partition(FIM_DO_DIAGRAMA)
    if not marca:
        raise ValueError("O documento não tem as marcas do diagrama gerado.")
    return f"{antes}{INICIO_DO_DIAGRAMA}\n\n{diagrama}\n\n{FIM_DO_DIAGRAMA}{depois}"


def gerar() -> dict[Path, str]:
    """Conteúdo esperado de cada documento."""
    documentos = {PASTA / "dicionario.md": montar_dicionario()}
    diagramas = {PASTA / "modelo.md": montar_modelo(), RAIZ / "README.md": montar_diagrama()}
    for caminho, diagrama in diagramas.items():
        documentos[caminho] = atualizar_diagrama(caminho.read_text(encoding="utf-8"), diagrama)
    return documentos


def main() -> None:
    """Grava os documentos."""
    for caminho, texto in gerar().items():
        caminho.write_text(texto, encoding="utf-8")
        print(f"Gravado: {caminho.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
