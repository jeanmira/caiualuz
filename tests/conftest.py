"""Recursos compartilhados pelos testes."""

from pathlib import Path

import pytest

PASTA_DO_REPOSITORIO = Path(__file__).resolve().parent.parent


@pytest.fixture
def caminho_da_configuracao_do_projeto() -> Path:
    """Caminho do arquivo de configuração versionado no repositório."""
    return PASTA_DO_REPOSITORIO / "config" / "projeto.toml"
