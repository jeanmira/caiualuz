"""Clima diário de cada município, combinando as estações que valem para ele."""

from collections.abc import Mapping
from datetime import date

import pandas as pd

from caiualuz.configuracao import LimiaresDeClima
from caiualuz.esquemas import ESQUEMA_DOS_DIAS_CLASSIFICADOS, validar
from caiualuz.juncao.classificacao_do_dia import classificar_dias
from caiualuz.juncao.clima_combinado import combinar_clima_das_estacoes


class ClimaDosMunicipios:
    """Entrega o clima combinado e os dias classificados para uma lista de estações.

    Municípios vizinhos usam as mesmas estações na mesma ordem. O resultado de
    cada combinação é guardado para não refazer a conta centenas de vezes.
    """

    def __init__(
        self,
        clima_por_estacao: Mapping[str, pd.DataFrame],
        limiares: LimiaresDeClima,
        primeiro_dia: date,
        ultimo_dia: date,
    ) -> None:
        """Guarda o clima diário de cada estação e o período a classificar."""
        self._clima_por_estacao = clima_por_estacao
        self._limiares = limiares
        self.primeiro_dia = primeiro_dia
        self.ultimo_dia = ultimo_dia
        self._clima_combinado: dict[tuple[str, ...], pd.DataFrame] = {}
        self._dias_classificados: dict[tuple[str, ...], pd.DataFrame] = {}
        self._dias_medidos: dict[tuple[str, ...], frozenset[date]] = {}

    def combinar(self, codigos_das_estacoes: tuple[str, ...]) -> pd.DataFrame:
        """Clima diário das estações pedidas, na ordem de preferência informada."""
        if codigos_das_estacoes not in self._clima_combinado:
            self._clima_combinado[codigos_das_estacoes] = combinar_clima_das_estacoes(
                [(codigo, self._clima_por_estacao[codigo]) for codigo in codigos_das_estacoes],
                self._limiares,
            )
        return self._clima_combinado[codigos_das_estacoes]

    def classificar(self, codigos_das_estacoes: tuple[str, ...]) -> pd.DataFrame:
        """Dias do período analisado, classificados com os limiares em uso."""
        if codigos_das_estacoes not in self._dias_classificados:
            dias = classificar_dias(
                self.combinar(codigos_das_estacoes),
                self._limiares,
                self.primeiro_dia,
                self.ultimo_dia,
            )
            self._dias_classificados[codigos_das_estacoes] = validar(
                dias, ESQUEMA_DOS_DIAS_CLASSIFICADOS
            )
        return self._dias_classificados[codigos_das_estacoes]

    def listar_dias_medidos(self, codigos_das_estacoes: tuple[str, ...]) -> frozenset[date]:
        """Dias em que ao menos uma das estações mediu o mínimo de horas.

        Não depende dos limiares de chuva e de rajada, ao contrário da escolha da
        estação de cada dia.
        """
        if codigos_das_estacoes not in self._dias_medidos:
            minimo = self._limiares.minimo_de_horas_medidas_por_dia
            self._dias_medidos[codigos_das_estacoes] = frozenset().union(
                *(
                    clima.loc[clima["horas_medidas"] >= minimo, "data"]
                    for clima in map(self._clima_por_estacao.__getitem__, codigos_das_estacoes)
                )
            )
        return self._dias_medidos[codigos_das_estacoes]
