"""Recorte e regras declaradas, lidos do arquivo de configuração e da metodologia.

O arquivo ``config/projeto.toml`` é a especificação do recorte (distribuidoras,
estado, limiares); ele é lido aqui com ``tomllib``, sem passar pelo código do
pipeline. As regras que só estão no texto da metodologia viram constantes.
"""

import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

# Metodologia: "Entram na contagem as interrupções com duração de 3 minutos ou mais".
DURACAO_MINIMA_EM_SEGUNDOS = 180
# Metodologia: "A partir de 2026 o arquivo mudou de formato [...] fica fora das
# comparações entre anos e da análise de clima".
PRIMEIRO_ANO_DO_FORMATO_NOVO = 2026
ULTIMO_DIA_DA_ANALISE_DE_CLIMA = date(PRIMEIRO_ANO_DO_FORMATO_NOVO - 1, 12, 31)
# O Paraná segue o horário de Brasília, sem horário de verão desde o Decreto
# 9.772/2019. De 2020 em diante o horário local é sempre UTC-3; usar o
# deslocamento fixo, em vez da base de fusos, é um caminho diferente do pipeline.
DESLOCAMENTO_DO_HORARIO_LOCAL_EM_HORAS = -3
# Metodologia: "a linha das 12h UTC vale de 11h a 12h UTC"; o dia é o do início
# dessa hora no horário de Brasília. Início da hora (-1) mais o fuso (-3).
DESLOCAMENTO_DO_INICIO_DA_HORA_MEDIDA_EM_HORAS = DESLOCAMENTO_DO_HORARIO_LOCAL_EM_HORAS - 1


@dataclass(frozen=True)
class Recorte:
    """Escolhas do projeto que definem o que entra em cada número."""

    cnpjs: tuple[int, ...]
    sigla_por_cnpj: dict[int, str]
    sigla_da_unidade_federativa: str
    codigo_da_unidade_federativa: str
    primeiro_ano: int
    rajada_em_quilometros_por_hora: float
    chuva_em_milimetros: float
    minimo_de_horas_medidas: int
    chuvas_da_sensibilidade: tuple[float, ...]
    rajadas_da_sensibilidade: tuple[float, ...]
    parcela_minima_dos_conjuntos: float
    quantidade_maxima_de_estacoes: int
    distancia_maxima_das_estacoes_em_quilometros: float
    unidades_federativas_das_estacoes: tuple[str, ...]


def ler_recorte(caminho_da_configuracao: Path) -> Recorte:
    """Lê o arquivo TOML e devolve o recorte."""
    with caminho_da_configuracao.open("rb") as arquivo:
        conteudo = tomllib.load(arquivo)
    distribuidoras = conteudo["distribuidoras"]
    clima = conteudo["clima"]
    sensibilidade = conteudo["analise_de_sensibilidade"]
    estacoes = conteudo["estacoes_meteorologicas"]
    return Recorte(
        cnpjs=tuple(int(item["cnpj"]) for item in distribuidoras),
        sigla_por_cnpj={int(item["cnpj"]): item["sigla"] for item in distribuidoras},
        sigla_da_unidade_federativa=conteudo["abrangencia"]["sigla_da_unidade_federativa"],
        codigo_da_unidade_federativa=conteudo["abrangencia"]["codigo_ibge_da_unidade_federativa"],
        primeiro_ano=int(conteudo["periodo"]["primeiro_ano"]),
        rajada_em_quilometros_por_hora=float(clima["limiar_de_rajada_em_quilometros_por_hora"]),
        chuva_em_milimetros=float(clima["limiar_de_chuva_em_milimetros_por_dia"]),
        minimo_de_horas_medidas=int(clima["minimo_de_horas_medidas_por_dia"]),
        chuvas_da_sensibilidade=tuple(
            float(valor) for valor in sensibilidade["limiares_de_chuva_em_milimetros_por_dia"]
        ),
        rajadas_da_sensibilidade=tuple(
            float(valor) for valor in sensibilidade["limiares_de_rajada_em_quilometros_por_hora"]
        ),
        parcela_minima_dos_conjuntos=float(
            conteudo["conjuntos_por_municipio"]["parcela_minima_das_interrupcoes"]
        ),
        quantidade_maxima_de_estacoes=int(estacoes["quantidade_maxima_por_municipio"]),
        distancia_maxima_das_estacoes_em_quilometros=float(
            estacoes["distancia_maxima_em_quilometros"]
        ),
        # Sem a lista, valem só as estações do próprio estado.
        unidades_federativas_das_estacoes=tuple(
            estacoes.get(
                "unidades_federativas", [conteudo["abrangencia"]["sigla_da_unidade_federativa"]]
            )
        ),
    )
