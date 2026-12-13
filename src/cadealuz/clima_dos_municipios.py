"""Clima diário de cada município, combinando as estações que valem para ele."""

from collections.abc import Mapping
from datetime import date

import pandas as pd

from cadealuz.configuracao import LimiaresDeClima
from cadealuz.juncao.classificacao_do_dia import classificar_dias
from cadealuz.juncao.clima_combinado import combinar_clima_das_estacoes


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

    def combinar(self, codigos_das_estacoes: tuple[str, ...]) -> pd.DataFrame:
        """Clima diário das estações pedidas, na ordem de preferência informada."""
        if codigos_das_estacoes not in self._clima_combinado:
            self._clima_combinado[codigos_das_estacoes] = combinar_clima_das_estacoes(
                [(codigo, self._clima_por_estacao[codigo]) for codigo in codigos_das_estacoes],
                self._limiares.minimo_de_horas_medidas_por_dia,
            )
        return self._clima_combinado[codigos_das_estacoes]

    def classificar(self, codigos_das_estacoes: tuple[str, ...]) -> pd.DataFrame:
        """Dias do período analisado, classificados com os limiares em uso."""
        if codigos_das_estacoes not in self._dias_classificados:
            self._dias_classificados[codigos_das_estacoes] = classificar_dias(
                self.combinar(codigos_das_estacoes),
                self._limiares,
                self.primeiro_dia,
                self.ultimo_dia,
            )
        return self._dias_classificados[codigos_das_estacoes]
