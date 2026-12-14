"""Padronização de textos que variam de um arquivo para outro."""

import re
import unicodedata

PALAVRAS_QUE_FICAM_EM_MINUSCULAS = frozenset({"da", "das", "de", "do", "dos", "e"})


def remover_acentos_e_passar_para_maiusculas(texto: str) -> str:
    """Devolve o texto em maiúsculas e sem acentos, para comparar grafias diferentes.

    Os arquivos antigos escrevem ``MANUTENCAO`` e os novos ``Manutenção``; depois
    desta função os dois ficam iguais.
    """
    texto_decomposto = unicodedata.normalize("NFKD", texto)
    texto_sem_acentos = "".join(
        caractere for caractere in texto_decomposto if not unicodedata.combining(caractere)
    )
    return texto_sem_acentos.upper().strip()


def padronizar_nome_proprio(nome: str) -> str:
    """Escreve um nome com iniciais maiúsculas.

    Exemplo: ``"ASSIS CHATEAUBRIAND"`` vira ``"Assis Chateaubriand"``.

    A ANEEL publica os nomes dos conjuntos ora em maiúsculas, ora não; o site
    mostra todos do mesmo jeito.
    """
    palavras = nome.strip().lower().split()
    palavras_padronizadas = [
        palavra
        if posicao > 0 and palavra in PALAVRAS_QUE_FICAM_EM_MINUSCULAS
        else palavra.capitalize()
        for posicao, palavra in enumerate(palavras)
    ]
    return " ".join(palavras_padronizadas)


def montar_endereco_da_pagina(nome: str) -> str:
    """Transforma um nome em trecho de endereço: minúsculas, números e hífens.

    Exemplo: ``"São José dos Pinhais"`` vira ``"sao-jose-dos-pinhais"``. Como o
    resultado vira nome de arquivo e de pasta, nada além desses caracteres passa.
    """
    nome_sem_acentos = remover_acentos_e_passar_para_maiusculas(nome).lower()
    return re.sub(r"[^a-z0-9]+", "-", nome_sem_acentos).strip("-")
