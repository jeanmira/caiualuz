"""Esquemas Pandera das tabelas do pipeline, nas três etapas: bruto, limpo e agregado.

Cada esquema é o contrato de uma tabela: colunas obrigatórias, tipos, chaves
únicas, faixas válidas e regras entre colunas. A validação roda em toda
execução do pipeline; uma violação interrompe o processamento com a lista do
que falhou, em vez de deixar um número errado chegar ao site.

As regras descrevem o que a fonte de fato garante, conferido nos arquivos
(docs/verificacao/esquemas.md). O que a fonte traz de estranho e o projeto
mantém por decisão declarada, como interrupções de mais de 30 dias ou códigos
IBGE de outros estados no arquivo de 2026, não reprova a validação.
"""

import re
from datetime import date

import numpy as np
import pandas as pd
import pandera.pandas as pa

# Códigos das unidades da federação no IBGE: o código de um município tem sete
# dígitos e começa pelo código do estado.
CODIGOS_DOS_ESTADOS_NO_IBGE = frozenset(
    {11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 25, 26, 27, 28, 29}
    | {31, 32, 33, 35, 41, 42, 43, 50, 51, 52, 53}
)
DURACAO_MINIMA_PARA_CONTAR_EM_MINUTOS = 3.0
HORAS_EM_UM_DIA = 24
MESES_DE_UM_ANO = 12
# DEC e FEC existem desde a Portaria nº 46/1978 do DNAEE, antecessor da ANEEL;
# o arquivo de limites traz anos de 1990 a 2032. Ano anterior a 1978 só pode
# ser erro de leitura.
PRIMEIRO_ANO_DOS_INDICADORES_DE_CONTINUIDADE = 1978
# Diferença tolerada ao recalcular uma coluna (razão, duração): só o resíduo
# das contas em ponto flutuante.
TOLERANCIA_DO_RECALCULO = 1e-9
QUANTIDADE_DE_VIOLACOES_NA_MENSAGEM = 10

# Nomes internos do Pandera traduzidos para a mensagem de erro.
NOME_DE_CADA_VERIFICACAO_DO_PANDERA = {
    "multiple_fields_uniqueness": "chave repetida",
    "field_uniqueness": "valor repetido",
    "column_in_schema": "coluna que o esquema não prevê",
    "column_in_dataframe": "coluna obrigatória ausente",
    "not_nullable": "valor ausente onde ele é obrigatório",
}
# Regras de faixa e de tipo do Pandera, com o limite ou o tipo entre parênteses.
TRADUCAO_DAS_REGRAS_COM_PARAMETRO = (
    (re.compile(r"^greater_than_or_equal_to\((.*)\)$"), r"precisa ser maior ou igual a \1"),
    (re.compile(r"^greater_than\((.*)\)$"), r"precisa ser maior que \1"),
    (re.compile(r"^in_range\((.*), (.*)\)$"), r"precisa estar entre \1 e \2"),
    (re.compile(r"^dtype\('(.*)'\)$"), r"precisa ser do tipo \1"),
)


class DadosForaDoEsquema(ValueError):
    """Uma tabela do pipeline não segue o seu esquema."""


def validar(tabela: pd.DataFrame, esquema: pa.DataFrameSchema) -> pd.DataFrame:
    """Valida a tabela inteira e devolve a mesma tabela, ou para com a lista das violações.

    A validação é "preguiçosa": junta todas as violações antes de parar, para a
    mensagem mostrar de uma vez tudo o que precisa ser revisto.

    Raises:
        DadosForaDoEsquema: com o nome da tabela e as primeiras violações.
    """
    try:
        return esquema.validate(tabela, lazy=True)
    except pa.errors.SchemaErrors as erros:
        raise DadosForaDoEsquema(_descrever_violacoes(esquema.name, erros.failure_cases)) from None


