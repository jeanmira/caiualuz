"""Confronto entre o pipeline e a segunda implementação independente (pacote ``verificacao``).

Três níveis:

1. Na integração contínua, sem dados brutos: ``data/processed`` contra o
   recálculo versionado em ``docs/verificacao/resultados``. Toda divergência
   precisa estar explicada, com os dois valores gravados; se um valor mudar,
   o teste falha.
2. Na integração contínua, com a pasta de brutos de amostra
   (``amostras.montar_pasta_de_dados_brutos``): o pipeline e a verificação
   rodam sobre os mesmos arquivos e o resultado tem de bater, salvo as
   divergências listadas abaixo, com valor fixado.
3. Localmente, com ``data/raw``: o recálculo a partir dos brutos reais tem de
   reproduzir o arquivo versionado. Sem os brutos, o teste é pulado.
"""

import json
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pytest

import amostras
from caiualuz.configuracao import carregar_configuracao
from caiualuz.pipeline import processar
from verificacao.amostras import janela_do_dia
from verificacao.caminhos import (
    ARQUIVO_DE_CONFIGURACAO,
    ARQUIVO_DO_RECALCULO,
    ARQUIVO_DO_RECALCULO_DO_CLIMA,
    PASTA_BRUTA,
    PASTA_PROCESSADA,
    dados_brutos_disponiveis,
)
from verificacao.classificacao import (
    CLIMA_SEVERO,
    SEM_DADO,
    TEMPO_BOM,
    Limiares,
    calcular_razao_e_percentual,
    classificar_dias,
    registrar_localidades,
)
from verificacao.comparacao import comparar
from verificacao.execucao import verificar
from verificacao.geografia import calcular_centroide, calcular_distancia_em_quilometros
from verificacao.publicados import extrair_valores_publicados

MOTIVO_SEM_BRUTOS = (
    "data/raw ausente: o recálculo a partir dos arquivos brutos reais só roda localmente "
    "(python -m verificacao depois de python -m caiualuz baixar)."
)
LIMIARES = Limiares(
    chuva_em_milimetros=50.0, rajada_em_quilometros_por_hora=60.0, minimo_de_horas=18
)
DATA_DA_EXECUCAO = date(2026, 12, 14)

# Nenhuma diferença na pasta de amostra. A última (o pipeline encerrava como
# extinto um conjunto que só ia até o fim do arquivo da distribuidora) foi
# corrigida no pipeline em 640f515; se uma diferença voltar, este teste falha.
DIVERGENCIAS_ESPERADAS_NA_AMOSTRA: dict[str, tuple[object, object]] = {}


def _ler_recalculo_versionado() -> tuple[dict, dict, dict[str, dict]]:
    principais = json.loads(ARQUIVO_DO_RECALCULO.read_text(encoding="utf-8"))
    clima = json.loads(ARQUIVO_DO_RECALCULO_DO_CLIMA.read_text(encoding="utf-8"))
    explicadas = principais.pop("divergencias_explicadas")
    return principais, clima, explicadas


def _divergencias_contra_o_publicado() -> tuple[list, dict[str, dict]]:
    principais, clima, explicadas = _ler_recalculo_versionado()
    publicados, publicado_clima = extrair_valores_publicados(PASTA_PROCESSADA)
    return comparar(publicados, principais) + comparar(publicado_clima, clima), explicadas


@pytest.mark.integration
def test_dados_publicados_batem_com_o_recalculo_independente() -> None:
    divergencias, explicadas = _divergencias_contra_o_publicado()

    sem_explicacao = [
        d
        for d in divergencias
        if d.caminho not in explicadas
        or [explicadas[d.caminho]["publicado"], explicadas[d.caminho]["independente"]]
        != [d.publicado, d.recalculado]
    ]
    assert sem_explicacao == [], (
        "Valores publicados diferentes do recálculo independente, ou com valor diferente do "
        f"explicado (ver docs/verificacao/comparacao.md): {sem_explicacao[:10]}"
    )


@pytest.mark.integration
def test_toda_divergencia_explicada_ainda_acontece() -> None:
    # Se o pipeline for corrigido, a explicação fica velha e precisa sair do arquivo.
    divergencias, explicadas = _divergencias_contra_o_publicado()

    assert set(explicadas) <= {divergencia.caminho for divergencia in divergencias}


