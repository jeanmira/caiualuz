/**
 * Acessibilidade das páginas principais com o axe-core, no build de produção
 * (execute "npm run build"). Confere as regras WCAG 2.0, 2.1 e 2.2 nos níveis
 * A e AA, nos dois temas das páginas de leitura e com o painel do explorador
 * aberto. Uma violação é listada com a regra e os elementos afetados.
 */
import assert from "node:assert/strict";
import type { Server } from "node:http";
import { after, before, test } from "node:test";

import AxeBuilder from "@axe-core/playwright";
import { type Browser, chromium, type Page } from "playwright";

import { criarServidorDeArquivos, iniciarServidor } from "./servidor_do_site.ts";

const ETIQUETAS_DAS_REGRAS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const TELA = { width: 1280, height: 800 };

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

async function listarViolacoes(pagina: Page): Promise<string[]> {
  const resultado = await new AxeBuilder({ page: pagina }).withTags(ETIQUETAS_DAS_REGRAS).analyze();
  return resultado.violations.map(
    (violacao) =>
      `${violacao.id} (${violacao.impact}): ${violacao.nodes
        .slice(0, 3)
        .map((no) => no.target.join(" "))
        .join("; ")}`,
  );
}

async function conferirPagina(
  endereco: string,
  opcoes: { tema?: "light" | "dark"; preparar?: (pagina: Page) => Promise<void> } = {},
): Promise<string[]> {
  const contexto = await navegador.newContext({
    viewport: TELA,
    reducedMotion: "reduce",
    colorScheme: opcoes.tema ?? "light",
  });
  try {
    const pagina = await contexto.newPage();
    await pagina.goto(new URL(endereco, enderecoDoSite).href);
    await pagina.evaluate(() => document.fonts.ready);
    if (await pagina.locator("[data-mapa]").count()) await pagina.waitForSelector("[data-mapa][data-pronto]");
    await opcoes.preparar?.(pagina);
    return await listarViolacoes(pagina);
  } finally {
    await contexto.close();
  }
}

for (const endereco of ["", "ranking/", "clima/", "metodologia/", "seus-direitos/", "sobre/", "municipio/toledo/"]) {
  // A página inicial é sempre escura; as páginas de leitura seguem o tema do sistema.
  for (const tema of endereco === "" ? (["dark"] as const) : (["light", "dark"] as const)) {
    test(`sem violação de acessibilidade em /${endereco} (tema ${tema === "light" ? "claro" : "escuro"})`, async () => {
      assert.deepEqual(await conferirPagina(endereco, { tema }), []);
    });
  }
}

test("sem violação de acessibilidade com o painel do explorador aberto", async () => {
  const violacoes = await conferirPagina("", {
    preparar: async (pagina) => {
      await pagina.locator("[data-campo-de-busca]").fill("Toledo");
      await pagina.locator("[data-campo-de-busca]").press("Enter");
      await pagina.locator("[data-painel] [data-nome]").filter({ hasText: "Toledo" }).waitFor();
    },
  });

  assert.deepEqual(violacoes, []);
});

test("sem violação de acessibilidade na página inicial com um município escolhido", async () => {
  const violacoes = await conferirPagina("?municipio=toledo", {
    preparar: async (pagina) => {
      await pagina.waitForSelector('[data-passo="municipio-clima"]:not([hidden])');
    },
  });

  assert.deepEqual(violacoes, []);
});

test("sem violação de acessibilidade com as tabelas recolhidas abertas na página do município", async () => {
  const violacoes = await conferirPagina("municipio/toledo/", {
    preparar: async (pagina) => {
      await pagina.evaluate(() => {
        for (const detalhes of document.querySelectorAll("details")) detalhes.open = true;
      });
    },
  });

  assert.deepEqual(violacoes, []);
});
