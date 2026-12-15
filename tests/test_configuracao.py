"""Testes da leitura e validação do arquivo de configuração."""

from pathlib import Path

import pytest

from caiualuz.configuracao import carregar_configuracao

pytestmark = pytest.mark.unit

CONFIGURACAO_VALIDA = """
[[distribuidoras]]
sigla = "COPEL-DIS"
nome = "Copel Distribuição"
cnpj = "04368898000106"

[[distribuidoras]]
sigla = "COCEL"
nome = "Cocel"
cnpj = "75805895000130"

[abrangencia]
sigla_da_unidade_federativa = "PR"
codigo_ibge_da_unidade_federativa = "41"

[periodo]
primeiro_ano = 2020

[conjuntos_por_municipio]
parcela_minima_das_interrupcoes = 0.8

[clima]
limiar_de_rajada_em_quilometros_por_hora = 60.0
limiar_de_chuva_em_milimetros_por_dia = 50.0
minimo_de_horas_medidas_por_dia = 18
cobertura_minima_por_ano = 0.5

[estacoes_meteorologicas]
unidades_federativas = ["PR", "SC"]
quantidade_maxima_por_municipio = 3
distancia_maxima_em_quilometros = 100.0

[estacoes_meteorologicas.definidas_por_municipio]
"4127700" = ["A820", "A825"]

[analise_de_sensibilidade]
limiares_de_chuva_em_milimetros_por_dia = [30.0, 40.0, 50.0]
limiares_de_rajada_em_quilometros_por_hora = [50.0, 60.0, 70.0]
coberturas_minimas_por_ano = [0.0, 0.5]

[[bases_geograficas]]
sigla_da_distribuidora = "COPEL-DIS"
identificador_do_arquivo = "5b9890585186452c8e78dfac89bf9519"
data_base = 2025-12-31
"""


def gravar_configuracao(pasta: Path, conteudo: str) -> Path:
    caminho = pasta / "projeto.toml"
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho


def test_carrega_o_arquivo_versionado_no_repositorio(
    caminho_da_configuracao_do_projeto: Path,
) -> None:
    configuracao = carregar_configuracao(caminho_da_configuracao_do_projeto)

    assert configuracao.distribuidoras[0].sigla == "COPEL-DIS"
    assert len(configuracao.distribuidoras) == 5
    assert configuracao.abrangencia.codigo_ibge_da_unidade_federativa == "41"
    assert configuracao.escolha_de_conjuntos.parcela_minima_das_interrupcoes == 0.8
    assert configuracao.escolha_de_estacoes.quantidade_maxima_por_municipio == 3
    assert configuracao.escolha_de_estacoes.unidades_federativas == ("PR", "SC", "SP", "MS")
    assert configuracao.agentes_fiscalizadores_dos_autos == ("ANEEL",)


def test_autos_de_infracao_so_das_distribuidoras_que_atuam_somente_no_estado(
    caminho_da_configuracao_do_projeto: Path,
) -> None:
    configuracao = carregar_configuracao(caminho_da_configuracao_do_projeto)

    # Energisa Sul-Sudeste e CPFL Jaguari também atuam em outros estados, e o
    # arquivo de autos não diz a que estado cada auto se refere.
    assert set(configuracao.sigla_por_cnpj_dos_autos_do_estado.values()) == {
        "COPEL-DIS",
        "COCEL",
        "PACTO ENERGIA PR",
    }


def test_le_todas_as_distribuidoras_e_seus_cnpjs_numericos(tmp_path: Path) -> None:
    configuracao = carregar_configuracao(gravar_configuracao(tmp_path, CONFIGURACAO_VALIDA))

    assert [distribuidora.sigla for distribuidora in configuracao.distribuidoras] == [
        "COPEL-DIS",
        "COCEL",
    ]
    assert configuracao.cnpjs_numericos == (4368898000106, 75805895000130)
    assert configuracao.sigla_por_cnpj_numerico[75805895000130] == "COCEL"


