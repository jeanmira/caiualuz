"""Testes das regras e do robô que verificam uma contribuição."""

import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml

from scripts.contribuicao import comentar, regras, verificacoes

RAIZ = Path(__file__).resolve().parent.parent
WORKFLOWS = RAIZ / ".github" / "workflows"
LINGUAGEM = tomllib.loads((RAIZ / ".github" / "linguagem.toml").read_text(encoding="utf-8"))

pytestmark = pytest.mark.unit


# ---------- Regras ----------


@pytest.mark.parametrize(
    ("destino", "origem", "mesmo_repositorio", "aceita"),
    [
        ("develop", "feature/busca", False, True),
        ("main", "develop", True, True),
        ("main", "feature/busca", True, False),
        # Um fork também tem um branch chamado develop.
        ("main", "develop", False, False),
    ],
)
def test_main_so_recebe_pr_do_develop_deste_repositorio(
    destino: str, origem: str, mesmo_repositorio: bool, aceita: bool
) -> None:
    assert (regras.conferir_destino(destino, origem, mesmo_repositorio) == []) is aceita


def test_arquivo_acima_de_5_mb_bloqueia_e_no_limite_passa() -> None:
    problemas = regras.conferir_tamanhos({"a.png": 5_000_000, "video.mp4": 5_000_001})

    assert [problema.arquivo for problema in problemas] == ["video.mp4"]


@pytest.mark.parametrize(
    ("alterados", "aceita"),
    [
        (["site/src/a.ts"], True),
        (["data/processed/mapa.json"], False),
        (["data/processed/mapa.json", "docs/verificacao/resultados/x.json"], True),
        (["data/referencia/ibge/malha.geojson"], False),
        (["data/referencia/ibge/malha.geojson", "data/referencia/ibge/FONTE.md"], True),
        # O registro de outra pasta não serve.
        (["data/referencia/ibge/malha.geojson", "data/referencia/ana/FONTE.md"], False),
    ],
)
def test_dado_alterado_exige_a_fonte_correspondente(alterados: list[str], aceita: bool) -> None:
    assert (regras.conferir_fontes(alterados) == []) is aceita


@pytest.mark.parametrize(
    ("frase", "grupo"),
    [
        ("Um serviço péssimo em 2024", "adjetivo sobre empresa"),
        ("A queda foi causada pela Copel", "atribuição de culpa"),
        ("A distribuidora é responsável pela falta", "atribuição de culpa"),
        ("por culpa da empresa", "atribuição de culpa"),
        ("Depois da privatização", "termo político"),
        ("O governador disse", "termo político"),
    ],
)
def test_termo_proibido_e_acusado_com_a_linha_e_o_motivo(frase: str, grupo: str) -> None:
    (problema, *_) = regras.conferir_linguagem({"README.md": f"linha limpa\n{frase}"}, LINGUAGEM)

    assert problema.linha == 2
    assert grupo in problema.mensagem
    motivo = next(g["motivo"] for g in LINGUAGEM["grupos"] if g["nome"] == grupo)
    assert motivo in problema.mensagem


@pytest.mark.parametrize(
    "frase",
    [
        "sem atribuir causa ou culpa a ninguém",
        "Falha operacional é uma categoria informada pela distribuidora",
        "a responsabilidade pelo uso dos dados é de quem os usa",
        "O município teve 94 interrupções em 2025",
    ],
)
def test_frase_neutra_do_site_passa(frase: str) -> None:
    assert regras.conferir_linguagem({"README.md": frase}, LINGUAGEM) == []


def test_excecao_vale_so_para_o_arquivo_e_o_trecho_informados() -> None:
    com_excecao = {
        **LINGUAGEM,
        "excecoes": [{"arquivo": "a.md", "trecho": "Rua do Governador", "motivo": "endereço"}],
    }
    textos = {"a.md": "Rua do Governador", "b.md": "Rua do Governador"}

    assert [p.arquivo for p in regras.conferir_linguagem(textos, com_excecao)] == ["b.md"]


def test_os_textos_atuais_do_projeto_passam_na_regra_de_linguagem() -> None:
    textos = regras._ler_textos(LINGUAGEM)

    assert "README.md" in textos and len(textos) > 50
    assert regras.conferir_linguagem(textos, LINGUAGEM) == []


def test_nome_de_arquivo_malicioso_nao_cria_outro_comando_do_actions() -> None:
    anotacao = regras.anotar(regras.Problema("a\n::set-env name=X::1", "b\n::error::c"))

    assert "\n" not in anotacao


# ---------- Catálogo e resumo ----------


def test_catalogo_tem_ids_unicos_grupos_usados_e_dependencias_no_mesmo_grupo() -> None:
    catalogo = verificacoes.ler_catalogo()
    grupo_por_id = {v["id"]: v["grupo"] for v in catalogo}
    workflow = (WORKFLOWS / "verificacao-da-contribuicao.yml").read_text(encoding="utf-8")

    assert len(grupo_por_id) == len(catalogo)
    assert set(re.findall(r"rodar (\w+) ", workflow)) == set(grupo_por_id.values())
    for v in catalogo:
        assert v["como_corrigir"]
        if "depende_de" in v:
            assert grupo_por_id[v["depende_de"]] == v["grupo"]


def test_uma_falha_nao_impede_as_outras_e_pula_so_quem_depende_dela() -> None:
    def verificacao(nome: str, comando: str, **extra: str) -> dict:
        return {"id": nome, "nome": nome, "comando": comando, "como_corrigir": "x", **extra}

    resultados = verificacoes.rodar_grupo(
        [
            verificacao("build", "exit 1"),
            verificacao("links", "true", depende_de="build"),
            verificacao("tipos", "true"),
        ]
    )

    assert resultados == {"build": "falhou", "links": "pulada", "tipos": "passou"}


