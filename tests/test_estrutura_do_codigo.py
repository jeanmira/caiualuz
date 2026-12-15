"""Limites de tamanho das funções do pipeline.

A complexidade (número de caminhos) fica com o ruff (regra C901, máximo 8). O
ruff não mede o comprimento, então este teste garante que nenhuma função passa
de 40 linhas de corpo, sem contar a docstring: acima disso, ela faz coisas
demais para ser lida de uma vez.
"""

import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
MAXIMO_DE_LINHAS_POR_FUNCAO = 40

pytestmark = pytest.mark.unit


def contar_linhas_do_corpo(funcao: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    corpo = funcao.body
    if ast.get_docstring(funcao) is not None:
        corpo = corpo[1:]
    if not corpo:
        return 0
    return corpo[-1].end_lineno - corpo[0].lineno + 1


def listar_funcoes_longas(pastas: list[Path]) -> list[str]:
    longas = []
    for arquivo in sorted(arquivo for pasta in pastas for arquivo in pasta.rglob("*.py")):
        for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
            if isinstance(no, ast.FunctionDef | ast.AsyncFunctionDef):
                linhas = contar_linhas_do_corpo(no)
                if linhas > MAXIMO_DE_LINHAS_POR_FUNCAO:
                    longas.append(
                        f"{arquivo.relative_to(RAIZ)}:{no.lineno} {no.name} ({linhas} linhas)"
                    )
    return longas


def test_nenhuma_funcao_do_pipeline_passa_de_40_linhas() -> None:
    assert listar_funcoes_longas([RAIZ / "src", RAIZ / "scripts", RAIZ / "verificacao"]) == []


def test_a_contagem_ignora_a_docstring_e_conta_ate_a_ultima_linha() -> None:
    funcao = ast.parse(
        'def f():\n    """Doc."""\n    a = 1\n\n    return (\n        a\n    )\n'
    ).body[0]

    assert contar_linhas_do_corpo(funcao) == 5
