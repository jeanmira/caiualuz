"""Leitura dos arquivos de estação do INMET e resumo do clima por dia.

O arquivo de cada estação tem 8 linhas de identificação antes do cabeçalho,
usa ponto e vírgula como separador, vírgula decimal, codificação Latin-1 e
horários em UTC.
"""

from pathlib import Path

import pandas as pd

from caiualuz.esquemas import ESQUEMA_DAS_MEDICOES_HORARIAS, ESQUEMA_DO_CLIMA_DIARIO, validar
from caiualuz.limpeza.numeros import converter_texto_com_virgula_decimal

LINHAS_DE_IDENTIFICACAO_DA_ESTACAO = 8
# As interrupções da ANEEL estão em horário local. O Paraná segue o horário de
# Brasília, então o dia do clima é contado nesse fuso.
FUSO_HORARIO_LOCAL = "America/Sao_Paulo"
DURACAO_DE_UMA_MEDICAO = pd.Timedelta(hours=1)
CASAS_DECIMAIS_DA_CHUVA = 1
METROS_POR_SEGUNDO_PARA_QUILOMETROS_POR_HORA = 3.6
# O INMET já usou -9999 para marcar medição ausente; nos arquivos recentes o
# campo fica vazio. Nenhuma medição real de chuva ou vento é negativa.
MENOR_VALOR_VALIDO = 0.0

INICIO_DO_NOME_DA_COLUNA_DE_CHUVA = "PRECIPITA"
INICIO_DO_NOME_DA_COLUNA_DE_RAJADA = "VENTO, RAJADA"


def ler_medicoes_horarias_do_inmet(caminho: Path) -> pd.DataFrame:
    """Lê o CSV de uma estação e devolve instante (UTC), chuva e rajada de cada hora."""
    tabela_bruta = pd.read_csv(
        caminho,
        sep=";",
        skiprows=LINHAS_DE_IDENTIFICACAO_DA_ESTACAO,
        dtype="string",
        encoding="latin-1",
    )
    tabela_bruta = _descartar_linhas_sem_data_ou_hora(tabela_bruta)
    coluna_de_chuva = _encontrar_coluna(tabela_bruta, INICIO_DO_NOME_DA_COLUNA_DE_CHUVA)
    coluna_de_rajada = _encontrar_coluna(tabela_bruta, INICIO_DO_NOME_DA_COLUNA_DE_RAJADA)
    medicoes = pd.DataFrame(
        {
            "instante_em_utc": _montar_instante_em_utc(
                tabela_bruta.iloc[:, 0], tabela_bruta.iloc[:, 1]
            ),
            "chuva_em_milimetros": _converter_medicao(tabela_bruta[coluna_de_chuva]),
            "rajada_em_metros_por_segundo": _converter_medicao(tabela_bruta[coluna_de_rajada]),
        }
    )
    return validar(medicoes, ESQUEMA_DAS_MEDICOES_HORARIAS)