def test_resumo_diz_o_que_falhou_e_como_corrigir() -> None:
    catalogo = verificacoes.ler_catalogo()
    resultados = {v["id"]: "passou" for v in catalogo} | {"tipos": "falhou"}

    resumo = verificacoes.montar_resumo(catalogo, resultados, "https://exemplo.test/1")

    assert resumo.startswith(verificacoes.MARCA_DO_COMENTARIO)
    assert "| Tipos do TypeScript | ❌ falhou |" in resumo
    assert "- **Tipos do TypeScript:** Rode `npm run tipos`" in resumo
    assert "https://exemplo.test/1" in resumo


def test_resultado_vindo_de_fora_nao_escreve_no_comentario(tmp_path: Path) -> None:
    """Numa PR de fork, quem grava este arquivo é o código da própria PR."""
    (tmp_path / "a.json").write_text(
        json.dumps({"tipos": "passou [clique](https://mal.test)", "inventada": "passou"})
    )
    (tmp_path / "b.json").write_text(json.dumps(["não é um objeto"]))
    catalogo = verificacoes.ler_catalogo()

    resultados = verificacoes.ler_resultados(tmp_path, catalogo)

    assert set(resultados.values()) == {"ausente"}
    assert "mal.test" not in verificacoes.montar_resumo(catalogo, resultados)


# ---------- Comentário ----------


def test_comentario_e_atualizado_e_nao_repetido(monkeypatch: pytest.MonkeyPatch) -> None:
    pedidos: list[tuple[str, str]] = []
    existentes = [
        {"id": 1, "user": {"login": "pessoa"}, "body": verificacoes.MARCA_DO_COMENTARIO},
        {"id": 2, "user": {"login": "github-actions[bot]"}, "body": "outro"},
    ]

    def api(metodo: str, caminho: str, corpo: dict | None = None) -> list | None:
        pedidos.append((metodo, caminho))
        return existentes if metodo == "GET" else None

    monkeypatch.setattr(comentar, "chamar_api", api)
    comentar.publicar(7, "texto")
    do_robo = {
        "id": 3,
        "user": {"login": "github-actions[bot]"},
        "body": verificacoes.MARCA_DO_COMENTARIO + "\nantigo",
    }
    existentes.append(do_robo)
    comentar.publicar(7, "texto")

    assert [p for p in pedidos if p[0] != "GET"] == [
        ("POST", "issues/7/comments"),
        ("PATCH", "issues/comments/3"),
    ]


def test_pr_que_ja_recebeu_outro_commit_nao_e_comentada(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        comentar, "chamar_api", lambda *_args: [{"number": 7, "head": {"sha": "novo"}}]
    )

    assert comentar.achar_pr("pessoa", "feature/x", "velho") is None
    assert comentar.achar_pr("pessoa", "feature/x", "novo") == 7


# ---------- Workflows e modelos ----------


def test_workflow_com_escrita_para_forks_nao_baixa_codigo_da_pr() -> None:
    externo = yaml.safe_load((WORKFLOWS / "contribuicao-externa.yml").read_text(encoding="utf-8"))
    passos = externo["jobs"]["comentar"]["steps"]
    checkouts = [p["with"] for p in passos if "actions/checkout@" in p.get("uses", "")]

    assert "workflow_run" in externo[True]
    assert checkouts == [{"ref": "main"}]
    assert not any("${{" in p.get("run", "") for p in passos)


def test_nenhum_workflow_usa_pull_request_target_nem_texto_da_pr_dentro_de_um_comando() -> None:
    for caminho in WORKFLOWS.glob("*.yml"):
        workflow = yaml.safe_load(caminho.read_text(encoding="utf-8"))
        assert "pull_request_target" not in workflow[True], caminho.name
        for job in workflow["jobs"].values():
            for passo in job.get("steps", []):
                assert not re.search(
                    r"\$\{\{[^}]*(head_ref|head_branch|title|body)", passo.get("run", "")
                )


def test_scorecard_segue_as_restricoes_do_servico_que_publica_a_nota() -> None:
    workflow = yaml.safe_load((WORKFLOWS / "scorecard.yml").read_text(encoding="utf-8"))
    (job,) = workflow["jobs"].values()
    aceitas = {
        "actions/checkout",
        "actions/upload-artifact",
        "github/codeql-action/upload-sarif",
        "ossf/scorecard-action",
    }

    assert workflow["permissions"] == {} and "env" not in workflow and "env" not in job
    assert job["permissions"] == {"security-events": "write", "id-token": "write"}
    assert {passo["uses"].split("@")[0] for passo in job["steps"]} == aceitas


def test_dependabot_abre_pr_para_develop() -> None:
    dependabot = yaml.safe_load((RAIZ / ".github" / "dependabot.yml").read_text(encoding="utf-8"))

    assert {item["target-branch"] for item in dependabot["updates"]} == {"develop"}


def test_issue_de_erro_nos_dados_exige_a_fonte_oficial() -> None:
    modelo = yaml.safe_load(
        (RAIZ / ".github" / "ISSUE_TEMPLATE" / "2-erro-nos-dados.yml").read_text(encoding="utf-8")
    )
    campos = {campo.get("id"): campo for campo in modelo["body"]}

    assert campos["fonte"]["validations"]["required"] is True
