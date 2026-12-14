/**
 * Testes de regressão contra o build de produção (execute "npm run build").
 *
 * Duas partes:
 * - fluxos das páginas principais que os outros testes não cobrem (ranking,
 *   metodologia, página de município e busca no explorador pelo celular);
 * - capturas de referência das mesmas telas no celular e no computador,
 *   comparadas pixel a pixel com tolerância. Uma mudança visual proposital
 *   pede capturas novas: ATUALIZAR_CAPTURAS=1 npm run test:visual.
 *
 * As capturas usam movimento reduzido, para que cada tela apareça no estado
 * final, sem depender do momento de uma animação.
 */
import assert from "node:assert/strict";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import type { Server } from "node:http";
import path from "node:path";
import { after, before, test } from "node:test";

import pixelmatch from "pixelmatch";
import { type Browser, chromium, type Page } from "playwright";
import { PNG } from "pngjs";

import { criarServidorDeArquivos, iniciarServidor } from "./servidor_do_site.ts";

const PASTA_DAS_REFERENCIAS = path.resolve("tests", "capturas-de-referencia");
const PASTA_DAS_DIFERENCAS = path.join(PASTA_DAS_REFERENCIAS, "diferencas");
const ATUALIZAR_CAPTURAS = process.env.ATUALIZAR_CAPTURAS === "1";
const TELAS = {
  celular: { width: 390, height: 844 },
  computador: { width: 1440, height: 900 },
} as const;
// Sensibilidade por pixel do pixelmatch (0 a 1) e parcela máxima de pixels
// diferentes. A folga cobre a suavização de fontes, que muda um pouco entre
// máquinas; uma seção fora do lugar ou uma cor trocada passa bem disso.
const SENSIBILIDADE_POR_PIXEL = 0.15;
const PARCELA_MAXIMA_DE_PIXELS_DIFERENTES = 0.02;

let servidor: Server;
let navegador: Browser;
let enderecoDoSite: string;

before(async () => {
  servidor = criarServidorDeArquivos();
  enderecoDoSite = await iniciarServidor(servidor);
  navegador = await chromium.launch();
});

after(async () => {
  await navegador.close();
  await new Promise((resolver) => servidor.close(resolver));
});

type NomeDaTela = keyof typeof TELAS;

/** Abre um endereço do site com movimento reduzido e espera as fontes carregarem. */
async function abrir(endereco: string, tela: NomeDaTela): Promise<{ pagina: Page; erros: string[] }> {
  const contexto = await navegador.newContext({ viewport: TELAS[tela], reducedMotion: "reduce" });
  const pagina = await contexto.newPage();
  const erros: string[] = [];
  pagina.on("pageerror", (erro) => erros.push(erro.message));
  pagina.on("console", (mensagem) => {
    if (mensagem.type() === "error") erros.push(mensagem.text());
  });
  await pagina.goto(new URL(endereco, enderecoDoSite).href);
  await pagina.evaluate(() => document.fonts.ready);
  return { pagina, erros };
}

/** Compara a tela atual com a captura de referência; sem referência (ou ao atualizar), grava uma. */
async function compararComReferencia(pagina: Page, nome: string): Promise<void> {
  const atual = PNG.sync.read(await pagina.screenshot({ animations: "disabled", caret: "hide" }));
  const caminhoDaReferencia = path.join(PASTA_DAS_REFERENCIAS, `${nome}.png`);
  if (ATUALIZAR_CAPTURAS || !existsSync(caminhoDaReferencia)) {
    mkdirSync(PASTA_DAS_REFERENCIAS, { recursive: true });
    writeFileSync(caminhoDaReferencia, PNG.sync.write(atual));
    return;
  }
  const referencia = PNG.sync.read(readFileSync(caminhoDaReferencia));
  assert.deepEqual([atual.width, atual.height], [referencia.width, referencia.height], `${nome}: tamanho mudou`);
  const diferenca = new PNG({ width: atual.width, height: atual.height });
  const pixelsDiferentes = pixelmatch(atual.data, referencia.data, diferenca.data, atual.width, atual.height, {
    threshold: SENSIBILIDADE_POR_PIXEL,
  });
  const parcela = pixelsDiferentes / (atual.width * atual.height);
  if (parcela > PARCELA_MAXIMA_DE_PIXELS_DIFERENTES) {
    // Grava a tela atual e a diferença para conferir o que mudou (pasta fora do git).
    mkdirSync(PASTA_DAS_DIFERENCAS, { recursive: true });
    writeFileSync(path.join(PASTA_DAS_DIFERENCAS, `${nome}-atual.png`), PNG.sync.write(atual));
    writeFileSync(path.join(PASTA_DAS_DIFERENCAS, `${nome}-diferenca.png`), PNG.sync.write(diferenca));
  }
  assert.ok(
    parcela <= PARCELA_MAXIMA_DE_PIXELS_DIFERENTES,
    `${nome}: ${(parcela * 100).toFixed(2)}% dos pixels mudaram (limite ${PARCELA_MAXIMA_DE_PIXELS_DIFERENTES * 100}%)`,
  );
}

