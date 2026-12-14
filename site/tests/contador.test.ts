/** Testes da leitura e escrita dos números que sobem até o valor final. */
import assert from "node:assert/strict";
import test from "node:test";

import { escreverValorDoContador, separarNumeroDoTexto } from "../src/movimento/numero_do_contador.ts";

test("separa o número do texto em volta, guardando as casas decimais", () => {
  assert.deepEqual(separarNumeroDoTexto("6,79 h"), {
    antes: "",
    numero: 6.79,
    casasDecimais: 2,
    depois: " h",
  });
});

test("entende o ponto como separador de milhar", () => {
  assert.deepEqual(separarNumeroDoTexto("3.458.029"), {
    antes: "",
    numero: 3458029,
    casasDecimais: 0,
    depois: "",
  });
});

test("aceita texto antes do número, como em valores em reais", () => {
  assert.deepEqual(separarNumeroDoTexto("R$ 1.234,50"), {
    antes: "R$ ",
    numero: 1234.5,
    casasDecimais: 2,
    depois: "",
  });
});

test("texto sem número não vira contador", () => {
  assert.equal(separarNumeroDoTexto("sem dado"), null);
});

test("escreve o valor intermediário no mesmo formato do final", () => {
  const partes = separarNumeroDoTexto("92%");
  assert.ok(partes);

  assert.equal(escreverValorDoContador(partes, 45.6), "46%");
  assert.equal(escreverValorDoContador(separarNumeroDoTexto("3.458.029") ?? partes, 1234567.4), "1.234.567");
  assert.equal(escreverValorDoContador(separarNumeroDoTexto("6,79 h") ?? partes, 3.1), "3,10 h");
});
