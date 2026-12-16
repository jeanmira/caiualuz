"""Unificação dos dois formatos em que a ANEEL publica as interrupções.

Até 2025 cada linha traz o conjunto elétrico, um código numérico de expurgo e
o fato gerador em um único texto (``ORIGEM-TIPO-CAUSA-DETALHE``). A partir de
2026 o arquivo traz também o município, descreve o expurgo por extenso, separa
o fato gerador em quatro colunas e guarda tudo como texto.

Este módulo converte os dois formatos para as mesmas colunas, de modo que o
resto do pipeline não precise saber de qual ano veio cada linha.
"""

import logging
import re
from collections.abc import Collection, Iterable
from pathlib import Path
from typing import Literal

import pandas as pd

from caiualuz.esquemas import (
    ESQUEMA_DAS_INTERRUPCOES_BRUTAS_A_PARTIR_DE_2026,
    ESQUEMA_DAS_INTERRUPCOES_BRUTAS_ATE_2025,
    ESQUEMA_DAS_INTERRUPCOES_PADRONIZADAS,
    validar,
)
from caiualuz.limpeza.arquivos_da_aneel import (
    ler_parquet_das_distribuidoras,
    listar_colunas_do_parquet,
)
from caiualuz.limpeza.textos import (
    padronizar_nome_proprio,
    remover_acentos_e_passar_para_maiusculas,
)
from caiualuz.limpeza.valores_reconhecidos import (
    FRACAO_MAXIMA_DE_CAUSAS_NAO_RECONHECIDAS,
    QUANTIDADE_MINIMA_DE_LINHAS,
    exigir_valores_reconhecidos,
)

registro = logging.getLogger(__name__)

TIPO_PROGRAMADA = "PROGRAMADA"
TIPOS_CONHECIDOS = {TIPO_PROGRAMADA, "NAO PROGRAMADA", "NAO-PROGRAMADA"}

Esquema = Literal["ate_2025", "a_partir_de_2026"]
# Primeiro ano do formato novo do arquivo de interrupções. O site usa o mesmo
# valor (site/src/dados/anos_parciais.ts) para separar esse ano das comparações.
PRIMEIRO_ANO_DO_FORMATO_NOVO = 2026
# Um arquivo anual pode trazer algumas linhas iniciadas no fim do ano anterior.
FRACAO_MAXIMA_DE_ANO_ANTERIOR = 0.01

# Pelas regras da ANEEL (PRODIST, Módulo 8), só interrupções com duração igual
# ou superior a 3 minutos entram no cálculo do DEC e do FEC.
DURACAO_MINIMA_EM_MINUTOS = 3.0

COLUNAS_QUE_SO_EXISTEM_ATE_2025 = {"IdeConjuntoUnidadeConsumidora", "DscFatoGeradorInterrupcao"}
COLUNAS_QUE_SO_EXISTEM_A_PARTIR_DE_2026 = {"CodConjUnidadeConsumidora", "DscFatoGeradorCausa"}

COLUNA_DO_CNPJ_POR_ESQUEMA: dict[Esquema, str] = {
    "ate_2025": "NumCPFCNPJ",
    "a_partir_de_2026": "NumCNPJDistribuidora",
}
ESQUEMA_BRUTO_DE_CADA_FORMATO = {
    "ate_2025": ESQUEMA_DAS_INTERRUPCOES_BRUTAS_ATE_2025,
    "a_partir_de_2026": ESQUEMA_DAS_INTERRUPCOES_BRUTAS_A_PARTIR_DE_2026,
}

