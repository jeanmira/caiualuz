"""Amostras sorteadas conferidas contra os arquivos brutos originais, por outro leitor.

As interrupções são relidas com ``pyarrow`` direto do Parquet da ANEEL e os dias
do INMET são refeitos com o módulo ``csv`` direto do ZIP anual, sem DuckDB e sem
as tabelas de trabalho. A semente é fixa para que qualquer pessoa sorteie as
mesmas linhas.
"""

import csv
import io
import random
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow.parquet as pq

from verificacao.banco import ler_csv_da_aneel
from verificacao.clima import FORMATO_DO_NOME_DO_ARQUIVO, LINHAS_DE_IDENTIFICACAO
from verificacao.publicados import ler_json
from verificacao.recorte import PRIMEIRO_ANO_DO_FORMATO_NOVO

SEMENTE = 20261214
QUANTIDADE_DE_INTERRUPCOES = 30
QUANTIDADE_DE_DIAS_DO_INMET = 10
HORAS_ENTRE_UTC_E_HORARIO_LOCAL = 3
COLUNAS_POR_FORMATO = {
    "antigo": {
        "identificador": "NumOrdemInterrupcao",
        "conjunto": "IdeConjuntoUnidadeConsumidora",
        "inicio": "DatInicioInterrupcao",
        "fim": "DatFimInterrupcao",
        "municipio": None,
    },
    "novo": {
        "identificador": "CodInterrupcao",
        "conjunto": "CodConjUnidadeConsumidora",
        "inicio": "DatInicioInterrupcao",
        "fim": "DatFimInterrupcao",
        "municipio": "CodMunicipioIBGE",
    },
}

SQL_DA_POPULACAO = """
SELECT * FROM (
    SELECT *, row_number() OVER (
        ORDER BY ano_do_arquivo, codigo_do_conjunto, inicio, fim, identificador,
                 unidades_consumidoras, codigo_do_municipio, programada, sem_expurgo
    ) - 1 AS posicao
    FROM interrupcoes WHERE entra_na_contagem
) WHERE list_contains($posicoes, posicao) ORDER BY posicao
"""


def sortear_interrupcoes(conexao: Any) -> pd.DataFrame:
    """Sorteia, entre as interrupções que entram nas contagens publicadas, as da amostra."""
    consulta = "SELECT count(*) FROM interrupcoes WHERE entra_na_contagem"
    total = conexao.execute(consulta).fetchone()[0]
    # Sorteio para amostragem reproduzível, não para segurança.
    sorteio = random.Random(SEMENTE)  # noqa: S311
    posicoes = sorted(sorteio.sample(range(total), QUANTIDADE_DE_INTERRUPCOES))
    return conexao.execute(SQL_DA_POPULACAO, {"posicoes": posicoes}).df()


def _ler_linhas_brutas(pasta_da_aneel: Path, ano: int, identificadores: list[str]) -> pd.DataFrame:
    caminho = pasta_da_aneel / f"interrupcoes-energia-eletrica-{ano}.parquet"
    colunas = COLUNAS_POR_FORMATO["novo" if ano >= PRIMEIRO_ANO_DO_FORMATO_NOVO else "antigo"]
    nomes = [nome for nome in colunas.values() if nome]
    tabela = pq.read_table(
        caminho, columns=nomes, filters=[(colunas["identificador"], "in", identificadores)]
    ).to_pandas()
    return tabela.rename(columns={nome: chave for chave, nome in colunas.items() if nome})


def _municipios_da_ligacao(pasta_da_aneel: Path) -> dict[int, list[str]]:
    ligacao = ler_csv_da_aneel(pasta_da_aneel / "indqual-municipio.csv")
    ligacao = ligacao[ligacao["SigUF"] == "PR"]
    return {
        int(codigo): sorted(grupo["CodMunicipio"].unique())
        for codigo, grupo in ligacao.groupby("IdeConjUnidConsumidoras")
    }


