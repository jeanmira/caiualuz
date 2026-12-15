"""Leitura e validação do arquivo de configuração do projeto.

O arquivo ``config/projeto.toml`` reúne as escolhas do projeto: qual
distribuidora e qual estado analisar, como escolher os conjuntos elétricos e as
estações meteorológicas de cada município e quais limiares definem um dia de
clima severo. Este módulo transforma o arquivo em objetos imutáveis e
recusa valores sem sentido logo no início, para que um erro de digitação não
vire um número errado no site.
"""

import math
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

QUANTIDADE_DE_DIGITOS_DO_CNPJ = 14
HORAS_EM_UM_DIA = 24
FORMATO_DO_CODIGO_IBGE_DE_MUNICIPIO = re.compile(r"\d{7}")
FORMATO_DO_CODIGO_IBGE_DE_ESTADO = re.compile(r"\d{2}")


@dataclass(frozen=True)
class Distribuidora:
    """Identificação da distribuidora nos arquivos da ANEEL."""

    sigla: str
    nome: str
    cnpj: str
    # O arquivo de autos de infração não informa o estado de cada auto: de uma
    # distribuidora que também atua em outros estados, um auto pode tratar de
    # fatos de fora do estado analisado.
    atua_somente_no_estado: bool = True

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
    # Fração mínima dos dias de um ano com medição para o ano entrar na comparação.
    cobertura_minima_por_ano: float = 0.0


@dataclass(frozen=True)
class Abrangencia:
    """Estado cujos municípios ganham página."""

    sigla_da_unidade_federativa: str
    codigo_ibge_da_unidade_federativa: str


@dataclass(frozen=True)
class EscolhaDeConjuntos:
    """Regra que define quais conjuntos elétricos representam cada município."""

    parcela_minima_das_interrupcoes: float


@dataclass(frozen=True)
class EscolhaDeEstacoes:
    """Regra que define quais estações meteorológicas valem para cada município."""

    # Estados cujas estações entram na escolha (o analisado e os vizinhos).
    unidades_federativas: tuple[str, ...]
    quantidade_maxima_por_municipio: int
    distancia_maxima_em_quilometros: float
    # Código IBGE do município -> códigos das estações, na ordem de preferência.
    definidas_por_municipio: Mapping[str, tuple[str, ...]]


@dataclass(frozen=True)
class AnaliseDeSensibilidade:
    """Limiares alternativos com que a separação por clima é refeita."""

    limiares_de_chuva_em_milimetros_por_dia: tuple[float, ...]
    limiares_de_rajada_em_quilometros_por_hora: tuple[float, ...]
    coberturas_minimas_por_ano: tuple[float, ...]


@dataclass(frozen=True)
class BaseGeografica:
    """Arquivo da BDGD de uma distribuidora, de onde sai o contorno dos conjuntos elétricos."""

    sigla_da_distribuidora: str
    identificador_do_arquivo: str
    data_base: date


