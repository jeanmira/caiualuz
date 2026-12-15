"""Comparação chave a chave entre o recálculo da verificação e os valores publicados.

Critério: inteiros, textos e valores lógicos têm de ser iguais; números reais
podem diferir em até um passo da quarta casa decimal (0,0001), que é a
precisão com que o site e o recálculo gravam os valores. Os dois lados partem
dos mesmos números brutos e das mesmas definições, então qualquer diferença
maior é de implementação, não de arredondamento.
"""

from dataclasses import dataclass
from typing import Any

TOLERANCIA_DOS_NUMEROS_REAIS = 1e-4
FOLGA_DE_PONTO_FLUTUANTE = 1e-9


@dataclass(frozen=True)
class Divergencia:
    """Um valor que difere entre o site e o recálculo."""

    caminho: str
    publicado: Any
    recalculado: Any


def _numeros_iguais(publicado: Any, recalculado: Any) -> bool:
    numericos = all(
        isinstance(valor, int | float) and not isinstance(valor, bool)
        for valor in (publicado, recalculado)
    )
    if not numericos:
        return publicado == recalculado
    if isinstance(publicado, int) and isinstance(recalculado, int):
        return publicado == recalculado
    limite = TOLERANCIA_DOS_NUMEROS_REAIS + FOLGA_DE_PONTO_FLUTUANTE
    return abs(publicado - recalculado) <= limite


def _comparar_dicionarios(
    publicado: dict, recalculado: dict, caminho: str, divergencias: list[Divergencia]
) -> None:
    for chave in sorted(set(publicado) | set(recalculado), key=str):
        if chave not in publicado or chave not in recalculado:
            divergencias.append(
                Divergencia(f"{caminho}/{chave}", publicado.get(chave), recalculado.get(chave))
            )
            continue
        _comparar(publicado[chave], recalculado[chave], f"{caminho}/{chave}", divergencias)


def _comparar(
    publicado: Any, recalculado: Any, caminho: str, divergencias: list[Divergencia]
) -> None:
    if isinstance(publicado, dict) and isinstance(recalculado, dict):
        _comparar_dicionarios(publicado, recalculado, caminho, divergencias)
        return
    listas = isinstance(publicado, list) and isinstance(recalculado, list)
    if listas and len(publicado) == len(recalculado):
        for posicao, (item_publicado, item_recalculado) in enumerate(
            zip(publicado, recalculado, strict=True)
        ):
            _comparar(item_publicado, item_recalculado, f"{caminho}/{posicao}", divergencias)
        return
    if listas or not _numeros_iguais(publicado, recalculado):
        divergencias.append(Divergencia(caminho, publicado, recalculado))


def comparar(publicado: dict[str, Any], recalculado: dict[str, Any]) -> list[Divergencia]:
    """Lista todas as divergências, com o caminho de cada valor (``chave/subchave/...``)."""
    divergencias: list[Divergencia] = []
    _comparar_dicionarios(publicado, recalculado, "", divergencias)
    return divergencias
