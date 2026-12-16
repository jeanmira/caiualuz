"""Testes do pipeline completo e da gravação dos arquivos que o site lê."""

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

import amostras
from caiualuz.configuracao import Configuracao, carregar_configuracao
from caiualuz.exportacao import converter_tabela_em_registros, gravar_json
from caiualuz.leitura import ler_tabelas_das_distribuidoras
from caiualuz.limpeza.interrupcoes import PRIMEIRO_ANO_DO_FORMATO_NOVO
from caiualuz.linha_de_comando import executar
from caiualuz.montagem_do_clima import calcular_ultimo_dia_comparavel
from caiualuz.pipeline import processar
from caiualuz.referencia import localizar_pasta_do_ibge

DATA_DA_EXECUCAO = date(2026, 12, 13)


def recusar_valor_que_nao_e_json(valor: str) -> None:
    raise AssertionError(f"O arquivo contém {valor}, que não é JSON válido.")


def ler_json_estrito(caminho: Path) -> dict:
    """Lê o arquivo recusando NaN e Infinity, que navegadores não aceitam."""
    return json.loads(
        caminho.read_text(encoding="utf-8"), parse_constant=recusar_valor_que_nao_e_json
    )


@pytest.mark.unit
def test_registros_trocam_valor_ausente_por_nulo_e_data_por_texto() -> None:
    tabela = pd.DataFrame(
        {"dia": [date(2024, 3, 10)], "valor": [float("nan")], "quantidade": [pd.NA]}
    ).astype({"quantidade": "Int64"})

    registros = converter_tabela_em_registros(tabela)

    assert registros == [{"dia": "2024-03-10", "valor": None, "quantidade": None}]


@pytest.mark.unit
def test_registros_arredondam_numeros_para_quatro_casas() -> None:
    registros = converter_tabela_em_registros(pd.DataFrame({"razao": [1 / 3]}))

    assert registros == [{"razao": 0.3333}]


@pytest.mark.unit
def test_gravar_duas_vezes_os_mesmos_dados_gera_arquivos_identicos(tmp_path: Path) -> None:
    primeiro = gravar_json({"b": 1, "a": [1.5, None]}, tmp_path / "primeiro.json")
    segundo = gravar_json({"a": [1.5, None], "b": 1}, tmp_path / "pasta" / "segundo.json")

    assert primeiro.read_bytes() == segundo.read_bytes()


@pytest.fixture
def configuracao(caminho_da_configuracao_do_projeto: Path) -> Configuracao:
    """Configuração do projeto, sem cobertura mínima.

    Na amostra cada estação mediu um dia só: com o corte, nenhum ano entraria na
    comparação e a separação por tipo de dia não seria testada.
    """
    do_projeto = carregar_configuracao(caminho_da_configuracao_do_projeto)
    limiares = replace(do_projeto.limiares_de_clima, cobertura_minima_por_ano=0.0)
    return replace(do_projeto, limiares_de_clima=limiares)


@pytest.fixture
def pasta_processada(tmp_path: Path, configuracao: Configuracao) -> Path:
    pasta_bruta = amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")
    destino = tmp_path / "processed"
    processar(configuracao, pasta_bruta, destino, DATA_DA_EXECUCAO)
    return destino


@pytest.mark.integration
def test_pipeline_grava_todos_os_arquivos_do_site(pasta_processada: Path) -> None:
    arquivos = sorted(
        str(caminho.relative_to(pasta_processada)) for caminho in pasta_processada.rglob("*.*json")
    )

    assert arquivos == [
        "clima_do_estado.json",
        "distribuidoras.json",
        "malha_dos_municipios.topojson",
        "mapa.json",
        "metadados.json",
        "municipios/ouro-verde-do-oeste.json",
        "municipios/toledo.json",
        "ranking_de_conjuntos.json",
    ]


@pytest.mark.integration
def test_ranking_usa_o_ultimo_ano_completo(pasta_processada: Path) -> None:
    ranking = ler_json_estrito(pasta_processada / "ranking_de_conjuntos.json")

    primeiro_conjunto = ranking["conjuntos"][0]
    assert ranking["ano_de_referencia"] == 2024
    assert primeiro_conjunto["codigo_do_conjunto"] == 15928
    assert primeiro_conjunto["sigla_da_distribuidora"] == "COPEL-DIS"
    assert primeiro_conjunto["razao_de_dec"] == 0.75
    assert primeiro_conjunto["municipios_atendidos"] == ["Ouro Verde do Oeste", "Toledo"]