@dataclass(frozen=True)
class Configuracao:
    """Todas as escolhas do projeto lidas do arquivo de configuração."""

    distribuidoras: tuple[Distribuidora, ...]
    abrangencia: Abrangencia
    primeiro_ano: int
    limiares_de_clima: LimiaresDeClima
    escolha_de_conjuntos: EscolhaDeConjuntos
    escolha_de_estacoes: EscolhaDeEstacoes
    analise_de_sensibilidade: AnaliseDeSensibilidade
    bases_geograficas: tuple[BaseGeografica, ...]
    agentes_fiscalizadores_dos_autos: tuple[str, ...] = ("ANEEL",)

    @property
    def cnpjs_numericos(self) -> tuple[int, ...]:
        """CNPJs de todas as distribuidoras, no formato usado para filtrar os arquivos."""
        return tuple(distribuidora.cnpj_numerico for distribuidora in self.distribuidoras)

    @property
    def sigla_por_cnpj_dos_autos_do_estado(self) -> dict[int, str]:
        """Distribuidoras cujos autos de infração são, com certeza, do estado analisado."""
        return {
            distribuidora.cnpj_numerico: distribuidora.sigla
            for distribuidora in self.distribuidoras
            if distribuidora.atua_somente_no_estado
        }

    @property
    def sigla_por_cnpj_numerico(self) -> dict[int, str]:
        """Sigla de cada distribuidora, a partir do CNPJ que aparece nos arquivos."""
        return {
            distribuidora.cnpj_numerico: distribuidora.sigla
            for distribuidora in self.distribuidoras
        }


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
            distribuidoras=_montar_distribuidoras(conteudo["distribuidoras"]),
            primeiro_ano=int(conteudo["periodo"]["primeiro_ano"]),
            limiares_de_clima=_montar_limiares_de_clima(conteudo["clima"]),
            abrangencia=_montar_abrangencia(conteudo["abrangencia"]),
            escolha_de_conjuntos=_montar_escolha_de_conjuntos(conteudo["conjuntos_por_municipio"]),
            escolha_de_estacoes=_montar_escolha_de_estacoes(conteudo["estacoes_meteorologicas"]),
            analise_de_sensibilidade=_montar_analise_de_sensibilidade(
                conteudo["analise_de_sensibilidade"]
            ),
            bases_geograficas=tuple(
                _montar_base_geografica(dados) for dados in conteudo["bases_geograficas"]
            ),
            agentes_fiscalizadores_dos_autos=_montar_agentes_fiscalizadores(
                conteudo.get("autos_de_infracao", {}).get(
                    "agentes_fiscalizadores_aceitos", ["ANEEL"]
                )
            ),
        )
    except KeyError as campo_ausente:
        raise ValueError(
            f"Falta o campo {campo_ausente.args[0]!r} em {caminho_do_arquivo.name}."
        ) from campo_ausente
    return configuracao


def _montar_agentes_fiscalizadores(valor: Any) -> tuple[str, ...]:
    """Siglas dos órgãos cujos autos de infração entram, padronizadas em maiúsculas.

    Um texto solto em vez de lista seria lido letra por letra, e uma lista
    vazia tiraria todos os autos sem aviso: os dois casos são recusados.
    """
    siglas = tuple(str(sigla).strip().upper() for sigla in valor) if isinstance(valor, list) else ()
    if not siglas or not all(siglas):
        raise ValueError(
            "agentes_fiscalizadores_aceitos deve ser uma lista com ao menos uma sigla, "
            'por exemplo ["ANEEL"].'
        )
    return siglas


def _montar_distribuidoras(lista: Any) -> tuple[Distribuidora, ...]:
    if not isinstance(lista, list) or not lista:
        raise ValueError("A configuração precisa de ao menos um bloco [[distribuidoras]].")
    distribuidoras = tuple(_montar_distribuidora(dados) for dados in lista)
    cnpjs = [distribuidora.cnpj for distribuidora in distribuidoras]
    if len(cnpjs) != len(set(cnpjs)):
        raise ValueError("Há um CNPJ repetido entre as distribuidoras configuradas.")
    return distribuidoras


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
    return Distribuidora(
        sigla=str(dados["sigla"]),
        nome=str(dados["nome"]),
        cnpj=cnpj,
        atua_somente_no_estado=bool(dados.get("atua_somente_no_estado", True)),
    )