def _traduzir_regra(nome_no_pandera: str) -> str:
    if nome_no_pandera in NOME_DE_CADA_VERIFICACAO_DO_PANDERA:
        return NOME_DE_CADA_VERIFICACAO_DO_PANDERA[nome_no_pandera]
    for padrao, traducao in TRADUCAO_DAS_REGRAS_COM_PARAMETRO:
        if padrao.match(nome_no_pandera):
            return padrao.sub(traducao, nome_no_pandera)
    return nome_no_pandera


def _descrever_violacoes(nome_da_tabela: str | None, casos: pd.DataFrame) -> str:
    """Uma linha por regra violada, com quantas vezes e o primeiro exemplo.

    Uma regra entre colunas é relatada pelo Pandera uma vez por coluna da
    linha; agrupar por regra evita que ela esconda as outras violações.
    """
    casos = casos.assign(
        local=casos["column"].where(casos["schema_context"] != "DataFrameSchema", "(tabela)"),
        regra=casos["check"].astype(str).map(_traduzir_regra),
    )
    regras = casos.groupby(["local", "regra"], sort=False, dropna=False)
    linhas = [
        _descrever_uma_regra(local, regra, grupo)
        for (local, regra), grupo in list(regras)[:QUANTIDADE_DE_VIOLACOES_NA_MENSAGEM]
    ]
    return (
        f"A tabela '{nome_da_tabela}' não segue o esquema ({regras.ngroups} regra(s) violada(s)):\n"
        + "\n".join(linhas)
    )


def _descrever_uma_regra(local: str, regra: str, grupo: pd.DataFrame) -> str:
    linhas_com_violacao = grupo["index"].dropna().unique()
    primeiro_valor = grupo["failure_case"].iloc[0]
    if len(linhas_com_violacao) == 0:
        # Violação da estrutura (coluna ausente ou a mais): o "valor" é o nome da coluna.
        return f"- {local}: {regra}: {primeiro_valor}"
    # Numa regra entre colunas o "valor" seria só o da primeira coluna da linha.
    valor = "" if local == "(tabela)" else f"primeiro valor {primeiro_valor!r}; "
    return (
        f"- {local}: {regra} ({len(linhas_com_violacao)} linha(s); "
        f"{valor}primeira linha {linhas_com_violacao[0]})"
    )


def _e_codigo_ibge_valido(codigos: pd.Series) -> pd.Series:
    texto = codigos.astype("string")
    sete_digitos = texto.str.fullmatch(r"\d{7}").fillna(False).astype(bool)
    codigo_do_estado = pd.to_numeric(texto.str[:2], errors="coerce")
    return sete_digitos & codigo_do_estado.isin(CODIGOS_DOS_ESTADOS_NO_IBGE)


def _e_data_e_hora(valores: pd.Series) -> bool:
    return pd.api.types.is_datetime64_any_dtype(valores)


CODIGO_IBGE_VALIDO = pa.Check(
    _e_codigo_ibge_valido, error="código IBGE com sete dígitos e estado existente"
)
E_DATA_E_HORA = pa.Check(_e_data_e_hora, error="coluna de data e hora")


def _e_data_e_hora_em_utc(valores: pd.Series) -> bool:
    # A unidade (segundo, microssegundo...) muda com a versão do pandas; o que
    # importa é ser data e hora com fuso UTC, já que o INMET registra em UTC.
    return _e_data_e_hora(valores) and str(getattr(valores.dt, "tz", None)) == "UTC"


E_DATA_E_HORA_EM_UTC = pa.Check(_e_data_e_hora_em_utc, error="data e hora em UTC")
NAO_NEGATIVO = pa.Check.ge(0)


def _e_finito_e_nao_negativo(valores: pd.Series) -> pd.Series:
    # ge(0) aceitaria infinito, que pode vir de uma divisão por zero ou do texto
    # "inf" e chegaria ao site como número.
    if not pd.api.types.is_numeric_dtype(valores):
        # O tipo errado já é relatado pela regra de tipo da coluna.
        return pd.Series(False, index=valores.index)
    return valores.isna() | ((valores >= 0) & np.isfinite(valores))


