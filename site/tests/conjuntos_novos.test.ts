import assert from "node:assert/strict";
import test from "node:test";

import { montarAvisoDosConjuntosNovos } from "../src/dados/conjuntos_novos.ts";

const conjunto = (nome: string, anos: number[]) => ({
  nome_do_conjunto: nome,
  indicadores_por_ano: anos.map((ano) => ({ ano })),
});

test("o aviso cita cada conjunto que só aparece depois do primeiro ano da série", () => {
  const conjuntos = [
    conjunto("Campo Mourão", [2020, 2021, 2022]),
    conjunto("Campo Bonito", [2022, 2023]),
    conjunto("Ubiratã", [2023]),
  ];

  assert.equal(
    montarAvisoDosConjuntosNovos(conjuntos, 2020),
    "Os conjuntos Campo Bonito (desde 2022) e Ubiratã (desde 2023) só aparecem nos dados da ANEEL a partir " +
      "desses anos; antes disso, os números desta página não os incluem.",
  );
});

test("com um conjunto só, a frase fica no singular", () => {
  assert.equal(
    montarAvisoDosConjuntosNovos([conjunto("Campo Bonito", [2022, 2023])], 2020),
    "O conjunto Campo Bonito (desde 2022) só aparece nos dados da ANEEL a partir desse ano; antes disso, os " +
      "números desta página não o incluem.",
  );
});

test("sem conjunto novo não há aviso", () => {
  assert.equal(montarAvisoDosConjuntosNovos([conjunto("Toledo", [2020, 2025])], 2020), null);
});

test("conjunto sem nenhum ano de indicador não entra no aviso", () => {
  assert.equal(montarAvisoDosConjuntosNovos([conjunto("Sem série", [])], 2020), null);
});
