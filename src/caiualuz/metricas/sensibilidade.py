"""Análise de sensibilidade dos limiares que definem um dia de clima severo.

Os limiares de chuva e de rajada são escolhas do projeto. Esta análise refaz a
separação entre clima severo e tempo bom com limiares mais baixos e mais altos,
para o leitor ver se o resultado depende da escolha.

A razão entre os dois grupos é calculada de dois jeitos. A agregada soma todas
as localidades e divide; nela, um conjunto elétrico com muitas interrupções e
muitos dias severos puxa o resultado, mesmo que nele o tempo não faça
diferença. A ajustada compara cada localidade com ela mesma: divide as
interrupções dos dias severos pelas que haveria se, em cada localidade, esses
dias tivessem a média dos dias de tempo bom dela.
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
from caiualuz.metricas.meses_ausentes import Mes, retirar_meses

# Colunas que definem com quem cada dia severo é comparado em cada método.
ESTRATOS_DE_CADA_COMPARACAO: dict[str, list[str]] = {
    "agregada": [],
    "conjunto": ["localidade"],
    "conjunto_e_mes": ["localidade", "mes"],
}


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
    # Como ``interrupcoes_por_dia``, contando uma vez as que começaram no mesmo instante.
    instantes_por_dia: pd.Series | None = None
    # Meses que faltam no arquivo da ANEEL ou são de anos sem cobertura mínima.
    meses_fora: frozenset[Mes] = frozenset()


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
        dias = _listar_dias_de_cada_localidade(localidades, limiares, primeiro_dia, ultimo_dia)
        totais = dias.groupby("tipo_de_dia").agg(
            dias=("registro", "size"), interrupcoes=("registro", "sum")
        )
        linha = _montar_linha(totais, limiares, limiares == limiares_em_uso)
        linhas.append(
            {**linha, "razao_ajustada": _calcular_razao(dias, "registro", ["localidade"])}
        )
    return pd.DataFrame(linhas)


def calcular_razao_por_metodo(
    localidades: Sequence[LocalidadeAnalisada],
    limiares: LimiaresDeClima,
    primeiro_dia: date,
    ultimo_dia: date,
) -> pd.DataFrame:
    """Razão entre clima severo e tempo bom conforme o que se conta e com quem se compara.

    Conta cada registro do arquivo ou, no mesmo conjunto, uma vez só os que
    começaram no mesmo instante (aproximação de um evento que atingiu vários
    equipamentos). Compara todos os dias juntos, dentro de cada conjunto, ou
    dentro de cada conjunto e mês do ano.
    """
    dias = _listar_dias_de_cada_localidade(localidades, limiares, primeiro_dia, ultimo_dia)
    return pd.DataFrame(
        [
            {
                "unidade": unidade,
                "comparacao": comparacao,
                "razao": _calcular_razao(dias, unidade, estratos),
            }
            for unidade in ("registro", "instante")
            for comparacao, estratos in ESTRATOS_DE_CADA_COMPARACAO.items()
        ]
    )


def _listar_dias_de_cada_localidade(
    localidades: Sequence[LocalidadeAnalisada],
    limiares: LimiaresDeClima,
    primeiro_dia: date,
    ultimo_dia: date,
) -> pd.DataFrame:
    """Uma linha por dia de cada localidade, com o tipo do dia e as duas contagens."""
    if not localidades:
        raise ValueError("A análise de sensibilidade precisa de ao menos uma localidade.")
    partes = []
    # Municípios vizinhos usam as mesmas estações: cada combinação é classificada uma vez.
    dias_por_estacoes: dict[tuple[str, ...], pd.DataFrame] = {}
    for posicao, localidade in enumerate(localidades):
        codigos = tuple(codigo for codigo, _ in localidade.clima_por_estacao)
        if codigos not in dias_por_estacoes:
            clima = combinar_clima_das_estacoes(localidade.clima_por_estacao, limiares)
            dias_por_estacoes[codigos] = classificar_dias(clima, limiares, primeiro_dia, ultimo_dia)
        dias = _recortar_ao_periodo_da_localidade(dias_por_estacoes[codigos], localidade)
        partes.append(_contar_em_cada_dia(dias, localidade).assign(localidade=posicao))
    return pd.concat(partes, ignore_index=True)


def _contar_em_cada_dia(dias: pd.DataFrame, localidade: LocalidadeAnalisada) -> pd.DataFrame:
    por_dia = localidade.interrupcoes_por_dia
    instantes = por_dia if localidade.instantes_por_dia is None else localidade.instantes_por_dia
    return pd.DataFrame(
        {
            "tipo_de_dia": dias["tipo_de_dia"],
            "mes": pd.to_datetime(dias["data"]).dt.month,
            "registro": dias["data"].map(por_dia).fillna(0),
            "instante": dias["data"].map(instantes).fillna(0),
        }
    )


def _calcular_razao(dias: pd.DataFrame, unidade: str, estratos: list[str]) -> float:
    """Interrupções dos dias severos divididas pelas esperadas com a média dos dias bons.

    A média é a do mesmo estrato; sem estratos, a de todos os dias. Estrato sem
    nenhum dia de tempo bom não tem com o que ser comparado e fica fora.
    """
    chaves = dias[estratos] if estratos else pd.DataFrame({"todos": 0}, index=dias.index)
    colunas = list(chaves.columns)
    tabela = chaves.assign(quantidade=dias[unidade], tipo_de_dia=dias["tipo_de_dia"])
    severos = tabela[tabela["tipo_de_dia"] == CLIMA_SEVERO].groupby(colunas)["quantidade"]
    bons = tabela[tabela["tipo_de_dia"] == TEMPO_BOM].groupby(colunas)["quantidade"]
    comparacao = pd.DataFrame(
        {"registradas": severos.sum(), "dias": severos.size(), "media": bons.mean()}
    ).dropna()
    return _dividir_ou_ausente(
        comparacao["registradas"].sum(), (comparacao["dias"] * comparacao["media"]).sum()
    )


def _recortar_ao_periodo_da_localidade(
    dias: pd.DataFrame, localidade: LocalidadeAnalisada
) -> pd.DataFrame:
    if localidade.primeiro_dia is not None:
        dias = dias[dias["data"] >= localidade.primeiro_dia]
    if localidade.ultimo_dia is not None:
        dias = dias[dias["data"] <= localidade.ultimo_dia]
    return retirar_meses(dias, dias["data"], localidade.meses_fora)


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