NUMERO_FINITO_NAO_NEGATIVO = pa.Check(
    _e_finito_e_nao_negativo, error="precisa ser um número finito maior ou igual a 0"
)
POSITIVO = pa.Check.gt(0)
ANO_ACEITO = pa.Check.ge(PRIMEIRO_ANO_DOS_INDICADORES_DE_CONTINUIDADE)


def _esquema_bruto(nome: str, colunas: list[str], coluna_do_conjunto: str) -> pa.DataFrameSchema:
    """Só confere que as colunas lidas pelo pipeline existem e que o conjunto está preenchido.

    Tipo e faixa de cada valor são conferidos depois da limpeza, quando o texto
    já foi convertido: na tabela bruta, quase tudo ainda é texto.
    """
    obrigatorias = {coluna: pa.Column(nullable=True) for coluna in colunas}
    obrigatorias[coluna_do_conjunto] = pa.Column(nullable=False)
    return pa.DataFrameSchema(obrigatorias, name=nome, strict=False)


# ---------- Bruto: as colunas que o pipeline lê precisam existir ----------

ESQUEMA_DAS_INTERRUPCOES_BRUTAS_ATE_2025 = _esquema_bruto(
    "interrupções brutas (formato até 2025)",
    [
        "NumCPFCNPJ",
        "IdeConjuntoUnidadeConsumidora",
        "NumOrdemInterrupcao",
        "DscConjuntoUnidadeConsumidora",
        "DatInicioInterrupcao",
        "DatFimInterrupcao",
        "DscTipoInterrupcao",
        "DscFatoGeradorInterrupcao",
        "IdeMotivoInterrupcao",
        "NumUnidadeConsumidora",
    ],
    coluna_do_conjunto="IdeConjuntoUnidadeConsumidora",
)
ESQUEMA_DAS_INTERRUPCOES_BRUTAS_A_PARTIR_DE_2026 = _esquema_bruto(
    "interrupções brutas (formato a partir de 2026)",
    [
        "NumCNPJDistribuidora",
        "CodConjUnidadeConsumidora",
        "CodInterrupcao",
        "DscConjuntoUnidadeConsumidora",
        "CodMunicipioIBGE",
        "DatInicioInterrupcao",
        "DatFimInterrupcao",
        "DscFatoGeradorTipo",
        "DscFatoGeradorCausa",
        "DscMotivoExpurgo",
        "QtdConsumidoresAfetados",
    ],
    coluna_do_conjunto="CodConjUnidadeConsumidora",
)
ESQUEMA_DOS_INDICADORES_BRUTOS = _esquema_bruto(
    "indicadores mensais brutos",
    [
        "NumCNPJ",
        "IdeConjUndConsumidoras",
        "DscConjUndConsumidoras",
        "SigIndicador",
        "AnoIndice",
        "NumPeriodoIndice",
        "VlrIndiceEnviado",
        "DatGeracaoConjuntoDados",
    ],
    coluna_do_conjunto="IdeConjUndConsumidoras",
)
ESQUEMA_DOS_LIMITES_BRUTOS = _esquema_bruto(
    "limites brutos",
    ["NumCNPJ", "IdeConjUndConsumidoras", "SigIndicador", "AnoLimiteQualidade", "VlrLimite"],
    coluna_do_conjunto="IdeConjUndConsumidoras",
)

# ---------- Limpo: tipos, faixas, chaves e regras entre colunas ----------


def _fim_depois_do_inicio(tabela: pd.DataFrame) -> pd.Series:
    return tabela["fim"].isna() | (tabela["fim"] >= tabela["inicio"])


def _so_conta_com_a_duracao_minima(tabela: pd.DataFrame) -> pd.Series:
    return ~tabela["entra_na_contagem"] | (
        tabela["duracao_em_minutos"] >= DURACAO_MINIMA_PARA_CONTAR_EM_MINUTOS
    )


