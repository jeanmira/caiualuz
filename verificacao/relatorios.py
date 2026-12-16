"""Gravação dos resultados: JSON determinístico e as tabelas Markdown geradas.

``fontes.md`` e ``amostras.md`` são inteiramente gerados por este módulo (o
texto de abertura explica o método); ``linhagem.md`` e ``comparacao.md`` são
escritos à mão a partir dos JSON, porque cada diferença precisa de explicação.
"""

import json
import math
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from verificacao.amostras import QUANTIDADE_DE_DIAS_DO_INMET, QUANTIDADE_DE_INTERRUPCOES, SEMENTE

# Lista só de números, textos ou nulos: fica numa linha só, para o arquivo ser
# pequeno e o diff mostrar um município ou conjunto por linha.
FORMATO_DE_LISTA_SIMPLES = re.compile(r"\[([^\[\]{}]*)\]")
QUEBRA_DO_RECUO = re.compile(r"\s*\n\s*")
TOLERANCIA_DA_CHUVA_EM_MILIMETROS = 0.05
TOLERANCIA_DA_RAJADA_EM_QUILOMETROS_POR_HORA = 0.01
PAGINAS_MOSTRADAS_POR_INTERRUPCAO = 3

TEXTO_DA_AMOSTRA_DE_INTERRUPCOES = (
    "População: as interrupções do recorte que entram nas contagens publicadas (3 minutos ou "
    "mais, distribuidoras e conjuntos do recorte, linhas inteiramente iguais contadas uma "
    "vez), ordenadas por arquivo, conjunto, início, fim e identificador. Cada sorteada foi "
    "procurada no Parquet original com `pyarrow` (sem DuckDB), pelo identificador, e "
    "conferida em conjunto, início, fim e, a partir de 2026, município. Início e fim estão no"
    " horário local, como a ANEEL publica (o Parquet não traz fuso; o perfil das horas abaixo"
    " confirma). Até 2025 o arquivo não traz município: a coluna mostra quantos municípios do"
    " Paraná a ligação da ANEEL associa ao conjunto. *Páginas que contam*: páginas de "
    "município cujos conjuntos principais ou antecessores incluem o da interrupção (a "
    "contagem de cada página soma os conjuntos inteiros); vazio quando o conjunto não é "
    "principal nem antecessor de nenhuma página. Essas interrupções entram no total do "
    "estado, mas em nenhuma página (ver linhagem.md). *Confere*: a linha existe no Parquet"
    " original com o mesmo identificador, conjunto, início, fim e município."
)


def converter_para_json(valor: Any) -> Any:
    """Troca tipos do numpy e do pandas por tipos do JSON; ausentes viram ``None``."""
    if isinstance(valor, dict):
        return {str(chave): converter_para_json(item) for chave, item in valor.items()}
    if isinstance(valor, list | tuple):
        return [converter_para_json(item) for item in valor]
    if hasattr(valor, "item") and not isinstance(valor, str):
        valor = valor.item()
    if isinstance(valor, datetime | date):
        return valor.isoformat()
    if isinstance(valor, float) and math.isnan(valor):
        return None
    if valor is not None and type(valor).__name__ in {"NAType", "NaTType"}:
        return None
    return valor


