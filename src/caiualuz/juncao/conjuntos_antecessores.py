"""Conjuntos extintos que contam o período anterior aos conjuntos atuais de um município.

Quando a distribuidora redivide a rede (vários conjuntos da Copel surgem em
janeiro de 2022), os conjuntos antigos deixam de ter dados publicados e os
novos começam do zero. A ligação oficial da ANEEL entre conjunto e município
(indqual-municipio) continua listando os antigos; é ela que diz quais
conjuntos extintos atendiam o município antes dos atuais.
"""

from collections.abc import Collection, Mapping
from datetime import date


def encontrar_conjuntos_antecessores(
    codigo_ibge: str,
    conjuntos_atuais: tuple[int, ...],
    codigos_ibge_por_conjunto: Mapping[int, Collection[str]],
    inicio_de_cada_conjunto: Mapping[int, date],
    fim_de_cada_conjunto: Mapping[int, date],
) -> tuple[int, ...]:
    """Conjuntos ligados ao município que terminaram antes de o mais antigo dos atuais começar.

    Sem a data de início de algum conjunto atual, não há como saber o que veio
    antes, e nenhum antecessor é atribuído (melhor faltar do que inventar).
    """
    if not conjuntos_atuais or any(c not in inicio_de_cada_conjunto for c in conjuntos_atuais):
        return ()
    inicio_dos_atuais = min(inicio_de_cada_conjunto[codigo] for codigo in conjuntos_atuais)
    return tuple(
        sorted(
            codigo
            for codigo, municipios in codigos_ibge_por_conjunto.items()
            if codigo_ibge in municipios
            and codigo not in conjuntos_atuais
            and codigo in fim_de_cada_conjunto
            and fim_de_cada_conjunto[codigo] < inicio_dos_atuais
        )
    )
