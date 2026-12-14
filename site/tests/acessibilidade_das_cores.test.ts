/**
 * Testes das contas de acessibilidade de cor: contraste da WCAG, simulação de
 * daltonismo e distância perceptual. São essas contas que garantem, a cada
 * construção, que a escala do mapa continua legível para todos.
 */
import assert from "node:assert/strict";
import test from "node:test";

import {
  avaliarEscalaSequencial,
  calcularContraste,
  calcularDistanciaPerceptual,
  simularVisaoDeCores,
  TIPOS_DE_VISAO,
} from "../src/cores/acessibilidade_das_cores.ts";
import { COR_DO_FUNDO_DO_MAPA, montarCoresDasFaixas } from "../src/mapa/cores.ts";

test("o contraste entre preto e branco é 21 e o de uma cor com ela mesma é 1", () => {
  assert.equal(Math.round(calcularContraste("#000000", "#ffffff")), 21);
  assert.equal(calcularContraste("#7a3b12", "#7a3b12"), 1);
});

test("o contraste não depende da ordem das cores", () => {
  assert.equal(calcularContraste("#1d1b18", "#f7f4ec"), calcularContraste("#f7f4ec", "#1d1b18"));
});

test("na simulação em tons de cinza, os três canais ficam iguais", () => {
  const cinza = simularVisaoDeCores("#d0402a", "cinza");

  assert.equal(cinza.slice(1, 3), cinza.slice(3, 5));
  assert.equal(cinza.slice(3, 5), cinza.slice(5, 7));
});

test("vermelho e verde de mesma luminosidade ficam parecidos para quem tem protanopia", () => {
  const vermelho = "#c0392b";
  const verde = "#4f8a2e";
  const distanciaNormal = calcularDistanciaPerceptual(vermelho, verde);
  const distanciaComProtanopia = calcularDistanciaPerceptual(
    simularVisaoDeCores(vermelho, "protanopia"),
    simularVisaoDeCores(verde, "protanopia"),
  );

  assert.ok(distanciaComProtanopia < distanciaNormal / 2);
});

test("a escala do mapa mantém a ordem das faixas em todas as simulações de visão", () => {
  const avaliacao = avaliarEscalaSequencial(montarCoresDasFaixas(6), COR_DO_FUNDO_DO_MAPA);

  for (const tipo of TIPOS_DE_VISAO) {
    assert.ok(avaliacao[tipo].ordemMantida, `ordem perdida na visão ${tipo}`);
    assert.ok(
      avaliacao[tipo].menorDistanciaEntreVizinhas >= 8,
      `faixas vizinhas parecidas demais na visão ${tipo}: ${avaliacao[tipo].menorDistanciaEntreVizinhas}`,
    );
  }
});

test("uma escala com duas faixas iguais é reprovada", () => {
  const avaliacao = avaliarEscalaSequencial(["#330a5f", "#330a5f", "#fcffa4"], "#0f0d12");

  assert.equal(avaliacao.normal.menorDistanciaEntreVizinhas, 0);
});
