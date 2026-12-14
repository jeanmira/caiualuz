"""Recursos compartilhados pelos testes."""

from pathlib import Path

import pytest

PASTA_DO_REPOSITORIO = Path(__file__).resolve().parent.parent


@pytest.fixture
def caminho_da_configuracao_do_projeto() -> Path:
    """Caminho do arquivo de configuração versionado no repositório."""
    return PASTA_DO_REPOSITORIO / "config" / "projeto.toml"


@pytest.fixture(autouse=True)
def aceitar_o_dominio_de_teste(monkeypatch: pytest.MonkeyPatch) -> None:
    """Os testes de download usam exemplo.test, que não é uma fonte real; aqui ele é aceito."""
    from caiualuz.download import cliente_http

    monkeypatch.setattr(
        cliente_http, "DOMINIOS_PERMITIDOS", cliente_http.DOMINIOS_PERMITIDOS | {"exemplo.test"}
    )