@pytest.mark.integration
def test_recalculo_cobre_todos_os_municipios_e_conjuntos_publicados() -> None:
    principais, clima, _ = _ler_recalculo_versionado()
    publicados, publicado_clima = extrair_valores_publicados(PASTA_PROCESSADA)

    assert principais["municipios"].keys() == publicados["municipios"].keys()
    assert clima["clima_das_paginas"].keys() == publicado_clima["clima_das_paginas"].keys()
    assert (
        principais["indicadores_por_conjunto"].keys()
        == publicados["indicadores_por_conjunto"].keys()
    )
    assert len(principais["municipios"]) == 399


# Na amostra cada estação mediu um dia só: com o corte do projeto nenhum ano entra na
# comparação com o clima; sem corte, a classificação dos dias também é confrontada.
@pytest.mark.integration
@pytest.mark.parametrize("cobertura_minima", ["0.5", "0.0"])
def test_pipeline_e_verificacao_concordam_na_pasta_de_amostra(
    tmp_path: Path, cobertura_minima: str
) -> None:
    pasta_bruta = amostras.montar_pasta_de_dados_brutos(tmp_path / "raw")
    arquivo_de_configuracao = tmp_path / "projeto.toml"
    texto = ARQUIVO_DE_CONFIGURACAO.read_text(encoding="utf-8")
    assert texto.count("cobertura_minima_por_ano = 0.5") == 1
    arquivo_de_configuracao.write_text(
        texto.replace(
            "cobertura_minima_por_ano = 0.5", f"cobertura_minima_por_ano = {cobertura_minima}"
        ),
        encoding="utf-8",
    )
    configuracao = carregar_configuracao(arquivo_de_configuracao)
    processar(configuracao, pasta_bruta, tmp_path / "processed", DATA_DA_EXECUCAO)

    _, resultado = verificar(pasta_bruta, arquivo_de_configuracao, tmp_path / "processed")

    encontradas = {d.caminho: (d.publicado, d.recalculado) for d in resultado.divergencias}
    assert encontradas == DIVERGENCIAS_ESPERADAS_NA_AMOSTRA


@pytest.mark.integration
@pytest.mark.skipif(not dados_brutos_disponiveis(PASTA_BRUTA), reason=MOTIVO_SEM_BRUTOS)
def test_recalculo_a_partir_dos_brutos_reproduz_o_arquivo_versionado() -> None:
    principais, clima, _ = _ler_recalculo_versionado()

    _, resultado = verificar(PASTA_BRUTA, ARQUIVO_DE_CONFIGURACAO, PASTA_PROCESSADA)

    assert comparar(principais, resultado.principais) == []
    assert comparar(clima, resultado.clima_das_paginas) == []


@pytest.mark.unit
def test_comparacao_exige_inteiros_iguais_e_tolera_um_passo_na_quarta_casa() -> None:
    publicado = {"inteiro": 10, "real": 3.4565, "lista": [1, 2.0001]}
    recalculado = {"inteiro": 11, "real": 3.4566, "lista": [1, 2.0003]}

    caminhos = [divergencia.caminho for divergencia in comparar(publicado, recalculado)]

    assert caminhos == ["/inteiro", "/lista/1"]


@pytest.mark.unit
def test_comparacao_aponta_chave_que_falta_de_um_lado() -> None:
    caminhos = [d.caminho for d in comparar({"a": 1, "b": 2}, {"a": 1})]

    assert caminhos == ["/b"]


def _clima_sintetico(conexao: duckdb.DuckDBPyConnection) -> None:
    # Dia 1: a mais próxima mediu 5 horas, sem nada severo; a segunda mediu o dia todo.
    # Dia 2: a mais próxima mediu 5 horas, mas registrou rajada de 80 km/h.
    # Dia 3: nenhuma estação mediu o mínimo de horas.
    clima = pd.DataFrame(
        {
            "estacao": ["PERTO", "LONGE", "PERTO", "LONGE", "PERTO"],
            "data": pd.to_datetime(
                ["2024-01-01", "2024-01-01", "2024-01-02", "2024-01-02", "2024-01-03"]
            ).date,
            "chuva_em_milimetros": [1.0, 0.0, 0.0, 0.0, 0.0],
            "rajada_em_quilometros_por_hora": [20.0, 30.0, 80.0, 30.0, 10.0],
            "horas_medidas": [5, 24, 5, 24, 3],
        }
    )
    conexao.register("clima_novo", clima)
    conexao.execute("CREATE TABLE clima_diario AS SELECT * FROM clima_novo")


