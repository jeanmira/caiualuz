/**
 * Testes do site já construído (pasta dist), sem navegador.
 *
 * Execute "npm run build" antes. Conferem que o mapa chega pronto no HTML:
 * todos os municípios, cada um com a cor que os dados pedem e com o link para
 * a sua página.
 */
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";
import { gzipSync } from "node:zlib";

import type { Mapa } from "../src/dados/tipos.ts";
import { montarCoresDasFaixas } from "../src/mapa/cores.ts";
import { QUANTIDADE_DE_FAIXAS } from "../src/mapa/dados_do_mapa.ts";
import { encontrarFaixa } from "../src/mapa/faixas.ts";
import type { DadosDoMapa, FormaDoConjunto } from "../src/mapa/tipos.ts";

const PASTA_DO_SITE = path.resolve("dist");
const PASTA_DOS_DADOS = path.resolve("..", "data", "processed");
const LIMITE_DE_JAVASCRIPT_COMPRIMIDO_EM_BYTES = 50_000;

const paginaInicial = readFileSync(path.join(PASTA_DO_SITE, "index.html"), "utf-8");
const mapa = JSON.parse(readFileSync(path.join(PASTA_DOS_DADOS, "mapa.json"), "utf-8")) as Mapa;
const dadosDoMapa = JSON.parse(
  readFileSync(path.join(PASTA_DO_SITE, "mapa", "dados.json"), "utf-8"),
) as DadosDoMapa;

interface FormaNoHtml {
  chave: string;
  faixa: number | null;
  endereco: string;
  rotulo: string;
}

