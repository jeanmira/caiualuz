/**
 * Testes do mapa em um navegador de verdade (Chromium, pelo Playwright).
 *
 * Execute "npm run build" antes: os testes servem a pasta dist (o build de
 * produção) em um endereço local e conferem a página sem JavaScript, com
 * movimento e com movimento reduzido. NAVEGADOR=firefox troca o navegador;
 * JANELA_VISIVEL=1 abre a janela em vez de rodar sem interface.
 */
import assert from "node:assert/strict";
import type { Server } from "node:http";
import { after, before, test } from "node:test";

import { type Browser, type BrowserContextOptions, chromium, firefox, type Page } from "playwright";

import { criarServidorDeArquivos, iniciarServidor } from "./servidor_do_site.ts";

const CODIGO_DE_TOLEDO = "4127700";
const TELA_DE_COMPUTADOR = { width: 1280, height: 800 };
const TELA_DE_CELULAR = { width: 375, height: 700 };
// Folga sobre os 300 ms das transições, para conferir o estado final.
const ESPERA_PELAS_TRANSICOES_EM_MILISSEGUNDOS = 450;
// Folga sobre a contagem dos números (0,8 s) e o desenho dos gráficos.
const ESPERA_PELA_CONTAGEM_EM_MILISSEGUNDOS = 1500;

let servidor: Server;
let navegador: Browser;
let enderecoDoSite: string;