def test_le_as_estacoes_definidas_a_mao_para_um_municipio(tmp_path: Path) -> None:
    configuracao = carregar_configuracao(gravar_configuracao(tmp_path, CONFIGURACAO_VALIDA))

    estacoes_definidas = configuracao.escolha_de_estacoes.definidas_por_municipio
    assert estacoes_definidas == {"4127700": ("A820", "A825")}


def test_le_os_limiares_da_analise_de_sensibilidade(tmp_path: Path) -> None:
    configuracao = carregar_configuracao(gravar_configuracao(tmp_path, CONFIGURACAO_VALIDA))

    sensibilidade = configuracao.analise_de_sensibilidade
    assert sensibilidade.limiares_de_chuva_em_milimetros_por_dia == (30.0, 40.0, 50.0)
    assert sensibilidade.limiares_de_rajada_em_quilometros_por_hora == (50.0, 60.0, 70.0)


def test_le_os_limiares_de_clima(tmp_path: Path) -> None:
    caminho = gravar_configuracao(tmp_path, CONFIGURACAO_VALIDA)

    limiares = carregar_configuracao(caminho).limiares_de_clima

    assert limiares.rajada_em_quilometros_por_hora == 60.0
    assert limiares.chuva_em_milimetros_por_dia == 50.0
    assert limiares.minimo_de_horas_medidas_por_dia == 18


def test_cnpj_numerico_descarta_o_zero_inicial(tmp_path: Path) -> None:
    caminho = gravar_configuracao(tmp_path, CONFIGURACAO_VALIDA)

    distribuidora = carregar_configuracao(caminho).distribuidoras[0]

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
        ("parcela_minima_das_interrupcoes = 0.8",
         "parcela_minima_das_interrupcoes = 1.5", "parcela_minima"),
        ("quantidade_maxima_por_municipio = 3",
         "quantidade_maxima_por_municipio = 0", "quantidade_maxima"),
        ('unidades_federativas = ["PR", "SC"]',
         "unidades_federativas = []", "unidades_federativas"),
        ('codigo_ibge_da_unidade_federativa = "41"',
         'codigo_ibge_da_unidade_federativa = "4"', "codigo_ibge_da_unidade_federativa"),
        ('"4127700" = ["A820", "A825"]', '"41277" = ["A820"]', "definidas_por_municipio"),
        ("limiares_de_chuva_em_milimetros_por_dia = [30.0, 40.0, 50.0]",
         "limiares_de_chuva_em_milimetros_por_dia = []", "analise_de_sensibilidade"),
        ("data_base = 2025-12-31", 'data_base = "31/12/2025"', "data_base"),
        ('cnpj = "04368898000106"', "cnpj = 4368898000106", "aspas"),
        ('sigla = "COPEL-DIS"\n', "", "sigla"),
        ('cnpj = "75805895000130"', 'cnpj = "04368898000106"', "repetido"),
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


@pytest.mark.parametrize(
    "valor",
    ['"ANEEL"', "[]", '["  "]'],
    ids=["texto em vez de lista", "lista vazia", "sigla em branco"],
)
def test_lista_de_orgaos_fiscalizadores_invalida_e_recusada(tmp_path: Path, valor: str) -> None:
    conteudo = (
        CONFIGURACAO_VALIDA + f"\n[autos_de_infracao]\nagentes_fiscalizadores_aceitos = {valor}\n"
    )

    with pytest.raises(ValueError, match="agentes_fiscalizadores_aceitos"):
        carregar_configuracao(gravar_configuracao(tmp_path, conteudo))


def test_siglas_dos_orgaos_fiscalizadores_sao_padronizadas(tmp_path: Path) -> None:
    conteudo = (
        CONFIGURACAO_VALIDA
        + '\n[autos_de_infracao]\nagentes_fiscalizadores_aceitos = [" aneel "]\n'
    )

    configuracao = carregar_configuracao(gravar_configuracao(tmp_path, conteudo))

    assert configuracao.agentes_fiscalizadores_dos_autos == ("ANEEL",)
