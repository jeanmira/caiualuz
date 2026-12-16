/**
 * Roteiros da demonstração: alguém usando o site inteiro, com Toledo como
 * exemplo de escolha. Três versões: a completa (com títulos de capítulo, de 60
 * a 100 segundos), a do GIF do README (de 20 a 25 segundos, sem títulos) e a do
 * celular (de 30 a 45 segundos, com toques).
 */
import { clicarEm, digitar, mostrarTitulo, moverMouse, passarSobre, passo, rolarAte, tocarEm } from "./gestos.mjs";

const MUNICIPIOS_PARA_A_DICA = ["4108304", "4113700", "4109401", "4106902"]; // Foz do Iguaçu, Londrina, Guarapuava, Curitiba
const MUNICIPIO_DO_CLIQUE = "4115200"; // Maringá
const formaDoExplorador = (codigo) => `[data-formas="municipios"] [data-chave="${codigo}"]`;

/** a. "O Paraná em dados": abertura e a história do estado, com um trecho rolando para cima. */
async function mostrarOParanaEmDados(pagina, { altura, comTitulo }) {
  if (comTitulo) await mostrarTitulo(pagina, "O Paraná em dados");
  await pagina.waitForTimeout(2200);
  await rolarAte(pagina, "#o-numero", { deslocamento: -altura * 0.3, duracao: 1600 });
  await pagina.waitForTimeout(700);
  await rolarAte(pagina, passo("estado"), { deslocamento: altura * 0.2, duracao: 1800 });
  await pagina.waitForTimeout(500);
  await rolarAte(pagina, passo("acima-do-limite"), { deslocamento: altura * 0.15, duracao: 2000 });
  await pagina.waitForTimeout(600);
  // Rolando para cima, a hachura volta; descendo de novo, ela cresce outra vez.
  await rolarAte(pagina, passo("acima-do-limite"), { deslocamento: -altura * 0.35, duracao: 1100 });
  await rolarAte(pagina, passo("acima-do-limite"), { deslocamento: altura * 0.15, duracao: 1100 });
  await rolarAte(pagina, passo("linha-do-tempo"), { deslocamento: altura * 0.65, duracao: 3200 });
  await pagina.waitForTimeout(500);
}

/** b. "Escolha sua cidade": busca por Toledo e a história de Toledo presa à rolagem. */
async function escolherACidade(pagina, { altura, comTitulo }) {
  await rolarAte(pagina, "[data-escolha]", { deslocamento: -altura * 0.15, duracao: 1500 });
  if (comTitulo) await mostrarTitulo(pagina, "Escolha sua cidade");
  await clicarEm(pagina, "[data-campo-da-escolha]", 800);
  await digitar(pagina, "[data-campo-da-escolha]", "Toledo");
  await pagina.keyboard.press("Enter");
  await pagina.waitForSelector(`${passo("municipio-zoom")}:not([hidden])`);
  await pagina.waitForTimeout(1600);
  for (const nome of ["municipio-zoom", "municipio-conjuntos", "municipio-linha-do-tempo", "municipio-clima"]) {
    await rolarAte(pagina, passo(nome), { deslocamento: altura * 0.15, duracao: 1500 });
    await pagina.waitForTimeout(900);
  }
}

/** c. "Explore o mapa": dicas em várias regiões, clique, indicador, play e camada de conjuntos. */
async function explorarOMapa(pagina, { altura, comTitulo, curto = false }) {
  await rolarAte(pagina, "[data-explore] [data-palco]", { deslocamento: -altura * 0.12, duracao: 1600 });
  if (comTitulo) await mostrarTitulo(pagina, "Explore o mapa");
  for (const codigo of curto ? MUNICIPIOS_PARA_A_DICA.slice(0, 2) : MUNICIPIOS_PARA_A_DICA) {
    await passarSobre(pagina, formaDoExplorador(codigo), 650);
    await pagina.waitForTimeout(450);
  }
  await clicarEm(pagina, formaDoExplorador(MUNICIPIO_DO_CLIQUE), 700);
  await pagina.waitForTimeout(1600);
  await clicarEm(pagina, '[data-explore] [data-indicador="1"]', 800);
  await pagina.waitForTimeout(1200);
  if (curto) return;
  await clicarEm(pagina, "[data-explore] [data-voltar]", 700);
  await pagina.waitForTimeout(500);
  await rolarAte(pagina, "[data-explore] [data-linha-do-tempo]", { deslocamento: -altura * 0.75, duracao: 900 });
  await clicarEm(pagina, "[data-explore] [data-reproduzir]", 700);
  // Todos os anos, em sequência: termina quando o botão volta a dizer "Reproduzir".
  const fimDaReproducao = () => document.querySelector("[data-explore] [data-texto-do-botao]")?.textContent === "Reproduzir";
  await pagina.waitForFunction(fimDaReproducao, undefined, { timeout: 30_000 });
  await pagina.waitForTimeout(900);
  await rolarAte(pagina, "[data-explore] [data-palco]", { deslocamento: -altura * 0.2, duracao: 900 });
  await clicarEm(pagina, '[data-explore] [data-camada="conjuntos"]', 800);
  await pagina.waitForTimeout(1800);
}

/** d. "Sua cidade em detalhe": a página de Toledo. */
async function verACidadeEmDetalhe(pagina, endereco, { altura, comTitulo }) {
  await pagina.goto(`${endereco}municipio/toledo/`);
  if (comTitulo) await mostrarTitulo(pagina, "Sua cidade em detalhe");
  await pagina.waitForTimeout(1200);
  await rolarAte(pagina, ".indicadores-em-destaque", { deslocamento: -altura * 0.3, duracao: 1500 });
  await pagina.waitForTimeout(900);
  await rolarAte(pagina, "main figure", { deslocamento: -altura * 0.1, duracao: 1600 });
  await pagina.waitForTimeout(900);
  await rolarAte(pagina, "#clima-severo-e-tempo-bom", { deslocamento: -altura * 0.1, duracao: 1800 });
  await pagina.waitForTimeout(900);
}

