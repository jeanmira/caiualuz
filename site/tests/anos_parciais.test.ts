/**
 * Testes das regras do ano parcial e do formato novo dos arquivos de
 * interrupções: 2026 nunca entra numa comparação entre anos sem aviso.
 */
import assert from "node:assert/strict";
import test from "node:test";

import {
  AVISO_DO_FORMATO_NOVO,
  ehAnoDoFormatoNovo,
  escreverAnoDaAnaliseDeClima,
  montarAvisoDoAnoDasInterrupcoes,
  separarSerieDoFormatoNovo,
} from "../src/dados/anos_parciais.ts";

test("2026 é o primeiro ano do formato novo das interrupções", () => {
  assert.equal(ehAnoDoFormatoNovo(2025), false);
  assert.equal(ehAnoDoFormatoNovo(2026), true);
  assert.equal(ehAnoDoFormatoNovo(2027), true);
});

test("o aviso do ano de formato novo diz até quando há dados", () => {
  assert.equal(
    montarAvisoDoAnoDasInterrupcoes(2026, "2026-09-30"),
    `${AVISO_DO_FORMATO_NOVO} (dados até 30/09/2026)`,
  );
  assert.equal(montarAvisoDoAnoDasInterrupcoes(2025, "2026-09-30"), null);
});

test("a série anual separa os anos do formato novo dos comparáveis", () => {
  const anos = [2024, 2025, 2026];
  const valores = [10, 12, 30];

  const { comparaveis, separados } = separarSerieDoFormatoNovo(anos, valores);

  assert.deepEqual(comparaveis, [10, 12, null]);
  assert.deepEqual(separados, [{ posicao: 2, valor: 30 }]);
});

test("ano do formato novo sem valor não vira ponto separado", () => {
  const { separados } = separarSerieDoFormatoNovo([2025, 2026], [5, null]);

  assert.deepEqual(separados, []);
});

test("a tabela de clima por ano diz que o ano do formato novo fica fora da análise", () => {
  assert.equal(escreverAnoDaAnaliseDeClima(2025), "2025");
  assert.equal(escreverAnoDaAnaliseDeClima(2026), `2026 (${AVISO_DO_FORMATO_NOVO}; fora da análise de clima)`);
});