function listarFormasDoMapa(): FormaNoHtml[] {
  const marcacoes = paginaInicial.match(/<a\b[^>]*class="forma[^>]*>/g) ?? [];
  return marcacoes.map((marcacao) => {
    const lerAtributo = (nome: string) => new RegExp(`${nome}="([^"]*)"`).exec(marcacao)?.[1] ?? "";
    const faixa = /faixa-(\d)/.exec(lerAtributo("class"))?.[1];
    return {
      chave: lerAtributo("data-chave"),
      faixa: faixa === undefined ? null : Number(faixa),
      endereco: lerAtributo("href"),
      rotulo: lerAtributo("aria-label"),
    };
  });
}

test("o SVG da página inicial tem todos os municípios do estado, uma vez cada", () => {
  const chavesNoHtml = listarFormasDoMapa().map((forma) => forma.chave);
  const codigosNosDados = mapa.municipios.map((municipio) => municipio.codigo_ibge);

  assert.equal(chavesNoHtml.length, new Set(chavesNoHtml).size);
  assert.deepEqual(chavesNoHtml.toSorted(), codigosNosDados.toSorted());
  assert.equal(chavesNoHtml.length + mapa.municipios_sem_dados.length, 399);
});

test("a cor de cada município bate com o valor dele no arquivo do pipeline", () => {
  const indicador = dadosDoMapa.camadas.municipios.indicadores[0];
  const anoInicial = dadosDoMapa.anos[dadosDoMapa.posicaoDoAnoInicial];
  const formaPorChave = new Map(listarFormasDoMapa().map((forma) => [forma.chave, forma]));

  for (const municipio of mapa.municipios) {
    const valorNoPipeline =
      municipio.indicadores_por_ano.find((linha) => linha.ano === anoInicial)
        ?.interrupcoes_por_mil_unidades_consumidoras ?? null;
    const valorArredondado = valorNoPipeline === null ? null : Math.round(valorNoPipeline);

    assert.equal(
      formaPorChave.get(municipio.codigo_ibge)?.faixa,
      encontrarFaixa(valorArredondado, indicador.limites),
      `cor errada em ${municipio.nome}`,
    );
  }
});

test("municípios com valor maior nunca ficam em faixa mais clara", () => {
  const camada = dadosDoMapa.camadas.municipios;
  const formaPorChave = new Map(listarFormasDoMapa().map((forma) => [forma.chave, forma]));
  const pares = camada.itens
    .map((item) => ({
      valor: item.valores[0][dadosDoMapa.posicaoDoAnoInicial],
      faixa: formaPorChave.get(item.chave)?.faixa ?? null,
    }))
    .filter((par): par is { valor: number; faixa: number } => par.valor !== null)
    .toSorted((primeiro, segundo) => primeiro.valor - segundo.valor);

  for (let posicao = 1; posicao < pares.length; posicao += 1) {
    assert.ok(pares[posicao].faixa >= pares[posicao - 1].faixa);
  }
  assert.equal(new Set(pares.map((par) => par.faixa)).size, QUANTIDADE_DE_FAIXAS);
});

test("as cores declaradas no HTML são as da escala, nos temas claro e escuro", () => {
  const cores = montarCoresDasFaixas(QUANTIDADE_DE_FAIXAS);
  const declarar = (lista: string[]) =>
    lista.map((cor, posicao) => `--faixa-${posicao}:${cor}`).join(";");

  assert.ok(paginaInicial.includes(`.mapa-interativo{${declarar(cores.claro)}}`));
  assert.ok(
    paginaInicial.includes(
      `@media (prefers-color-scheme:dark){.mapa-interativo{${declarar(cores.escuro)}}}`,
    ),
  );
});

test("cada município do mapa é um link para uma página que existe", () => {
  for (const forma of listarFormasDoMapa()) {
    assert.match(forma.endereco, /^\/.*municipio\/[a-z0-9-]+\/$/);
    const pasta = forma.endereco.slice(forma.endereco.indexOf("municipio/"));
    assert.ok(existsSync(path.join(PASTA_DO_SITE, pasta, "index.html")), forma.endereco);
  }
});

test("cada município tem rótulo para leitor de tela com o nome e o valor", () => {
  const nomePorChave = new Map(mapa.municipios.map((municipio) => [municipio.codigo_ibge, municipio.nome]));

  for (const forma of listarFormasDoMapa()) {
    const nome = nomePorChave.get(forma.chave) ?? "";
    assert.ok(forma.rotulo.startsWith(`${nome}: `), forma.rotulo);
    assert.match(forma.rotulo, /Interrupções, por mil unidades consumidoras, em \d{4}/);
  }
});

test("a tabela abaixo do mapa tem uma linha por município", () => {
  const tabela = /<table data-tabela[\s\S]*?<\/table>/.exec(paginaInicial)?.[0] ?? "";

  assert.equal((tabela.match(/<th scope="row"/g) ?? []).length, mapa.municipios.length);
});

test("a página inicial só carrega JavaScript de arquivo do próprio site", () => {
  const scripts = paginaInicial.match(/<script\b[^>]*>/g) ?? [];

  assert.equal(scripts.length, 1);
  assert.match(scripts[0], /^<script type="module" src="\/[^"]*_astro\/[^"]+\.js">$/);
  assert.match(paginaInicial, /Content-Security-Policy" content="default-src 'none'; script-src 'self';/);
});

test("o JavaScript da página inicial fica dentro do limite, comprimido", () => {
  const pasta = path.join(PASTA_DO_SITE, "_astro");
  const tamanhoComprimido = readdirSync(pasta)
    .filter((arquivo) => arquivo.endsWith(".js"))
    .reduce((soma, arquivo) => soma + gzipSync(readFileSync(path.join(pasta, arquivo))).length, 0);

  assert.ok(tamanhoComprimido > 0);
  assert.ok(
    tamanhoComprimido <= LIMITE_DE_JAVASCRIPT_COMPRIMIDO_EM_BYTES,
    `JavaScript comprimido: ${tamanhoComprimido} bytes`,
  );
});

test("toda forma da camada de conjuntos tem dados para pintar", () => {
  const formas = JSON.parse(
    readFileSync(path.join(PASTA_DO_SITE, "mapa", "conjuntos.json"), "utf-8"),
  ) as FormaDoConjunto[];
  const chavesComDados = new Set(dadosDoMapa.camadas.conjuntos.itens.map((item) => item.chave));

  for (const forma of formas) assert.ok(chavesComDados.has(forma.chave), forma.chave);
});