def _paginas_por_conjunto(pasta_processada: Path) -> dict[int, list[str]]:
    mapa = ler_json(pasta_processada / "mapa.json")
    paginas: dict[int, list[str]] = {}
    for resumo in mapa["municipios"]:
        pagina = ler_json(pasta_processada / "municipios" / f"{resumo['endereco_da_pagina']}.json")
        for conjunto in [*pagina["conjuntos"], *pagina.get("conjuntos_antecessores", [])]:
            paginas.setdefault(conjunto["codigo_do_conjunto"], []).append(resumo["nome"])
    return paginas


def _conferir_uma_interrupcao(
    amostra: pd.Series, brutas: pd.DataFrame, ligacao: dict, paginas: dict
) -> dict[str, Any]:
    inicio, fim = amostra["inicio"], amostra["fim"]
    candidatas = brutas[
        (brutas["identificador"].astype(str) == amostra["identificador"])
        & (pd.to_numeric(brutas["conjunto"]) == amostra["codigo_do_conjunto"])
        & (pd.to_datetime(brutas["inicio"]) == inicio)
        & (pd.to_datetime(brutas["fim"]) == fim)
    ]
    municipio = amostra["codigo_do_municipio"]
    return {
        "arquivo": int(amostra["ano_do_arquivo"]),
        "identificador": amostra["identificador"],
        "conjunto": int(amostra["codigo_do_conjunto"]),
        "inicio_local": inicio.isoformat(sep=" "),
        "fim_local": fim.isoformat(sep=" "),
        "duracao_em_minutos": round((fim - inicio).total_seconds() / 60, 2),
        "programada": bool(amostra["programada"]),
        "municipio": municipio if isinstance(municipio, str) else None,
        "municipios_do_conjunto_no_pr": len(ligacao.get(int(amostra["codigo_do_conjunto"]), [])),
        "linhas_iguais_no_bruto": len(candidatas),
        "municipio_confere": municipio is None
        or not isinstance(municipio, str)
        or bool((candidatas["municipio"].astype(str) == municipio).any()),
        "paginas_que_contam": paginas.get(int(amostra["codigo_do_conjunto"]), []),
    }


def conferir_interrupcoes(
    conexao: Any, pasta_bruta: Path, pasta_processada: Path
) -> list[dict[str, Any]]:
    """Cada interrupção sorteada procurada no Parquet original pelo identificador."""
    amostras = sortear_interrupcoes(conexao)
    ligacao = _municipios_da_ligacao(pasta_bruta / "aneel")
    paginas = _paginas_por_conjunto(pasta_processada)
    registros = []
    for ano, grupo in amostras.groupby("ano_do_arquivo"):
        brutas = _ler_linhas_brutas(
            pasta_bruta / "aneel", int(ano), grupo["identificador"].tolist()
        )
        registros.extend(
            _conferir_uma_interrupcao(linha, brutas, ligacao, paginas)
            for _, linha in grupo.iterrows()
        )
    return registros


def listar_dias_publicados(pasta_processada: Path) -> pd.DataFrame:
    """Dias com clima publicado nas páginas (lista dos dias com mais interrupções)."""
    mapa = ler_json(pasta_processada / "mapa.json")
    linhas = []
    for resumo in mapa["municipios"]:
        pagina = ler_json(pasta_processada / "municipios" / f"{resumo['endereco_da_pagina']}.json")
        linhas.extend(
            {**dia, "pagina": resumo["nome"]}
            for dia in pagina["clima"]["dias_com_mais_interrupcoes"]
        )
    return pd.DataFrame(linhas)


def _ou_nada(valor: Any) -> Any:
    """Valor publicado ausente (``null`` no JSON, ``NaN`` na tabela) vira ``None``."""
    return None if pd.isna(valor) else valor


def _numero(texto: str) -> float | None:
    texto = texto.strip().replace(",", ".")
    if not texto:
        return None
    valor = float(texto)
    return valor if valor >= 0 else None