def resumir_clima_por_dia(medicoes_horarias: pd.DataFrame) -> pd.DataFrame:
    """Resume as medições horárias em uma linha por dia, no horário de Brasília.

    As medições de anos seguidos devem ser juntadas antes de chamar esta
    função: como o arquivo está em UTC, as últimas horas de 31 de dezembro no
    horário de Brasília ficam no arquivo do ano seguinte.

    Returns:
        Tabela com ``data``, ``chuva_em_milimetros`` (soma do dia),
        ``rajada_maxima_em_quilometros_por_hora`` e ``horas_medidas`` (quantas
        horas do dia tiveram medição de chuva e de rajada).
    """
    # Ao juntar arquivos de anos seguidos, a mesma hora pode aparecer duas vezes.
    medicoes_horarias = medicoes_horarias.drop_duplicates("instante_em_utc")
    # Convenção de hora anterior: a linha das H UTC acumula a chuva e guarda a
    # rajada máxima da hora que termina em H. O dia de cada medição é o do
    # início dessa hora; sem isso, a hora das 23h à meia-noite local cairia no
    # dia seguinte. O INMET não documenta de forma explícita o intervalo da
    # chuva e da rajada; a escolha e as evidências estão na metodologia.
    inicio_da_hora_medida = medicoes_horarias["instante_em_utc"] - DURACAO_DE_UMA_MEDICAO
    instante_local = inicio_da_hora_medida.dt.tz_convert(FUSO_HORARIO_LOCAL)
    # Só conta a hora em que os dois sensores mediram: com um deles parado, um dia
    # de chuva forte ou de vento forte poderia passar por tempo bom.
    houve_medicao = (
        medicoes_horarias["chuva_em_milimetros"].notna()
        & medicoes_horarias["rajada_em_metros_por_segundo"].notna()
    )
    medicoes = medicoes_horarias.assign(data=instante_local.dt.date, houve_medicao=houve_medicao)
    medicoes_por_dia = medicoes.groupby("data")
    clima_diario = pd.DataFrame(
        {
            # min_count=1: um dia sem nenhuma medição de chuva fica ausente, não zero.
            # Arredondada a 0,1 mm (o pluviômetro mede de 0,2 em 0,2): a soma em ponto
            # flutuante deixava 30,0 mm como 29,999999999999996, abaixo do limiar.
            "chuva_em_milimetros": medicoes_por_dia["chuva_em_milimetros"]
            .sum(min_count=1)
            .astype("float64")
            .round(CASAS_DECIMAIS_DA_CHUVA),
            "rajada_maxima_em_quilometros_por_hora": medicoes_por_dia[
                "rajada_em_metros_por_segundo"
            ].max()
            * METROS_POR_SEGUNDO_PARA_QUILOMETROS_POR_HORA,
            "horas_medidas": medicoes_por_dia["houve_medicao"].sum().astype("int64"),
        }
    )
    # Um período inteiro sem um dos sensores deixa a coluna toda vazia, e o
    # pandas a guarda como texto; o tipo numérico é fixado aqui, e não pelo esquema.
    clima_diario = clima_diario.astype(
        {"chuva_em_milimetros": "float64", "rajada_maxima_em_quilometros_por_hora": "float64"}
    )
    return validar(
        _descartar_anemometro_parado(clima_diario).reset_index(), ESQUEMA_DO_CLIMA_DIARIO
    )


def _descartar_anemometro_parado(clima_diario: pd.DataFrame) -> pd.DataFrame:
    """Trata como sem medição de vento o dia em que a maior rajada foi zero.

    Não existe dia inteiro sem nenhum sopro: zero o dia todo é sensor travado. A
    estação A822 ficou assim em todos os dias medidos de 2020, que passavam por
    tempo bom. A chuva do dia continua valendo.
    """
    parado = clima_diario["rajada_maxima_em_quilometros_por_hora"] == 0
    return clima_diario.assign(
        rajada_maxima_em_quilometros_por_hora=clima_diario[
            "rajada_maxima_em_quilometros_por_hora"
        ].mask(parado),
        horas_medidas=clima_diario["horas_medidas"].mask(parado, 0),
    )


def _descartar_linhas_sem_data_ou_hora(tabela_bruta: pd.DataFrame) -> pd.DataFrame:
    """Remove linhas em branco, que aparecem no fim de alguns arquivos."""
    datas = tabela_bruta.iloc[:, 0].str.strip()
    horas = tabela_bruta.iloc[:, 1].str.strip()
    tem_data_e_hora = datas.notna() & horas.notna() & (datas != "") & (horas != "")
    return tabela_bruta[tem_data_e_hora.fillna(False)]


def _encontrar_coluna(tabela: pd.DataFrame, inicio_do_nome: str) -> str:
    """Localiza a coluna pelo início do nome, que é a parte estável entre os anos."""
    for nome_da_coluna in tabela.columns:
        if nome_da_coluna.upper().startswith(inicio_do_nome):
            return nome_da_coluna
    raise ValueError(f"O arquivo do INMET não tem coluna iniciada por {inicio_do_nome!r}.")


def _montar_instante_em_utc(datas: pd.Series, horas: pd.Series) -> pd.Series:
    """Junta ``2024/06/15`` e ``1600 UTC`` em um instante com fuso UTC."""
    datas_com_hifen = datas.str.replace("/", "-", regex=False)
    quatro_digitos_da_hora = horas.str.replace(":", "", regex=False).str.slice(0, 4)
    return pd.to_datetime(
        datas_com_hifen + " " + quatro_digitos_da_hora, format="%Y-%m-%d %H%M", utc=True
    )


def _converter_medicao(textos: pd.Series) -> pd.Series:
    valores = converter_texto_com_virgula_decimal(textos)
    return valores.where(valores >= MENOR_VALOR_VALIDO)
