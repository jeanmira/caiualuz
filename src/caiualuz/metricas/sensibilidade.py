"""Análise de sensibilidade dos limiares que definem um dia de clima severo.

Os limiares de chuva e de rajada são escolhas do projeto. Esta análise refaz a
separação entre clima severo e tempo bom com limiares mais baixos e mais altos,
para o leitor ver se o resultado depende da escolha.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from itertools import product

import pandas as pd

from caiualuz.configuracao import LimiaresDeClima
from caiualuz.juncao.classificacao_do_dia import (
    CLIMA_SEVERO,
    SEM_DADO_METEOROLOGICO,
    TEMPO_BOM,
    classificar_dias,
)
from caiualuz.juncao.clima_combinado import combinar_clima_das_estacoes


@dataclass(frozen=True)
class LocalidadeAnalisada:
    """Estações de um município e suas interrupções não programadas por dia.

    Guarda o clima de cada estação, e não o clima já combinado: a escolha da
    estação de cada dia depende dos limiares (vale a que registrou chuva ou
    vento acima deles), e cada cenário da análise tem os seus.
    """

    # Código e clima diário de cada estação, da mais próxima para a mais distante.
    clima_por_estacao: tuple[tuple[str, pd.DataFrame], ...]
    # Índice: data de início. Valor: quantas interrupções começaram no dia.
    interrupcoes_por_dia: pd.Series
    # Primeiro dia em que a localidade existe (o conjunto mais antigo dela);
    # sem ele, vale o primeiro dia do período analisado.
    primeiro_dia: date | None = None
    # Último dia em que a localidade existe (um conjunto extinto para de contar).
    ultimo_dia: date | None = None


def analisar_sensibilidade(
    localidades: Sequence[LocalidadeAnalisada],
    limiares_em_uso: LimiaresDeClima,
    limiares_de_chuva: Iterable[float],
    limiares_de_rajada: Iterable[float],
    primeiro_dia: date,
    ultimo_dia: date,
) -> pd.DataFrame:
    """Devolve uma linha por combinação de limiares, somando todas as localidades.

    Os dias são "dias de município": um mesmo dia do calendário conta uma vez
    para cada localidade, com o tipo que teve nela.
    """
    linhas = []
    for chuva, rajada in product(limiares_de_chuva, limiares_de_rajada):
        limiares = replace(
            limiares_em_uso,
            chuva_em_milimetros_por_dia=chuva,
            rajada_em_quilometros_por_hora=rajada,
        )
        totais = _somar_dias_e_interrupcoes(localidades, limiares, primeiro_dia, ultimo_dia)
        linhas.append(_montar_linha(totais, limiares, limiares == limiares_em_uso))
    return pd.DataFrame(linhas)


def _somar_dias_e_interrupcoes(
    localidades: Sequence[LocalidadeAnalisada],
    limiares: LimiaresDeClima,
    primeiro_dia: date,
    ultimo_dia: date,
) -> pd.DataFrame:
    """Soma, por tipo de dia, os dias e as interrupções de todas as localidades."""
    if not localidades:
        raise ValueError("A análise de sensibilidade precisa de ao menos uma localidade.")
    totais_por_localidade = []
    # Municípios vizinhos usam as mesmas estações: cada combinação é classificada uma vez.
    dias_por_estacoes: dict[tuple[str, ...], pd.DataFrame] = {}
    for localidade in localidades:
        codigos = tuple(codigo for codigo, _ in localidade.clima_por_estacao)
        if codigos not in dias_por_estacoes:
            clima = combinar_clima_das_estacoes(localidade.clima_por_estacao, limiares)
            dias_por_estacoes[codigos] = classificar_dias(clima, limiares, primeiro_dia, ultimo_dia)
        dias = dias_por_estacoes[codigos]
        dias = _recortar_ao_periodo_da_localidade(dias, localidade)
        interrupcoes = dias["data"].map(localidade.interrupcoes_por_dia).fillna(0)
        totais_por_localidade.append(
            pd.DataFrame({"dias": 1, "interrupcoes": interrupcoes})
            .groupby(dias["tipo_de_dia"])
            .sum()
        )
    return pd.concat(totais_por_localidade).groupby(level=0).sum()


def _recortar_ao_periodo_da_localidade(
    dias: pd.DataFrame, localidade: LocalidadeAnalisada
) -> pd.DataFrame:
    if localidade.primeiro_dia is not None:
        dias = dias[dias["data"] >= localidade.primeiro_dia]
    if localidade.ultimo_dia is not None:
        dias = dias[dias["data"] <= localidade.ultimo_dia]
    return dias


def _montar_linha(totais: pd.DataFrame, limiares: LimiaresDeClima, em_uso: bool) -> dict:
    def total(tipo_de_dia: str, coluna: str) -> int:
        return int(totais[coluna].get(tipo_de_dia, 0))

    dias_severos = total(CLIMA_SEVERO, "dias")
    dias_bons = total(TEMPO_BOM, "dias")
    interrupcoes_em_severo = total(CLIMA_SEVERO, "interrupcoes")
    interrupcoes_em_tempo_bom = total(TEMPO_BOM, "interrupcoes")
    por_dia_em_severo = _dividir_ou_ausente(interrupcoes_em_severo, dias_severos)
    por_dia_em_tempo_bom = _dividir_ou_ausente(interrupcoes_em_tempo_bom, dias_bons)
    classificadas = interrupcoes_em_severo + interrupcoes_em_tempo_bom
    return {
        "chuva_em_milimetros_por_dia": limiares.chuva_em_milimetros_por_dia,
        "rajada_em_quilometros_por_hora": limiares.rajada_em_quilometros_por_hora,
        "limiares_em_uso": em_uso,
        "dias_de_clima_severo": dias_severos,
        "dias_de_tempo_bom": dias_bons,
        "dias_sem_dado": total(SEM_DADO_METEOROLOGICO, "dias"),
        "interrupcoes_em_clima_severo": interrupcoes_em_severo,
        "interrupcoes_em_tempo_bom": interrupcoes_em_tempo_bom,
        "interrupcoes_por_dia_em_clima_severo": por_dia_em_severo,
        "interrupcoes_por_dia_em_tempo_bom": por_dia_em_tempo_bom,
        "razao_entre_clima_severo_e_tempo_bom": (
            por_dia_em_severo / por_dia_em_tempo_bom if por_dia_em_tempo_bom else float("nan")
        ),
        "percentual_em_tempo_bom": 100
        * _dividir_ou_ausente(interrupcoes_em_tempo_bom, classificadas),
    }


def _dividir_ou_ausente(numerador: float, denominador: float) -> float:
    return numerador / denominador if denominador else float("nan")