COLUNAS_DE_TEXTO_REPETIDO = [
    "nome_do_conjunto",
    "codigo_ibge_do_municipio",
    "causa",
    "motivo_do_expurgo",
]
_SEPARADOR_DO_FATO_GERADOR = r"\s*[-;/]?\s*"
PADRAO_DO_FATO_GERADOR = re.compile(
    # Algumas linhas começam com símbolos ("***INTERNA-..."); eles são ignorados.
    r"^\W*(?:INTERN|EXTERN)[AO]"
    + _SEPARADOR_DO_FATO_GERADOR
    + r"(?:NAO[\s-]*)?PROGRAMADA"
    + _SEPARADOR_DO_FATO_GERADOR
    # "NAO-CLASSIFICADA": o hífen depois de NAO faz parte da causa, não a separa.
    + r"(?P<causa>(?:NAO-)?[^-;/]*[^-;/\s])"
)
CAUSA_QUANDO_NAO_INFORMADA = "Não classificada"
# Manutenção e alteração não levam "programada" no rótulo: no formato de 2026
# há manutenção não programada, e o tipo já fica na coluna ``programada``.
ROTULOS_DAS_CAUSAS = {
    "MEIO AMBIENTE": "Meio ambiente",
    "PROPRIAS DO SISTEMA": "Próprias do sistema",
    "PROPRIAS SISTEMA": "Próprias do sistema",
    "TERCEIROS": "Terceiros",
    "FALHA OPERACIONAL": "Falha operacional",
    "MANUTENCAO": "Manutenção",
    "ALTERACAO": "Alteração",
    "ALIVIO DE CARGA": "Alívio de carga",
    "ORIGEM EXTERNA E TIPO PROGRAMADA": "Origem externa",
    "NAO CLASSIFICADA": CAUSA_QUANDO_NAO_INFORMADA,
}

# Códigos do dicionário de dados publicado pela ANEEL para os arquivos até 2025.
ROTULOS_DOS_CODIGOS_DE_EXPURGO = {
    0: "Sem expurgo",
    1: "Falha na unidade consumidora",
    2: "Obra de interesse do consumidor",
    3: "Situação de emergência",
    4: "Suspensão prevista em regulamentação",
    5: "Racionamento",
    6: "Dia crítico",
    7: "Alívio de carga solicitado pelo ONS",
    8: "Origem externa à distribuição",
}
# A partir de 2026 o motivo vem por extenso. Cada trecho abaixo, já sem acentos
# e em maiúsculas, identifica o mesmo motivo dos códigos antigos.
TRECHOS_QUE_IDENTIFICAM_O_EXPURGO = (
    ("NAO HOUVE", 0),
    ("FALHA NAS INSTALACOES", 1),
    ("OBRAS DE INTERESSE", 2),
    ("EMERGENCIA", 3),
    ("SUSPENSAO", 4),
    ("RACIONAMENTO", 5),
    ("DIA CRITICO", 6),
    ("ONS", 7),
    ("EXTERNA", 8),
)
EXPURGO_NAO_RECONHECIDO = "Outro motivo"

COLUNAS_PADRONIZADAS = [
    "identificador_da_interrupcao",
    "cnpj_da_distribuidora",
    "codigo_do_conjunto",
    "nome_do_conjunto",
    "codigo_ibge_do_municipio",
    "inicio",
    "fim",
    "duracao_em_minutos",
    "programada",
    "causa",
    "motivo_do_expurgo",
    "unidades_consumidoras_atingidas",
    "entra_na_contagem",
]


class EsquemaDesconhecido(ValueError):
    """As colunas do arquivo não correspondem a nenhum formato conhecido."""


def identificar_esquema(colunas: Iterable[str]) -> Esquema:
    """Descobre o formato do arquivo pelas colunas, e não pelo ano no nome.

    Raises:
        EsquemaDesconhecido: se as colunas não forem de nenhum dos dois
            formatos. A mensagem lista as colunas recebidas, para facilitar a
            adaptação quando a ANEEL mudar o arquivo outra vez.
    """
    colunas_recebidas = set(colunas)
    if colunas_recebidas >= COLUNAS_QUE_SO_EXISTEM_ATE_2025:
        return "ate_2025"
    if colunas_recebidas >= COLUNAS_QUE_SO_EXISTEM_A_PARTIR_DE_2026:
        return "a_partir_de_2026"
    raise EsquemaDesconhecido(
        "Formato de interrupções não reconhecido. Colunas recebidas: "
        + ", ".join(sorted(colunas_recebidas))
    )


def ler_interrupcoes_das_distribuidoras(
    caminho: Path, cnpjs_numericos: Collection[int]
) -> pd.DataFrame:
    """Lê de um arquivo anual todas as interrupções das distribuidoras, já padronizadas.

    O arquivo é lido uma vez só, para todos os conjuntos. A tabela volta
    compactada (veja ``compactar_interrupcoes``) porque um ano tem mais de meio
    milhão de linhas.
    """
    esquema = identificar_esquema(listar_colunas_do_parquet(caminho))
    tabela_bruta = ler_parquet_das_distribuidoras(
        caminho, COLUNA_DO_CNPJ_POR_ESQUEMA[esquema], cnpjs_numericos
    )
    validar(tabela_bruta, ESQUEMA_BRUTO_DE_CADA_FORMATO[esquema])
    padronizada = validar(
        padronizar_interrupcoes(tabela_bruta), ESQUEMA_DAS_INTERRUPCOES_PADRONIZADAS
    )
    _exigir_formato_do_ano(caminho.name, esquema, padronizada)
    return compactar_interrupcoes(padronizada)