def _duracao_igual_a_fim_menos_inicio(tabela: pd.DataFrame) -> pd.Series:
    # Proteção contra regressão: a duração é calculada assim na padronização, e
    # a regra acusa uma mudança posterior que altere só um dos lados.
    calculada = (tabela["fim"] - tabela["inicio"]).dt.total_seconds() / 60
    diferenca = (calculada - tabela["duracao_em_minutos"]).abs()
    return tabela["duracao_em_minutos"].isna() | (diferenca < TOLERANCIA_DO_RECALCULO)


COLUNAS_DAS_INTERRUPCOES_LIMPAS = {
    "cnpj_da_distribuidora": pa.Column("int64", POSITIVO),
    "codigo_do_conjunto": pa.Column("int64", POSITIVO),
    "nome_do_conjunto": pa.Column(nullable=True),
    "codigo_ibge_do_municipio": pa.Column(nullable=True, checks=CODIGO_IBGE_VALIDO),
    "inicio": pa.Column(checks=E_DATA_E_HORA, nullable=True),
    "fim": pa.Column(checks=E_DATA_E_HORA, nullable=True),
    "duracao_em_minutos": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
    "programada": pa.Column(bool),
    "causa": pa.Column(nullable=True),
    "motivo_do_expurgo": pa.Column(nullable=True),
    "unidades_consumidoras_atingidas": pa.Column("int64", NAO_NEGATIVO),
    "entra_na_contagem": pa.Column(bool),
}
REGRAS_ENTRE_COLUNAS_DAS_INTERRUPCOES = [
    pa.Check(_fim_depois_do_inicio, error="o fim não pode ser antes do início"),
    pa.Check(
        _so_conta_com_a_duracao_minima,
        error="só entra na contagem a interrupção de 3 minutos ou mais",
    ),
    pa.Check(_duracao_igual_a_fim_menos_inicio, error="duração igual a fim menos início"),
]

# Logo depois da padronização de um arquivo anual, ainda com o identificador.
# Não há chave única: nem a combinação de identificador, conjunto, início e fim
# é única na própria fonte (veja docs/verificacao/esquemas.md), e a linha
# inteira já é deduplicada pela padronização logo antes (conferi-la de novo
# custaria segundos e memória sem nunca reprovar).
# O arquivo de 2026 traz 49 interrupções da Copel com código de conjunto 0, que
# não pode ser atribuído a nenhum conjunto: elas são aceitas aqui e saem no
# filtro dos conjuntos do estado, e a tabela do período exige código positivo.
ESQUEMA_DAS_INTERRUPCOES_PADRONIZADAS = pa.DataFrameSchema(
    {
        "identificador_da_interrupcao": pa.Column(nullable=True),
        **COLUNAS_DAS_INTERRUPCOES_LIMPAS,
        "codigo_do_conjunto": pa.Column("int64", NAO_NEGATIVO),
    },
    checks=REGRAS_ENTRE_COLUNAS_DAS_INTERRUPCOES,
    name="interrupções padronizadas de um arquivo anual",
    strict=True,
)


def ler_data_de_geracao(texto: str) -> date:
    """Data em que a ANEEL gerou o arquivo, que fecha o período das interrupções.

    Raises:
        DadosForaDoEsquema: se a data não puder ser lida (coluna vazia no arquivo).
    """
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise DadosForaDoEsquema(
            f"A data de geração do arquivo de interrupções não pôde ser lida: {texto!r}."
        ) from None


