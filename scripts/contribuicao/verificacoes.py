"""Roda as verificações de um grupo do catálogo e monta o resumo para a PR.

Uso, na raiz do repositório::

    python3 -m scripts.contribuicao.verificacoes rodar site resultados/site.json
    python3 -m scripts.contribuicao.verificacoes resumir resultados/ > resumo.md

Só usa a biblioteca padrão. O arquivo de resultados traz apenas o id e a situação
de cada verificação: o texto do resumo sai sempre do catálogo, porque num pull
request de fora o arquivo é escrito por código que ninguém revisou ainda.
"""

import json
import subprocess
import sys
import tomllib
from pathlib import Path

from scripts.contribuicao.regras import escapar_para_anotacao

RAIZ = Path(__file__).resolve().parent.parent.parent
CATALOGO = RAIZ / ".github" / "verificacoes.toml"
MARCA_DO_COMENTARIO = "<!-- verificacao-da-contribuicao -->"
PASSOU, FALHOU, PULADA, AUSENTE = "passou", "falhou", "pulada", "ausente"
ROTULOS = {
    PASSOU: "✅ passou",
    FALHOU: "❌ falhou",
    PULADA: "⏭️ pulada",
    AUSENTE: "⚠️ não rodou",
}


def ler_catalogo(caminho: Path = CATALOGO) -> list[dict]:
    """Verificações na ordem em que rodam e aparecem no resumo."""
    return tomllib.loads(caminho.read_text(encoding="utf-8"))["verificacoes"]


def rodar_grupo(verificacoes: list[dict]) -> dict[str, str]:
    """Roda todas, mesmo depois de uma falha; só pula a que depende de outra que falhou."""
    resultados: dict[str, str] = {}
    for verificacao in verificacoes:
        dependencia = verificacao.get("depende_de")
        if dependencia and resultados.get(dependencia) != PASSOU:
            resultados[verificacao["id"]] = PULADA
            continue
        print(f"::group::{verificacao['nome']}", flush=True)
        # Os comandos vêm do catálogo versionado, e não de entrada externa.
        codigo = subprocess.run(  # noqa: S603
            ["bash", "-c", verificacao["comando"]],  # noqa: S607
            cwd=RAIZ / verificacao.get("pasta", "."),
            check=False,
        ).returncode
        print("::endgroup::", flush=True)
        resultados[verificacao["id"]] = PASSOU if codigo == 0 else FALHOU
        if codigo != 0:
            texto = f"{verificacao['nome']}: {verificacao['como_corrigir']}"
            print(
                f"::error title=Verificação que falhou::{escapar_para_anotacao(texto)}", flush=True
            )
    return resultados


def ler_resultados(pasta: Path, catalogo: list[dict]) -> dict[str, str]:
    """Junta os arquivos dos grupos e descarta tudo o que não é id e situação conhecidos."""
    recebidos: dict[str, str] = {}
    for arquivo in sorted(pasta.rglob("*.json")):
        conteudo = json.loads(arquivo.read_text(encoding="utf-8"))
        if isinstance(conteudo, dict):
            recebidos.update(conteudo)
    return {
        v["id"]: recebidos[v["id"]]
        if recebidos.get(v["id"]) in (PASSOU, FALHOU, PULADA)
        else AUSENTE
        for v in catalogo
    }


def montar_resumo(catalogo: list[dict], resultados: dict[str, str], endereco: str = "") -> str:
    """Texto do comentário: o resultado de cada verificação e como corrigir as que falharam."""
    pendentes = [v for v in catalogo if resultados[v["id"]] != PASSOU]
    titulo = (
        "Todas as verificações passaram."
        if not pendentes
        else f"{len(pendentes)} de {len(catalogo)} verificações precisam de atenção."
    )
    linhas = [MARCA_DO_COMENTARIO, "## Verificação da contribuição", "", titulo, ""]
    falhas = [v for v in catalogo if resultados[v["id"]] == FALHOU]
    if falhas:
        linhas += ["### Como corrigir", ""]
        linhas += [f"- **{v['nome']}:** {v['como_corrigir']}" for v in falhas]
        linhas.append("")
    linhas += ["| Verificação | Resultado |", "|---|---|"]
    linhas += [f"| {v['nome']} | {ROTULOS[resultados[v['id']]]} |" for v in catalogo]
    if endereco:
        linhas += ["", f"[Ver a execução completa]({endereco})"]
    return "\n".join(linhas) + "\n"


def main(argumentos: list[str]) -> int:
    """Interpreta ``rodar <grupo> <arquivo>`` ou ``resumir <pasta> [endereço]``."""
    catalogo = ler_catalogo()
    match argumentos:
        case ["rodar", grupo, destino]:
            escolhidas = [v for v in catalogo if v["grupo"] == grupo]
            if not escolhidas:
                print(f"Grupo desconhecido: {grupo}")
                return 2
            resultados = rodar_grupo(escolhidas)
            Path(destino).parent.mkdir(parents=True, exist_ok=True)
            Path(destino).write_text(json.dumps(resultados, indent=2), encoding="utf-8")
            return 0 if set(resultados.values()) == {PASSOU} else 1
        case ["resumir", pasta, *resto]:
            resultados = ler_resultados(Path(pasta), catalogo)
            print(montar_resumo(catalogo, resultados, resto[0] if resto else ""), end="")
            return 0 if set(resultados.values()) == {PASSOU} else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