@pytest.mark.integration
def test_pagina_do_municipio_tem_populacao_conjuntos_e_interrupcoes(
    pasta_processada: Path,
) -> None:
    toledo = ler_json_estrito(pasta_processada / "municipios" / "toledo.json")

    assert toledo["municipio"]["nome"] == "Toledo"
    assert toledo["municipio"]["populacao"] == 150470
    assert [conjunto["codigo_do_conjunto"] for conjunto in toledo["conjuntos"]] == [15928]
    assert toledo["conjuntos"][0]["parcela_das_interrupcoes"] == pytest.approx(0.6667, abs=1e-4)
    assert toledo["conjuntos"][0]["compensacoes_por_ano"][0]["valor_pago_em_reais"] == 150.0
    quantidade_por_ano = {
        linha["ano"]: linha["quantidade"] for linha in toledo["interrupcoes"]["por_ano"]
    }
    # Em 2026 entra também a interrupção do município vizinho: ela é do mesmo conjunto.
    assert quantidade_por_ano == {2024: 3, 2026: 4}


@pytest.mark.integration
def test_cada_municipio_com_interrupcoes_registradas_ganha_uma_pagina(
    pasta_processada: Path,
) -> None:
    vizinho = ler_json_estrito(pasta_processada / "municipios" / "ouro-verde-do-oeste.json")

    assert vizinho["municipio"]["codigo_ibge"] == amostras.CODIGO_IBGE_DE_OURO_VERDE_DO_OESTE
    assert [conjunto["codigo_do_conjunto"] for conjunto in vizinho["conjuntos"]] == [15928]


@pytest.mark.integration
def test_pagina_do_municipio_separa_clima_severo_de_tempo_bom(pasta_processada: Path) -> None:
    toledo = ler_json_estrito(pasta_processada / "municipios" / "toledo.json")

    resumo_por_tipo = {linha["tipo_de_dia"]: linha for linha in toledo["clima"]["resumo"]}
    assert resumo_por_tipo["clima_severo"]["dias"] == 1
    assert resumo_por_tipo["clima_severo"]["interrupcoes"] == 1
    assert toledo["clima"]["periodo"] == {"inicio": "2020-01-01", "fim": "2025-12-31"}


def test_analises_de_clima_que_juntam_anos_param_antes_do_formato_novo(
    pasta_processada: Path,
) -> None:
    """O arquivo de 2026 conta um evento por município atingido: não se soma aos anteriores."""
    toledo = ler_json_estrito(pasta_processada / "municipios" / "toledo.json")
    estado = ler_json_estrito(pasta_processada / "clima_do_estado.json")

    assert toledo["clima"]["periodo"]["fim"] == "2025-12-31"
    assert estado["periodo"]["fim"] == "2025-12-31"
    assert all(dia["data"] < "2026" for dia in toledo["clima"]["dias_com_mais_interrupcoes"])
    assert 2026 in {linha["ano"] for linha in toledo["clima"]["resumo_por_ano"]}


@pytest.mark.integration
def test_dia_sem_medicao_nao_entra_como_tempo_bom_e_a_segunda_estacao_reduz_a_falta(
    pasta_processada: Path,
) -> None:
    toledo = ler_json_estrito(pasta_processada / "municipios" / "toledo.json")

    resumo_por_tipo = {linha["tipo_de_dia"]: linha for linha in toledo["clima"]["resumo"]}
    # O resumo do período para em 31/12/2025, antes do formato novo do arquivo.
    # Na amostra, o arquivo de 2024 só tem março: de abril a dezembro os meses faltam,
    # e os dias deles não contam nem como dias sem dado.
    dias_ausentes = (date(2024, 12, 31) - date(2024, 4, 1)).days + 1
    dias_do_periodo = (date(2025, 12, 31) - date(2020, 1, 1)).days + 1 - dias_ausentes
    # A estação mais próxima mediu um dia (de clima severo); a alternativa, outro (calmo).
    assert resumo_por_tipo["tempo_bom"]["dias"] == 1
    assert resumo_por_tipo["sem_dado_meteorologico"]["dias"] == dias_do_periodo - 2
    assert toledo["clima"]["dias_sem_dado_so_com_a_estacao_mais_proxima"] == dias_do_periodo - 1
    # A interrupção de 12/03/2024 cai num dia sem medição: fica fora das duas categorias.
    # As de 2026 ficam fora do resumo do período.
    assert resumo_por_tipo["tempo_bom"]["interrupcoes"] == 0
    assert resumo_por_tipo["sem_dado_meteorologico"]["interrupcoes"] == 1