def montar_esquema_das_interrupcoes_do_periodo(
    primeiro_dia: date, ultimo_dia: date
) -> pa.DataFrameSchema:
    """Tabela final de interrupções: todas com início dentro do período analisado.

    O último dia é o da geração do arquivo mais recente: nenhuma interrupção
    pode começar depois de a ANEEL gerar o arquivo que a registra, porque o
    arquivo traz interrupções apuradas, já ocorridas, e não as programadas.
    """
    dentro_do_periodo = pa.Check.in_range(
        pd.Timestamp(primeiro_dia),
        pd.Timestamp(ultimo_dia) + pd.Timedelta(days=1),
        include_max=False,
    )
    colunas = {
        **COLUNAS_DAS_INTERRUPCOES_LIMPAS,
        "inicio": pa.Column(checks=[E_DATA_E_HORA, dentro_do_periodo]),
    }
    return pa.DataFrameSchema(
        colunas,
        checks=REGRAS_ENTRE_COLUNAS_DAS_INTERRUPCOES,
        name="interrupções do período",
        strict=True,
    )


ESQUEMA_DOS_INDICADORES_MENSAIS = pa.DataFrameSchema(
    {
        "cnpj_da_distribuidora": pa.Column("int64", POSITIVO),
        "codigo_do_conjunto": pa.Column("int64", POSITIVO),
        "nome_do_conjunto": pa.Column(nullable=True),
        "indicador": pa.Column(str),
        "ano": pa.Column("int64", ANO_ACEITO),
        "mes": pa.Column("int64", pa.Check.in_range(1, MESES_DE_UM_ANO)),
        "valor": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "data_de_geracao": pa.Column(nullable=True),
    },
    unique=["codigo_do_conjunto", "indicador", "ano", "mes"],
    name="indicadores mensais",
    strict=True,
)
ESQUEMA_DOS_LIMITES = pa.DataFrameSchema(
    {
        "codigo_do_conjunto": pa.Column("int64", POSITIVO),
        "indicador": pa.Column(str),
        "ano": pa.Column("int64", ANO_ACEITO),
        "limite": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
    },
    unique=["codigo_do_conjunto", "indicador", "ano"],
    name="limites de DEC e FEC",
    strict=True,
)
# Ligação N:N: um conjunto atende vários municípios, e um município tem vários conjuntos.
ESQUEMA_DA_LIGACAO = pa.DataFrameSchema(
    {
        "codigo_do_conjunto": pa.Column("int64", POSITIVO),
        "codigo_ibge_do_municipio": pa.Column(checks=CODIGO_IBGE_VALIDO),
        "nome_do_municipio": pa.Column(nullable=True),
        "sigla_da_unidade_federativa": pa.Column(),
    },
    unique=["codigo_do_conjunto", "codigo_ibge_do_municipio"],
    name="ligação entre conjuntos e municípios",
    strict=True,
)
ESQUEMA_DAS_MEDICOES_HORARIAS = pa.DataFrameSchema(
    {
        "instante_em_utc": pa.Column(checks=E_DATA_E_HORA_EM_UTC),
        "chuva_em_milimetros": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "rajada_em_metros_por_segundo": pa.Column(
            "float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True
        ),
    },
    name="medições horárias do INMET",
    strict=True,
)
ESQUEMA_DO_CLIMA_DIARIO = pa.DataFrameSchema(
    {
        "data": pa.Column(unique=True),
        "chuva_em_milimetros": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "rajada_maxima_em_quilometros_por_hora": pa.Column(
            "float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True
        ),
        "horas_medidas": pa.Column("int64", pa.Check.in_range(0, HORAS_EM_UM_DIA)),
    },
    name="clima diário de uma estação",
    strict=True,
)

# ---------- Agregado: o que vira número no site ----------


def _parcelas_do_municipio_somam_um(tabela: pd.DataFrame) -> pd.Series:
    somas = tabela.groupby("codigo_ibge_do_municipio")["parcela"].transform("sum")
    return (somas - 1).abs() < TOLERANCIA_DO_RECALCULO