def _ler_horas_do_zip(pasta_do_inmet: Path, ano: int, estacao: str) -> list[list[str]]:
    caminho = pasta_do_inmet / f"{ano}.zip"
    if not caminho.exists():
        return []
    with zipfile.ZipFile(caminho) as pacote:
        for nome in pacote.namelist():
            reconhecido = FORMATO_DO_NOME_DO_ARQUIVO.fullmatch(nome.rsplit("/", 1)[-1])
            if reconhecido and reconhecido["codigo"].upper() == estacao:
                texto = pacote.read(nome).decode("latin-1")
                return list(csv.reader(io.StringIO(texto), delimiter=";"))
    return []


def janela_do_dia(dia_local: date) -> tuple[datetime, datetime]:
    """Rótulos UTC das linhas que pertencem ao dia local, inclusive nas duas pontas.

    A linha das H UTC vale de H-1 a H UTC; o dia é o do início dessa hora no
    horário de Brasília (UTC-3). O dia D vai, portanto, das 04h UTC de D às 03h
    UTC de D+1.
    """
    primeira = datetime.combine(dia_local, datetime.min.time()) + timedelta(
        hours=HORAS_ENTRE_UTC_E_HORARIO_LOCAL + 1
    )
    return primeira, primeira + timedelta(hours=23)


def _somar_horas(
    linhas: list[list[str]], janela: tuple[datetime, datetime]
) -> tuple[list, list, int]:
    cabecalho = [nome.upper() for nome in linhas[LINHAS_DE_IDENTIFICACAO]]
    coluna_de_chuva = next(i for i, n in enumerate(cabecalho) if n.startswith("PRECIPITA"))
    coluna_de_rajada = next(i for i, n in enumerate(cabecalho) if n.startswith("VENTO, RAJADA"))
    chuvas, rajadas, horas = [], [], 0
    for campos in linhas[LINHAS_DE_IDENTIFICACAO + 1 :]:
        rotulo = datetime.strptime(
            campos[0].replace("-", "/") + campos[1][:4].replace(":", ""), "%Y/%m/%d%H%M"
        )
        if janela[0] <= rotulo <= janela[1]:
            chuva, rajada = _numero(campos[coluna_de_chuva]), _numero(campos[coluna_de_rajada])
            chuvas += [chuva] if chuva is not None else []
            rajadas += [rajada] if rajada is not None else []
            horas += chuva is not None and rajada is not None
    return chuvas, rajadas, horas


def refazer_dia_do_inmet(pasta_do_inmet: Path, estacao: str, dia_local: date) -> dict[str, Any]:
    """Chuva, rajada e horas medidas de um dia local, lidas das linhas UTC do ZIP original.

    Se todas as rajadas do dia valem zero, o anemômetro estava parado: a rajada é
    ausente e nenhuma hora conta como medida.
    """
    janela = janela_do_dia(dia_local)
    chuvas, rajadas, horas = [], [], 0
    for ano in sorted({janela[0].year, janela[1].year}):
        linhas = _ler_horas_do_zip(pasta_do_inmet, ano, estacao)
        if not linhas:
            # A estação não tem arquivo nesse ano: as horas dele simplesmente faltam.
            continue
        chuvas_do_ano, rajadas_do_ano, horas_do_ano = _somar_horas(linhas, janela)
        chuvas, rajadas, horas = (
            chuvas + chuvas_do_ano,
            rajadas + rajadas_do_ano,
            horas + horas_do_ano,
        )
    if rajadas and max(rajadas) == 0:
        rajadas, horas = [], 0
    return {
        "janela_utc": f"{janela[0]:%Y-%m-%d %H}h a {janela[1]:%Y-%m-%d %H}h",
        # Soma em decimal (arredondada a 0,1 mm), como a medição é registrada.
        "chuva_no_bruto": round(sum(chuvas), 1) if chuvas else None,
        "rajada_no_bruto": round(max(rajadas) * 3.6, 2) if rajadas else None,
        "horas_com_chuva_e_rajada": horas,
    }


