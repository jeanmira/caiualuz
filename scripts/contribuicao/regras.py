"""Regras que uma contribuição precisa cumprir, lidas da diferença com o destino.

Uso, na raiz do repositório::

    BASE=origin/develop python3 -m scripts.contribuicao.regras linguagem

Só usa a biblioteca padrão: roda antes de instalar qualquer coisa. Cada problema
vira uma anotação do GitHub Actions, com arquivo, linha e motivo.
"""

import os
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
REGRAS_DE_LINGUAGEM = RAIZ / ".github" / "linguagem.toml"
TAMANHO_MAXIMO_EM_BYTES = 5 * 1000 * 1000
PASTA_DE_REFERENCIA = "data/referencia/"
PASTA_PROCESSADA = "data/processed/"
PASTA_DO_RECALCULO = "docs/verificacao/"
REGISTRO_DA_FONTE = "FONTE.md"


@dataclass(frozen=True)
class Problema:
    """Um motivo para a contribuição não entrar ainda."""

    arquivo: str
    mensagem: str
    linha: int | None = None


def conferir_destino(destino: str, origem: str, mesmo_repositorio: bool) -> list[Problema]:
    """O main só recebe PRs do develop deste repositório."""
    if destino != "main" or (origem == "develop" and mesmo_repositorio):
        return []
    return [Problema("", f"PR de {origem} para main: abra para develop.")]


def conferir_tamanhos(tamanho_por_arquivo: dict[str, int]) -> list[Problema]:
    """Nenhum arquivo novo ou alterado passa do limite."""
    return [
        Problema(arquivo, f"{tamanho / 1_000_000:.1f} MB: o limite é de 5 MB por arquivo.")
        for arquivo, tamanho in sorted(tamanho_por_arquivo.items())
        if tamanho > TAMANHO_MAXIMO_EM_BYTES
    ]


def conferir_fontes(alterados: list[str]) -> list[Problema]:
    """Dado alterado precisa vir com o registro da fonte ou do recálculo alterado."""
    problemas = []
    for pasta in sorted({str(Path(a).parent) for a in alterados if _e_dado_de_referencia(a)}):
        if f"{pasta}/{REGISTRO_DA_FONTE}" not in alterados:
            problemas.append(
                Problema(pasta, f"dados alterados sem atualizar {pasta}/{REGISTRO_DA_FONTE}.")
            )
    processados = any(arquivo.startswith(PASTA_PROCESSADA) for arquivo in alterados)
    if processados and not any(arquivo.startswith(PASTA_DO_RECALCULO) for arquivo in alterados):
        problemas.append(
            Problema(PASTA_PROCESSADA, f"dados alterados sem o recálculo em {PASTA_DO_RECALCULO}.")
        )
    return problemas


def _e_dado_de_referencia(arquivo: str) -> bool:
    return arquivo.startswith(PASTA_DE_REFERENCIA) and not arquivo.endswith(REGISTRO_DA_FONTE)


def conferir_linguagem(textos: dict[str, str], regras: dict) -> list[Problema]:
    """Procura, linha a linha, os termos que os textos do projeto não usam."""
    grupos = [
        (grupo, re.compile(rf"(?<!\w)(?:{'|'.join(grupo['padroes'])})(?!\w)", re.IGNORECASE))
        for grupo in regras["grupos"]
    ]
    excecoes = [(e["arquivo"], e["trecho"]) for e in regras.get("excecoes", [])]
    problemas = []
    for arquivo, texto in textos.items():
        for numero, linha in enumerate(texto.splitlines(), start=1):
            if any(arquivo == a and trecho in linha for a, trecho in excecoes):
                continue
            problemas.extend(
                Problema(arquivo, f'"{achado[0]}": {grupo["nome"]}. {grupo["motivo"]}', numero)
                for grupo, padrao in grupos
                for achado in padrao.finditer(linha)
            )
    return problemas


def _git(*argumentos: str) -> str:
    return subprocess.run(  # noqa: S603
        ["git", *argumentos],  # noqa: S607
        cwd=RAIZ,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _listar_alterados(*filtros: str) -> list[str]:
    base = os.environ.get("BASE", "origin/develop")
    return [
        a for a in _git("diff", "--name-only", "-z", *filtros, f"{base}...HEAD").split("\0") if a
    ]


def _medir_alterados() -> dict[str, int]:
    # O tamanho é o do commit, e não o do disco: é ele que entra no histórico.
    return {
        arquivo: int(_git("cat-file", "-s", f"HEAD:{arquivo}"))
        for arquivo in _listar_alterados("--diff-filter=d")
    }


def _ler_textos(regras: dict) -> dict[str, str]:
    arquivos = sorted({a for padrao in regras["arquivos"] for a in RAIZ.glob(padrao)})
    return {str(a.relative_to(RAIZ)): a.read_text(encoding="utf-8") for a in arquivos}


def _destino_da_pr() -> list[Problema]:
    return conferir_destino(
        os.environ.get("DESTINO", "develop"),
        os.environ.get("ORIGEM", ""),
        os.environ.get("MESMO_REPOSITORIO", "true") == "true",
    )


def _linguagem_dos_textos() -> list[Problema]:
    regras = tomllib.loads(REGRAS_DE_LINGUAGEM.read_text(encoding="utf-8"))
    return conferir_linguagem(_ler_textos(regras), regras)


REGRAS: dict[str, Callable[[], list[Problema]]] = {
    "destino": _destino_da_pr,
    "tamanho": lambda: conferir_tamanhos(_medir_alterados()),
    "fonte": lambda: conferir_fontes(_listar_alterados()),
    "linguagem": _linguagem_dos_textos,
}


def escapar_para_anotacao(texto: str) -> str:
    """Um nome de arquivo com quebra de linha não pode criar outro comando."""
    for caractere, codigo in (("%", "%25"), ("\r", "%0D"), ("\n", "%0A")):
        texto = texto.replace(caractere, codigo)
    return texto


def anotar(problema: Problema) -> str:
    """Linha que o GitHub Actions mostra junto do arquivo."""
    arquivo = escapar_para_anotacao(problema.arquivo).replace(":", "%3A").replace(",", "%2C")
    posicao = f",line={problema.linha}" if problema.linha else ""
    local = f" file={arquivo}{posicao}" if problema.arquivo else ""
    return f"::error{local}::{escapar_para_anotacao(problema.mensagem)}"


def main(argumentos: list[str]) -> int:
    """Roda uma regra e devolve 1 se ela achar algum problema."""
    if len(argumentos) != 1 or argumentos[0] not in REGRAS:
        print(f"Uso: python3 -m scripts.contribuicao.regras <{'|'.join(REGRAS)}>")
        return 2
    problemas = REGRAS[argumentos[0]]()
    for problema in problemas:
        print(anotar(problema))
    print(f"{argumentos[0]}: {len(problemas)} problema(s).")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
