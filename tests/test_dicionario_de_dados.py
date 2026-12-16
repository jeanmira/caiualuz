"""A documentação do modelo de dados precisa ser a do código e a dos dados publicados."""

import inspect
import re

import pandera.pandas as pa
import pytest

from caiualuz import esquemas
from scripts import dicionario_de_dados as dicionario

pytestmark = pytest.mark.unit

DESCRICOES = dicionario.ler_descricoes()
TIPOS_DO_JSON = {
    "texto": {"str"},
    "data": {"str"},
    "inteiro": {"int"},
    "decimal": {"float", "int"},
    "sim ou não": {"bool"},
}


def test_documentos_gerados_estao_em_dia() -> None:
    """Se falhar, rode ``python -m scripts.dicionario_de_dados`` e envie o resultado."""
    for caminho, esperado in dicionario.gerar().items():
        assert caminho.read_text(encoding="utf-8") == esperado, caminho.name


def test_mudanca_num_esquema_muda_o_dicionario(monkeypatch: pytest.MonkeyPatch) -> None:
    antes = dicionario.montar_dicionario()
    mudado = esquemas.ESQUEMA_DOS_LIMITES.update_column("limite", nullable=False)
    monkeypatch.setattr(esquemas, "ESQUEMA_DOS_LIMITES", mudado)

    assert dicionario.montar_dicionario() != antes


def test_todo_esquema_do_pipeline_esta_no_dicionario() -> None:
    no_codigo = {n for n, v in vars(esquemas).items() if isinstance(v, pa.DataFrameSchema)}
    no_codigo |= {n for n, _ in inspect.getmembers(esquemas, inspect.isfunction) if "montar" in n}
    descritos = {t["esquema"] for t in DESCRICOES["tabelas"] if "esquema" in t}

    assert descritos == no_codigo


def test_toda_tabela_tem_granularidade_chave_e_origem() -> None:
    for tabela in DESCRICOES["tabelas"]:
        esquema = dicionario.obter_esquema(tabela["esquema"]) if "esquema" in tabela else None
        assert tabela["linha"] and tabela["fontes"], tabela["id"]
        assert "chave" in tabela or (esquema and esquema.unique), tabela["id"]


def test_json_publicados_seguem_os_campos_os_tipos_e_os_nulos_descritos() -> None:
    estrutura = dicionario.ler_estrutura_dos_json()

    proprias = {t["caminho"]: t.get("colunas", {}) for t in DESCRICOES["json"]}
    assert set(proprias) == set(estrutura)
    for caminho, campos in estrutura.items():
        for campo, tipos in campos.items():
            texto = (DESCRICOES["colunas"] | proprias[caminho])[campo]
            local = f"{caminho}/{campo}"
            assert "NoneType" not in tipos or texto.get("nulo"), local
            aceitos = TIPOS_DO_JSON.get(texto["tipo"], {"list"}) | {"NoneType"}
            assert tipos <= aceitos, local


def test_diagrama_liga_entidades_que_existem_e_so_usa_nomes_aceitos_pelo_mermaid() -> None:
    nomes = {entidade["nome"] for entidade in DESCRICOES["entidades"]}

    assert all({r["de"], r["para"]} <= nomes for r in DESCRICOES["relacoes"])
    for parte in (None, *(p["id"] for p in DESCRICOES["partes"])):
        for linha in dicionario.montar_diagrama(parte).splitlines()[2:-1]:
            assert re.fullmatch(
                r'    [A-Z_]+ [|o}]{2}--[|o{]{2} [A-Z_]+ : "[^"]+"'
                r"|    [A-Z_]+ \{|    \}"
                r"|        [a-zç_ã]+ [a-z_]+( PK| FK| PK,FK)?",
                linha,
            ), linha


def test_toda_relacao_aparece_em_alguma_parte_do_modelo() -> None:
    modelo = dicionario.montar_modelo()

    for relacao in DESCRICOES["relacoes"]:
        assert f"{relacao['de']} {relacao['cardinalidade']} {relacao['para']} :" in modelo


def test_toda_chave_estrangeira_do_diagrama_tem_uma_relacao() -> None:
    ligadas = {nome for r in DESCRICOES["relacoes"] for nome in (r["de"], r["para"])}
    com_chave = {
        e["nome"]
        for e in DESCRICOES["entidades"]
        if any("FK" in c for c in [*e["colunas"], *e.get("fora_da_tabela", [])])
    }

    assert com_chave <= ligadas