/** e. "Ranking": os conjuntos acima do limite, com os medidores. */
async function verORanking(pagina, endereco, { altura }) {
  await pagina.goto(`${endereco}ranking/`);
  await mostrarTitulo(pagina, "Ranking");
  await pagina.waitForTimeout(1000);
  await rolarAte(pagina, ".ranking", { deslocamento: -altura * 0.2, duracao: 1500 });
  await pagina.waitForTimeout(600);
  await rolarAte(pagina, ".ranking", { deslocamento: altura * 0.6, duracao: 2000 });
  await pagina.waitForTimeout(500);
}

/** f. "Metodologia aberta": sensibilidade e fontes. */
async function verAMetodologia(pagina, endereco, { altura }) {
  await pagina.goto(`${endereco}metodologia/`);
  await mostrarTitulo(pagina, "Metodologia aberta");
  await pagina.waitForTimeout(900);
  await rolarAte(pagina, "main table", { deslocamento: -altura * 0.3, duracao: 1800 });
  await pagina.waitForTimeout(1000);
  await rolarAte(pagina, "main h2", { deslocamento: -altura * 0.1, duracao: 1500 });
  await pagina.waitForTimeout(800);
}

/** g. Final: o estado inteiro colorido. */
async function voltarAoEstado(pagina, endereco, { altura }) {
  await pagina.goto(endereco);
  await pagina.waitForTimeout(600);
  await rolarAte(pagina, passo("estado"), { deslocamento: altura * 0.2, duracao: 1700 });
  await pagina.waitForTimeout(2000);
}

export async function encenarDemonstracaoCompleta(pagina, endereco, tela) {
  const opcoes = { altura: tela.height, comTitulo: true };
  await pagina.goto(endereco);
  await moverMouse(pagina, tela.width * 0.6, tela.height * 0.55, 600);
  await mostrarOParanaEmDados(pagina, opcoes);
  await escolherACidade(pagina, opcoes);
  await explorarOMapa(pagina, opcoes);
  await verACidadeEmDetalhe(pagina, endereco, opcoes);
  await verORanking(pagina, endereco, opcoes);
  await verAMetodologia(pagina, endereco, opcoes);
  await voltarAoEstado(pagina, endereco, opcoes);
}

export async function encenarGifDoReadme(pagina, endereco, tela) {
  const opcoes = { altura: tela.height, comTitulo: false };
  await pagina.goto(endereco);
  await moverMouse(pagina, tela.width * 0.6, tela.height * 0.55, 400);
  await pagina.waitForTimeout(1100);
  await rolarAte(pagina, passo("acima-do-limite"), { deslocamento: tela.height * 0.15, duracao: 2200 });
  await pagina.waitForTimeout(300);
  await rolarAte(pagina, passo("linha-do-tempo"), { deslocamento: tela.height * 0.55, duracao: 2200 });
  await rolarAte(pagina, "[data-escolha]", { deslocamento: -tela.height * 0.15, duracao: 1100 });
  await clicarEm(pagina, "[data-campo-da-escolha]", 600);
  await digitar(pagina, "[data-campo-da-escolha]", "Toledo");
  await pagina.keyboard.press("Enter");
  await pagina.waitForSelector(`${passo("municipio-zoom")}:not([hidden])`);
  await pagina.waitForTimeout(1100);
  await rolarAte(pagina, passo("municipio-conjuntos"), { deslocamento: tela.height * 0.15, duracao: 1300 });
  await pagina.waitForTimeout(700);
  await explorarOMapa(pagina, { ...opcoes, curto: true });
}

export async function encenarCelular(pagina, endereco, tela) {
  const alturaDaTela = tela.height;
  await pagina.goto(endereco);
  await pagina.waitForTimeout(2600);
  for (const [alvo, deslocamento] of [
    ["#o-numero", -0.25],
    [passo("estado"), 0.25],
    [passo("acima-do-limite"), 0.25],
    [passo("linha-do-tempo"), 0.25],
    [passo("linha-do-tempo"), 0.65],
  ]) {
    await rolarAte(pagina, alvo, { deslocamento: alturaDaTela * deslocamento, duracao: 1800 });
    await pagina.waitForTimeout(1000);
  }
  await rolarAte(pagina, "[data-escolha]", { deslocamento: -alturaDaTela * 0.1, duracao: 1200 });
  await tocarEm(pagina, "[data-campo-da-escolha]");
  await digitar(pagina, "[data-campo-da-escolha]", "Toledo");
  await pagina.keyboard.press("Enter");
  await pagina.waitForSelector(`${passo("municipio-zoom")}:not([hidden])`);
  await pagina.waitForTimeout(2000);
  for (const nome of ["municipio-conjuntos", "municipio-linha-do-tempo", "municipio-clima"]) {
    await rolarAte(pagina, passo(nome), { deslocamento: alturaDaTela * 0.25, duracao: 1700 });
    await pagina.waitForTimeout(1300);
  }
  await pagina.goto(`${endereco}municipio/toledo/`);
  await pagina.waitForTimeout(1600);
  await rolarAte(pagina, ".indicadores-em-destaque", { deslocamento: -alturaDaTela * 0.2, duracao: 1700 });
  await pagina.waitForTimeout(1300);
  await rolarAte(pagina, "main figure", { deslocamento: -alturaDaTela * 0.1, duracao: 1800 });
  await pagina.waitForTimeout(1600);
}