@pytest.mark.unit
def test_classificacao_usa_a_estacao_seguinte_e_preserva_registro_severo_de_perto() -> None:
    conexao = duckdb.connect()
    _clima_sintetico(conexao)
    registrar_localidades(
        conexao,
        pd.DataFrame({"localidade": ["X", "X"], "estacao": ["PERTO", "LONGE"], "ordem": [0, 1]}),
    )

    classificar_dias(conexao, (date(2024, 1, 1), date(2024, 1, 4)), LIMIARES)

    dias = conexao.execute("SELECT data, tipo_de_dia, estacao FROM dias ORDER BY data").fetchall()
    assert [(tipo, estacao) for _, tipo, estacao in dias] == [
        (TEMPO_BOM, "LONGE"),
        (CLIMA_SEVERO, "PERTO"),
        (SEM_DADO, "PERTO"),
        (SEM_DADO, None),
    ]


@pytest.mark.unit
def test_classificacao_respeita_o_periodo_de_existencia_da_localidade() -> None:
    conexao = duckdb.connect()
    _clima_sintetico(conexao)
    registrar_localidades(
        conexao,
        pd.DataFrame(
            {
                "localidade": ["X"],
                "estacao": ["PERTO"],
                "ordem": [0],
                "primeiro_dia": [date(2024, 1, 2)],
                "ultimo_dia": [date(2024, 1, 3)],
            }
        ),
    )

    classificar_dias(conexao, (date(2024, 1, 1), date(2024, 1, 4)), LIMIARES)

    datas = [
        linha[0] for linha in conexao.execute("SELECT data FROM dias ORDER BY data").fetchall()
    ]
    assert datas == [date(2024, 1, 2), date(2024, 1, 3)]


@pytest.mark.unit
def test_dia_local_vai_das_04h_utc_as_03h_utc_do_dia_seguinte() -> None:
    primeira, ultima = janela_do_dia(date(2024, 3, 10))

    assert (primeira.isoformat(), ultima.isoformat()) == (
        "2024-03-10T04:00:00",
        "2024-03-11T03:00:00",
    )


@pytest.mark.unit
def test_percentual_ignora_dias_sem_dado_e_razao_compara_interrupcoes_por_dia() -> None:
    resumo = {
        CLIMA_SEVERO: {"dias": 10, "interrupcoes": 100, "unidades_consumidoras": 0},
        TEMPO_BOM: {"dias": 100, "interrupcoes": 300, "unidades_consumidoras": 0},
        SEM_DADO: {"dias": 5, "interrupcoes": 999, "unidades_consumidoras": 0},
    }

    resultado = calcular_razao_e_percentual(resumo)

    assert resultado["razao_entre_clima_severo_e_tempo_bom"] == pytest.approx(10 / 3)
    assert resultado["percentual_em_tempo_bom"] == pytest.approx(75.0)


@pytest.mark.unit
def test_centroide_desconta_a_area_do_buraco() -> None:
    externo = [[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]]
    buraco = [[1, 1], [1, 2], [2, 2], [2, 1], [1, 1]]

    latitude, longitude = calcular_centroide({"type": "Polygon", "coordinates": [externo, buraco]})

    # Quadrado de área 16 com centro em 2, menos buraco de área 1 com centro em 1,5.
    esperado = (16 * 2 - 1 * 1.5) / 15
    assert (latitude, longitude) == pytest.approx((esperado, esperado))


@pytest.mark.unit
def test_distancia_de_um_grau_de_latitude() -> None:
    assert calcular_distancia_em_quilometros((0.0, 0.0), (1.0, 0.0)) == pytest.approx(
        111.19, abs=0.01
    )
