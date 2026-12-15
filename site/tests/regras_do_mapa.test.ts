/** Testes das regras do mapa que não dependem do navegador. */
import assert from "node:assert/strict";
import test from "node:test";

import { descreverBuscaSemEscolha, listarPorNome, normalizarNome } from "../src/mapa/busca.ts";
import { calcularContraste } from "../src/cores/acessibilidade_das_cores.ts";
import { COR_DO_FUNDO_DO_MAPA, montarCoresDasFaixas } from "../src/mapa/cores.ts";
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

test("as faixas clareiam do menor para o maior valor e se separam do fundo escuro", () => {
  // Contra o fundo, o contorno claro dos municípios também ajuda a separar as formas.
  const CONTRASTE_MINIMO_COM_O_FUNDO = 1.4;
  const cores = montarCoresDasFaixas(QUANTIDADE_DE_FAIXAS);

  assert.equal(cores.length, QUANTIDADE_DE_FAIXAS);
  for (let posicao = 1; posicao < QUANTIDADE_DE_FAIXAS; posicao += 1) {
    assert.ok(calcularContraste(cores[posicao], "#000000") > calcularContraste(cores[posicao - 1], "#000000"));
  }
  assert.ok(calcularContraste(cores[0], COR_DO_FUNDO_DO_MAPA) >= CONTRASTE_MINIMO_COM_O_FUNDO);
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

  const buscar = (texto: string) => listarPorNome(texto, itens).map((item) => item.chave);

  assert.deepEqual(buscar("toledo"), ["1"]);
  assert.deepEqual(buscar("sao jose dos"), ["2"]);
  assert.deepEqual(buscar("curitiba"), []);
  assert.deepEqual(buscar(""), []);
});

test("com mais de um nome possível a busca mostra quais são, em vez de escolher um", () => {
  const itens = ["São José dos Pinhais", "São José da Boa Vista", "São José das Palmeiras"].map((nome) => ({ chave: nome, nome }));

  const encontrados = listarPorNome("sao jose", itens);

  assert.equal(encontrados.length, 3);
  assert.match(descreverBuscaSemEscolha(encontrados), /^Há 3 nomes .*São José dos Pinhais.*Escreva o nome completo\.$/);
  assert.equal(descreverBuscaSemEscolha([]), "Nenhum nome encontrado.");
});

test("o apóstrofo de Diamante D'Oeste pode ser escrito por extenso", () => {
  const itens = [{ chave: "1", nome: "Diamante D'Oeste" }];

  for (const texto of ["diamante do oeste", "Diamante d’Oeste", "diamante d'oeste"]) {
    assert.equal(listarPorNome(texto, itens).length, 1, texto);
  }
});
