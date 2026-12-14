/**
 * Testes do mapa em um navegador de verdade (Chromium, pelo Playwright).
 *
 * Execute "npm run build" antes: os testes servem a pasta dist em um endereço
 * local e conferem a página sem JavaScript e com a interação ligada.
 */
import assert from "node:assert/strict";
import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import path from "node:path";
import { after, before, test } from "node:test";

import { type Browser, type BrowserContextOptions, chromium, type Page } from "playwright";

const PASTA_DO_SITE = path.resolve("dist");
const CODIGO_DE_TOLEDO = "4127700";
const TELA_DE_COMPUTADOR = { width: 1280, height: 800 };
const TELA_DE_CELULAR = { width: 375, height: 700 };
// Folga sobre os 300 ms das transições, para conferir o estado final.
const ESPERA_PELAS_TRANSICOES_EM_MILISSEGUNDOS = 450;
const TIPO_DE_CADA_EXTENSAO: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
};

let servidor: Server;
let navegador: Browser;
let enderecoDoSite: string;

/** Serve os arquivos da pasta dist, como uma hospedagem de site estático. */
function criarServidorDeArquivos(): Server {
  return createServer((pedido, resposta) => {
    let arquivo: string;
    try {
      const caminhoPedido = decodeURIComponent(new URL(pedido.url ?? "/", "http://localhost").pathname);
      arquivo = path.join(PASTA_DO_SITE, caminhoPedido);
    } catch {
      // Endereço com codificação inválida, como "%E0%A4%A".
      resposta.writeHead(400).end();
      return;
    }
    // Impede que um endereço com ".." leia arquivos de fora da pasta do site.
    if (arquivo !== PASTA_DO_SITE && !arquivo.startsWith(PASTA_DO_SITE + path.sep)) {
      resposta.writeHead(403).end();
      return;
    }
    if (existsSync(arquivo) && statSync(arquivo).isDirectory()) arquivo = path.join(arquivo, "index.html");
    if (!existsSync(arquivo)) {
      resposta.writeHead(404).end();
      return;
    }
    resposta.writeHead(200, {
      "Content-Type": TIPO_DE_CADA_EXTENSAO[path.extname(arquivo)] ?? "application/octet-stream",
    });
    createReadStream(arquivo).pipe(resposta);
  });
}

before(async () => {
  servidor = criarServidorDeArquivos();
  await new Promise<void>((resolver) => servidor.listen(0, "127.0.0.1", resolver));
  enderecoDoSite = `http://127.0.0.1:${(servidor.address() as AddressInfo).port}/`;
  navegador = await chromium.launch();
});

after(async () => {
  await navegador.close();
  await new Promise((resolver) => servidor.close(resolver));
});

/** Abre a página inicial em um contexto novo e devolve a página e os erros registrados nela. */
async function abrirPaginaInicial(
  opcoes: BrowserContextOptions,
): Promise<{ pagina: Page; erros: string[] }> {
  const contexto = await navegador.newContext({ viewport: TELA_DE_COMPUTADOR, ...opcoes });
  const pagina = await contexto.newPage();
  const erros: string[] = [];
  pagina.on("pageerror", (erro) => erros.push(erro.message));
  pagina.on("console", (mensagem) => {
    if (mensagem.type() === "error") erros.push(mensagem.text());
  });
  await pagina.goto(enderecoDoSite);
  if (opcoes.javaScriptEnabled !== false) await pagina.waitForSelector("[data-mapa][data-pronto]");
  return { pagina, erros };
}

function buscarForma(pagina: Page, chave: string) {
  return pagina.locator(`[data-formas="municipios"] [data-chave="${chave}"]`);
}

async function esperarTransicoes(pagina: Page): Promise<void> {
  await pagina.waitForTimeout(ESPERA_PELAS_TRANSICOES_EM_MILISSEGUNDOS);
}

