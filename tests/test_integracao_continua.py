"""Regras que a configuração da integração contínua precisa manter.

Uma mudança descuidada no workflow (uma ação por etiqueta, um passo removido,
a cobertura mínima baixada) não quebra nenhum teste do código; este arquivo
acusa a mudança.
"""

import re
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent
WORKFLOWS = RAIZ / ".github" / "workflows"
INTEGRACAO_CONTINUA = WORKFLOWS / "integracao-continua.yml"
HASH_DE_COMMIT = re.compile(r"^[^@]+@[0-9a-f]{40}$")

pytestmark = pytest.mark.unit


def ler_yaml(caminho: Path) -> dict:
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))


def comandos_do_job(workflow: dict, nome_do_job: str) -> str:
    return "\n".join(passo.get("run", "") for passo in workflow["jobs"][nome_do_job]["steps"])


@pytest.mark.parametrize("caminho", sorted(WORKFLOWS.glob("*.yml")), ids=lambda c: c.name)
def test_toda_acao_de_terceiros_e_fixada_pelo_hash_do_commit(caminho: Path) -> None:
    workflow = ler_yaml(caminho)
    acoes = [
        passo["uses"]
        for job in workflow["jobs"].values()
        for passo in job.get("steps", [])
        if "uses" in passo
    ]

    assert acoes
    assert [acao for acao in acoes if not HASH_DE_COMMIT.match(acao)] == []


def test_integracao_continua_roda_em_main_em_pull_request_e_toda_madrugada() -> None:
    # O YAML lê a chave "on" como o booleano True.
    gatilhos = ler_yaml(INTEGRACAO_CONTINUA)[True]

    assert gatilhos["push"]["branches"] == ["main"]
    assert "pull_request" in gatilhos
    minuto, hora, *dia_mes_e_semana = gatilhos["schedule"][0]["cron"].split()
    assert dia_mes_e_semana == ["*", "*", "*"]
    assert minuto.isdigit() and hora.isdigit()


def test_pipeline_exige_cobertura_de_90_por_cento_e_audita_as_dependencias() -> None:
    comandos = comandos_do_job(ler_yaml(INTEGRACAO_CONTINUA), "pipeline")

    assert "--cov-fail-under=90" in comandos
    auditoria = next(linha for linha in comandos.splitlines() if "pip-audit" in linha)
    for opcao in ("--strict", "--require-hashes", "--disable-pip", "requirements.lock"):
        assert opcao in auditoria, opcao
    assert "bandit" in comandos and "ruff check" in comandos


def test_site_confere_vulnerabilidades_tipos_testes_build_e_verificador() -> None:
    comandos = comandos_do_job(ler_yaml(INTEGRACAO_CONTINUA), "site")

    for comando in (
        "npm audit",
        "npm run tipos",
        "npm run estrutura",
        "npm test",
        "npm run build",
        "npm run verificar",
        "npm run links",
        "npm run ortografia",
        "npm run links:externos",
    ):
        assert comando in comandos, comando
    assert "npm run test:site" in comandos
    assert "npm run test:visual" in comandos


def test_atualizacao_dos_dados_regrava_as_capturas_e_as_registra_com_os_dados() -> None:
    workflow = ler_yaml(WORKFLOWS / "atualizar-dados.yml")

    assert "ATUALIZAR_CAPTURAS=1 npm run test:visual" in comandos_do_job(workflow, "processar")
    assert "site/tests/capturas-de-referencia" in comandos_do_job(workflow, "registrar")


def test_dependabot_cobre_pip_npm_e_as_acoes() -> None:
    configuracao = ler_yaml(RAIZ / ".github" / "dependabot.yml")

    assert {atualizacao["package-ecosystem"] for atualizacao in configuracao["updates"]} == {
        "pip",
        "npm",
        "github-actions",
    }


def test_seguranca_roda_codeql_nas_duas_linguagens_e_gitleaks_em_todo_o_historico() -> None:
    workflow = ler_yaml(WORKFLOWS / "seguranca.yml")
    acoes = [passo.get("uses", "") for job in workflow["jobs"].values() for passo in job["steps"]]
    checkout_do_gitleaks = workflow["jobs"]["segredos"]["steps"][0]

    assert workflow["jobs"]["codeql"]["strategy"]["matrix"]["linguagem"] == [
        "python",
        "javascript-typescript",
    ]
    assert any(acao.startswith("github/codeql-action/analyze@") for acao in acoes)
    assert any(acao.startswith("gitleaks/gitleaks-action@") for acao in acoes)
    assert checkout_do_gitleaks["with"]["fetch-depth"] == 0
    assert workflow["permissions"] == {"contents": "read"}


def test_atualizacao_semanal_refaz_e_registra_o_recalculo_junto_com_os_dados() -> None:
    workflow = ler_yaml(WORKFLOWS / "atualizar-dados.yml")
    processar = comandos_do_job(workflow, "processar")
    registrar = comandos_do_job(workflow, "registrar")

    # Sem isso, a primeira mudança de dados deixaria data/processed diferente do recálculo.
    assert processar.index("caiualuz processar") < processar.index("python -m verificacao")
    assert processar.index("python -m verificacao") < processar.index(
        "tests/test_verificacao_independente.py"
    )
    assert "git add --all data/processed docs/verificacao" in registrar


def test_atualizacao_com_fonte_fora_do_ar_nao_processa_nem_registra() -> None:
    workflow = ler_yaml(WORKFLOWS / "atualizar-dados.yml")
    passos = workflow["jobs"]["processar"]["steps"]
    posicao = next(i for i, passo in enumerate(passos) if passo.get("id") == "baixar")

    assert "scripts/baixar_com_novas_tentativas.sh" in passos[posicao]["run"]
    assert [
        passo
        for passo in passos[posicao + 1 :]
        if passo.get("if")
        not in (
            "steps.baixar.outputs.situacao == 'baixado'",
            # O passo dos textos só roda com as fontes baixadas.
            "steps.textos.outputs.textos == 'em-dia'",
        )
    ] == []
    condicao = workflow["jobs"]["registrar"]["if"]
    assert "needs.processar.outputs.textos == 'em-dia'" in condicao
    # O push só ensaia a atualização: quem registra dados é a execução semanal ou a manual.
    assert "github.event_name != 'push'" in condicao


def test_atualizacao_semanal_ignora_mudanca_so_na_data_de_geracao(tmp_path: Path) -> None:
    registrar = comandos_do_job(ler_yaml(WORKFLOWS / "atualizar-dados.yml"), "registrar")
    comando = re.search(r'\[ -z "\$\((git diff .*?)\)" \]', registrar)
    assert comando is not None
    arquivo = tmp_path / "data" / "processed" / "metadados.json"
    arquivo.parent.mkdir(parents=True)

    def executar(linha: str) -> str:
        return subprocess.run(  # noqa: S602
            linha, shell=True, cwd=tmp_path, check=True, capture_output=True, text=True
        ).stdout

    def gravar(data: str, valor: int) -> None:
        arquivo.write_text(f'{{\n "gerado_em": "{data}",\n "a": 1,\n "valor": {valor}\n}}\n')
        executar("git add --all")

    executar("git init -q")
    gravar("2026-12-07", 1)
    executar("git -c user.name=teste -c user.email=teste@exemplo.com commit -qm inicio")
    gravar("2026-12-14", 1)
    assert executar(comando[1]) == ""
    gravar("2026-12-14", 2)
    assert executar(comando[1]) != ""