before(async () => {
  servidor = criarServidorDeArquivos();
  enderecoDoSite = await iniciarServidor(servidor);
  // NAVEGADOR=firefox roda em Firefox; JANELA_VISIVEL=1 abre a janela de verdade.
  const tipoDeNavegador = process.env.NAVEGADOR === "firefox" ? firefox : chromium;
  navegador = await tipoDeNavegador.launch({ headless: process.env.JANELA_VISIVEL !== "1" });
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

interface PassoDaReproducao {
  momento: number;
  posicao: string;
  rotulo: string;
}

/** Liga um observador que anota cada ano mostrado e a posição da barra naquele instante. */
async function observarAnosMostrados(pagina: Page): Promise<() => Promise<PassoDaReproducao[]>> {
  await pagina.evaluate(() => {
    const anotados: { momento: number; posicao: string; rotulo: string }[] = [];
    const anoMostrado = document.querySelector("[data-ano-mostrado]");
    if (!anoMostrado) throw new Error("ano mostrado não encontrado");
    new MutationObserver(() => {
      const posicao = document.querySelector<HTMLInputElement>("[data-ano]")?.value ?? "";
      anotados.push({ momento: performance.now(), posicao, rotulo: anoMostrado.textContent ?? "" });
    }).observe(anoMostrado, { childList: true, characterData: true, subtree: true });
    Object.assign(window, { anosAnotados: anotados });
  });
  return () => pagina.evaluate(() => (window as unknown as { anosAnotados: PassoDaReproducao[] }).anosAnotados);
}

test("a reprodução começa no primeiro ano e mostra todos em sequência, com pausa em cada um", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  const ultimaPosicao = Number(await pagina.locator("[data-ano]").getAttribute("max"));
  const primeiroAno = 2020;
  const lerAnotados = await observarAnosMostrados(pagina);
  // O mapa abre no último ano completo: era dali que a reprodução partia.
  assert.equal(await pagina.locator("[data-ano-mostrado]").innerText(), "2025");

  await pagina.locator("[data-reproduzir]").click();
  await pagina.waitForFunction(
    () => document.querySelector("[data-texto-do-botao]")?.textContent === "Reproduzir",
    undefined,
    { timeout: PRAZO_DA_REPRODUCAO_EM_MILISSEGUNDOS },
  );

  const passos = await lerAnotados();
  const posicoes = Array.from({ length: ultimaPosicao + 1 }, (_, posicao) => posicao);
  assert.deepEqual(passos.map((passo) => passo.rotulo.slice(0, 4)), posicoes.map((p) => String(primeiroAno + p)));
  assert.deepEqual(passos.map((passo) => passo.posicao), posicoes.map(String));
  for (const [posicao, passo] of passos.slice(1).entries()) {
    assert.ok(passo.momento - passos[posicao].momento >= PAUSA_MINIMA_EM_CADA_ANO_EM_MILISSEGUNDOS, passo.rotulo);
  }
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("entre um ano e o seguinte, a cor dos municípios passa por tons intermediários", async () => {
  const { pagina } = await abrirPaginaInicial({});
  await pagina.locator("[data-reproduzir]").click();
  await pagina.waitForFunction(() => document.querySelector("[data-ano-mostrado]")?.textContent === "2021");

  const coresNoMeio = await lerCoresDosMunicipios(pagina);
  const duracao = await buscarForma(pagina, CODIGO_DE_TOLEDO)
    .locator("path")
    .evaluate((forma) => getComputedStyle(forma).transitionDuration);
  assert.equal(duracao, "0.5s");
  await esperarFimDaTrocaDeCor(pagina);
  const coresDaEscala = new Set(await lerCoresDosMunicipios(pagina));

  const intermediarias = coresNoMeio.filter((cor) => !coresDaEscala.has(cor));
  assert.ok(intermediarias.length > 20, `só ${intermediarias.length} municípios em transição`);
  await pagina.context().close();
});

test("pausar e reproduzir de novo continua do mesmo ano; um ano escolhido à mão também vale como começo", async () => {
  const { pagina } = await abrirPaginaInicial({});
  const ano = pagina.locator("[data-ano-mostrado]");
  const botao = pagina.locator("[data-reproduzir]");
  const esperarAno = (texto: string) =>
    pagina.waitForFunction((esperado) => document.querySelector("[data-ano-mostrado]")?.textContent === esperado, texto);

  await botao.click();
  await esperarAno("2021");
  await botao.click();
  assert.equal(await ano.innerText(), "2021");
  await botao.click();
  assert.equal(await ano.innerText(), "2021");
  await esperarAno("2022");

  await pagina.locator("[data-ano]").fill("4");
  assert.equal(await botao.innerText(), "Reproduzir");
  await botao.click();
  assert.equal(await ano.innerText(), "2024");
  await esperarAno("2025");
  await pagina.context().close();
});

function lerCoresDosMunicipios(pagina: Page): Promise<string[]> {
  return pagina
    .locator('[data-formas="municipios"] [data-chave] path')
    .evaluateAll((formas) => formas.map((forma) => getComputedStyle(forma).fill));
}

/** Espera as transições de cor em curso acabarem, sem depender de um tempo fixo. */
async function esperarFimDaTrocaDeCor(pagina: Page): Promise<void> {
  await pagina.locator('[data-formas="municipios"]').evaluate(async (grupo) => {
    await Promise.all(grupo.getAnimations({ subtree: true }).map((animacao) => animacao.finished));
  });
}

test("em 2026 o mapa diz que as quedas em tempo bom ficam fora da análise de clima", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  const legenda = pagina.locator("[data-titulo-da-legenda]");
  const cabecalhoDoTempoBom = pagina.locator("[data-tabela] thead th").last();
  const aviso = /\(fora da análise de clima\)/;

  await pagina.locator('[data-indicador="2"]').click();
  assert.doesNotMatch(await legenda.innerText(), aviso);

  await pagina.locator("[data-ano]").fill(await pagina.locator("[data-ano]").getAttribute("max") ?? "");
  assert.match(await legenda.innerText(), aviso);
  assert.match((await cabecalhoDoTempoBom.textContent()) ?? "", aviso);
  assert.match((await buscarForma(pagina, CODIGO_DE_TOLEDO).getAttribute("aria-label")) ?? "", aviso);

  await buscarForma(pagina, CODIGO_DE_TOLEDO).focus();
  assert.match(await pagina.locator("[data-dica] [data-valor]").innerText(), aviso);
  await buscarForma(pagina, CODIGO_DE_TOLEDO).press("Enter");
  assert.match(await pagina.locator("[data-titulo-da-serie]").innerText(), /\(2026: .*; fora da análise de clima\)/);

  await pagina.locator('[data-indicador="0"]').click();
  const notasDoPainel = pagina.locator("[data-valores] [data-nota-do-ano]");
  assert.deepEqual(await notasDoPainel.allTextContents(), ["", "", "fora da análise de clima"]);
  await pagina.setViewportSize({ width: 390, height: 844 });
  assert.ok(await notasDoPainel.last().isVisible(), "no celular o painel esconde o aviso de 2026");
  assert.doesNotMatch(await legenda.innerText(), aviso);
  assert.match((await cabecalhoDoTempoBom.textContent()) ?? "", aviso);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("a busca aceita o nome sem acento e leva o mapa até o município", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  // As sugestões só são criadas quando a pessoa chega ao campo, para não pesar na abertura.
  assert.equal(await pagina.locator("[data-sugestoes] option").count(), 0);
  await pagina.locator("[data-campo-de-busca]").focus();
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
// Prazo para uma animação presa à rolagem chegar ao estado esperado.
const PRAZO_DAS_ANIMACOES_EM_MILISSEGUNDOS = 5000;
const PRAZO_DA_REPRODUCAO_EM_MILISSEGUNDOS = 30_000;
// A pausa é de 1,2 s depois da troca de cor; a folga cobre o arredondamento do temporizador.
const PAUSA_MINIMA_EM_CADA_ANO_EM_MILISSEGUNDOS = 1150;
const ATRASO_DO_NAVEGADOR_OCUPADO_EM_MILISSEGUNDOS = 1000;
const MINIMO_DE_MUNICIPIOS_PINTADOS_PELA_ROLAGEM = 300;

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

// Cores que denunciam o defeito antigo (mapa apagado na transição) ou um preenchimento vazio.
const PREENCHIMENTOS_PROIBIDOS = new Set(["rgb(42, 37, 51)", "none", "rgba(0, 0, 0, 0)", ""]);

/** Confere todos os municípios do mapa da história: nenhum sem cor, e o "sem dado" só onde falta dado. */
function contarMunicipiosSemCor(pagina: Page): Promise<number> {
  return pagina.locator("[data-municipios-da-historia] path").evaluateAll((formas, proibidos) => {
    const anoMostrado = document.querySelector("[data-numero-do-ano]")?.textContent ?? "";
    const anos = (document.querySelector<SVGSVGElement>("[data-desenho-da-historia]")?.dataset.anos ?? "").split(" ");
    const posicao = anos.indexOf(anoMostrado);
    return formas.filter((forma) => {
      const preenchimento = getComputedStyle(forma).fill;
      if ((proibidos as string[]).includes(preenchimento)) return true;
      const faixa = ((forma as SVGPathElement).dataset.faixas ?? "").split(" ")[posicao];
      return preenchimento === "rgb(61, 56, 70)" && faixa !== "-";
    }).length;
  }, [...PREENCHIMENTOS_PROIBIDOS]);
}

test("sem JavaScript a página mostra o Paraná, os passos e a lista de municípios com link", async () => {
  const { pagina } = await abrirPaginaInicial({ javaScriptEnabled: false });

  assert.equal(await pagina.locator("[data-titulo-que-acende]").innerText(), "Caiu a Luz");
  assert.equal(await pagina.locator('[data-passo]:not([hidden])').count(), 3);
  assert.equal(await pagina.locator(".passo-do-municipio:not([hidden])").count(), 0);
  assert.equal(await pagina.locator(".lista-de-municipios a").count(), 399);
  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "resumo");
  assert.equal(await contarMunicipiosSemCor(pagina), 0);
  assert.equal(await pagina.locator("[data-formulario-da-escolha]").isVisible(), false);
  await pagina.context().close();
});

test("a história acompanha a rolagem: valores intermediários no meio e volta ao rolar para cima", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  const lerOpacidades = () =>
    pagina.evaluate(() => ({
      municipios: Number(getComputedStyle(document.querySelector("[data-municipios-da-historia]") as Element).opacity),
      conjuntos: [...document.querySelectorAll("[data-conjuntos-acima-do-limite] path")].map((forma) =>
        Number(getComputedStyle(forma).opacity),
      ),
    }));

  await rolarAtePasso(pagina, "acima-do-limite", 0.1);
  const noMeio = await lerOpacidades();
  await rolarAtePasso(pagina, "acima-do-limite", 0.5);
  const noCentro = await lerOpacidades();
  await rolarAtePasso(pagina, "estado", 0.5);
  const deVolta = await lerOpacidades();

  assert.ok(noMeio.municipios < 1 && noMeio.municipios >= 0.55, `opacidade no meio: ${noMeio.municipios}`);
  assert.ok(noMeio.conjuntos.some((opacidade) => opacidade > 0 && opacidade < 1), "a hachura não cresceu aos poucos");
  assert.ok(noCentro.conjuntos.filter((opacidade) => opacidade > 0.9).length > noMeio.conjuntos.filter((opacidade) => opacidade > 0.9).length);
  assert.ok(deVolta.municipios > 0.95, "ao voltar, os municípios não recuperaram a opacidade");
  assert.ok(deVolta.conjuntos.every((opacidade) => opacidade < 0.1), "ao voltar, a hachura não sumiu");
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("a linha do tempo avança e volta no tempo com a rolagem, interpolando a cor", async () => {
  const { pagina } = await abrirPaginaInicial({});
  const lerAno = async () => Number(await pagina.locator("[data-numero-do-ano]").innerText());
  // Espera pela condição, com prazo, em vez de um tempo fixo: na integração
  // contínua a pintura pela rolagem às vezes demora mais que os 700 ms do passo.
  const esperarAno = (condicao: string, ano: number) =>
    pagina.waitForFunction(
      ([comparacao, referencia]) => {
        const atual = Number(document.querySelector("[data-numero-do-ano]")?.textContent);
        return comparacao === "maior" ? atual > Number(referencia) : atual < Number(referencia);
      },
      [condicao, ano] as const,
      { timeout: PRAZO_DAS_ANIMACOES_EM_MILISSEGUNDOS },
    );

  await rolarAtePasso(pagina, "linha-do-tempo", 0.3);
  const anoNoComeco = await lerAno();
  await pagina
    .waitForFunction(
      (minimo) =>
        [...document.querySelectorAll<SVGPathElement>("[data-municipios-da-historia] path")].filter(
          (forma) => forma.style.fill !== "",
        ).length > minimo,
      MINIMO_DE_MUNICIPIOS_PINTADOS_PELA_ROLAGEM,
      { timeout: PRAZO_DAS_ANIMACOES_EM_MILISSEGUNDOS },
    )
    .catch(() => assert.fail("as cores não estão sendo pintadas pela rolagem"));
  await rolarAtePasso(pagina, "linha-do-tempo", 0.8);
  await esperarAno("maior", anoNoComeco).catch(() => assert.fail(`o ano não avançou de ${anoNoComeco}`));
  const anoAdiante = await lerAno();
  await rolarAtePasso(pagina, "linha-do-tempo", 0.3);
  await esperarAno("menor", anoAdiante).catch(() => assert.fail(`o ano não voltou de ${anoAdiante}`));
  await pagina.context().close();
});

/** Abre a página inicial num navegador ocupado, em que o momento ocioso demora a chegar. */
async function abrirComNavegadorOcupado(): Promise<Page> {
  const contexto = await navegador.newContext({ viewport: TELA_DE_COMPUTADOR });
  const pagina = await contexto.newPage();
  await pagina.addInitScript((atraso) => {
    const pedirOcioso = window.requestIdleCallback.bind(window);
    window.requestIdleCallback = (tarefa, opcoes) => window.setTimeout(() => pedirOcioso(tarefa, opcoes), atraso);
  }, ATRASO_DO_NAVEGADOR_OCUPADO_EM_MILISSEGUNDOS);
  await pagina.goto(enderecoDoSite);
  return pagina;
}

test("quem chega à linha do tempo antes de a página terminar de montar vê o ano daquele ponto", async () => {
  const pagina = await abrirComNavegadorOcupado();
  const anoDeReferencia = await pagina.locator("[data-numero-do-ano]").innerText();

  await rolarAtePasso(pagina, "linha-do-tempo", 0.3);

  await pagina.waitForFunction(
    (referencia) => Number(document.querySelector("[data-numero-do-ano]")?.textContent) < Number(referencia),
    anoDeReferencia,
    { timeout: PRAZO_DAS_ANIMACOES_EM_MILISSEGUNDOS },
  );
  await pagina.context().close();
});

test("Enter na busca antes de a página terminar de montar não se perde", async () => {
  const pagina = await abrirComNavegadorOcupado();
  const campo = pagina.locator("[data-campo-da-escolha]");

  await campo.fill("toledo");
  await campo.press("Enter");

  await pagina.waitForURL(/\?municipio=toledo$/);
  assert.equal(await pagina.locator("[data-nome-do-escolhido]").innerText(), "Toledo");
  await pagina.context().close();
});

test("em cada passo e no meio das transições, nenhum município fica sem cor", async () => {
  const { pagina } = await abrirPaginaInicial({});

  for (const [passo, fracao] of [
    ["estado", 0.2],
    ["estado", 0.6],
    ["acima-do-limite", 0.2],
    ["acima-do-limite", 0.5],
    ["acima-do-limite", 0.9],
    ["linha-do-tempo", 0.1],
    ["linha-do-tempo", 0.5],
    ["linha-do-tempo", 0.95],
  ] as const) {
    await rolarAtePasso(pagina, passo, fracao);
    // Uma leitura no meio da suavização e outra depois dela.
    assert.equal(await contarMunicipiosSemCor(pagina), 0, `${passo} ${fracao}, durante`);
    await pagina.waitForTimeout(500);
    assert.equal(await contarMunicipiosSemCor(pagina), 0, `${passo} ${fracao}, depois`);
  }
  await pagina.context().close();
});

test("o número grande conta uma vez e, com a página parada, mostra sempre o valor final", async () => {
  const { pagina } = await abrirPaginaInicial({});
  const numero = pagina.locator("#o-numero [data-contador]");
  const valorFinal = await pagina.locator("#o-numero .visualmente-oculto").first().innerText().then((texto) => texto.split(" ")[0]);

  for (const fracaoDaTela of [0.9, 0.7, 0.5, 0.2, 0.8]) {
    await pagina.evaluate((fracao) => {
      const elemento = document.querySelector("#o-numero [data-contador]") as HTMLElement;
      window.scrollTo(0, elemento.getBoundingClientRect().top + window.scrollY - window.innerHeight * fracao);
    }, fracaoDaTela);
    await pagina.waitForTimeout(ESPERA_PELA_CONTAGEM_EM_MILISSEGUNDOS);
    assert.equal(await numero.innerText(), valorFinal, `número a ${fracaoDaTela * 100}% da tela`);
  }
  await pagina.context().close();
});

/** Textos dos números em destaque e gráficos que não estão no desenho completo. */
function lerDadosNaTela(pagina: Page) {
  return pagina.evaluate(() => ({
    numeros: [...document.querySelectorAll(".indicadores-em-destaque .valor")].map((numero) => numero.textContent?.trim()),
    graficosIncompletos: [...document.querySelectorAll<SVGElement>("main .coluna, main .barra")].filter((forma) => {
      const { a: largura, d: altura } = new DOMMatrix(getComputedStyle(forma).transform);
      return largura !== 1 || altura !== 1;
    }).length,
  }));
}

for (const viewport of [{ width: 1920, height: 1080 }, { width: 1440, height: 900 }, { width: 390, height: 844 }]) {
  test(`em ${viewport.width} x ${viewport.height}, os números do município parados em qualquer rolagem são os dos dados`, async () => {
    const semMovimento = await navegador.newContext({ viewport, javaScriptEnabled: false });
    const referencia = await semMovimento.newPage();
    await referencia.goto(`${enderecoDoSite}municipio/toledo/`);
    const esperados = (await referencia.locator(".indicadores-em-destaque .valor").allTextContents()).map((texto) => texto.trim());
    await semMovimento.close();

    const contexto = await navegador.newContext({ viewport });
    const pagina = await contexto.newPage();
    await pagina.goto(`${enderecoDoSite}municipio/toledo/`);
    const altura = await pagina.evaluate(() => document.documentElement.scrollHeight);
    for (const fracao of [0, 0.02, 0.05, 0.1, 0.5, 1, 0.03]) {
      await pagina.evaluate((posicao) => window.scrollTo(0, posicao), altura * fracao);
      await pagina.waitForTimeout(ESPERA_PELA_CONTAGEM_EM_MILISSEGUNDOS);
      assert.deepEqual(await lerDadosNaTela(pagina), { numeros: esperados, graficosIncompletos: 0 }, `rolagem em ${fracao}`);
    }
    await contexto.close();
  });
}

test("ao imprimir a página do município no meio da contagem, os números e os gráficos estão completos", async () => {
  const contexto = await navegador.newContext({ viewport: { width: 1920, height: 1080 } });
  const pagina = await contexto.newPage();
  await pagina.goto(`${enderecoDoSite}municipio/toledo/`);
  await pagina.evaluate(() => window.dispatchEvent(new Event("beforeprint")));

  const { numeros, graficosIncompletos } = await lerDadosNaTela(pagina);
  const copias = await pagina
    .locator(".indicadores-em-destaque .valor + .visualmente-oculto")
    .allTextContents();
  assert.ok(copias.length > 0);
  for (const copia of copias) assert.ok(numeros.includes(copia.trim()), copia);
  assert.equal(graficosIncompletos, 0);
  await contexto.close();
});

test("se a pessoa troca de município antes de o primeiro carregar, vale a última escolha", async () => {
  const { pagina } = await abrirPaginaInicial({});
  await pagina.route("**/toledo/historia.json", async (rota) => {
    await new Promise((resolver) => setTimeout(resolver, 1200));
    await rota.continue();
  });
  const campo = pagina.locator("[data-campo-da-escolha]");
  const respostaAtrasada = pagina.waitForResponse("**/toledo/historia.json");
  for (const nome of ["Toledo", "Maringá"]) {
    await campo.fill(nome);
    await campo.press("Enter");
  }
  await pagina.waitForURL(/\?municipio=maringa$/);
  await respostaAtrasada;
  await pagina.waitForTimeout(300);

  assert.match(pagina.url(), /\?municipio=maringa$/);
  assert.equal(await pagina.locator("[data-nome-do-escolhido]").innerText(), "Maringá");
  await pagina.context().close();
});

test("escolher pela busca cria uma entrada só no histórico e leva o foco à história do município", async () => {
  const { pagina } = await abrirPaginaInicial({});
  const entradasAntes = await pagina.evaluate(() => history.length);
  const campo = pagina.locator("[data-campo-da-escolha]");

  await campo.fill("Toledo");
  await campo.press("Enter");
  await pagina.waitForURL(/\?municipio=toledo$/);
  await pagina.waitForFunction(() => document.activeElement?.hasAttribute("data-nome-do-escolhido"));
  await campo.press("Enter");
  await pagina.waitForTimeout(300);

  assert.equal(await pagina.evaluate(() => history.length), entradasAntes + 1);
  assert.match((await pagina.locator("[data-aviso-da-escolha]").textContent()) ?? "", /história de Toledo/);
  await pagina.context().close();
});

test("se os dados do município não baixam, a página avisa e a tentativa seguinte funciona", async () => {
  const { pagina } = await abrirPaginaInicial({});
  const campo = pagina.locator("[data-campo-da-escolha]");
  const aviso = pagina.locator("[data-aviso-da-escolha]");
  await pagina.route("**/historia.json", (rota) => rota.abort());

  await campo.fill("Toledo");
  await campo.press("Enter");
  await aviso.filter({ hasText: "Não foi possível carregar" }).waitFor();
  assert.doesNotMatch(pagina.url(), /municipio=/);

  await pagina.unroute("**/historia.json");
  await campo.press("Enter");
  await pagina.waitForURL(/\?municipio=toledo$/);
  assert.match((await aviso.textContent()) ?? "", /história de Toledo/);
  await pagina.context().close();
});

test("se os dados do mapa não baixam, a busca e o explorador avisam", async () => {
  const contexto = await navegador.newContext({ viewport: TELA_DE_COMPUTADOR });
  const pagina = await contexto.newPage();
  await pagina.route("**/mapa/dados.json", (rota) => rota.abort());
  await pagina.goto(enderecoDoSite);

  await pagina.locator("[data-aviso-sem-interacao]").waitFor({ state: "visible" });
  await pagina.locator("[data-campo-da-escolha]").fill("Toledo");
  await pagina.locator("[data-campo-da-escolha]").press("Enter");
  await pagina.locator("[data-aviso-da-escolha]").filter({ hasText: "Não foi possível carregar" }).waitFor();
  await contexto.close();
});

test("um município que não existe no endereço gera um aviso, e não um erro", async () => {
  const contexto = await navegador.newContext({ viewport: TELA_DE_COMPUTADOR });
  const pagina = await contexto.newPage();
  const erros: string[] = [];
  pagina.on("pageerror", (erro) => erros.push(erro.message));
  pagina.on("console", (mensagem) => {
    if (mensagem.type() === "error") erros.push(mensagem.text());
  });

  await pagina.goto(`${enderecoDoSite}?municipio=naoexiste`);
  await pagina.locator("[data-aviso-da-escolha]").filter({ hasText: "não foi encontrado" }).waitFor();

  assert.deepEqual(erros, []);
  await contexto.close();
});

test("com movimento reduzido, há aviso, tudo aparece pronto e o botão liga as animações nesta visita", async () => {
  const { pagina, erros } = await abrirPaginaInicial({ reducedMotion: "reduce" });
  const aviso = pagina.locator("[data-aviso-de-movimento]");

  // A página só monta o movimento quando o navegador fica ocioso: o aviso aparece logo depois de abrir.
  await aviso.waitFor({ state: "visible" });
  assert.match(await aviso.innerText(), /animações estão desativadas pelas configurações de acessibilidade/);
  assert.match(await pagina.locator("#o-numero [data-contador]").innerText(), /^\d{1,3}(\.\d{3})+$/);
  await rolarAtePasso(pagina, "acima-do-limite");
  assert.equal(await lerEstadoDoMapaDaHistoria(pagina), "acima-do-limite");
  assert.equal(
    await pagina.locator("[data-conjuntos-acima-do-limite]").evaluate((grupo) => getComputedStyle(grupo).opacity),
    "1",
  );

  await pagina.locator("[data-ativar-animacoes]").click();

  assert.equal(await aviso.isVisible(), false);
  assert.match((await pagina.locator("html").getAttribute("class")) ?? "", /animacoes-ativadas/);
  // Com as animações ligadas, a opacidade acompanha a rolagem: em algum ponto
  // do começo do passo ela está entre o início (1) e o fim (0,55).
  const opacidades: number[] = [];
  await rolarAtePasso(pagina, "estado");
  for (const fracao of [0, 0.03, 0.06, 0.09, 0.12]) {
    await rolarAtePasso(pagina, "acima-do-limite", fracao);
    await pagina.waitForTimeout(300);
    opacidades.push(
      Number(await pagina.locator("[data-municipios-da-historia]").evaluate((grupo) => getComputedStyle(grupo).opacity)),
    );
  }
  assert.ok(
    opacidades.some((opacidade) => opacidade < 0.99 && opacidade > 0.56),
    `com animações ligadas, a opacidade deveria passar pelo meio: ${opacidades.join(", ")}`,
  );
  await pagina.reload();
  await pagina.waitForSelector("[data-mapa][data-pronto]");
  // A escolha não é guardada: ao recarregar, o aviso volta.
  await aviso.waitFor({ state: "visible" });
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("escolher o município pela busca conta a história dele e vai para o endereço da página", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  const campo = pagina.locator("[data-campo-da-escolha]");

  await campo.fill("toledo");
  await campo.press("Enter");
  await pagina.waitForURL(/\?municipio=toledo$/);
  await pagina.waitForSelector('[data-passo="municipio-zoom"]:not([hidden])');

  assert.equal(await pagina.locator("[data-nome-do-escolhido]").innerText(), "Toledo");
  assert.ok((await pagina.locator("[data-conjuntos-do-escolhido] dt").count()) >= 1);
  assert.match(await pagina.locator("[data-anos-do-escolhido]").innerText(), /2026 \(ano parcial, formato novo da ANEEL/);
  await rolarAtePasso(pagina, "municipio-conjuntos");
  assert.match((await pagina.locator("[data-camera-da-historia]").getAttribute("transform")) ?? "", /matrix\((?!1,0,0,1,0,0\))/);
  assert.equal(await contarMunicipiosSemCor(pagina), 0);

  await pagina.goBack();
  await pagina.waitForFunction(() => document.querySelector<HTMLElement>('[data-passo="municipio-zoom"]')?.hidden);
  assert.doesNotMatch(pagina.url(), /municipio=/);

  await pagina.goForward();
  await pagina.waitForSelector('[data-passo="municipio-zoom"]:not([hidden])');
  assert.equal(await pagina.locator("[data-nome-do-escolhido]").innerText(), "Toledo");

  await pagina.locator("[data-ver-o-estado]").click();
  await pagina.waitForFunction(() => document.querySelector<HTMLElement>('[data-passo="municipio-zoom"]')?.hidden);
  assert.doesNotMatch(pagina.url(), /municipio=/);
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("o mapa da história responde ao mouse: dica ao passar e escolha ao clicar", async () => {
  const { pagina, erros } = await abrirPaginaInicial({});
  await rolarAtePasso(pagina, "estado");
  const curitiba = pagina.locator('[data-municipios-da-historia] [data-chave="4106902"]');
  assert.ok(await pagina.locator("[data-convite-para-tocar]").isVisible());

  await curitiba.hover();

  assert.match(await pagina.locator("[data-dica-da-historia]").innerText(), /^Curitiba\n\d+ em \d{4}/);
  assert.match(await curitiba.evaluate((forma) => getComputedStyle(forma).cursor), /pointer/);

  await curitiba.click();
  await pagina.waitForURL(/\?municipio=curitiba$/);
  await pagina.waitForSelector('[data-passo="municipio-zoom"]:not([hidden])');
  assert.equal(await pagina.locator("[data-nome-do-escolhido]").innerText(), "Curitiba");
  assert.deepEqual(erros, []);
  await pagina.context().close();
});

test("abrir a página com ?municipio= já mostra a história do município", async () => {
  const contexto = await navegador.newContext({ viewport: TELA_DE_COMPUTADOR });
  const pagina = await contexto.newPage();
  await pagina.goto(`${enderecoDoSite}?municipio=londrina`);

  await pagina.waitForSelector('[data-passo="municipio-zoom"]:not([hidden])');

  assert.equal(await pagina.locator("[data-nome-do-escolhido]").innerText(), "Londrina");
  await contexto.close();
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

    for (const passo of ["estado", "acima-do-limite", "linha-do-tempo"]) {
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

test("os medidores do ranking mostram a fração do limite em qualquer rolagem, sem animação", async () => {
  const contexto = await navegador.newContext({ viewport: TELA_DE_COMPUTADOR });
  const pagina = await contexto.newPage();
  await pagina.goto(`${enderecoDoSite}ranking/`);

  const animados = await pagina
    .locator(".ranking .preenchimento")
    .evaluateAll((medidores) => medidores.filter((medidor) => medidor.getAnimations().length > 0).length);

  assert.equal(animados, 0);
  await contexto.close();
});

for (const viewport of [TELA_DE_COMPUTADOR, { width: 1920, height: 1080 }, TELA_DE_CELULAR]) {
  test(`em ${viewport.width} px, cada passo do município parado no centro mostra dados completos e cores de um ano só`, async () => {
    const { pagina, erros } = await abrirPaginaInicial({ viewport });
    await pagina.goto(`${enderecoDoSite}?municipio=toledo`);
    await pagina.waitForSelector('[data-passo="municipio-clima"]:not([hidden])');
    const listarCores = () =>
      pagina.locator("[data-municipios-da-historia] path").evaluateAll((formas) => formas.map((forma) => getComputedStyle(forma).fill));
    await rolarAtePasso(pagina, "estado");
    await pagina.waitForTimeout(ESPERA_PELA_CONTAGEM_EM_MILISSEGUNDOS);
    const coresDeReferencia = await listarCores();

    await rolarAtePasso(pagina, "municipio-linha-do-tempo", 0.6);
    await pagina.waitForTimeout(400);
    await rolarAtePasso(pagina, "municipio-clima");
    await pagina.waitForTimeout(ESPERA_PELA_CONTAGEM_EM_MILISSEGUNDOS);

    const numeros = pagina.locator("[data-numero-do-severo], [data-numero-do-tempo-bom]");
    assert.deepEqual(await numeros.evaluateAll((lista) => lista.map((numero) => getComputedStyle(numero).opacity)), ["1", "1"]);
    assert.deepEqual(await listarCores(), coresDeReferencia);
    assert.deepEqual(erros, []);
    await pagina.context().close();
  });
}

test("a barra de DEC e FEC da história tem a marca do limite no lugar certo", async () => {
  const { pagina } = await abrirPaginaInicial({ reducedMotion: "reduce" });
  await pagina.goto(`${enderecoDoSite}?municipio=toledo`);
  await pagina.waitForSelector('[data-passo="municipio-conjuntos"]:not([hidden])');

  const marca = await pagina
    .locator(".trilho-da-medida")
    .first()
    .evaluate((trilho) => Number.parseFloat(getComputedStyle(trilho, "::after").left) / trilho.clientWidth);

  assert.ok(Math.abs(marca - 0.5) < 0.01, `marca em ${marca}`);
  assert.ok(await pagina.getByText("o traço marca 100% do limite").isVisible());
  await pagina.context().close();
});

test("ao recarregar com um município escolhido, a página volta ao passo em que a pessoa estava", async () => {
  const { pagina } = await abrirPaginaInicial({ reducedMotion: "reduce" });
  await pagina.goto(`${enderecoDoSite}?municipio=toledo`);
  await pagina.waitForSelector('[data-passo="municipio-clima"]:not([hidden])');
  const lerDistanciaDoPasso = () =>
    pagina.locator('[data-passo="municipio-linha-do-tempo"]').evaluate((passo) => passo.getBoundingClientRect().top);
  await rolarAtePasso(pagina, "municipio-linha-do-tempo");
  await pagina.waitForFunction(() => window.history.state?.posicao !== undefined);
  const antes = await lerDistanciaDoPasso();

  await pagina.reload();
  await pagina.waitForSelector('[data-passo="municipio-clima"]:not([hidden])');
  await pagina.waitForTimeout(800);

  assert.ok(Math.abs((await lerDistanciaDoPasso()) - antes) < 40, `${antes} / ${await lerDistanciaDoPasso()}`);
  await pagina.context().close();
});

test("se a história não baixa depois de um clique no mapa, o aviso aparece junto do mapa", async () => {
  const { pagina } = await abrirPaginaInicial({ reducedMotion: "reduce" });
  await pagina.route("**/historia.json", (rota) => rota.abort());
  await rolarAtePasso(pagina, "estado");

  await pagina.locator(`[data-municipios-da-historia] [data-chave="${CODIGO_DE_TOLEDO}"]`).click();

  const aviso = pagina.locator("[data-aviso-da-historia]");
  await aviso.filter({ hasText: "Não foi possível carregar" }).waitFor({ state: "visible" });
  await pagina.context().close();
});

test("ao imprimir a página inicial, os mapas e os textos aparecem e não sobram folhas vazias", async () => {
  const { pagina } = await abrirPaginaInicial({});
  await pagina.goto(`${enderecoDoSite}?municipio=toledo`);
  await pagina.waitForSelector('[data-passo="municipio-clima"]:not([hidden])');
  await pagina.evaluate(() => window.dispatchEvent(new Event("beforeprint")));
  await pagina.emulateMedia({ media: "print" });

  const escondidos = await pagina.evaluate(() =>
    ["[data-desenho-da-historia]", "[data-mapa] .leva", ".conteudo-do-passo", ".explore h2"].filter((seletor) =>
      [...document.querySelectorAll(seletor)].some((elemento) => {
        for (let atual: Element | null = elemento; atual; atual = atual.parentElement) {
          if (getComputedStyle(atual).opacity === "0") return true;
        }
        return false;
      }),
    ),
  );
  const alturaDosPassos = await pagina
    .locator("[data-passo]:not([hidden])")
    .evaluateAll((passos) => passos.map((passo) => Number.parseFloat(getComputedStyle(passo).minHeight) || 0));

  assert.deepEqual(escondidos, []);
  assert.ok(alturaDosPassos.every((altura) => altura === 0));
  await pagina.context().close();
});