def _montar_limiares_de_clima(dados: dict[str, Any]) -> LimiaresDeClima:
    limiares = LimiaresDeClima(
        rajada_em_quilometros_por_hora=float(dados["limiar_de_rajada_em_quilometros_por_hora"]),
        chuva_em_milimetros_por_dia=float(dados["limiar_de_chuva_em_milimetros_por_dia"]),
        minimo_de_horas_medidas_por_dia=int(dados["minimo_de_horas_medidas_por_dia"]),
        cobertura_minima_por_ano=_ler_fracao(dados["cobertura_minima_por_ano"]),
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


def _ler_fracao(valor: object) -> float:
    fracao = float(str(valor))
    if not 0 <= fracao <= 1:
        raise ValueError(f"A cobertura mínima deve ficar entre 0 e 1; valor recebido: {valor!r}.")
    return fracao


def _montar_abrangencia(dados: dict[str, Any]) -> Abrangencia:
    codigo = str(dados["codigo_ibge_da_unidade_federativa"])
    _validar_formato("codigo_ibge_da_unidade_federativa", codigo, FORMATO_DO_CODIGO_IBGE_DE_ESTADO)
    return Abrangencia(
        sigla_da_unidade_federativa=str(dados["sigla_da_unidade_federativa"]),
        codigo_ibge_da_unidade_federativa=codigo,
    )


def _montar_escolha_de_conjuntos(dados: dict[str, Any]) -> EscolhaDeConjuntos:
    parcela = float(dados["parcela_minima_das_interrupcoes"])
    if not 0 < parcela <= 1:
        raise ValueError("parcela_minima_das_interrupcoes deve ser maior que 0 e no máximo 1.")
    return EscolhaDeConjuntos(parcela_minima_das_interrupcoes=parcela)


def _montar_escolha_de_estacoes(dados: dict[str, Any]) -> EscolhaDeEstacoes:
    quantidade_maxima = int(dados["quantidade_maxima_por_municipio"])
    distancia_maxima = float(dados["distancia_maxima_em_quilometros"])
    if quantidade_maxima < 1:
        raise ValueError("quantidade_maxima_por_municipio deve ser pelo menos 1.")
    if not (math.isfinite(distancia_maxima) and distancia_maxima > 0):
        raise ValueError("distancia_maxima_em_quilometros deve ser um número maior que zero.")
    unidades_federativas = tuple(str(sigla).upper() for sigla in dados["unidades_federativas"])
    if not unidades_federativas:
        raise ValueError("unidades_federativas das estações não pode ser vazia.")
    return EscolhaDeEstacoes(
        unidades_federativas=unidades_federativas,
        quantidade_maxima_por_municipio=quantidade_maxima,
        distancia_maxima_em_quilometros=distancia_maxima,
        definidas_por_municipio=_montar_estacoes_definidas(
            dados.get("definidas_por_municipio", {})
        ),
    )


def _montar_estacoes_definidas(dados: dict[str, Any]) -> dict[str, tuple[str, ...]]:
    estacoes_definidas = {}
    for codigo_ibge, codigos_das_estacoes in dados.items():
        codigo_valido = FORMATO_DO_CODIGO_IBGE_DE_MUNICIPIO.fullmatch(codigo_ibge)
        lista_valida = isinstance(codigos_das_estacoes, list) and codigos_das_estacoes
        if not (codigo_valido and lista_valida):
            raise ValueError(
                "Em definidas_por_municipio, cada linha deve ter um código IBGE de 7 dígitos "
                f"e uma lista de estações; linha recebida: {codigo_ibge!r}."
            )
        estacoes_definidas[codigo_ibge] = tuple(str(codigo) for codigo in codigos_das_estacoes)
    return estacoes_definidas


def _montar_analise_de_sensibilidade(dados: dict[str, Any]) -> AnaliseDeSensibilidade:
    analise = AnaliseDeSensibilidade(
        limiares_de_chuva_em_milimetros_por_dia=_converter_em_limiares(
            dados["limiares_de_chuva_em_milimetros_por_dia"]
        ),
        limiares_de_rajada_em_quilometros_por_hora=_converter_em_limiares(
            dados["limiares_de_rajada_em_quilometros_por_hora"]
        ),
        coberturas_minimas_por_ano=tuple(
            _ler_fracao(valor) for valor in dados["coberturas_minimas_por_ano"]
        ),
    )
    return analise


def _montar_base_geografica(dados: dict[str, Any]) -> BaseGeografica:
    data_base = dados["data_base"]
    if not isinstance(data_base, date):
        raise ValueError("data_base deve ser uma data no formato AAAA-MM-DD, sem aspas.")
    return BaseGeografica(
        sigla_da_distribuidora=str(dados["sigla_da_distribuidora"]),
        identificador_do_arquivo=str(dados["identificador_do_arquivo"]),
        data_base=data_base,
    )


def _converter_em_limiares(valores: Any) -> tuple[float, ...]:
    limiares_validos = isinstance(valores, list) and valores
    if not limiares_validos or any(not (float(valor) > 0) for valor in valores):
        raise ValueError(
            "Em analise_de_sensibilidade, cada lista precisa de ao menos um limiar maior que zero."
        )
    return tuple(float(valor) for valor in valores)


def _validar_formato(nome_do_campo: str, valor: str, formato: re.Pattern[str]) -> None:
    if not formato.fullmatch(valor):
        raise ValueError(f"Valor inválido para {nome_do_campo}: {valor!r}.")
