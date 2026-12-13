"""Leitura e validação do arquivo de configuração do projeto.

O arquivo ``config/projeto.toml`` reúne as escolhas do projeto: qual
distribuidora analisar, quais municípios têm página e quais limiares definem um
dia de clima severo. Este módulo transforma o arquivo em objetos imutáveis e
recusa valores sem sentido logo no início, para que um erro de digitação não
vire um número errado no site.
"""

import math
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

QUANTIDADE_DE_DIGITOS_DO_CNPJ = 14
HORAS_EM_UM_DIA = 24
FORMATO_DO_CODIGO_IBGE_DE_MUNICIPIO = re.compile(r"\d{7}")
# O endereço vira nome de pasta e trecho de URL: só letras minúsculas,
# números e hífen, para não permitir barras nem "..".
FORMATO_DO_ENDERECO_DA_PAGINA = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


@dataclass(frozen=True)
class Distribuidora:
    """Identificação da distribuidora nos arquivos da ANEEL."""

    sigla: str
    cnpj: str

    @property
    def cnpj_numerico(self) -> int:
        """CNPJ como número inteiro.

        Parte dos arquivos da ANEEL guarda o CNPJ como número, o que elimina o
        zero inicial; é nesse formato que os filtros precisam comparar.
        """
        return int(self.cnpj)


@dataclass(frozen=True)
class LimiaresDeClima:
    """Valores a partir dos quais um dia é classificado como clima severo."""

    rajada_em_quilometros_por_hora: float
    chuva_em_milimetros_por_dia: float
    minimo_de_horas_medidas_por_dia: int


@dataclass(frozen=True)
class EstacaoMeteorologica:
    """Estação automática do INMET usada para descrever o clima de um município."""

    codigo_inmet: str
    nome: str
    distancia_em_quilometros: float


@dataclass(frozen=True)
class Municipio:
    """Município que recebe uma página no site."""

    nome: str
    sigla_da_unidade_federativa: str
    endereco_da_pagina: str
    codigo_ibge: str
    conjuntos_principais: tuple[int, ...]
    estacao_meteorologica: EstacaoMeteorologica


@dataclass(frozen=True)
class Configuracao:
    """Todas as escolhas do projeto lidas do arquivo de configuração."""

    distribuidora: Distribuidora
    primeiro_ano: int
    limiares_de_clima: LimiaresDeClima
    municipios: tuple[Municipio, ...]


def carregar_configuracao(caminho_do_arquivo: Path) -> Configuracao:
    """Lê o arquivo TOML e devolve a configuração validada.

    Raises:
        FileNotFoundError: se o arquivo não existir.
        ValueError: se algum valor for inválido.
    """
    with caminho_do_arquivo.open("rb") as arquivo:
        conteudo = tomllib.load(arquivo)

    try:
        configuracao = Configuracao(
            distribuidora=_montar_distribuidora(conteudo["distribuidora"]),
            primeiro_ano=int(conteudo["periodo"]["primeiro_ano"]),
            limiares_de_clima=_montar_limiares_de_clima(conteudo["clima"]),
            municipios=tuple(_montar_municipio(dados) for dados in conteudo["municipios"]),
        )
    except KeyError as campo_ausente:
        raise ValueError(
            f"Falta o campo {campo_ausente.args[0]!r} em {caminho_do_arquivo.name}."
        ) from campo_ausente
    _validar_enderecos_de_pagina_unicos(configuracao.municipios)
    return configuracao