def gravar_json(dados: Any, caminho: Path) -> None:
    """Grava com chaves ordenadas e recuo fixo: mesmos dados, mesmos bytes."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(
        converter_para_json(dados), ensure_ascii=False, sort_keys=True, indent=1, allow_nan=False
    )
    # O JSON nunca tem quebra de linha dentro de um texto (ela vira "\\n"), então
    # só as quebras do recuo são trocadas.
    texto = FORMATO_DE_LISTA_SIMPLES.sub(
        lambda lista: "[" + QUEBRA_DO_RECUO.sub(" ", lista[1]).strip() + "]", texto
    )
    caminho.write_text(texto + "\n", encoding="utf-8")


def _tabela(cabecalho: list[str], linhas: list[list[Any]]) -> str:
    def celula(valor: Any) -> str:
        return "" if valor is None else str(valor).replace("|", "\\|")

    partes = ["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)]
    partes += ["| " + " | ".join(celula(valor) for valor in linha) + " |" for linha in linhas]
    return "\n".join(partes)


def escrever_fontes(fontes: list[dict[str, Any]], caminho: Path) -> None:
    """Gera ``fontes.md``: origem, data do download, tamanho e SHA-256 de cada arquivo bruto."""
    abertura = (
        "# Fontes dos dados brutos\n\n"
        "Gerado por `python -m verificacao` (módulo `verificacao/fontes.py`). Uma linha por "
        "arquivo de `data/raw` e da cópia do IBGE em `data/referencia/ibge`. "
        "*Modificado em* é a data de gravação do arquivo no disco, que o "
        "pipeline usa como data do download (`os.stat`, em UTC). *Gerado em* é a maior data da "
        "coluna `DatGeracaoConjuntoDados`, que a ANEEL grava dentro do arquivo; é ela que "
        '`data/processed/metadados.json` mostra como "atualizado em" (interrupções 2026-11-12, '
        "indicadores e ligação 2026-12-05, autos 2026-12-07).\n\n"
        "Para a ANEEL o pipeline guarda só o conjunto de dados e o nome do recurso; o endereço "
        "final do arquivo é descoberto no catálogo (CKAN) na hora do download e **não é "
        "registrado**. Por isso a origem aparece como a consulta ao catálogo. O SHA-256 permite "
        "conferir se um arquivo baixado de novo é o mesmo usado aqui.\n\n"
    )
    linhas = [
        [
            f"`{fonte['arquivo']}`",
            fonte["origem"],
            fonte["modificado_em_utc"],
            fonte["data_de_geracao_no_arquivo"],
            f"{fonte['tamanho_em_bytes']:,}".replace(",", "."),
            f"`{fonte['sha256']}`",
        ]
        for fonte in fontes
    ]
    cabecalho = ["Arquivo", "Origem", "Modificado em (UTC)", "Gerado em", "Bytes", "SHA-256"]
    caminho.write_text(abertura + _tabela(cabecalho, linhas) + "\n", encoding="utf-8")


def _confere_o_dia(dia: dict[str, Any]) -> str:
    chuva_ok = (dia["chuva_publicada"] is None and dia["chuva_no_bruto"] is None) or (
        dia["chuva_publicada"] is not None
        and dia["chuva_no_bruto"] is not None
        and abs(dia["chuva_publicada"] - dia["chuva_no_bruto"]) <= TOLERANCIA_DA_CHUVA_EM_MILIMETROS
    )
    rajada_ok = (dia["rajada_publicada"] is None and dia["rajada_no_bruto"] is None) or (
        dia["rajada_publicada"] is not None
        and dia["rajada_no_bruto"] is not None
        and abs(dia["rajada_publicada"] - dia["rajada_no_bruto"])
        <= TOLERANCIA_DA_RAJADA_EM_QUILOMETROS_POR_HORA
    )
    return "sim" if chuva_ok and rajada_ok else "**não**"


def _resumir_paginas(paginas: list[str]) -> str:
    """Primeiras páginas da lista, para a tabela caber na tela."""
    sobra = " ..." if len(paginas) > PAGINAS_MOSTRADAS_POR_INTERRUPCAO else ""
    return ", ".join(paginas[:PAGINAS_MOSTRADAS_POR_INTERRUPCAO]) + sobra


def _confere_a_interrupcao(registro: dict[str, Any]) -> str:
    achou = registro["linhas_iguais_no_bruto"] >= 1 and registro["municipio_confere"]
    return "sim" if achou else "**não**"


def _secao_das_interrupcoes(registros: list[dict[str, Any]]) -> str:
    linhas = [
        [
            numero,
            registro["arquivo"],
            f"`{registro['identificador']}`",
            registro["conjunto"],
            registro["municipio"] or f"({registro['municipios_do_conjunto_no_pr']} no PR)",
            registro["inicio_local"],
            registro["fim_local"],
            registro["duracao_em_minutos"],
            "sim" if registro["programada"] else "não",
            registro["linhas_iguais_no_bruto"],
            _resumir_paginas(registro["paginas_que_contam"]),
            _confere_a_interrupcao(registro),
        ]
        for numero, registro in enumerate(registros, start=1)
    ]
    cabecalho = [
        "#", "Arquivo", "Identificador", "Conjunto", "Município", "Início (local)",
        "Fim (local)", "Duração (min)", "Programada", "Linhas no bruto", "Páginas que contam",
        "Confere",
    ]  # fmt: skip
    return _tabela(cabecalho, linhas)


def _secao_dos_dias(resultado: dict[str, Any]) -> str:
    linhas = [
        [
            numero,
            dia["estacao"],
            dia["data_local"],
            dia["janela_utc"],
            dia["pagina"],
            dia["chuva_publicada"],
            dia["chuva_no_bruto"],
            dia["rajada_publicada"],
            dia["rajada_no_bruto"],
            dia["horas_com_chuva_e_rajada"],
            f"`{dia['tipo_de_dia_publicado']}`",
            _confere_o_dia(dia),
        ]
        for numero, dia in enumerate(resultado["amostra"], start=1)
    ]
    cabecalho = [
        "#", "Estação", "Dia (local)", "Janela lida (UTC)", "Página", "Chuva publicada (mm)",
        "Chuva no ZIP (mm)", "Rajada publicada (km/h)", "Rajada no ZIP (km/h)",
        "Horas com chuva e rajada", "Tipo publicado", "Confere",
    ]  # fmt: skip
    return _tabela(cabecalho, linhas)


def _secao_dos_fusos(fusos: dict[str, Any]) -> str:
    aneel = _tabela(
        ["Hora local de início", "Programadas", "Não programadas"],
        [
            [hora["hora_local"], hora["programadas"], hora["nao_programadas"]]
            for hora in fusos["aneel_inicio_por_hora_local"]
        ],
    )
    inmet = _tabela(
        ["Hora UTC da máxima", "Dias"],
        [
            [hora["hora_utc"], hora["dias"]]
            for hora in fusos["inmet_hora_utc_da_temperatura_maxima"]
        ],
    )
    return f"### ANEEL (2020 a 2025)\n\n{aneel}\n\n### INMET (estações do Paraná)\n\n{inmet}\n"


def escrever_amostras(
    interrupcoes: list[dict[str, Any]], dias: dict[str, Any], fusos: dict[str, Any], caminho: Path
) -> None:
    """Gera ``amostras.md``: um registro por linha, com o resultado da conferência."""
    texto = (
        "# Amostras conferidas contra os arquivos brutos\n\n"
        f"Gerado por `python -m verificacao` (módulo `verificacao/amostras.py`). Semente fixa: "
        f"`{SEMENTE}` (`random.Random(semente).sample`).\n\n"
        f"## {QUANTIDADE_DE_INTERRUPCOES} interrupções\n\n"
        + TEXTO_DA_AMOSTRA_DE_INTERRUPCOES
        + "\n\n"
        + _secao_das_interrupcoes(interrupcoes)
        + f"\n\n## {QUANTIDADE_DE_DIAS_DO_INMET} dias do INMET\n\n"
        "População: os dias com chuva e rajada publicados nas páginas (lista dos dias com mais "
        f"interrupções), {dias['dias_publicados_distintos']} pares estação e dia distintos. "
        "Pares com valores diferentes entre páginas: "
        f"{dias['dias_com_valores_diferentes_entre_paginas']}. "
        "Cada dia sorteado foi refeito com o módulo `csv` direto do ZIP anual do INMET. A linha "
        "das H UTC vale de H-1 a H UTC e o dia é o do início dessa hora no horário de Brasília "
        "(UTC-3 desde o fim do horário de verão, em 2019): o dia local D reúne as linhas das 04h "
        "UTC de D às 03h UTC de D+1. Critério: chuva igual a 0,05 mm e rajada a "
        "0,01 km/h (a chuva publicada tem uma casa e a rajada vem de m/s vezes 3,6).\n\n"
        + _secao_dos_dias(dias)
        + "\n\n## Fusos horários\n\n"
        "Se a ANEEL publicasse em UTC, o pico das interrupções programadas (marcadas em horário "
        "comercial) cairia por volta das 11h-13h. Se o INMET publicasse em horário local, a "
        "temperatura máxima cairia por volta das 14h-16h no arquivo; em UTC ela cai às 17h-19h.\n\n"
        + _secao_dos_fusos(fusos)
    )
    caminho.write_text(texto, encoding="utf-8")