@pytest.mark.integration
def test_pagina_do_municipio_lista_as_estacoes_usadas_com_distancia(
    pasta_processada: Path,
) -> None:
    toledo = ler_json_estrito(pasta_processada / "municipios" / "toledo.json")

    estacoes = toledo["estacoes_meteorologicas"]
    assert [estacao["codigo_inmet"] for estacao in estacoes] == ["A999", "A820"]
    assert [estacao["dias_usados"] for estacao in estacoes] == [1, 1]
    assert estacoes[0]["distancia_em_quilometros"] < estacoes[1]["distancia_em_quilometros"]


@pytest.mark.integration
def test_mapa_tem_os_indicadores_de_cada_municipio_por_ano(pasta_processada: Path) -> None:
    mapa = ler_json_estrito(pasta_processada / "mapa.json")

    assert mapa["anos"] == [2024, 2026]
    assert mapa["anos_incompletos"] == [2026]
    toledo = next(m for m in mapa["municipios"] if m["endereco_da_pagina"] == "toledo")
    indicadores_de_2024 = toledo["indicadores_por_ano"][0]
    assert indicadores_de_2024["ano"] == 2024
    assert indicadores_de_2024["mediana_de_restabelecimento_em_minutos"] == pytest.approx(76.5)
    assert indicadores_de_2024["percentual_em_tempo_bom"] == 0.0


@pytest.mark.integration
def test_mapa_lista_os_municipios_do_estado_sem_dados_da_distribuidora(
    tmp_path: Path, configuracao: Configuracao
) -> None:
    pasta_bruta = amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")
    arquivo_de_populacao = localizar_pasta_do_ibge(pasta_bruta) / "populacao_censo_2022.json"
    resposta_do_ibge = json.loads(arquivo_de_populacao.read_text(encoding="utf-8"))
    resposta_do_ibge[0]["resultados"][0]["series"].append(
        {"localidade": {"id": "4112009", "nome": "Jacarezinho - PR"}, "serie": {"2022": "40375"}}
    )
    arquivo_de_populacao.write_text(json.dumps(resposta_do_ibge), encoding="utf-8")

    processar(configuracao, pasta_bruta, tmp_path / "processed", DATA_DA_EXECUCAO)

    mapa = ler_json_estrito(tmp_path / "processed" / "mapa.json")
    assert mapa["municipios_sem_dados"] == [{"codigo_ibge": "4112009", "nome": "Jacarezinho"}]


@pytest.mark.integration
def test_mapa_tem_a_serie_anual_de_cada_conjunto_eletrico(pasta_processada: Path) -> None:
    mapa = ler_json_estrito(pasta_processada / "mapa.json")

    conjunto = next(c for c in mapa["conjuntos"] if c["codigo_do_conjunto"] == 15928)
    assert conjunto["nome_do_conjunto"] == "Toledo"
    assert conjunto["municipios_atendidos"] == ["Ouro Verde do Oeste", "Toledo"]
    indicadores_de_2024 = next(i for i in conjunto["indicadores_por_ano"] if i["ano"] == 2024)
    assert indicadores_de_2024["razao_de_dec"] == 0.75


@pytest.mark.integration
def test_clima_do_estado_tem_a_analise_de_sensibilidade_e_as_estacoes(
    pasta_processada: Path,
) -> None:
    clima_do_estado = ler_json_estrito(pasta_processada / "clima_do_estado.json")

    assert len(clima_do_estado["sensibilidade"]) == 9
    em_uso = [linha for linha in clima_do_estado["sensibilidade"] if linha["limiares_em_uso"]]
    assert [(linha["chuva_em_milimetros_por_dia"], linha["rajada_em_quilometros_por_hora"])
            for linha in em_uso] == [(50.0, 60.0)]  # fmt: skip
    assert sorted(estacao["codigo_inmet"] for estacao in clima_do_estado["estacoes"]) == [
        "A820",
        "A999",
    ]