async function abrirPainelPelaBusca(pagina: Page, nome: string): Promise<void> {
  await pagina.locator("[data-campo-de-busca]").scrollIntoViewIfNeeded();
  await pagina.locator("[data-campo-de-busca]").fill(nome);
  await pagina.locator("[data-campo-de-busca]").press("Enter");
  await pagina.locator("[data-painel] [data-nome]").filter({ hasText: nome }).waitFor();
}

test("o ranking lista todos os conjuntos em ordem, cada um com link para a página do conjunto", async () => {
  const { pagina, erros } = await abrir("ranking/", "computador");
  const ranking = JSON.parse(readFileSync(path.resolve("..", "data", "processed", "ranking_de_conjuntos.json"), "utf-8"));

  assert.equal(await pagina.locator("h1").innerText(), "Ranking dos conjuntos elétricos");
  assert.equal(await pagina.locator("ol.ranking > li").count(), ranking.conjuntos.length);
  assert.equal(
    await pagina.locator("ol.ranking > li").first().getAttribute("id"),
    `conjunto-${ranking.conjuntos[0].codigo_do_conjunto}`,
  );
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("a metodologia mostra as nove combinações da análise de sensibilidade e as limitações", async () => {
  const { pagina, erros } = await abrir("metodologia/", "computador");

  assert.equal(await pagina.locator("table tbody tr").first().locator("..").locator("tr").count(), 9);
  assert.ok(await pagina.getByRole("heading", { name: "Limitações" }).isVisible());
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("a página de Toledo traz o nome, os conjuntos, os gráficos com fonte e os avisos dos dados", async () => {
  const { pagina, erros } = await abrir("municipio/toledo/", "celular");

  assert.match(await pagina.locator("h1").innerText(), /Toledo/);
  const figuras = pagina.locator("main figure");
  assert.ok((await figuras.count()) >= 4);
  for (const figura of await figuras.all()) {
    assert.match(await figura.innerText(), /Fontes?:/);
  }
  assert.ok(await pagina.getByText(/não trazem interrupções da Copel Distribuição em junho de 2025/).isVisible());
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("no celular, a busca do explorador abre o painel do município dentro da tela", async () => {
  const { pagina, erros } = await abrir("", "celular");
  await pagina.waitForSelector("[data-mapa][data-pronto]");

  await abrirPainelPelaBusca(pagina, "Maringá");

  const caixa = await pagina.locator("[data-painel]").boundingBox();
  assert.ok(caixa && caixa.x >= 0 && caixa.x + caixa.width <= TELAS.celular.width + 1);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

for (const tela of Object.keys(TELAS) as NomeDaTela[]) {
  test(`capturas de referência no ${tela}: início, explorador com painel, município, ranking e metodologia`, async () => {
    const inicio = await abrir("", tela);
    await compararComReferencia(inicio.pagina, `${tela}-inicio`);
    await inicio.pagina.waitForSelector("[data-mapa][data-pronto]");
    await abrirPainelPelaBusca(inicio.pagina, "Maringá");
    await inicio.pagina.locator("[data-mapa]").scrollIntoViewIfNeeded();
    await compararComReferencia(inicio.pagina, `${tela}-explorador-com-painel`);
    assert.deepEqual(inicio.erros, []);
    await inicio.pagina.context().close();

    for (const [endereco, nome] of [
      ["municipio/toledo/", "municipio-toledo"],
      ["ranking/", "ranking"],
      ["metodologia/", "metodologia"],
    ]) {
      const { pagina, erros } = await abrir(endereco, tela);
      await compararComReferencia(pagina, `${tela}-${nome}`);
      assert.deepEqual(erros, []);
      await pagina.context().close();
    }
  });
}