def _montar_distribuidora(dados: dict[str, Any]) -> Distribuidora:
    if not isinstance(dados["cnpj"], str):
        # Um número em TOML não pode começar com zero, então o CNPJ perderia o
        # primeiro dígito sem que ninguém percebesse.
        raise ValueError("Escreva o CNPJ entre aspas, para manter o zero inicial.")
    cnpj = dados["cnpj"]
    apenas_digitos = cnpj.isascii() and cnpj.isdigit()
    if not (apenas_digitos and len(cnpj) == QUANTIDADE_DE_DIGITOS_DO_CNPJ):
        raise ValueError(
            f"O CNPJ da distribuidora deve ter {QUANTIDADE_DE_DIGITOS_DO_CNPJ} dígitos, "
            f"sem pontuação; valor recebido: {cnpj!r}."
        )
    return Distribuidora(sigla=str(dados["sigla"]), cnpj=cnpj)


def _montar_limiares_de_clima(dados: dict[str, Any]) -> LimiaresDeClima:
    limiares = LimiaresDeClima(
        rajada_em_quilometros_por_hora=float(dados["limiar_de_rajada_em_quilometros_por_hora"]),
        chuva_em_milimetros_por_dia=float(dados["limiar_de_chuva_em_milimetros_por_dia"]),
        minimo_de_horas_medidas_por_dia=int(dados["minimo_de_horas_medidas_por_dia"]),
    )
    valores_que_devem_ser_positivos = (
        limiares.rajada_em_quilometros_por_hora,
        limiares.chuva_em_milimetros_por_dia,
        limiares.minimo_de_horas_medidas_por_dia,
    )
    # "not (valor > 0)" também recusa nan, que passaria por "valor <= 0".
    if any(not (math.isfinite(valor) and valor > 0) for valor in valores_que_devem_ser_positivos):
        raise ValueError("Todo limiar de clima deve ser um número maior que zero.")
    if limiares.minimo_de_horas_medidas_por_dia > HORAS_EM_UM_DIA:
        raise ValueError(f"minimo_de_horas_medidas_por_dia não pode passar de {HORAS_EM_UM_DIA}.")
    return limiares


def _montar_municipio(dados: dict[str, Any]) -> Municipio:
    if not isinstance(dados["conjuntos_principais"], list) or not dados["conjuntos_principais"]:
        raise ValueError(
            f"O município {dados['nome']!r} precisa de uma lista com ao menos um código "
            "em conjuntos_principais."
        )
    conjuntos_principais = tuple(int(codigo) for codigo in dados["conjuntos_principais"])
    _validar_formato(
        "endereco_da_pagina", str(dados["endereco_da_pagina"]), FORMATO_DO_ENDERECO_DA_PAGINA
    )
    _validar_formato("codigo_ibge", str(dados["codigo_ibge"]), FORMATO_DO_CODIGO_IBGE_DE_MUNICIPIO)
    return Municipio(
        nome=str(dados["nome"]),
        sigla_da_unidade_federativa=str(dados["sigla_da_unidade_federativa"]),
        endereco_da_pagina=str(dados["endereco_da_pagina"]),
        codigo_ibge=str(dados["codigo_ibge"]),
        conjuntos_principais=conjuntos_principais,
        estacao_meteorologica=_montar_estacao_meteorologica(dados["estacao_meteorologica"]),
    )


def _validar_formato(nome_do_campo: str, valor: str, formato: re.Pattern[str]) -> None:
    if not formato.fullmatch(valor):
        raise ValueError(f"Valor inválido para {nome_do_campo}: {valor!r}.")


def _montar_estacao_meteorologica(dados: dict[str, Any]) -> EstacaoMeteorologica:
    return EstacaoMeteorologica(
        codigo_inmet=str(dados["codigo_inmet"]),
        nome=str(dados["nome"]),
        distancia_em_quilometros=float(dados["distancia_em_quilometros"]),
    )


def _validar_enderecos_de_pagina_unicos(municipios: tuple[Municipio, ...]) -> None:
    """Impede que duas páginas de município sejam geradas no mesmo endereço."""
    enderecos = [municipio.endereco_da_pagina for municipio in municipios]
    if len(enderecos) != len(set(enderecos)):
        raise ValueError("Cada município precisa de um endereco_da_pagina diferente.")
