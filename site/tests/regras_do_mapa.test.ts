/** Testes das regras do mapa que não dependem do navegador. */
import assert from "node:assert/strict";
import test from "node:test";

import { encontrarPorNome, normalizarNome } from "../src/mapa/busca.ts";
import { calcularLuminancia, montarCoresDasFaixas } from "../src/mapa/cores.ts";
import { calcularLimitesDasFaixas, encontrarFaixa } from "../src/mapa/faixas.ts";
import { formatarValorDoIndicador } from "../src/mapa/indicadores.ts";

const QUANTIDADE_DE_FAIXAS = 6;

test("limites das faixas dividem os valores em grupos de tamanho parecido", () => {
  const valores = Array.from({ length: 600 }, (_, posicao) => posicao + 1);

  const limites = calcularLimitesDasFaixas(valores, QUANTIDADE_DE_FAIXAS, 5);

  assert.deepEqual(limites, [100, 200, 300, 400, 500]);
});

test("limites são arredondados para o passo e nunca se repetem", () => {
  const valores = [1, 1, 1, 1, 2, 2, 2, 3, 40, 80, 81, 82];

  const limites = calcularLimitesDasFaixas(valores, QUANTIDADE_DE_FAIXAS, 5);

  assert.deepEqual(limites, [...new Set(limites)]);
  assert.ok(limites.every((limite) => limite % 5 === 0));
  assert.ok(limites.every((limite, posicao) => posicao === 0 || limite > limites[posicao - 1]));
});

test("valores ausentes não entram no cálculo dos limites", () => {
  const limites = calcularLimitesDasFaixas([null, 10, 20, null, 30, 40, 50, 60], 3, 1);

  assert.equal(limites.length, 2);
});

test("a faixa de um valor é a posição dele entre os limites", () => {
  const limites = [100, 200, 300];

  assert.equal(encontrarFaixa(50, limites), 0);
  assert.equal(encontrarFaixa(100, limites), 1, "o limite pertence à faixa de cima");
  assert.equal(encontrarFaixa(250, limites), 2);
  assert.equal(encontrarFaixa(999, limites), 3);
});

test("valor ausente não tem faixa", () => {
  assert.equal(encontrarFaixa(null, [100, 200]), null);
});

test("no tema claro as faixas escurecem; no escuro, clareiam", () => {
  const { claro, escuro } = montarCoresDasFaixas(QUANTIDADE_DE_FAIXAS);

  const luminanciasNoClaro = claro.map(calcularLuminancia);
  const luminanciasNoEscuro = escuro.map(calcularLuminancia);
  assert.equal(claro.length, QUANTIDADE_DE_FAIXAS);
  assert.equal(escuro.length, QUANTIDADE_DE_FAIXAS);
  for (let posicao = 1; posicao < QUANTIDADE_DE_FAIXAS; posicao += 1) {
    assert.ok(luminanciasNoClaro[posicao] < luminanciasNoClaro[posicao - 1]);
    assert.ok(luminanciasNoEscuro[posicao] > luminanciasNoEscuro[posicao - 1]);
  }
});

test("faixas vizinhas diferem em luminosidade, não só em matiz", () => {
  // Quem não distingue vermelho de verde ainda separa as faixas pelo claro e escuro.
  const DIFERENCA_MINIMA_DE_LUMINANCIA = 0.03;
  const { claro, escuro } = montarCoresDasFaixas(QUANTIDADE_DE_FAIXAS);

  for (const cores of [claro, escuro]) {
    const luminancias = cores.map(calcularLuminancia);
    for (let posicao = 1; posicao < luminancias.length; posicao += 1) {
      const diferenca = Math.abs(luminancias[posicao] - luminancias[posicao - 1]);
      assert.ok(diferenca >= DIFERENCA_MINIMA_DE_LUMINANCIA, `${cores[posicao]}: ${diferenca}`);
    }
  }
});

test("valores são escritos conforme o tipo do indicador", () => {
  assert.equal(formatarValorDoIndicador("inteiro", 93.96), "94");
  assert.equal(formatarValorDoIndicador("duracao", 150), "2 h 30 min");
  assert.equal(formatarValorDoIndicador("percentual", 83.06), "83%");
  assert.equal(formatarValorDoIndicador("percentual", null), "sem dado");
});

test("a busca ignora acentos, maiúsculas e espaços sobrando", () => {
  assert.equal(normalizarNome("  São José dos Pinhais "), "sao jose dos pinhais");
});

test("a busca prefere o nome exato e aceita o começo do nome", () => {
  const itens = [
    { chave: "1", nome: "Toledo" },
    { chave: "2", nome: "São José dos Pinhais" },
    { chave: "3", nome: "São José da Boa Vista" },
  ];

  assert.equal(encontrarPorNome("toledo", itens)?.chave, "1");
  assert.equal(encontrarPorNome("sao jose dos", itens)?.chave, "2");
  assert.equal(encontrarPorNome("curitiba", itens), null);
  assert.equal(encontrarPorNome("", itens), null);
});