def _exigir_formato_do_ano(
    nome_do_arquivo: str, esquema: Esquema, interrupcoes: pd.DataFrame
) -> None:
    """Interrompe se um ano anterior a 2026 vier no formato novo.

    As análises que juntam anos param no fim de 2025 porque o formato novo conta
    de outro jeito. Um ano antigo republicado nesse formato entraria nelas sem
    nenhum outro sinal.
    """
    if esquema != "a_partir_de_2026" or len(interrupcoes) < QUANTIDADE_MINIMA_DE_LINHAS:
        return
    anos = interrupcoes["inicio"].dt.year
    antigas = int((anos < PRIMEIRO_ANO_DO_FORMATO_NOVO).sum())
    if antigas > FRACAO_MAXIMA_DE_ANO_ANTERIOR * len(interrupcoes):
        raise EsquemaDesconhecido(
            f"{nome_do_arquivo} está no formato de {PRIMEIRO_ANO_DO_FORMATO_NOVO}, mas traz "
            f"{antigas} interrupções de anos anteriores. Reveja o corte das análises que juntam "
            "anos antes de publicar."
        )


def compactar_interrupcoes(interrupcoes: pd.DataFrame) -> pd.DataFrame:
    """Reduz a memória ocupada pela tabela sem perder informação usada nos cálculos.

    O identificador só serve para descartar linhas repetidas, o que a
    padronização já fez. Os textos se repetem em milhares de linhas; como
    categoria, cada texto é guardado uma vez.
    """
    compacta = interrupcoes.drop(columns=["identificador_da_interrupcao"])
    return compacta.astype(dict.fromkeys(COLUNAS_DE_TEXTO_REPETIDO, "category"))


def descompactar_interrupcoes(interrupcoes: pd.DataFrame) -> pd.DataFrame:
    """Devolve as colunas de categoria ao tipo de texto comum.

    Os cálculos agrupam por essas colunas; com categorias, um agrupamento
    listaria também os valores que não aparecem no recorte.
    """
    return interrupcoes.astype(dict.fromkeys(COLUNAS_DE_TEXTO_REPETIDO, "object"))


def padronizar_interrupcoes(tabela_bruta: pd.DataFrame) -> pd.DataFrame:
    """Converte uma tabela de qualquer um dos formatos para as colunas padronizadas."""
    if identificar_esquema(tabela_bruta.columns) == "ate_2025":
        tabela = _extrair_colunas_do_esquema_ate_2025(tabela_bruta)
    else:
        tabela = _extrair_colunas_do_esquema_a_partir_de_2026(tabela_bruta)
    return _concluir_padronizacao(tabela)


def _extrair_colunas_do_esquema_ate_2025(tabela_bruta: pd.DataFrame) -> pd.DataFrame:
    fatos_geradores = tabela_bruta["DscFatoGeradorInterrupcao"].astype("string")
    # A extração roda uma vez por texto distinto: são poucas dezenas de textos
    # repetidos em milhões de linhas.
    causa_de_cada_fato = {
        fato: _causa_dentro_do_fato_gerador(fato) for fato in fatos_geradores.dropna().unique()
    }
    return pd.DataFrame(
        {
            "cnpj_da_distribuidora": tabela_bruta["NumCPFCNPJ"],
            "codigo_do_conjunto": tabela_bruta["IdeConjuntoUnidadeConsumidora"],
            "identificador_da_interrupcao": tabela_bruta["NumOrdemInterrupcao"],
            "nome_do_conjunto": tabela_bruta["DscConjuntoUnidadeConsumidora"],
            "codigo_ibge_do_municipio": None,
            "inicio": tabela_bruta["DatInicioInterrupcao"],
            "fim": tabela_bruta["DatFimInterrupcao"],
            "programada": _e_programada(tabela_bruta["DscTipoInterrupcao"]),
            "causa": fatos_geradores.map(causa_de_cada_fato),
            "motivo_do_expurgo": tabela_bruta["IdeMotivoInterrupcao"].map(
                _rotulo_do_codigo_de_expurgo
            ),
            "unidades_consumidoras_atingidas": tabela_bruta["NumUnidadeConsumidora"],
        }
    )


