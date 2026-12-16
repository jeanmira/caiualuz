"""Testes da unificação dos dois formatos de interrupções."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

import amostras
from caiualuz.esquemas import DadosForaDoEsquema
from caiualuz.limpeza.interrupcoes import (
    EsquemaDesconhecido,
    descompactar_interrupcoes,
    identificar_esquema,
    ler_interrupcoes_das_distribuidoras,
    padronizar_interrupcoes,
)
from caiualuz.limpeza.volume_de_interrupcoes import exigir_volume_de_cada_distribuidora

pytestmark = pytest.mark.unit


def test_identifica_o_esquema_publicado_ate_2025() -> None:
    colunas = amostras.interrupcoes_brutas_ate_2025().columns

    assert identificar_esquema(colunas) == "ate_2025"


def test_identifica_o_esquema_publicado_a_partir_de_2026() -> None:
    colunas = amostras.interrupcoes_brutas_a_partir_de_2026().columns

    assert identificar_esquema(colunas) == "a_partir_de_2026"


def test_colunas_desconhecidas_geram_erro_que_lista_o_que_chegou() -> None:
    with pytest.raises(EsquemaDesconhecido, match="ColunaNova"):
        identificar_esquema(["ColunaNova", "OutraColuna"])


def test_os_dois_esquemas_geram_a_mesma_tabela_padronizada() -> None:
    do_esquema_antigo = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())
    do_esquema_novo = padronizar_interrupcoes(amostras.interrupcoes_brutas_a_partir_de_2026())

    # O município só existe no esquema novo e cada esquema numera as
    # interrupções a seu modo; todo o resto precisa coincidir.
    colunas_que_diferem = {"codigo_ibge_do_municipio", "identificador_da_interrupcao"}
    colunas_em_comum = [
        coluna for coluna in do_esquema_novo.columns if coluna not in colunas_que_diferem
    ]
    pd.testing.assert_frame_equal(
        do_esquema_antigo[colunas_em_comum], do_esquema_novo[colunas_em_comum]
    )


def test_esquema_novo_preenche_o_municipio_e_o_antigo_nao() -> None:
    do_esquema_antigo = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())
    do_esquema_novo = padronizar_interrupcoes(amostras.interrupcoes_brutas_a_partir_de_2026())

    assert do_esquema_antigo["codigo_ibge_do_municipio"].isna().all()
    assert set(do_esquema_novo["codigo_ibge_do_municipio"]) == {"4127700"}


def test_linha_repetida_conta_uma_vez() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())

    assert len(interrupcoes) == 4


def test_texto_do_esquema_novo_vira_data_e_numero() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_a_partir_de_2026())

    primeira = interrupcoes.iloc[0]
    assert primeira["inicio"] == pd.Timestamp("2024-03-10 14:00:00")
    assert primeira["unidades_consumidoras_atingidas"] == 120
    assert primeira["duracao_em_minutos"] == pytest.approx(150.0)


def test_somente_interrupcoes_de_tres_minutos_ou_mais_entram_na_contagem() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())

    entra_por_duracao = dict(
        zip(
            interrupcoes["duracao_em_minutos"].round(2),
            interrupcoes["entra_na_contagem"],
            strict=True,
        )
    )
    assert entra_por_duracao == {150.0: True, 20.0: True, 2.98: False, 3.0: True}


def test_interrupcao_sem_data_de_fim_nao_entra_na_contagem() -> None:
    tabela_bruta = amostras.interrupcoes_brutas_a_partir_de_2026()
    tabela_bruta.loc[0, "DatFimInterrupcao"] = None

    interrupcoes = padronizar_interrupcoes(tabela_bruta)

    assert not interrupcoes.iloc[0]["entra_na_contagem"]


def test_programada_e_causa_ficam_em_colunas_proprias() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())

    assert interrupcoes["programada"].tolist() == [False, True, False, False]
    assert interrupcoes["causa"].tolist() == [
        "Meio ambiente",
        "Manutenção",
        "Próprias do sistema",
        "Terceiros",
    ]


@pytest.mark.parametrize(
    ("fato_gerador", "causa_esperada"),
    [
        ("INTERNA-NAO PROGRAMADA-MEIO AMBIENTE-ARVORE OU VEGETACAO", "Meio ambiente"),
        ("INTERNA-NAO-PROGRAMADA-MEIO AMBIENTE-CORROSAO", "Meio ambiente"),
        ("INTERNA;NAO PROGRAMADA;PROPRIAS DO SISTEMA;FALHA DE MATERIAL", "Próprias do sistema"),
        ("Interna/Nao Programada/Proprias do Sistema/Nao identificada", "Próprias do sistema"),
        ("INTERNO - NAO PROGRAMADA - TERCEIROS - ABALROAMENTO", "Terceiros"),
        ("INTERNA - NAO PROGRAMADA - PROPRIAS DO SISTEMA;NAO IDENTIFICADA", "Próprias do sistema"),
        ("INTERNA NAO PROGRAMADA PROPRIAS DO SISTEMA-FALHA DE MATERIAL", "Próprias do sistema"),
        ("Interna-Não programada-Não classificada", "Não classificada"),
        ("***INTERNA-NAO PROGRAMADA-MEIO AMBIENTE", "Meio ambiente"),
        ("INTERNA - NAO PROGRAMADA - PROPRIAS SISTEMA;NAO IDENTIFICADA", "Próprias do sistema"),
        ("INTERNA-NAO PROGRAMADA-ALIVIO DE CARGA", "Alívio de carga"),
        ("Interna;Nao Programada;Manutencao;Emergencial", "Manutenção"),
        ("INTERNA-NAO PROGRAMADA-NAO-CLASSIFICADA", "Não classificada"),
        ("EXTERNA-PROGRAMADA-MANUTENCAO-PREVENTIVA", "Manutenção"),
        ("EXTERNA-NAO-PROGRAMADA", "Não classificada"),
        ("---", "Não classificada"),
    ],
)
def test_causa_e_lida_com_qualquer_separador_publicado(fato_gerador, causa_esperada) -> None:
    """A ANEEL separa ORIGEM, TIPO, CAUSA e DETALHE com hífen, ponto e vírgula ou barra.

    De 2020 a 2022 boa parte das linhas usa "NAO-PROGRAMADA", com hífen dentro do tipo.
    """
    tabela_bruta = amostras.interrupcoes_brutas_ate_2025().head(1).copy()
    tabela_bruta["DscFatoGeradorInterrupcao"] = fato_gerador

    assert padronizar_interrupcoes(tabela_bruta)["causa"].tolist() == [causa_esperada]


@pytest.mark.parametrize(
    ("causa_de_2026", "rotulo_esperado"),
    [
        ("Alívio de Carga", "Alívio de carga"),
        ("Origem Externa e Tipo Programada", "Origem externa"),
    ],
)
def test_causas_que_so_aparecem_no_formato_de_2026_tem_rotulo(
    causa_de_2026, rotulo_esperado
) -> None:
    tabela_bruta = amostras.interrupcoes_brutas_a_partir_de_2026().head(1).copy()
    tabela_bruta["DscFatoGeradorCausa"] = causa_de_2026

    assert padronizar_interrupcoes(tabela_bruta)["causa"].tolist() == [rotulo_esperado]


def test_motivo_do_expurgo_usa_os_mesmos_rotulos_nos_dois_esquemas() -> None:
    interrupcoes = padronizar_interrupcoes(amostras.interrupcoes_brutas_ate_2025())

    assert interrupcoes["motivo_do_expurgo"].tolist() == [
        "Sem expurgo",
        "Sem expurgo",
        "Situação de emergência",
        "Dia crítico",
    ]


@pytest.mark.parametrize(
    "tabela_bruta",
    [amostras.interrupcoes_brutas_ate_2025(), amostras.interrupcoes_brutas_a_partir_de_2026()],
    ids=["esquema_ate_2025", "esquema_a_partir_de_2026"],
)
def test_le_do_arquivo_todos_os_conjuntos_da_distribuidora(
    tmp_path: Path, tabela_bruta: pd.DataFrame
) -> None:
    caminho = tmp_path / "interrupcoes.parquet"
    tabela_bruta.to_parquet(caminho)

    interrupcoes = ler_interrupcoes_das_distribuidoras(caminho, amostras.CNPJS_DAS_DISTRIBUIDORAS)

    assert set(interrupcoes["codigo_do_conjunto"]) == {15928, 15968}
    assert len(interrupcoes) == 4


def test_tabela_compactada_volta_a_ter_textos_comuns(tmp_path: Path) -> None:
    caminho = tmp_path / "interrupcoes.parquet"
    amostras.interrupcoes_brutas_ate_2025().to_parquet(caminho)
    compactada = ler_interrupcoes_das_distribuidoras(caminho, amostras.CNPJS_DAS_DISTRIBUIDORAS)

    descompactada = descompactar_interrupcoes(compactada)

    assert compactada["causa"].dtype == "category"
    assert descompactada["causa"].dtype == "object"
    assert descompactada["causa"].tolist() == compactada["causa"].tolist()


def test_interrupcoes_diferentes_com_os_mesmos_dados_nao_sao_fundidas() -> None:
    tabela_bruta = amostras.interrupcoes_brutas_a_partir_de_2026()
    # Duas falhas simultâneas, com os mesmos horários e a mesma quantidade de
    # unidades atingidas, mas registradas com códigos de interrupção diferentes.
    outra_interrupcao_identica = tabela_bruta.iloc[[0]].assign(CodInterrupcao="99")

    interrupcoes = padronizar_interrupcoes(pd.concat([tabela_bruta, outra_interrupcao_identica]))

    assert len(interrupcoes) == 5


def test_data_que_nao_pode_ser_lida_gera_aviso(caplog: pytest.LogCaptureFixture) -> None:
    tabela_bruta = amostras.interrupcoes_brutas_a_partir_de_2026()
    tabela_bruta.loc[0, "DatFimInterrupcao"] = "data ilegível"

    with caplog.at_level("WARNING"):
        padronizar_interrupcoes(tabela_bruta)

    assert "1 valor" in caplog.text


def test_tipo_programada_e_reconhecido_em_qualquer_grafia() -> None:
    tabela_bruta = amostras.interrupcoes_brutas_a_partir_de_2026()
    tabela_bruta["DscFatoGeradorTipo"] = tabela_bruta["DscFatoGeradorTipo"].str.upper()

    interrupcoes = padronizar_interrupcoes(tabela_bruta)

    assert interrupcoes["programada"].tolist() == [False, True, False, False]


def test_nome_de_conjunto_ausente_nao_interrompe_a_limpeza() -> None:
    tabela_bruta = amostras.interrupcoes_brutas_a_partir_de_2026()
    tabela_bruta["DscConjuntoUnidadeConsumidora"] = None

    interrupcoes = padronizar_interrupcoes(tabela_bruta)

    assert len(interrupcoes) == 4


def _arquivo_de_2026(**mudancas: object) -> pd.DataFrame:
    """Linhas válidas do formato de 2026, em quantidade em que o limite é cobrado."""
    valores = {
        "NumCNPJDistribuidora": "04368898000106",
        "CodConjUnidadeConsumidora": "15928",
        "CodInterrupcao": [str(numero) for numero in range(200)],
        "DscConjuntoUnidadeConsumidora": "Toledo",
        "CodMunicipioIBGE": "4127700",
        "DatInicioInterrupcao": "2026-01-09 18:52:16",
        "DatFimInterrupcao": "2026-01-09 19:52:16",
        "DscFatoGeradorTipo": "Não Programada",
        "DscFatoGeradorCausa": "Meio Ambiente",
        "DscMotivoExpurgo": "Não houve expurgo",
        "QtdConsumidoresAfetados": "10",
    }
    return pd.DataFrame({**valores, **mudancas})


def test_arquivo_no_formato_conhecido_passa_pelo_limite_de_valores_nao_reconhecidos() -> None:
    assert padronizar_interrupcoes(_arquivo_de_2026())["entra_na_contagem"].all()


def test_arquivo_de_2026_com_colunas_tipadas_da_o_mesmo_resultado_que_em_texto() -> None:
    """Em 14/12/2026 a ANEEL republicou o arquivo com números e datas no lugar de textos."""
    em_texto = _arquivo_de_2026()
    tipado = em_texto.astype(
        {
            "NumCNPJDistribuidora": "int64",
            "CodConjUnidadeConsumidora": "int64",
            "CodMunicipioIBGE": "int64",
            "DatInicioInterrupcao": "datetime64[ms]",
            "DatFimInterrupcao": "datetime64[ms]",
            "QtdConsumidoresAfetados": "int64",
        }
    )

    padronizado = padronizar_interrupcoes(tipado)

    pd.testing.assert_frame_equal(padronizado, padronizar_interrupcoes(em_texto))
    assert set(padronizado["codigo_ibge_do_municipio"]) == {"4127700"}


def test_codigo_de_municipio_numerico_com_falhas_continua_sem_casas_decimais() -> None:
    """Uma coluna de números com ausentes vira decimal: "4127700.0" não é um código."""
    codigos = [4127700.0] * 199 + [None]

    padronizado = padronizar_interrupcoes(_arquivo_de_2026(CodMunicipioIBGE=codigos))

    assert set(padronizado["codigo_ibge_do_municipio"].dropna()) == {"4127700"}


@pytest.mark.parametrize(
    ("mudanca", "coluna_citada"),
    [
        ({"DatInicioInterrupcao": "09/01/2026 18:52"}, "Data e hora"),
        ({"DscFatoGeradorTipo": "Interrupção não programada"}, "Tipo da interrupção"),
        ({"DscFatoGeradorCausa": "01 - Meio Ambiente"}, "Causa"),
        ({"QtdConsumidoresAfetados": "123,0"}, "Unidades consumidoras"),
    ],
)
def test_coluna_que_muda_de_formato_interrompe_em_vez_de_virar_zero(
    mudanca: dict, coluna_citada: str
) -> None:
    with pytest.raises(DadosForaDoEsquema, match=coluna_citada):
        padronizar_interrupcoes(_arquivo_de_2026(**mudanca))


def _volume(quantidade_por_ano: dict[int, int], cnpj: int = 1) -> pd.DataFrame:
    partes = [
        pd.DataFrame(
            {
                "cnpj_da_distribuidora": cnpj,
                "inicio": pd.to_datetime([f"{ano}-01-15"] * quantidade),
                "entra_na_contagem": True,
            }
        )
        for ano, quantidade in quantidade_por_ano.items()
    ]
    return pd.concat(partes, ignore_index=True)


def test_distribuidora_que_some_ou_encolhe_demais_interrompe() -> None:
    outra = _volume({2025: 1000, 2026: 1000}, cnpj=2)
    siglas = {1: "A", 2: "B"}
    for quantidade_em_2026 in (0, 300):
        tabela = pd.concat([_volume({2025: 1000, 2026: quantidade_em_2026}), outra])
        with pytest.raises(DadosForaDoEsquema, match="A: 1000 em 2025"):
            exigir_volume_de_cada_distribuidora(tabela, siglas, date(2026, 12, 31))


def test_ano_parcial_e_comparado_pelos_meses_que_tem() -> None:
    # 300 até março é mais que os 1.000 do ano anterior, por mês.
    exigir_volume_de_cada_distribuidora(
        _volume({2025: 1000, 2026: 300}), {1: "A"}, date(2026, 3, 31)
    )


def test_ano_antigo_republicado_no_formato_novo_interrompe(tmp_path: Path) -> None:
    caminho = tmp_path / "interrupcoes-energia-eletrica-2025.parquet"
    _arquivo_de_2026(
        DatInicioInterrupcao="2025-03-09 18:52:16",
        DatFimInterrupcao="2025-03-09 19:52:16",
        DatGeracaoConjuntoDados="2026-11-12",
    ).to_parquet(caminho)

    with pytest.raises(EsquemaDesconhecido, match="traz 200 interrupções de anos anteriores"):
        ler_interrupcoes_das_distribuidoras(caminho, amostras.CNPJS_DAS_DISTRIBUIDORAS)