ESQUEMA_DAS_PARCELAS = pa.DataFrameSchema(
    {
        "codigo_ibge_do_municipio": pa.Column(checks=CODIGO_IBGE_VALIDO),
        "codigo_do_conjunto": pa.Column("int64", POSITIVO),
        "interrupcoes": pa.Column("int64", POSITIVO),
        "parcela": pa.Column("float64", pa.Check.in_range(0, 1)),
    },
    checks=[
        pa.Check(_parcelas_do_municipio_somam_um, error="as parcelas de cada município somam 1")
    ],
    unique=["codigo_ibge_do_municipio", "codigo_do_conjunto"],
    name="parcela de cada conjunto no município",
    strict=True,
)
TIPOS_DE_DIA_ACEITOS = ("clima_severo", "tempo_bom", "sem_dado_meteorologico")
ESQUEMA_DOS_DIAS_CLASSIFICADOS = pa.DataFrameSchema(
    {
        "data": pa.Column(unique=True),
        "tipo_de_dia": pa.Column(
            checks=pa.Check.isin(TIPOS_DE_DIA_ACEITOS, error="um dos três tipos de dia")
        ),
        "chuva_em_milimetros": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "rajada_maxima_em_quilometros_por_hora": pa.Column(
            "float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True
        ),
        "codigo_da_estacao": pa.Column(nullable=True),
    },
    name="dias classificados",
    strict=True,
)


def _ano_completo_tem_doze_meses(tabela: pd.DataFrame) -> pd.Series:
    return tabela["ano_completo"] == (tabela["meses_com_dado"] == MESES_DE_UM_ANO)


def _razao_confere(tabela: pd.DataFrame, indicador: str) -> pd.Series:
    razao, limite = tabela[f"razao_de_{indicador}"], tabela[f"limite_de_{indicador}"]
    esperada = tabela[indicador] / limite.where(limite > 0)
    return (razao.isna() & esperada.isna()) | ((razao - esperada).abs() < TOLERANCIA_DO_RECALCULO)


def _razao_e_apurado_dividido_pelo_limite(tabela: pd.DataFrame) -> pd.Series:
    return _razao_confere(tabela, "dec") & _razao_confere(tabela, "fec")


ESQUEMA_DOS_INDICADORES_ANUAIS = pa.DataFrameSchema(
    {
        "codigo_do_conjunto": pa.Column("int64", POSITIVO),
        "ano": pa.Column("int64", ANO_ACEITO),
        "dec": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "fec": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "meses_com_dado": pa.Column("int64", pa.Check.in_range(1, MESES_DE_UM_ANO)),
        "consumidores": pa.Column("Int64", NAO_NEGATIVO, nullable=True),
        "limite_de_dec": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "razao_de_dec": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "limite_de_fec": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "razao_de_fec": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
        "ano_completo": pa.Column(bool),
        "nome_do_conjunto": pa.Column(nullable=True),
    },
    checks=[
        pa.Check(_ano_completo_tem_doze_meses, error="ano completo é o que tem 12 meses"),
        pa.Check(
            _razao_e_apurado_dividido_pelo_limite,
            error="razão igual ao apurado dividido pelo limite",
        ),
    ],
    unique=["codigo_do_conjunto", "ano"],
    name="indicadores anuais",
    strict=True,
)


def _posicoes_seguidas_a_partir_de_um(posicoes: pd.Series) -> bool:
    posicoes = posicoes.dropna()
    return sorted(posicoes.tolist()) == list(range(1, len(posicoes) + 1))


# Um conjunto sem limite publicado fica no fim, sem limite, razão nem posição.
ESQUEMA_DO_RANKING = pa.DataFrameSchema(
    {
        "posicao": pa.Column(
            "Int64",
            pa.Check(_posicoes_seguidas_a_partir_de_um, error="posições 1, 2, 3... sem falhas"),
            nullable=True,
        ),
        "codigo_do_conjunto": pa.Column("int64", POSITIVO, unique=True),
        "dec": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO),
        "limite_de_dec": pa.Column("float64", POSITIVO, nullable=True),
        "razao_de_dec": pa.Column("float64", NUMERO_FINITO_NAO_NEGATIVO, nullable=True),
    },
    name="ranking dos conjuntos",
    strict=False,
)
