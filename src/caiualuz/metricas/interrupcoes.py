"""Quantidade de interrupções por período e tempo de restabelecimento.

Todas as funções consideram apenas as interrupções de 3 minutos ou mais
(coluna ``entra_na_contagem``), que é o critério da ANEEL para DEC e FEC.
Interrupções expurgadas do cálculo oficial (por exemplo, em situação de
emergência) continuam incluídas aqui: o consumidor ficou sem energia do mesmo
jeito. É uma das razões pelas quais estes números não reproduzem o DEC e o FEC.
"""

from collections.abc import Mapping
from datetime import date

import pandas as pd

MINUTOS_EM_UMA_HORA = 60
# Limite superior de cada faixa, em horas, e o nome exibido.
FAIXAS_DE_DURACAO = (
    (1, "Até 1 hora"),
    (3, "De 1 a 3 horas"),
    (8, "De 3 a 8 horas"),
    (24, "De 8 a 24 horas"),
    (float("inf"), "Mais de 24 horas"),
)

MESES_NO_ANO = 12


def resumir_interrupcoes_por_ano(interrupcoes: pd.DataFrame) -> pd.DataFrame:
    """Devolve, por ano, a quantidade de interrupções e o tempo de restabelecimento.

    O tempo de restabelecimento é a mediana da duração das interrupções não
    programadas: a duração de um desligamento programado é planejada, não é o
    tempo que a rede levou para voltar. A média não é publicada porque os
    arquivos trazem alguns registros com duração de meses, e um único deles
    muda a média de um ano inteiro.
    """
    consideradas = _interrupcoes_consideradas(interrupcoes)
    por_ano = consideradas.groupby("ano")
    nao_programadas_por_ano = consideradas[~consideradas["programada"]].groupby("ano")
    resumo = pd.DataFrame(
        {
            "quantidade": por_ano.size(),
            "quantidade_programada": por_ano["programada"].sum(),
            "mediana_de_restabelecimento_em_minutos": nao_programadas_por_ano[
                "duracao_em_minutos"
            ].median(),
            "unidades_consumidoras_atingidas": por_ano["unidades_consumidoras_atingidas"].sum(),
        }
    ).reset_index()
    resumo["quantidade_nao_programada"] = resumo["quantidade"] - resumo["quantidade_programada"]
    return resumo


def contar_interrupcoes_por_mes(interrupcoes: pd.DataFrame) -> pd.DataFrame:
    """Devolve a quantidade de interrupções iniciadas em cada mês."""
    consideradas = _interrupcoes_consideradas(interrupcoes)
    consideradas = consideradas.assign(mes=consideradas["inicio"].dt.month)
    return consideradas.groupby(["ano", "mes"]).size().rename("quantidade").reset_index()


def distribuir_por_faixa_de_duracao(interrupcoes: pd.DataFrame) -> pd.DataFrame:
    """Devolve, por ano, quantas interrupções duraram até 1 hora, de 1 a 3 horas etc.

    Todas as faixas aparecem em todos os anos, mesmo com quantidade zero, para
    que os gráficos de anos diferentes sejam comparáveis.
    """
    consideradas = _interrupcoes_consideradas(interrupcoes)
    nomes_das_faixas = [nome for _, nome in FAIXAS_DE_DURACAO]
    limites_em_minutos = [0.0] + [
        limite_em_horas * MINUTOS_EM_UMA_HORA for limite_em_horas, _ in FAIXAS_DE_DURACAO
    ]
    faixa_de_cada_interrupcao = pd.cut(
        consideradas["duracao_em_minutos"],
        bins=limites_em_minutos,
        labels=nomes_das_faixas,
        right=True,
    )
    contagem = (
        consideradas.assign(faixa=faixa_de_cada_interrupcao)
        .groupby(["ano", "faixa"], observed=False)
        .size()
        .rename("quantidade")
        .reset_index()
    )
    return contagem.astype({"faixa": "object"})


def contar_interrupcoes_por_causa(interrupcoes: pd.DataFrame) -> pd.DataFrame:
    """Devolve, por ano, a quantidade de interrupções de cada causa, da mais frequente à menos."""
    consideradas = _interrupcoes_consideradas(interrupcoes)
    contagem = consideradas.groupby(["ano", "causa"]).size().rename("quantidade").reset_index()
    return contagem.sort_values(
        ["ano", "quantidade", "causa"], ascending=[True, False, True]
    ).reset_index(drop=True)


def _interrupcoes_consideradas(interrupcoes: pd.DataFrame) -> pd.DataFrame:
    """Filtra as interrupções de 3 minutos ou mais e acrescenta o ano de início."""
    consideradas = interrupcoes[interrupcoes["entra_na_contagem"]]
    return consideradas.assign(ano=consideradas["inicio"].dt.year)


def listar_meses_sem_interrupcoes(
    interrupcoes: pd.DataFrame, sigla_por_conjunto: Mapping[int, str], ultimo_dia: date
) -> list[dict[str, int | str]]:
    """Lista os meses em que uma distribuidora não tem nenhuma interrupção no arquivo.

    Uma distribuidora com milhares de interrupções por mês não passa um mês
    inteiro sem nenhuma: um mês vazio indica que ele falta no arquivo publicado
    (junho de 2025 da Copel, por exemplo). A lista serve para declarar a lacuna
    ao lado dos totais, que ficam abaixo do real nesses anos. Só entram os anos
    em que a distribuidora aparece, do primeiro mês com dados até o último dia.
    """
    consideradas = _interrupcoes_consideradas(interrupcoes)
    meses_com_dados = (
        consideradas.assign(
            sigla_da_distribuidora=consideradas["codigo_do_conjunto"].map(sigla_por_conjunto),
            mes=consideradas["inicio"].dt.month,
        )
        .dropna(subset=["sigla_da_distribuidora"])
        .groupby(["sigla_da_distribuidora", "ano"])["mes"]
        .agg(set)
    )
    lacunas = []
    for (sigla, ano), meses in meses_com_dados.items():
        ultimo_mes = ultimo_dia.month if ano == ultimo_dia.year else MESES_NO_ANO
        lacunas.extend(
            {"sigla_da_distribuidora": sigla, "ano": int(ano), "mes": mes}
            # Antes do primeiro mês com dados a distribuidora pode ainda não existir.
            for mes in range(min(meses), ultimo_mes + 1)
            if mes not in meses
        )
    return sorted(
        lacunas, key=lambda lacuna: (lacuna["ano"], lacuna["mes"], lacuna["sigla_da_distribuidora"])
    )