@pytest.mark.integration
def test_distribuidora_tem_compensacoes_e_autos_de_infracao(pasta_processada: Path) -> None:
    distribuidoras = ler_json_estrito(pasta_processada / "distribuidoras.json")

    assert distribuidoras["compensacoes_por_ano"][0]["quantidade_de_compensacoes"] == 5
    assert len(distribuidoras["autos_de_infracao"]) == 2
    assert distribuidoras["autos_de_infracao"][0]["sigla_da_distribuidora"] == "COPEL-DIS"
    com_conjuntos = [d for d in distribuidoras["distribuidoras"] if d["quantidade_de_conjuntos"]]
    assert [(d["sigla"], d["quantidade_de_conjuntos"]) for d in com_conjuntos] == [("COPEL-DIS", 1)]


@pytest.mark.integration
def test_estado_soma_as_interrupcoes_registradas_de_cada_ano(pasta_processada: Path) -> None:
    distribuidoras = ler_json_estrito(pasta_processada / "distribuidoras.json")
    toledo = ler_json_estrito(pasta_processada / "municipios" / "toledo.json")

    # Na amostra o estado tem um só conjunto, o mesmo que atende Toledo.
    por_ano_no_estado = {
        linha["ano"]: linha["quantidade"] for linha in distribuidoras["interrupcoes_por_ano"]
    }
    por_ano_em_toledo = {
        linha["ano"]: linha["quantidade"] for linha in toledo["interrupcoes"]["por_ano"]
    }
    assert por_ano_no_estado == por_ano_em_toledo
    assert set(distribuidoras["interrupcoes_por_ano"][0]) == {
        "ano",
        "quantidade",
        "quantidade_nao_programada",
    }


def test_mapa_conta_por_ano_as_interrupcoes_que_nao_estao_em_nenhuma_pagina(
    pasta_processada: Path,
) -> None:
    distribuidoras = ler_json_estrito(pasta_processada / "distribuidoras.json")
    mapa = ler_json_estrito(pasta_processada / "mapa.json")

    total_do_estado = {
        linha["ano"]: linha["quantidade"] for linha in distribuidoras["interrupcoes_por_ano"]
    }
    fora = {linha["ano"]: linha for linha in mapa["interrupcoes_fora_das_paginas_por_ano"]}
    # O total de cada ano é o mesmo do estado; na amostra, o único conjunto tem página.
    assert {ano: linha["interrupcoes"] for ano, linha in fora.items()} == total_do_estado
    assert all(linha["fora_das_paginas"] == 0 for linha in fora.values())
    assert all(linha["percentual_fora_das_paginas"] == 0 for linha in fora.values())


@pytest.mark.integration
def test_conjunto_que_so_atende_outro_estado_fica_fora(
    tmp_path: Path, configuracao: Configuracao
) -> None:
    pasta_bruta = amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")
    ligacao = amostras.ligacao_bruta_entre_conjuntos_e_municipios()
    # O conjunto 15928 passa a atender só municípios paulistas.
    ligacao.loc[ligacao["IdeConjUnidConsumidoras"] == "15928", ["CodMunicipio", "SigUF"]] = [
        ["3550308", "SP"],
        ["3509502", "SP"],
    ]
    amostras.gravar_csv_no_formato_da_aneel(
        ligacao, pasta_bruta / "aneel" / "indqual-municipio.csv"
    )

    tabelas = ler_tabelas_das_distribuidoras(configuracao, pasta_bruta)

    assert 15928 not in tabelas.conjuntos_do_estado
    assert tabelas.indicadores_anuais.empty


