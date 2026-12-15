"""Testes do download da atualização semanal quando uma fonte está fora do ar.

O script roda no GitHub Actions. Aqui um comando falso faz o papel do pipeline e
devolve, em sequência, os códigos de saída de cada tentativa.
"""

import subprocess
from pathlib import Path

import pytest

from caiualuz import linha_de_comando
from caiualuz.download.cliente_http import FonteIndisponivel

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "scripts" / "baixar_com_novas_tentativas.sh"
FONTE_INDISPONIVEL = 75
TEMPO_ESGOTADO = 124

pytestmark = pytest.mark.unit


def executar_com_codigos(pasta: Path, codigos: list[int]) -> tuple[int, str, str, int]:
    """Roda o script; devolve o código, o texto, as saídas do passo e o número de tentativas."""
    fila = pasta / "codigos"
    fila.write_text("".join(f"{codigo}\n" for codigo in codigos))
    contagem = pasta / "contagem"
    contagem.touch()
    comando = pasta / "comando"
    comando.write_text(
        "#!/usr/bin/env bash\n"
        f'codigo=$(head -n 1 "{fila}")\n'
        f'sed -i 1d "{fila}"\n'
        f'echo x >> "{contagem}"\n'
        'echo "ERROR resposta da tentativa com código $codigo"\n'
        'exit "$codigo"\n'
    )
    comando.chmod(0o755)
    saidas = pasta / "saidas"
    saidas.touch()
    resultado = subprocess.run(  # noqa: S603
        ["bash", str(SCRIPT), str(comando)],  # noqa: S607
        env={
            "PATH": "/usr/bin:/bin",
            "GITHUB_OUTPUT": str(saidas),
            "GITHUB_STEP_SUMMARY": str(pasta / "resumo"),
            "ESPERA_EM_SEGUNDOS": "0",
        },
        capture_output=True,
        text=True,
        check=False,
    )
    tentativas = len(contagem.read_text().splitlines())
    return resultado.returncode, resultado.stdout, saidas.read_text(), tentativas


def test_fonte_que_volta_na_segunda_tentativa_segue_normalmente(tmp_path: Path) -> None:
    codigo, _, saidas, tentativas = executar_com_codigos(tmp_path, [FONTE_INDISPONIVEL, 0])

    assert (codigo, tentativas) == (0, 2)
    assert saidas == "situacao=baixado\n"


@pytest.mark.parametrize("falha", [FONTE_INDISPONIVEL, TEMPO_ESGOTADO])
def test_fonte_fora_do_ar_termina_com_aviso_e_sem_falhar(tmp_path: Path, falha: int) -> None:
    codigo, texto, saidas, tentativas = executar_com_codigos(tmp_path, [falha] * 3)

    assert (codigo, tentativas) == (0, 3)
    assert saidas == "situacao=fonte-indisponivel\n"
    assert "::warning title=Fonte fora do ar::" in texto
    assert "continuam os mesmos" in (tmp_path / "resumo").read_text()


def test_erro_do_programa_reprova_na_primeira_tentativa_e_mostra_a_mensagem(tmp_path: Path) -> None:
    codigo, texto, saidas, tentativas = executar_com_codigos(tmp_path, [1, 0])

    assert (codigo, tentativas) == (1, 1)
    assert saidas == ""
    assert "::error title=Erro ao baixar::ERROR resposta da tentativa com código 1" in texto


def test_linha_de_comando_separa_fonte_fora_do_ar_de_erro_do_programa(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caminho_da_configuracao_do_projeto: Path
) -> None:
    def fonte_fora_do_ar(*_args: object, **_kwargs: object) -> None:
        raise FonteIndisponivel("INMET fora do ar")

    monkeypatch.setattr(linha_de_comando, "baixar_todas_as_fontes", fonte_fora_do_ar)

    codigo = linha_de_comando.executar(
        [
            "baixar",
            "--configuracao",
            str(caminho_da_configuracao_do_projeto),
            "--pasta-de-dados",
            str(tmp_path),
        ]
    )

    assert codigo == FONTE_INDISPONIVEL


def test_passo_que_falha_mostra_o_erro_numa_anotacao_e_mantem_o_codigo() -> None:
    resultado = subprocess.run(  # noqa: S603
        [  # noqa: S607
            "bash",
            str(RAIZ / "scripts" / "anotar_falha.sh"),
            "bash",
            "-c",
            "echo tudo bem; echo 'ERROR coluna ausente'; exit 3",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert resultado.returncode == 3
    assert "::error title=Erro::ERROR coluna ausente" in resultado.stdout
    assert "::error title=Erro::tudo bem" not in resultado.stdout