test("sem JavaScript o mapa aparece pintado e o município leva à sua página", async () => {
  const { pagina } = await abrirPaginaInicial({ javaScriptEnabled: false });

  assert.equal(await pagina.locator('[data-formas="municipios"] a.forma').count(), 399);
  assert.ok(await buscarForma(pagina, CODIGO_DE_TOLEDO).isVisible());
  const corDeToledo = await buscarForma(pagina, CODIGO_DE_TOLEDO)
    .locator("path")
    .evaluate((contorno) => getComputedStyle(contorno).fill);
  assert.match(corDeToledo, /^rgb\(/);
  assert.notEqual(corDeToledo, "rgb(0, 0, 0)");
  // Os controles dependem de JavaScript e ficam escondidos; a tabela continua.
  assert.equal(await pagina.locator("[data-controles]").isVisible(), false);
  assert.equal(await pagina.locator("[data-tabela] tbody tr").count(), 399);

  await buscarForma(pagina, CODIGO_DE_TOLEDO).click();

  await pagina.waitForURL(/\/municipio\/toledo\/$/);
  assert.match(await pagina.locator("h1").innerText(), /Toledo/);
  await pagina.context().close();
});

test("clicar em um município amplia o mapa e abre o painel com o resumo", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});

  await buscarForma(pagina, CODIGO_DE_TOLEDO).click();
  await esperarTransicoes(pagina);

  const painel = pagina.locator("[data-painel]");
  assert.ok(await painel.isVisible());
  assert.equal(await painel.locator("[data-nome]").innerText(), "Toledo");
  assert.equal(await painel.locator("dd").count(), 3);
  assert.match(await painel.locator("dd").first().innerText(), /^\d+$/);
  assert.match((await painel.locator("[data-pagina]").getAttribute("href")) ?? "", /\/municipio\/toledo\/$/);
  assert.ok((await painel.locator("[data-serie] path").getAttribute("d"))?.startsWith("M"));
  assert.match((await pagina.locator("[data-camera]").getAttribute("transform")) ?? "", /scale\((?!1\))/);

  await pagina.locator("[data-voltar]").click();
  await esperarTransicoes(pagina);

  assert.equal(await painel.isVisible(), false);
  assert.match((await pagina.locator("[data-camera]").getAttribute("transform")) ?? "", /scale\(1\)/);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("trocar o indicador repinta o mapa, a legenda e os rótulos", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  const classesAntes = await pagina
    .locator('[data-formas="municipios"] a.forma')
    .evaluateAll((formas) => formas.map((forma) => forma.getAttribute("class")));

  await pagina.locator('[data-indicador="1"]').click();

  const classesDepois = await pagina
    .locator('[data-formas="municipios"] a.forma')
    .evaluateAll((formas) => formas.map((forma) => forma.getAttribute("class")));
  assert.notDeepEqual(classesDepois, classesAntes);
  assert.equal(await pagina.locator('[data-indicador="1"]').getAttribute("aria-pressed"), "true");
  assert.equal(await pagina.locator('[data-indicador="0"]').getAttribute("aria-pressed"), "false");
  assert.match(await pagina.locator("[data-titulo-da-legenda]").innerText(), /^Tempo para a luz voltar/);
  assert.match(
    (await buscarForma(pagina, CODIGO_DE_TOLEDO).getAttribute("aria-label")) ?? "",
    /^Toledo: \d+ h \d+ min\. Tempo para a luz voltar/,
  );
  assert.match((await pagina.locator("[data-tabela] thead").textContent()) ?? "", /Tempo para a luz voltar/);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("a linha do tempo muda o ano do mapa e o botão avança sozinho", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});

  await pagina.locator("[data-ano]").fill("0");

  assert.equal(await pagina.locator("[data-ano-mostrado]").innerText(), "2020");
  assert.match(await pagina.locator("[data-titulo-da-legenda]").innerText(), /em 2020$/);
  assert.equal(await pagina.locator("[data-tabela] caption").textContent(), "Valores de 2020");

  await pagina.locator("[data-reproduzir]").click();
  assert.equal(await pagina.locator("[data-reproduzir]").innerText(), "Pausar");
  await pagina.waitForFunction(
    () => document.querySelector("[data-ano-mostrado]")?.textContent === "2021",
  );
  await pagina.locator("[data-reproduzir]").click();

  assert.equal(await pagina.locator("[data-reproduzir]").innerText(), "Reproduzir");
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("a busca aceita o nome sem acento e leva o mapa até o município", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  assert.equal(await pagina.locator("[data-sugestoes] option").count(), 399);

  await pagina.locator("[data-campo-de-busca]").fill("foz do iguacu");
  await pagina.locator("[data-campo-de-busca]").press("Enter");
  await esperarTransicoes(pagina);

  assert.equal(await pagina.locator("[data-painel] [data-nome]").innerText(), "Foz do Iguaçu");

  await pagina.locator("[data-campo-de-busca]").fill("cidade que não existe");
  await pagina.locator("[data-campo-de-busca]").press("Enter");

  assert.equal(await pagina.locator("[data-aviso-da-busca]").innerText(), "Nenhum nome encontrado.");
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("pelo teclado: Enter abre o painel, Esc fecha e devolve o foco ao município", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});

  await buscarForma(pagina, CODIGO_DE_TOLEDO).focus();
  assert.ok(await pagina.locator("[data-dica]").isVisible());
  await pagina.keyboard.press("Enter");
  await esperarTransicoes(pagina);

  assert.equal(await pagina.evaluate(() => document.activeElement?.textContent), "Toledo");

  await pagina.keyboard.press("Escape");
  await esperarTransicoes(pagina);

  assert.equal(await pagina.locator("[data-painel]").isVisible(), false);
  assert.equal(
    await pagina.evaluate(() => (document.activeElement as HTMLElement | null)?.dataset.chave),
    CODIGO_DE_TOLEDO,
  );
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("a camada por conjunto elétrico mostra DEC e FEC como percentual do limite", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});

  await pagina.locator('[data-camada="conjuntos"]').click();
  await pagina.waitForSelector('[data-formas="conjuntos"] [data-chave]');

  assert.ok((await pagina.locator('[data-formas="conjuntos"] [data-chave]').count()) > 100);
  assert.equal(await pagina.locator('[data-formas="municipios"]').isVisible(), false);
  assert.equal(await pagina.locator("[data-indicadores] button").count(), 2);
  assert.match(await pagina.locator("[data-titulo-da-legenda]").innerText(), /^DEC .*% do limite da ANEEL/);
  assert.match(
    (await pagina.locator('[data-formas="conjuntos"] [data-chave]').first().getAttribute("aria-label")) ?? "",
    /: (\d+%|sem dado)\. DEC/,
  );

  await pagina.locator('[data-camada="municipios"]').click();

  assert.ok(await pagina.locator('[data-formas="municipios"]').isVisible());
  assert.equal(await pagina.locator("[data-indicadores] button").count(), 3);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("cliques seguidos na camada de conjuntos desenham cada conjunto uma vez só", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});

  await pagina.locator('[data-camada="conjuntos"]').dblclick();
  await pagina.waitForSelector('[data-formas="conjuntos"] [data-chave]');
  await esperarTransicoes(pagina);

  const chaves = await pagina
    .locator('[data-formas="conjuntos"] [data-chave]')
    .evaluateAll((formas) => formas.map((forma) => (forma as SVGElement).dataset.chave));
  assert.equal(chaves.length, new Set(chaves).size);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("pedir municípios enquanto os conjuntos carregam mantém a camada de municípios", async () => {
  const { pagina } = await abrirPaginaInicial({});
  // Segura a resposta dos conjuntos até o segundo clique acontecer.
  let liberarResposta: () => void = () => {};
  const respostaLiberada = new Promise<void>((resolver) => (liberarResposta = resolver));
  await pagina.route("**/mapa/conjuntos.json", async (rota) => {
    await respostaLiberada;
    await rota.continue();
  });

  await pagina.locator('[data-camada="conjuntos"]').click();
  await pagina.locator('[data-camada="municipios"]').click();
  liberarResposta();
  await pagina.waitForSelector('[data-formas="conjuntos"] [data-chave]', { state: "attached" });

  assert.ok(await pagina.locator('[data-formas="municipios"]').isVisible());
  assert.equal(await pagina.locator('[data-camada="municipios"]').getAttribute("aria-pressed"), "true");
  await pagina.context().close();
});

