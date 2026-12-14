"""Conjuntos extintos que a ANEEL liga ao município contam o período anterior aos atuais."""

from datetime import date

from caiualuz.juncao.conjuntos_antecessores import encontrar_conjuntos_antecessores

TOLEDO = "4127700"
INICIO = {1: date(2022, 1, 1), 2: date(2020, 1, 1), 3: date(2020, 1, 1), 4: date(2020, 1, 1)}
FIM = {1: date(2026, 9, 30), 2: date(2021, 12, 31), 3: date(2026, 9, 30), 4: date(2021, 12, 31)}


def test_antecessor_e_o_conjunto_ligado_ao_municipio_que_terminou_antes_do_atual() -> None:
    ligacao = {1: {TOLEDO}, 2: {TOLEDO, "4100103"}, 3: {TOLEDO}, 4: {"4100103"}}

    antecessores = encontrar_conjuntos_antecessores(TOLEDO, (1,), ligacao, INICIO, FIM)

    # 3 ainda existe (não é antecessor); 4 não é ligado ao município.
    assert antecessores == (2,)


def test_municipio_com_conjunto_desde_o_inicio_nao_ganha_antecessor() -> None:
    ligacao = {2: {TOLEDO}, 3: {TOLEDO}}

    assert encontrar_conjuntos_antecessores(TOLEDO, (3,), ligacao, INICIO, FIM) == ()


def test_sem_data_de_inicio_do_conjunto_atual_nao_ha_como_saber_o_antecessor() -> None:
    ligacao = {2: {TOLEDO}, 9: {TOLEDO}}

    assert encontrar_conjuntos_antecessores(TOLEDO, (9,), ligacao, INICIO, FIM) == ()
