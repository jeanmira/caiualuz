"""Publica o resumo das verificações num comentário único da PR.

Uso (o token vem de GITHUB_TOKEN e o repositório, de GITHUB_REPOSITORY)::

    python3 -m scripts.contribuicao.comentar publicar 12 resumo.md
    python3 -m scripts.contribuicao.comentar achar-pr   # usa DONO, RAMO e COMMIT

Cada execução atualiza o mesmo comentário, em vez de encher a conversa.
"""

import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from scripts.contribuicao.verificacoes import MARCA_DO_COMENTARIO

ENDERECO_DA_API = "https://api.github.com"
AUTOR_DOS_COMENTARIOS = "github-actions[bot]"
COMENTARIOS_POR_PAGINA = 100
TEMPO_LIMITE_EM_SEGUNDOS = 30


def chamar_api(metodo: str, caminho: str, corpo: dict | None = None) -> Any:
    """Faz um pedido à API do GitHub e devolve a resposta convertida."""
    pedido = urllib.request.Request(  # noqa: S310
        f"{ENDERECO_DA_API}/repos/{os.environ['GITHUB_REPOSITORY']}/{caminho}",
        data=json.dumps(corpo).encode() if corpo else None,
        method=metodo,
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(pedido, timeout=TEMPO_LIMITE_EM_SEGUNDOS) as resposta:  # noqa: S310
        return json.load(resposta)


def achar_comentario_anterior(numero: int) -> int | None:
    """Comentário que este robô já publicou na PR, se houver."""
    pagina = 1
    while True:
        comentarios = chamar_api(
            "GET", f"issues/{numero}/comments?per_page={COMENTARIOS_POR_PAGINA}&page={pagina}"
        )
        for comentario in comentarios:
            do_robo = comentario["user"]["login"] == AUTOR_DOS_COMENTARIOS
            if do_robo and comentario["body"].startswith(MARCA_DO_COMENTARIO):
                return int(comentario["id"])
        if len(comentarios) < COMENTARIOS_POR_PAGINA:
            return None
        pagina += 1


def publicar(numero: int, texto: str) -> None:
    """Cria o comentário ou troca o texto do que já existe."""
    anterior = achar_comentario_anterior(numero)
    if anterior is None:
        chamar_api("POST", f"issues/{numero}/comments", {"body": texto})
    else:
        chamar_api("PATCH", f"issues/comments/{anterior}", {"body": texto})


def achar_pr(dono: str, ramo: str, commit: str) -> int | None:
    """PR aberta cujo último commit é o da execução, ou nada se ela já andou."""
    filtro = urllib.parse.urlencode({"state": "open", "head": f"{dono}:{ramo}"})
    for pr in chamar_api("GET", f"pulls?{filtro}"):
        if pr["head"]["sha"] == commit:
            return int(pr["number"])
    return None


def main(argumentos: list[str]) -> int:
    """Interpreta ``publicar <número> <arquivo>`` ou ``achar-pr``."""
    match argumentos:
        case ["publicar", numero, arquivo]:
            publicar(int(numero), Path(arquivo).read_text(encoding="utf-8"))
            return 0
        case ["achar-pr"]:
            numero = achar_pr(os.environ["DONO"], os.environ["RAMO"], os.environ["COMMIT"])
            print(numero or "")
            return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