@pytest.mark.integration
def test_metadados_registram_data_limiares_e_data_de_cada_fonte(pasta_processada: Path) -> None:
    metadados = ler_json_estrito(pasta_processada / "metadados.json")

    assert metadados["gerado_em"] == "2026-12-13"
    assert metadados["limiares_de_clima"]["rajada_em_quilometros_por_hora"] == 60.0
    assert metadados["fontes"]["indicadores"]["atualizado_em"] == "2026-12-05"
    assert metadados["fontes"]["interrupcoes"]["atualizado_em"] == "2026-11-12"
    assert metadados["fontes"]["clima"]["atualizado_em"] == "2024-03-11"
    assert metadados["quantidade_de_municipios"] == 2
    assert metadados["fontes"]["municipios_dos_conjuntos"]["atualizado_em"] == "2026-12-05"
    assert metadados["fontes"]["autos_de_infracao"]["atualizado_em"] is not None


def test_metadados_identificam_cada_distribuidora_pelo_cnpj_formatado(
    pasta_processada: Path,
) -> None:
    metadados = ler_json_estrito(pasta_processada / "metadados.json")

    copel = next(d for d in metadados["distribuidoras"] if d["sigla"] == "COPEL-DIS")
    assert copel["cnpj"] == "04.368.898/0001-06"


@pytest.mark.integration
def test_comando_processar_le_a_pasta_raw_e_grava_a_pasta_processed(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path
) -> None:
    amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")

    codigo_de_saida = executar(
        [
            "processar",
            "--configuracao",
            str(caminho_da_configuracao_do_projeto),
            "--pasta-de-dados",
            str(tmp_path),
        ]
    )

    assert codigo_de_saida == 0
    assert (tmp_path / "processed" / "metadados.json").exists()


@pytest.mark.integration
def test_comando_processar_sem_dados_brutos_devolve_erro_sem_interromper_com_excecao(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path
) -> None:
    codigo_de_saida = executar(
        [
            "processar",
            "--configuracao",
            str(caminho_da_configuracao_do_projeto),
            "--pasta-de-dados",
            str(tmp_path),
        ]
    )

    assert codigo_de_saida == 1


@pytest.mark.parametrize(
    ("ultimo_dia_com_dados", "ultimo_dia_comparavel"),
    [
        (date(2026, 9, 30), date(2025, 12, 31)),
        (date(2025, 6, 30), date(2025, 6, 30)),
    ],
)
def test_ultimo_dia_comparavel_para_antes_do_formato_novo_ou_no_ultimo_dia_com_dados(
    ultimo_dia_com_dados: date, ultimo_dia_comparavel: date
) -> None:
    assert calcular_ultimo_dia_comparavel(ultimo_dia_com_dados) == ultimo_dia_comparavel


def test_pipeline_e_site_usam_o_mesmo_primeiro_ano_do_formato_novo() -> None:
    """A constante existe nos dois lados; se uma mudar sozinha, os recortes divergem."""
    texto_do_site = (
        Path(__file__).resolve().parent.parent / "site" / "src" / "dados" / "anos_parciais.ts"
    ).read_text(encoding="utf-8")

    assert f"PRIMEIRO_ANO_DO_FORMATO_NOVO = {PRIMEIRO_ANO_DO_FORMATO_NOVO};" in texto_do_site


@pytest.mark.integration
def test_com_a_cobertura_minima_do_projeto_ano_pouco_medido_fica_sem_dado(
    tmp_path: Path, caminho_da_configuracao_do_projeto: Path
) -> None:
    pasta_bruta = amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")
    configuracao = carregar_configuracao(caminho_da_configuracao_do_projeto)

    processar(configuracao, pasta_bruta, tmp_path / "processed", DATA_DA_EXECUCAO)

    toledo = ler_json_estrito(tmp_path / "processed" / "municipios" / "toledo.json")
    assert not any(linha["entra_na_comparacao"] for linha in toledo["clima"]["cobertura_por_ano"])
    assert toledo["clima"]["resumo_por_ano"] == []
    assert {linha["dias"] for linha in toledo["clima"]["resumo"]} == {0}
    assert all(linha["razao_ajustada"] is None for linha in toledo["clima"]["sensibilidade"])
    assert {linha["percentual_em_tempo_bom"] for linha in toledo["indicadores_do_mapa"]} == {None}
    # As contagens não dependem do tempo e continuam lá.
    assert sum(linha["quantidade"] for linha in toledo["interrupcoes"]["por_ano"]) == 7