def conferir_dias_do_inmet(pasta_bruta: Path, pasta_processada: Path) -> dict[str, Any]:
    """Sorteia dias publicados e refaz cada um a partir do ZIP.

    Também conta os pares de estação e dia publicados com valores diferentes em páginas diferentes.
    """
    publicados = listar_dias_publicados(pasta_processada).dropna(subset=["codigo_da_estacao"])
    valores_por_dia = publicados.groupby(["codigo_da_estacao", "data"])[
        ["chuva_em_milimetros", "rajada_maxima_em_quilometros_por_hora"]
    ].nunique(dropna=False)
    inconsistentes = int((valores_por_dia > 1).any(axis=1).sum())
    unicos = publicados.drop_duplicates(["codigo_da_estacao", "data"]).sort_values(
        ["codigo_da_estacao", "data"]
    )
    sorteio = random.Random(SEMENTE)  # noqa: S311
    posicoes = sorted(sorteio.sample(range(len(unicos)), QUANTIDADE_DE_DIAS_DO_INMET))
    registros = []
    for _, dia in unicos.iloc[posicoes].iterrows():
        refeito = refazer_dia_do_inmet(
            pasta_bruta / "inmet", dia["codigo_da_estacao"], date.fromisoformat(dia["data"])
        )
        registros.append(
            {
                "estacao": dia["codigo_da_estacao"],
                "data_local": dia["data"],
                "pagina": dia["pagina"],
                "chuva_publicada": _ou_nada(dia["chuva_em_milimetros"]),
                "rajada_publicada": _ou_nada(dia["rajada_maxima_em_quilometros_por_hora"]),
                "tipo_de_dia_publicado": dia["tipo_de_dia"],
                **refeito,
            }
        )
    return {
        "dias_publicados_distintos": len(unicos),
        "dias_com_valores_diferentes_entre_paginas": inconsistentes,
        "amostra": registros,
    }


SQL_DO_PERFIL_HORARIO_DA_ANEEL = """
SELECT hour(inicio) AS hora_local,
       count(*) FILTER (WHERE programada) AS programadas,
       count(*) FILTER (WHERE NOT programada) AS nao_programadas
FROM interrupcoes WHERE entra_na_contagem AND ano < $ano_do_formato_novo
GROUP BY ALL ORDER BY ALL
"""

# Hora (UTC) da temperatura máxima de cada estação em cada dia UTC: se o arquivo
# está mesmo em UTC, a máxima cai por volta de 17h-19h UTC (14h-16h no Paraná).
SQL_DA_HORA_DA_TEMPERATURA_MAXIMA = """
SELECT hora_utc, count(*) AS dias FROM (
    -- Com duas horas empatadas na máxima, vale a primeira: o resultado não varia.
    SELECT arg_max(hour(instante_utc), temperatura
                   ORDER BY temperatura DESC, instante_utc) AS hora_utc
    FROM medicoes_horarias WHERE temperatura IS NOT NULL
    GROUP BY estacao, CAST(instante_utc AS DATE)
    HAVING count(temperatura) = 24
) GROUP BY ALL ORDER BY ALL
"""


def conferir_fusos(conexao: Any, ano_do_formato_novo: int) -> dict[str, Any]:
    """Indícios do fuso de cada fonte, a partir do perfil das horas."""
    return {
        "aneel_inicio_por_hora_local": conexao.execute(
            SQL_DO_PERFIL_HORARIO_DA_ANEEL, {"ano_do_formato_novo": ano_do_formato_novo}
        )
        .df()
        .to_dict("records"),
        "inmet_hora_utc_da_temperatura_maxima": conexao.execute(SQL_DA_HORA_DA_TEMPERATURA_MAXIMA)
        .df()
        .to_dict("records"),
    }