def _extrair_colunas_do_esquema_a_partir_de_2026(tabela_bruta: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "cnpj_da_distribuidora": tabela_bruta["NumCNPJDistribuidora"],
            "codigo_do_conjunto": tabela_bruta["CodConjUnidadeConsumidora"],
            "identificador_da_interrupcao": tabela_bruta["CodInterrupcao"],
            "nome_do_conjunto": tabela_bruta["DscConjuntoUnidadeConsumidora"],
            "codigo_ibge_do_municipio": tabela_bruta["CodMunicipioIBGE"],
            "inicio": tabela_bruta["DatInicioInterrupcao"],
            "fim": tabela_bruta["DatFimInterrupcao"],
            "programada": _e_programada(tabela_bruta["DscFatoGeradorTipo"]),
            "causa": tabela_bruta["DscFatoGeradorCausa"],
            "motivo_do_expurgo": tabela_bruta["DscMotivoExpurgo"].map(_rotulo_do_texto_de_expurgo),
            "unidades_consumidoras_atingidas": tabela_bruta["QtdConsumidoresAfetados"],
        }
    )


def _concluir_padronizacao(tabela: pd.DataFrame) -> pd.DataFrame:
    """Aplica os tipos finais e as colunas calculadas, iguais para os dois formatos.

    Linhas repetidas são removidas comparando todas as colunas, inclusive o
    identificador da interrupção: duas falhas simultâneas com os mesmos horários
    continuam sendo duas interrupções.
    """
    unidades_atingidas = _ler_unidades_atingidas(tabela["unidades_consumidoras_atingidas"])
    causas = _ler_causas(tabela["causa"])
    tabela = tabela.assign(
        cnpj_da_distribuidora=pd.to_numeric(tabela["cnpj_da_distribuidora"]).astype("int64"),
        codigo_do_conjunto=pd.to_numeric(tabela["codigo_do_conjunto"]).astype("int64"),
        nome_do_conjunto=tabela["nome_do_conjunto"]
        .astype("string")
        .map(padronizar_nome_proprio, na_action="ignore")
        .astype("object"),
        codigo_ibge_do_municipio=_ler_codigos_de_municipio(tabela["codigo_ibge_do_municipio"]),
        inicio=_converter_para_data_e_hora(tabela["inicio"]),
        fim=_converter_para_data_e_hora(tabela["fim"]),
        identificador_da_interrupcao=tabela["identificador_da_interrupcao"]
        .astype("string")
        .astype("object"),
        causa=causas.astype("object"),
        motivo_do_expurgo=tabela["motivo_do_expurgo"].astype("object"),
        # Unidade atingida ausente vira zero, de propósito: a interrupção continua
        # contada, mas não soma unidades. Por isso o esquema não vê esses nulos.
        unidades_consumidoras_atingidas=unidades_atingidas.fillna(0).astype("int64"),
    )
    tabela["duracao_em_minutos"] = (tabela["fim"] - tabela["inicio"]).dt.total_seconds() / 60
    # Comparação com valor ausente resulta em falso: interrupção sem data de
    # fim não tem duração conhecida e por isso não entra na contagem.
    tabela["entra_na_contagem"] = tabela["duracao_em_minutos"] >= DURACAO_MINIMA_EM_MINUTOS
    return (
        tabela[COLUNAS_PADRONIZADAS]
        .drop_duplicates()
        .sort_values(["inicio", "codigo_do_conjunto"], kind="stable")
        .reset_index(drop=True)
    )


def _ler_codigos_de_municipio(codigos: pd.Series) -> pd.Series:
    """Código do IBGE sempre como texto, que é como o resto do pipeline o compara.

    O arquivo de 2026 já foi publicado com o código em texto e em número.
    """
    if pd.api.types.is_numeric_dtype(codigos):
        codigos = codigos.astype("Int64").astype("string")
    return codigos.astype("object")


