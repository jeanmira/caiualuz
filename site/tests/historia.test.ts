/**
 * Testes das contas da história contada na página inicial: o ano mostrado
 * conforme a rolagem e as faixas de cada ano guardadas no HTML. São funções
 * puras, sem GSAP nem navegador.
 */
import assert from "node:assert/strict";
import test from "node:test";

import { calcularCaixaDoDesenho, calcularEnquadramento } from "../src/historia/geometria.ts";
import {
  escolherPosicaoDoAno,
  escreverFaixasDeCadaAno,
  lerFaixasDeCadaAno,
  separarProgresso,
} from "../src/historia/linha_do_tempo.ts";

test("a caixa de um desenho cobre todos os seus pontos", () => {
  const caixa = calcularCaixaDoDesenho("M10,20L30,25L15,60ZM5,40L8,41Z");

  assert.deepEqual(caixa, { x: 5, y: 20, largura: 25, altura: 40 });
});

test("a caixa aceita números negativos e decimais", () => {
  const caixa = calcularCaixaDoDesenho("M-2.5,3L4.5,-1.5L1,0Z");

  assert.deepEqual(caixa, { x: -2.5, y: -1.5, largura: 7, altura: 4.5 });
});

test("o enquadramento centraliza a forma e respeita a margem", () => {
  const tela = { largura: 800, altura: 600 };
  const caixa = { x: 100, y: 100, largura: 100, altura: 50 };

  const enquadramento = calcularEnquadramento(caixa, tela, { margem: 0.1, escalaMaxima: 20 });

  // A forma ocupa 80% da largura (margem de 10% de cada lado).
  assert.equal(enquadramento.escala, 6.4);
  const centroDepoisDoZoom = {
    horizontal: (caixa.x + caixa.largura / 2) * enquadramento.escala + enquadramento.deslocamentoHorizontal,
    vertical: (caixa.y + caixa.altura / 2) * enquadramento.escala + enquadramento.deslocamentoVertical,
  };
  assert.deepEqual(centroDepoisDoZoom, { horizontal: 400, vertical: 300 });
});

test("o enquadramento não passa da escala máxima em formas pequenas", () => {
  const enquadramento = calcularEnquadramento(
    { x: 10, y: 10, largura: 1, altura: 1 },
    { largura: 800, altura: 600 },
    { margem: 0.1, escalaMaxima: 5 },
  );

  assert.equal(enquadramento.escala, 5);
});

test("o ano acompanha a rolagem e nunca sai da lista", () => {
  assert.equal(escolherPosicaoDoAno(0, 7), 0);
  assert.equal(escolherPosicaoDoAno(0.5, 7), 3);
  assert.equal(escolherPosicaoDoAno(0.999, 7), 6);
  assert.equal(escolherPosicaoDoAno(1, 7), 6);
  assert.equal(escolherPosicaoDoAno(-0.2, 7), 0);
});

test("o progresso da rolagem se divide entre dois anos vizinhos e fica preso às pontas", () => {
  assert.deepEqual(separarProgresso(2.25, 7), { anterior: 2, seguinte: 3, fracao: 0.25, maisProximo: 2 });
  assert.deepEqual(separarProgresso(2.75, 7), { anterior: 2, seguinte: 3, fracao: 0.75, maisProximo: 3 });
  assert.deepEqual(separarProgresso(-1, 7), { anterior: 0, seguinte: 1, fracao: 0, maisProximo: 0 });
  assert.deepEqual(separarProgresso(9, 7), { anterior: 6, seguinte: 6, fracao: 0, maisProximo: 6 });
  assert.deepEqual(separarProgresso(3, 7), { anterior: 3, seguinte: 4, fracao: 0, maisProximo: 3 });
  assert.deepEqual(separarProgresso(0.5, 7), { anterior: 0, seguinte: 1, fracao: 0.5, maisProximo: 1 });
});

test("com um ano só, ou nenhum, o progresso fica sempre na primeira posição", () => {
  assert.deepEqual(separarProgresso(0.7, 1), { anterior: 0, seguinte: 0, fracao: 0, maisProximo: 0 });
  assert.deepEqual(separarProgresso(0.7, 0), { anterior: 0, seguinte: 0, fracao: 0, maisProximo: 0 });
});

test("as faixas de cada ano vão e voltam do HTML sem perder o sem dado", () => {
  const faixas = [0, 3, null, 5];

  const texto = escreverFaixasDeCadaAno(faixas);

  assert.equal(texto, "0 3 - 5");
  assert.deepEqual(lerFaixasDeCadaAno(texto), faixas);
});

test("atributo de faixas vazio não vira a faixa zero", () => {
  assert.deepEqual(lerFaixasDeCadaAno(""), []);
});

test("sem anos, a posição do ano é sempre a primeira", () => {
  assert.equal(escolherPosicaoDoAno(0.5, 0), 0);
});
