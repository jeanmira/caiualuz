"""Descoberta dos municípios atendidos, com os conjuntos e as estações de cada um."""

import logging
from collections.abc import Mapping
from dataclasses import dataclass

import pandas as pd

from caiualuz.configuracao import Configuracao
from caiualuz.geografia.municipios import Coordenadas, EstacaoProxima, escolher_estacoes_proximas
from caiualuz.juncao.conjuntos_principais import escolher_conjuntos_principais
from caiualuz.limpeza.estacoes import EstacaoMeteorologica
from caiualuz.limpeza.textos import montar_endereco_da_pagina

registro = logging.getLogger(__name__)


@dataclass(frozen=True)
class ConjuntoPrincipal:
    """Conjunto elétrico de um município e a parcela das interrupções dele no conjunto."""

    codigo_do_conjunto: int
    parcela_das_interrupcoes: float


@dataclass(frozen=True)
class MunicipioAtendido:
    """Município que ganha uma página no site."""

    nome: str
    sigla_da_unidade_federativa: str
    endereco_da_pagina: str
    codigo_ibge: str
    conjuntos_principais: tuple[ConjuntoPrincipal, ...]
    # Na ordem de consulta: a primeira é a mais próxima.
    estacoes: tuple[EstacaoProxima, ...]
    # Conjuntos extintos que atendiam o município antes dos principais
    # (veja caiualuz.juncao.conjuntos_antecessores).
    conjuntos_antecessores: tuple[int, ...] = ()

    @property
    def codigos_dos_conjuntos(self) -> tuple[int, ...]:
        """Códigos dos conjuntos principais, do que mais pesa para o que menos pesa."""
        return tuple(conjunto.codigo_do_conjunto for conjunto in self.conjuntos_principais)

    @property
    def codigos_com_antecessores(self) -> tuple[int, ...]:
        """Conjuntos principais e, antes da criação deles, os antecessores."""
        return self.codigos_dos_conjuntos + self.conjuntos_antecessores

    @property
    def codigos_das_estacoes(self) -> tuple[str, ...]:
        """Códigos das estações, na ordem de consulta."""
        return tuple(estacao.codigo_inmet for estacao in self.estacoes)


def descobrir_municipios_atendidos(
    configuracao: Configuracao,
    parcelas_por_conjunto: pd.DataFrame,
    nome_por_municipio: Mapping[str, str],
    centro_por_municipio: Mapping[str, Coordenadas],
    estacoes: tuple[EstacaoMeteorologica, ...],
) -> tuple[MunicipioAtendido, ...]:
    """Monta a lista dos municípios do estado que têm interrupções registradas.

    Um município entra quando é do estado configurado, aparece nos arquivos de
    interrupções e é conhecido pelo IBGE (nome e malha). Os demais são
    registrados em aviso e ficam fora, em vez de ganhar uma página incompleta.

    Raises:
        ValueError: se dois municípios resultarem no mesmo endereço de página.
    """
    codigo_do_estado = configuracao.abrangencia.codigo_ibge_da_unidade_federativa
    conjuntos_por_municipio = escolher_conjuntos_principais(
        parcelas_por_conjunto, configuracao.escolha_de_conjuntos.parcela_minima_das_interrupcoes
    )
    parcela_de_cada_par = parcelas_por_conjunto.set_index(
        ["codigo_ibge_do_municipio", "codigo_do_conjunto"]
    )["parcela"]

    municipios = []
    for codigo_ibge in sorted(conjuntos_por_municipio):
        if not codigo_ibge.startswith(codigo_do_estado):
            continue
        if codigo_ibge not in nome_por_municipio or codigo_ibge not in centro_por_municipio:
            registro.warning(
                "Município %s sem nome ou malha do IBGE; fica sem página.", codigo_ibge
            )
            continue
        nome = nome_por_municipio[codigo_ibge]
        municipios.append(
            MunicipioAtendido(
                nome=nome,
                sigla_da_unidade_federativa=configuracao.abrangencia.sigla_da_unidade_federativa,
                endereco_da_pagina=montar_endereco_da_pagina(nome),
                codigo_ibge=codigo_ibge,
                conjuntos_principais=tuple(
                    ConjuntoPrincipal(codigo, float(parcela_de_cada_par[(codigo_ibge, codigo)]))
                    for codigo in conjuntos_por_municipio[codigo_ibge]
                ),
                estacoes=escolher_estacoes_proximas(
                    centro_por_municipio[codigo_ibge],
                    estacoes,
                    configuracao.escolha_de_estacoes,
                    configuracao.escolha_de_estacoes.definidas_por_municipio.get(codigo_ibge),
                ),
            )
        )
    _exigir_enderecos_de_pagina_unicos(municipios)
    return tuple(municipios)


def _exigir_enderecos_de_pagina_unicos(municipios: list[MunicipioAtendido]) -> None:
    """Impede que duas páginas de município sejam geradas no mesmo endereço."""
    enderecos = [municipio.endereco_da_pagina for municipio in municipios]
    repetidos = sorted({endereco for endereco in enderecos if enderecos.count(endereco) > 1})
    if repetidos:
        raise ValueError(f"Municípios diferentes com o mesmo endereço de página: {repetidos}.")