def _ler_unidades_atingidas(valores: pd.Series) -> pd.Series:
    unidades = pd.to_numeric(valores, errors="coerce")
    exigir_valores_reconhecidos("Unidades consumidoras atingidas", unidades.isna())
    return unidades


def _ler_causas(causas_como_publicadas: pd.Series) -> pd.Series:
    causas = causas_como_publicadas.map(_rotulo_da_causa)
    exigir_valores_reconhecidos(
        "Causa da interrupção",
        causas == CAUSA_QUANDO_NAO_INFORMADA,
        FRACAO_MAXIMA_DE_CAUSAS_NAO_RECONHECIDAS,
    )
    return causas


def _e_programada(tipos_de_interrupcao: pd.Series) -> pd.Series:
    """Diz, linha a linha, se o tipo publicado é "Programada", em qualquer grafia."""
    tipos_comparaveis = tipos_de_interrupcao.map(
        remover_acentos_e_passar_para_maiusculas, na_action="ignore"
    )
    exigir_valores_reconhecidos(
        "Tipo da interrupção (programada ou não)", ~tipos_comparaveis.isin(TIPOS_CONHECIDOS)
    )
    return (tipos_comparaveis == TIPO_PROGRAMADA).fillna(False).astype("bool")


def _converter_para_data_e_hora(valores: pd.Series) -> pd.Series:
    """Converte para data e hora com precisão de segundos, a mesma dos arquivos.

    Um valor que não pode ser lido vira ausente (a interrupção deixa de entrar
    na contagem) e a quantidade é registrada. Se forem muitos, o formato do
    arquivo mudou e o processamento para.
    """
    # ISO8601 é o formato dos arquivos ("2026-01-09 18:52:16"); fixá-lo evita que
    # o pandas adivinhe um formato diferente para cada arquivo.
    convertidos = pd.to_datetime(valores, errors="coerce", format="ISO8601")
    ilegiveis = valores.notna() & convertidos.isna()
    exigir_valores_reconhecidos("Data e hora da interrupção", ilegiveis)
    quantidade_ilegivel = int(ilegiveis.sum())
    if quantidade_ilegivel:
        registro.warning(
            "%d valor(es) de data e hora de interrupção não puderam ser lidos.",
            quantidade_ilegivel,
        )
    return convertidos.dt.as_unit("s")


def _causa_dentro_do_fato_gerador(fato_gerador: str) -> str:
    """Extrai a CAUSA de um fato gerador escrito como ORIGEM, TIPO, CAUSA e DETALHE.

    Cada distribuidora separa as partes de um jeito: hífen, ponto e vírgula,
    barra, hífen com espaços ou só espaço, e de 2020 a 2022 várias escrevem o
    tipo como "NAO-PROGRAMADA". Por isso a leitura reconhece a origem e o tipo
    pelo nome, e não pela posição depois de dividir o texto num separador só.
    """
    encontrado = PADRAO_DO_FATO_GERADOR.match(
        remover_acentos_e_passar_para_maiusculas(fato_gerador)
    )
    if encontrado is None:
        return CAUSA_QUANDO_NAO_INFORMADA
    return encontrado["causa"]


def _rotulo_da_causa(causa_como_publicada: object) -> str:
    if not isinstance(causa_como_publicada, str):
        return CAUSA_QUANDO_NAO_INFORMADA
    chave = remover_acentos_e_passar_para_maiusculas(causa_como_publicada)
    return ROTULOS_DAS_CAUSAS.get(chave, CAUSA_QUANDO_NAO_INFORMADA)


def _rotulo_do_codigo_de_expurgo(codigo: object) -> str:
    if pd.isna(codigo):
        return EXPURGO_NAO_RECONHECIDO
    return ROTULOS_DOS_CODIGOS_DE_EXPURGO.get(int(codigo), EXPURGO_NAO_RECONHECIDO)


def _rotulo_do_texto_de_expurgo(texto: object) -> str:
    if not isinstance(texto, str):
        return EXPURGO_NAO_RECONHECIDO
    texto_comparavel = remover_acentos_e_passar_para_maiusculas(texto)
    for trecho, codigo in TRECHOS_QUE_IDENTIFICAM_O_EXPURGO:
        if trecho in texto_comparavel:
            return ROTULOS_DOS_CODIGOS_DE_EXPURGO[codigo]
    return EXPURGO_NAO_RECONHECIDO