test("com o mapa ampliado, o foco do teclado traz para a vista o município focado", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  const CODIGO_DE_CURITIBA = "4106902";
  await buscarForma(pagina, CODIGO_DE_TOLEDO).click();
  await esperarTransicoes(pagina);

  // Curitiba fica do outro lado do estado, fora do recorte ampliado em Toledo.
  await buscarForma(pagina, CODIGO_DE_CURITIBA).focus();
  await esperarTransicoes(pagina);

  const [curitiba, mapa] = await Promise.all([
    buscarForma(pagina, CODIGO_DE_CURITIBA).boundingBox(),
    pagina.locator("[data-desenho]").boundingBox(),
  ]);
  assert.ok(curitiba && mapa);
  const centro = curitiba.x + curitiba.width / 2;
  assert.ok(centro > mapa.x && centro < mapa.x + mapa.width, "Curitiba continua fora da vista");
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

/** Rola até o meio de um passo da história e espera as transições. */
async function rolarAtePasso(pagina: Page, nome: string, fracaoDoPasso = 0.5): Promise<void> {
  await pagina.evaluate(
    ([nomeDoPasso, fracao]) => {
      const passo = document.querySelector<HTMLElement>(`[data-passo="${nomeDoPasso}"]`);
      if (!passo) throw new Error(`passo ${nomeDoPasso} não encontrado`);
      const topo = passo.getBoundingClientRect().top + window.scrollY;
      window.scrollTo(0, topo + passo.offsetHeight * Number(fracao) - window.innerHeight * 0.55);
    },
    [nome, fracaoDoPasso] as const,
  );
  await pagina.waitForTimeout(700);
}

function lerEstadoDoMapaDaHistoria(pagina: Page): Promise<string | null> {
  return pagina.locator("[data-desenho-da-historia]").getAttribute("data-estado");
}

test("sem JavaScript a história está completa: título, número, passos e mapa", async () => {
  const { pagina } = await abrirPaginaInicial({ javaScriptEnabled: false });

  assert.equal(await pagina.locator("[data-titulo-que-acende]").innerText(), "Caiu a Luz");
  assert.match(await pagina.locator("#o-numero [data-contador]").innerText(), /^\d{1,3}(\.\d{3})+$/);
  assert.equal(await pagina.locator("[data-passo]").count(), 4);
  for (const passo of await pagina.locator("[data-passo]").all()) {
    assert.ok((await passo.innerText()).length > 80);
  }
  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "resumo");
  assert.ok(await pagina.locator("[data-contorno-do-municipio]").isVisible());
  assert.equal(await pagina.locator("[data-valores-de-cada-ano] li").count(), 7);
  await pagina.context().close();
});

