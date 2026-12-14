"""Extração do contorno dos conjuntos elétricos da base geográfica da distribuidora.

A ANEEL publica a Base de Dados Geográfica da Distribuidora (BDGD) como um
banco de dados geográfico compactado. A camada ``CONJ`` traz um polígono para
cada conjunto de unidades consumidoras, que é a área em que valem os limites
de DEC e FEC.
"""

import json
import logging
import zipfile
from collections.abc import Collection, Iterable, Sequence
from datetime import date
from pathlib import Path, PurePosixPath

import numpy as np
import pyogrio.errors
import pyogrio.raw
import shapely

from caiualuz.limpeza.textos import padronizar_nome_proprio

registro = logging.getLogger(__name__)

EXTENSAO_DA_BASE = ".gdb"
CAMADA_DOS_CONJUNTOS = "CONJ"
COLUNA_DO_CODIGO = "COD_ID"
COLUNA_DO_NOME = "NOME"
# Em graus: cerca de 300 metros. O contorno original tem detalhe de rua, muito
# além do que aparece em um mapa do estado inteiro.
TOLERANCIA_DA_SIMPLIFICACAO_EM_GRAUS = 0.003
# Quatro casas decimais de grau são cerca de 10 metros.
PRECISAO_DAS_COORDENADAS_EM_GRAUS = 0.0001
CASAS_DECIMAIS_DAS_COORDENADAS = 4
# A maior base em uso (Copel, 2025) tem cerca de 8 GB descompactada.
TAMANHO_MAXIMO_DA_BASE_DESCOMPACTADA_EM_BYTES = 30 * 1024**3


def extrair_malha_dos_conjuntos(
    caminhos_das_bases_compactadas: Sequence[Path],
    destino: Path,
    data_base: date | None = None,
    codigos_de_interesse: Collection[int] | None = None,
) -> Path:
    """Grava em GeoJSON o contorno simplificado dos conjuntos elétricos de várias bases.

    As bases usam o sistema de coordenadas SIRGAS 2000, que na escala de um
    mapa coincide com o WGS 84 esperado pelo GeoJSON (a diferença é menor que
    um metro); por isso as coordenadas são gravadas sem conversão.

    Args:
        caminhos_das_bases_compactadas: arquivos ZIP, um por distribuidora.
        destino: arquivo GeoJSON de saída.
        data_base: data a que as bases se referem, registrada no arquivo.
        codigos_de_interesse: se informado, só estes conjuntos são gravados
            (as distribuidoras que atuam em vários estados têm conjuntos fora
            do estado analisado).

    Raises:
        ValueError: se algum arquivo não for uma base com a camada de conjuntos.
    """
    conjunto_por_codigo: dict[int, dict] = {}
    for caminho in caminhos_das_bases_compactadas:
        for conjunto in _extrair_conjuntos_de_uma_base(caminho):
            codigo = conjunto["properties"]["codigo_do_conjunto"]
            if codigos_de_interesse is None or codigo in codigos_de_interesse:
                conjunto_por_codigo.setdefault(codigo, conjunto)
    malha = {
        "type": "FeatureCollection",
        "data_base": data_base.isoformat() if data_base else None,
        "features": [conjunto_por_codigo[codigo] for codigo in sorted(conjunto_por_codigo)],
    }
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(malha, ensure_ascii=False), encoding="utf-8")
    return destino


def _extrair_conjuntos_de_uma_base(caminho_da_base_compactada: Path) -> list[dict]:
    codigos, nomes, contornos = _ler_camada_dos_conjuntos(caminho_da_base_compactada)
    contornos = shapely.simplify(
        contornos, TOLERANCIA_DA_SIMPLIFICACAO_EM_GRAUS, preserve_topology=True
    )
    contornos = shapely.set_precision(contornos, PRECISAO_DAS_COORDENADAS_EM_GRAUS)
    return montar_conjuntos(codigos, nomes, contornos)


def montar_conjuntos(
    codigos: Iterable[int], nomes: Iterable[str], contornos: Iterable[shapely.Geometry | None]
) -> list[dict]:
    """Monta um registro do GeoJSON para cada conjunto que tem contorno.

    Um conjunto pode vir sem geometria na base, ou com uma área tão pequena
    que some na simplificação. Esses ficam de fora, com um aviso, em vez de
    derrubar a extração inteira.
    """
    conjuntos = []
    for codigo, nome, contorno in zip(codigos, nomes, contornos, strict=True):
        if contorno is None or contorno.is_empty:
            registro.warning("Conjunto %d sem contorno na base geográfica.", int(codigo))
            continue
        conjuntos.append(
            {
                "type": "Feature",
                "properties": {
                    "codigo_do_conjunto": int(codigo),
                    "nome_do_conjunto": padronizar_nome_proprio(str(nome)),
                },
                "geometry": _converter_em_multipoligono(contorno),
            }
        )
    return conjuntos


