"""Testes da leitura e validação do arquivo de configuração."""

from pathlib import Path

import pytest

from cadealuz.configuracao import carregar_configuracao

pytestmark = pytest.mark.unit

CONFIGURACAO_VALIDA = """
[distribuidora]
sigla = "COPEL-DIS"
cnpj = "04368898000106"

[periodo]
primeiro_ano = 2020

[clima]
limiar_de_rajada_em_quilometros_por_hora = 60.0
limiar_de_chuva_em_milimetros_por_dia = 50.0
minimo_de_horas_medidas_por_dia = 18

[[municipios]]
nome = "Toledo"
sigla_da_unidade_federativa = "PR"
endereco_da_pagina = "toledo"
codigo_ibge = "4127700"
conjuntos_principais = [15928, 15968]

[municipios.estacao_meteorologica]
codigo_inmet = "A820"
nome = "Marechal Cândido Rondon"
distancia_em_quilometros = 35
"""


def gravar_configuracao(pasta: Path, conteudo: str) -> Path:
    caminho = pasta / "projeto.toml"
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho


def test_carrega_o_arquivo_versionado_no_repositorio(
    caminho_da_configuracao_do_projeto: Path,
) -> None:
    configuracao = carregar_configuracao(caminho_da_configuracao_do_projeto)

    toledo = configuracao.municipios[0]
    assert toledo.nome == "Toledo"
    assert toledo.conjuntos_principais == (15928, 15968)
    assert toledo.estacao_meteorologica.codigo_inmet == "A820"


def test_le_os_limiares_de_clima(tmp_path: Path) -> None:
    caminho = gravar_configuracao(tmp_path, CONFIGURACAO_VALIDA)

    limiares = carregar_configuracao(caminho).limiares_de_clima

    assert limiares.rajada_em_quilometros_por_hora == 60.0
    assert limiares.chuva_em_milimetros_por_dia == 50.0
    assert limiares.minimo_de_horas_medidas_por_dia == 18


def test_cnpj_numerico_descarta_o_zero_inicial(tmp_path: Path) -> None:
    caminho = gravar_configuracao(tmp_path, CONFIGURACAO_VALIDA)

    distribuidora = carregar_configuracao(caminho).distribuidora

    assert distribuidora.cnpj_numerico == 4368898000106


def test_recusa_cnpj_que_nao_tem_catorze_digitos(tmp_path: Path) -> None:
    conteudo = CONFIGURACAO_VALIDA.replace("04368898000106", "123")
    caminho = gravar_configuracao(tmp_path, conteudo)

    with pytest.raises(ValueError, match="CNPJ"):
        carregar_configuracao(caminho)


def test_recusa_limiar_de_clima_negativo(tmp_path: Path) -> None:
    conteudo = CONFIGURACAO_VALIDA.replace(
        "limiar_de_rajada_em_quilometros_por_hora = 60.0",
        "limiar_de_rajada_em_quilometros_por_hora = -1.0",
    )
    caminho = gravar_configuracao(tmp_path, conteudo)

    with pytest.raises(ValueError, match="limiar"):
        carregar_configuracao(caminho)


def test_recusa_dois_municipios_com_o_mesmo_endereco_de_pagina(tmp_path: Path) -> None:
    bloco_do_municipio = CONFIGURACAO_VALIDA[CONFIGURACAO_VALIDA.index("[[municipios]]") :]
    caminho = gravar_configuracao(tmp_path, CONFIGURACAO_VALIDA + bloco_do_municipio)

    with pytest.raises(ValueError, match="endereco_da_pagina"):
        carregar_configuracao(caminho)


def test_recusa_municipio_sem_conjunto_principal(tmp_path: Path) -> None:
    conteudo = CONFIGURACAO_VALIDA.replace("[15928, 15968]", "[]")
    caminho = gravar_configuracao(tmp_path, conteudo)

    with pytest.raises(ValueError, match="conjuntos_principais"):
        carregar_configuracao(caminho)


def test_arquivo_inexistente_gera_erro_claro(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        carregar_configuracao(tmp_path / "nao_existe.toml")


@pytest.mark.parametrize(
    ("trecho_original", "trecho_invalido", "texto_esperado_no_erro"),
    [
        ("limiar_de_chuva_em_milimetros_por_dia = 50.0",
         "limiar_de_chuva_em_milimetros_por_dia = nan", "limiar"),
        ("minimo_de_horas_medidas_por_dia = 18",
         "minimo_de_horas_medidas_por_dia = 25", "minimo_de_horas"),
        ("conjuntos_principais = [15928, 15968]",
         'conjuntos_principais = "15928"', "conjuntos_principais"),
        ('endereco_da_pagina = "toledo"', 'endereco_da_pagina = "../toledo"',
         "endereco_da_pagina"),
        ('codigo_ibge = "4127700"', 'codigo_ibge = "41277"', "codigo_ibge"),
        ('cnpj = "04368898000106"', "cnpj = 4368898000106", "aspas"),
        ('sigla = "COPEL-DIS"\n', "", "sigla"),
    ],
)  # fmt: skip
def test_recusa_valores_invalidos_com_mensagem_que_cita_o_campo(
    tmp_path: Path, trecho_original: str, trecho_invalido: str, texto_esperado_no_erro: str
) -> None:
    assert trecho_original in CONFIGURACAO_VALIDA
    conteudo = CONFIGURACAO_VALIDA.replace(trecho_original, trecho_invalido)
    caminho = gravar_configuracao(tmp_path, conteudo)

    with pytest.raises(ValueError, match=texto_esperado_no_erro):
        carregar_configuracao(caminho)