test("a rolagem leva o mapa da história de passo em passo, nos dois sentidos", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});

  await rolarAtePasso(pagina, "estado");
  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "estado");
  await rolarAtePasso(pagina, "municipio");
  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "municipio");
  assert.match((await pagina.locator("[data-camera-da-historia]").getAttribute("transform")) ?? "", /matrix\((?!1,0,0,1,0,0\))/);

  await rolarAtePasso(pagina, "acima-do-limite");

  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "acima-do-limite");
  assert.equal(
    await pagina.locator("[data-conjuntos-acima-do-limite]").evaluate((grupo) => getComputedStyle(grupo).opacity),
    "1",
  );

  await rolarAtePasso(pagina, "linha-do-tempo", 0.97);

  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "linha-do-tempo");
  assert.equal(await pagina.locator("[data-ano-em-destaque]").innerText(), "2026");
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("com movimento reduzido, números e título já aparecem prontos e o mapa troca de passo sem transição", async () => {
  const { pagina, erros } = await abrirPaginaInicial({ reducedMotion: "reduce" });
  const numeroNoHtml = await pagina.locator("#o-numero [data-contador]").innerText();

  assert.match(numeroNoHtml, /^\d{1,3}(\.\d{3})+$/);
  assert.equal(await pagina.locator("[data-titulo-que-acende] div, [data-titulo-que-acende] span").count(), 0);

  await rolarAtePasso(pagina, "municipio");

  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "municipio");
  assert.equal(await pagina.locator("#o-numero [data-contador]").innerText(), numeroNoHtml);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("se o movimento reduzido for ligado no meio da linha do tempo, o mapa continua no passo certo", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  await rolarAtePasso(pagina, "linha-do-tempo", 0.6);

  await pagina.emulateMedia({ reducedMotion: "reduce" });
  await pagina.waitForTimeout(600);
  await rolarAtePasso(pagina, "linha-do-tempo", 0.7);

  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "linha-do-tempo");
  assert.match(
    (await pagina.locator("[data-camera-da-historia]").getAttribute("transform")) ?? "",
    /matrix\((?!1,0,0,1,0,0\))/,
  );
  const classesDosMunicipios = await pagina
    .locator(".municipio-da-historia")
    .evaluateAll((formas) => formas.map((forma) => forma.getAttribute("class") ?? ""));
  assert.ok(classesDosMunicipios.every((classe) => /\b(faixa-\d|sem-dado)\b/.test(classe)));
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("nas páginas de município, o leitor de tela recebe o valor final dos números que contam", async () => {
  const contexto = await navegador.newContext({ viewport: TELA_DE_COMPUTADOR });
  const pagina = await contexto.newPage();
  await pagina.goto(`${enderecoDoSite}municipio/toledo/`);
  await pagina.waitForTimeout(300);

  const numeros = await pagina.locator(".indicadores-em-destaque .valor").evaluateAll((elementos) =>
    elementos.map((elemento) => ({
      escondido: elemento.getAttribute("aria-hidden"),
      copia: elemento.nextElementSibling?.classList.contains("visualmente-oculto")
        ? elemento.nextElementSibling.textContent
        : null,
    })),
  );
  assert.ok(numeros.length > 0);
  for (const numero of numeros) {
    assert.equal(numero.escondido, "true");
    assert.match(numero.copia ?? "", /\d/);
  }
  await contexto.close();
});

test("no computador, a roda do mouse rola a página e o zoom pede Ctrl", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  const desenho = pagina.locator("[data-mapa] [data-desenho]");
  await desenho.scrollIntoViewIfNeeded();
  const caixa = await desenho.boundingBox();
  assert.ok(caixa);
  await pagina.mouse.move(caixa.x + caixa.width / 2, caixa.y + caixa.height / 2);
  const rolagemAntes = await pagina.evaluate(() => window.scrollY);

  await pagina.mouse.wheel(0, 300);
  await pagina.waitForTimeout(400);

  assert.ok((await pagina.evaluate(() => window.scrollY)) > rolagemAntes, "a página não rolou");
  assert.match((await pagina.locator("[data-camera]").getAttribute("transform")) ?? "", /scale\(1\)|^$/);
  assert.ok(await pagina.locator("[data-aviso-de-zoom]").isVisible());
  assert.match(await pagina.locator("[data-aviso-de-zoom]").innerText(), /(Ctrl|⌘) \+ rolagem para ampliar/);

  await pagina.keyboard.down("Control");
  await pagina.mouse.wheel(0, -400);
  await pagina.keyboard.up("Control");
  await pagina.waitForTimeout(400);

  assert.match((await pagina.locator("[data-camera]").getAttribute("transform")) ?? "", /scale\((?!1\))/);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("o gráfico do clima termina desenhado, com os números, depois da rolagem", async () => {
  const { pagina } = await abrirPaginaInicial({});

  await pagina.locator("[data-grafico-do-clima]").scrollIntoViewIfNeeded();
  await pagina.mouse.wheel(0, 900);
  await pagina.waitForTimeout(1200);

  const opacidades = await pagina
    .locator("[data-numero-da-barra]")
    .evaluateAll((numeros) => numeros.map((numero) => getComputedStyle(numero).opacity));
  assert.deepEqual(opacidades, ["1", "1"]);
  await pagina.context().close();
});

for (const largura of [375, 768, 1440]) {
  test(`em ${largura} px de largura não há rolagem lateral`, async () => {
    const { pagina } = await abrirPaginaInicial({ viewport: { width: largura, height: 850 } });

    for (const passo of ["estado", "municipio", "linha-do-tempo"]) {
      await rolarAtePasso(pagina, passo);
      const sobra = await pagina.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      );
      assert.equal(sobra, 0, `passo ${passo}`);
    }
    await pagina.context().close();
  });
}

test("nas páginas de leitura o botão troca o tema sem recarregar e a escolha é lembrada", async () => {
  const contexto = await navegador.newContext({ viewport: TELA_DE_COMPUTADOR, colorScheme: "light" });
  const pagina = await contexto.newPage();
  await pagina.goto(`${enderecoDoSite}metodologia/`);
  const fundoClaro = await pagina.evaluate(() => getComputedStyle(document.body).backgroundColor);
  let recarregou = false;
  pagina.on("framenavigated", () => {
    recarregou = true;
  });

  await pagina.locator("[data-trocar-tema]").click();

  assert.equal(await pagina.locator("html").getAttribute("data-tema"), "escuro");
  assert.equal(await pagina.locator("[data-trocar-tema]").getAttribute("aria-pressed"), "true");
  assert.notEqual(await pagina.evaluate(() => getComputedStyle(document.body).backgroundColor), fundoClaro);
  assert.equal(recarregou, false);

  await pagina.goto(`${enderecoDoSite}sobre/`);

  assert.equal(await pagina.locator("html").getAttribute("data-tema"), "escuro");
  await contexto.close();
});

test("sem JavaScript as páginas de leitura seguem o tema do sistema e escondem o botão", async () => {
  const contexto = await navegador.newContext({ javaScriptEnabled: false, colorScheme: "dark" });
  const pagina = await contexto.newPage();
  await pagina.goto(`${enderecoDoSite}metodologia/`);

  assert.equal(await pagina.locator("[data-trocar-tema]").isVisible(), false);
  const fundo = await pagina.evaluate(() => getComputedStyle(document.body).backgroundColor);
  assert.equal(fundo, "rgb(21, 18, 27)");
  await contexto.close();
});

test("no celular não há rolagem lateral e o toque abre a gaveta dentro da tela", async () => {
  const { pagina, erros } = await abrirPaginaInicial({
    viewport: TELA_DE_CELULAR,
    hasTouch: true,
    isMobile: true,
  });
  const larguraQueSobra = await pagina.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  assert.equal(larguraQueSobra, 0);

  await pagina.locator("[data-palco]").scrollIntoViewIfNeeded();
  await buscarForma(pagina, CODIGO_DE_TOLEDO).tap();
  await esperarTransicoes(pagina);

  const gaveta = await pagina.locator("[data-painel]").boundingBox();
  assert.ok(gaveta);
  assert.equal(Math.round(gaveta.y + gaveta.height), TELA_DE_CELULAR.height);
  assert.ok(gaveta.height <= TELA_DE_CELULAR.height * 0.5);
  assert.equal(gaveta.width, TELA_DE_CELULAR.width);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("com movimento reduzido não há animação nem transição no mapa", async () => {
  const { pagina, erros } = await abrirPaginaInicial({ reducedMotion: "reduce" });

  const duracoes = await pagina.evaluate(() => {
    const leva = document.querySelector(".leva");
    const contorno = document.querySelector(".forma path");
    const painel = document.querySelector("[data-painel]");
    return [leva, contorno, painel].map((elemento) => {
      const estilo = getComputedStyle(elemento as Element);
      return `${estilo.animationName} ${estilo.transitionDuration}`;
    });
  });
  assert.deepEqual(duracoes, ["none 0s", "none 0s", "none 0s"]);

  await buscarForma(pagina, CODIGO_DE_TOLEDO).click();
  // Sem transição, o painel e o valor final aparecem logo em seguida.
  await pagina.waitForTimeout(50);

  assert.ok(await pagina.locator("[data-painel]").isVisible());
  assert.match(await pagina.locator("[data-painel] dd").first().innerText(), /^\d+$/);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("as transições do mapa duram no máximo 300 ms", async () => {
  const { pagina } = await abrirPaginaInicial({});

  const maiorDuracaoEmSegundos = await pagina.evaluate(() =>
    Math.max(
      ...[...document.querySelectorAll(".mapa-interativo *")].flatMap((elemento) => {
        const estilo = getComputedStyle(elemento);
        return [...estilo.transitionDuration.split(","), ...estilo.animationDuration.split(",")].map(
          (duracao) => Number.parseFloat(duracao),
        );
      }),
    ),
  );

  assert.ok(maiorDuracaoEmSegundos <= 0.3, `maior duração: ${maiorDuracaoEmSegundos}s`);
  await pagina.context().close();
});