def _ler_camada_dos_conjuntos(
    caminho_da_base_compactada: Path,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    # "/vsizip/" faz a biblioteca ler a base de dentro do ZIP, sem descompactar
    # mais de um gigabyte em disco para usar uma única camada.
    pasta_da_base = _encontrar_pasta_da_base(caminho_da_base_compactada)
    caminho_dentro_do_arquivo = f"/vsizip/{caminho_da_base_compactada.resolve()}/{pasta_da_base}"
    try:
        _, _, contornos_em_wkb, (codigos, nomes) = pyogrio.raw.read(
            caminho_dentro_do_arquivo,
            layer=CAMADA_DOS_CONJUNTOS,
            columns=[COLUNA_DO_CODIGO, COLUNA_DO_NOME],
        )
    except pyogrio.errors.DataSourceError as falha:
        raise ValueError(
            f"{caminho_da_base_compactada.name} não é uma base geográfica com a camada "
            f"{CAMADA_DOS_CONJUNTOS}."
        ) from falha
    return codigos, nomes, shapely.from_wkb(contornos_em_wkb)


def _encontrar_pasta_da_base(caminho_da_base_compactada: Path) -> str:
    """Nome da pasta ``.gdb`` que fica na raiz do arquivo compactado."""
    try:
        with zipfile.ZipFile(caminho_da_base_compactada) as arquivo_compactado:
            _recusar_base_grande_demais(arquivo_compactado, caminho_da_base_compactada.name)
            pastas_na_raiz = {
                PurePosixPath(nome).parts[0] for nome in arquivo_compactado.namelist()
            }
    except zipfile.BadZipFile as falha:
        raise ValueError(
            f"{caminho_da_base_compactada.name} não é um arquivo ZIP válido."
        ) from falha
    pastas_de_base = sorted(pasta for pasta in pastas_na_raiz if pasta.endswith(EXTENSAO_DA_BASE))
    if len(pastas_de_base) != 1:
        raise ValueError(
            f"{caminho_da_base_compactada.name} deveria conter exatamente uma pasta "
            f"{EXTENSAO_DA_BASE}; contém {len(pastas_de_base)}."
        )
    return pastas_de_base[0]


def _recusar_base_grande_demais(arquivo_compactado: zipfile.ZipFile, nome: str) -> None:
    """Confere o tamanho declarado do conteúdo antes de entregar o arquivo ao leitor.

    O download já limita o tamanho do arquivo compactado, mas um arquivo
    adulterado poderia declarar pouco e expandir muito ao ser lido.
    """
    tamanho_descompactado = sum(item.file_size for item in arquivo_compactado.infolist())
    if tamanho_descompactado > TAMANHO_MAXIMO_DA_BASE_DESCOMPACTADA_EM_BYTES:
        raise ValueError(
            f"{nome} tem {tamanho_descompactado} bytes depois de descompactado, acima do "
            f"teto de {TAMANHO_MAXIMO_DA_BASE_DESCOMPACTADA_EM_BYTES}."
        )


def _converter_em_multipoligono(contorno: shapely.Geometry) -> dict:
    """Devolve a geometria no formato do GeoJSON, sempre como ``MultiPolygon``.

    A simplificação pode devolver um polígono simples; manter um tipo só
    poupa quem lê o arquivo de tratar dois casos.
    """
    if contorno.geom_type == "Polygon":
        contorno = shapely.MultiPolygon([contorno])
    geometria = json.loads(shapely.to_geojson(contorno))
    geometria["coordinates"] = _arredondar(geometria["coordinates"])
    return geometria


def _arredondar(coordenadas: list) -> list:
    """Arredonda as coordenadas: a conversão para texto deixa resíduos como -53.812300000001."""
    if isinstance(coordenadas[0], (int, float)):
        return [round(valor, CASAS_DECIMAIS_DAS_COORDENADAS) for valor in coordenadas]
    return [_arredondar(parte) for parte in coordenadas]
