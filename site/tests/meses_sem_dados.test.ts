import assert from "node:assert/strict";
import test from "node:test";

import { montarAvisoDosMesesSemDados } from "../src/dados/meses_sem_dados.ts";

const distribuidoras = [
  { sigla: "COPEL-DIS", nome: "Copel Distribuição" },
  { sigla: "COCEL", nome: "Cocel (Companhia Campolarguense de Energia)" },
];
const lacunas = [
  { sigla_da_distribuidora: "COCEL", ano: 2022, mes: 8, interrupcoes: 0 },
  { sigla_da_distribuidora: "COPEL-DIS", ano: 2025, mes: 6, interrupcoes: 0 },
];

test("o aviso cita mês, ano e distribuidora de cada lacuna, com o nome curto", () => {
  assert.equal(
    montarAvisoDosMesesSemDados(lacunas, distribuidoras),
    "Os arquivos da ANEEL não trazem interrupções da Cocel em agosto de 2022 e da Copel Distribuição em " +
      "junho de 2025; os totais desses anos não incluem esses meses.",
  );
});

test("o aviso pode ficar só com as distribuidoras que atendem o município", () => {
  assert.equal(
    montarAvisoDosMesesSemDados(lacunas, distribuidoras, new Set(["COPEL-DIS"])),
    "Os arquivos da ANEEL não trazem interrupções da Copel Distribuição em junho de 2025; o total desse ano não inclui esse mês.",
  );
});

test("sem lacuna não há aviso", () => {
  assert.equal(montarAvisoDosMesesSemDados(lacunas, distribuidoras, new Set(["ESS"])), null);
  assert.equal(montarAvisoDosMesesSemDados([], distribuidoras), null);
});

test("ao lado de um gráfico de um ano só entram os meses que faltam nesse ano", () => {
  const siglas = new Set(["COPEL-DIS", "COCEL"]);

  assert.match(montarAvisoDosMesesSemDados(lacunas, distribuidoras, siglas, 2025) ?? "", /^[^;]*junho de 2025; o total desse ano/);
  assert.doesNotMatch(montarAvisoDosMesesSemDados(lacunas, distribuidoras, siglas, 2025) ?? "", /2022/);
  assert.equal(montarAvisoDosMesesSemDados(lacunas, distribuidoras, siglas, 2024), null);
});

test("um mês com poucas interrupções no arquivo é dito como incompleto, e não como vazio", () => {
  const parcial = [{ sigla_da_distribuidora: "COPEL-DIS", ano: 2025, mes: 6, interrupcoes: 12 }];

  assert.match(montarAvisoDosMesesSemDados(parcial, distribuidoras) ?? "", /^Os arquivos da ANEEL não trazem, ou trazem só em parte, as interrupções da Copel/);
});
