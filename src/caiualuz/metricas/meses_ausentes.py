"""Meses que faltam no arquivo de interrupções, retirados da comparação com o clima.

Um mês que a ANEEL não publicou não é um mês sem interrupções. Se os dias dele
contassem, entrariam como dias com zero interrupções e baixariam as
interrupções por dia do tipo de tempo que mais ocorreu naquele mês.
"""

from collections.abc import Collection, Iterable, Mapping

import pandas as pd

Mes = tuple[int, int]


def agrupar_meses_por_distribuidora(
    lacunas: Iterable[Mapping[str, int | str]],
) -> dict[str, frozenset[Mes]]:
    """Meses ausentes (ano e mês) de cada distribuidora, pela sigla.

    Args:
        lacunas: saída de ``listar_meses_sem_interrupcoes``.
    """
    meses: dict[str, set[Mes]] = {}
    for lacuna in lacunas:
        sigla = str(lacuna["sigla_da_distribuidora"])
        meses.setdefault(sigla, set()).add((int(lacuna["ano"]), int(lacuna["mes"])))
    return {sigla: frozenset(conjunto_de_meses) for sigla, conjunto_de_meses in meses.items()}


def retirar_meses(tabela: pd.DataFrame, datas: pd.Series, meses: Collection[Mes]) -> pd.DataFrame:
    """Linhas da tabela cuja data não cai em nenhum dos meses.

    Args:
        tabela: dias ou interrupções.
        datas: a data de cada linha da tabela, na mesma ordem.
        meses: pares de ano e mês a retirar.
    """
    if not meses:
        return tabela
    datas = pd.to_datetime(datas)
    cai_num_dos_meses = pd.Series(False, index=tabela.index)
    for ano, mes in meses:
        cai_num_dos_meses |= (datas.dt.year == ano) & (datas.dt.month == mes)
    return tabela[~cai_num_dos_meses]
