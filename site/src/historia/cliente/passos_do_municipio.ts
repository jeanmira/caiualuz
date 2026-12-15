/**
 * Preenche os passos do município escolhido com os dados baixados. Todo texto
 * entra por textContent: nada do arquivo vira HTML.
 */
import type { ConjuntoDaHistoria, HistoriaDoMunicipio } from "../municipio_da_historia";

const LARGURA_UTIL_DAS_BARRAS_DO_CLIMA = 300;
const INICIO_DO_NUMERO_DA_BARRA = 10;

function escrever(raiz: HTMLElement, seletor: string, texto: string): void {
  const elemento = raiz.querySelector(seletor);
  if (elemento) elemento.textContent = texto;
}

function criar<Tag extends keyof HTMLElementTagNameMap>(tag: Tag, texto = "", classe = ""): HTMLElementTagNameMap[Tag] {
  const elemento = document.createElement(tag);
  elemento.textContent = texto;
  if (classe) elemento.className = classe;
  return elemento;
}

/** Linha "DEC 6,79 h para limite de 7,00 h" com o trilho que mostra a fração do limite. */
function criarMedida(rotulo: string, valor: string, limite: string, fracao: number): HTMLElement[] {
  const texto = criar("span", `${rotulo} ${valor} para limite de ${limite}`);
  const trilho = criar("span", "", "trilho-da-medida");
  trilho.setAttribute("aria-hidden", "true");
  const preenchimento = criar("span", "", "preenchimento-da-medida");
  preenchimento.style.transform = `scaleX(${fracao})`;
  trilho.append(preenchimento);
  return [texto, trilho];
}

function criarConjunto(conjunto: ConjuntoDaHistoria): HTMLElement {
  const bloco = criar("div");
  const titulo = criar("dt", `Conjunto ${conjunto.nome}`);
  titulo.append(criar("small", conjunto.parcela));
  const medidas = criar("dd");
  medidas.append(
    ...criarMedida("DEC", conjunto.dec, conjunto.limiteDeDec, conjunto.fracaoDoLimiteDeDec),
    ...criarMedida("FEC", conjunto.fec, conjunto.limiteDeFec, conjunto.fracaoDoLimiteDeFec),
  );
  bloco.append(titulo, medidas);
  return bloco;
}

function preencherClima(raiz: HTMLElement, historia: HistoriaDoMunicipio): void {
  const { clima } = historia;
  const maior = Math.max(clima.severo.valor, clima.tempoBom.valor, 1);
  for (const [nome, dados, rotulo] of [
    ["severo", clima.severo, "Dias de clima severo"],
    ["tempo-bom", clima.tempoBom, "Dias de tempo bom"],
  ] as const) {
    const fim = (dados.valor / maior) * LARGURA_UTIL_DAS_BARRAS_DO_CLIMA;
    raiz.querySelector(`[data-barra-do-${nome}]`)?.setAttribute("x2", String(fim));
    const numero = raiz.querySelector(`[data-numero-do-${nome}]`);
    numero?.setAttribute("x", String(fim + INICIO_DO_NUMERO_DA_BARRA));
    if (numero) numero.textContent = dados.porDia;
    escrever(raiz, `[data-rotulo-do-${nome}]`, `${rotulo} (${dados.dias} dias)`);
  }
  raiz
    .querySelector("[data-barras-do-clima-do-escolhido]")
    ?.setAttribute(
      "aria-label",
      `Interrupções não programadas iniciadas por dia: ${clima.severo.porDia} em dias de clima severo (${clima.severo.dias} dias) ` +
        `e ${clima.tempoBom.porDia} em dias de tempo bom (${clima.tempoBom.dias} dias).`,
    );
  escrever(raiz, "[data-periodo-do-clima]", `Interrupções não programadas iniciadas por dia, de ${clima.periodo}.`);
  escrever(
    raiz,
    "[data-resumo-do-clima]",
    `${clima.percentualEmTempoBom} das interrupções em dias com medição começaram em dias de tempo bom. ` +
      "A comparação é descritiva e não indica, sozinha, a causa das interrupções.",
  );
  escrever(
    raiz,
    "[data-nota-do-clima]",
    `Estações do INMET usadas: ${clima.estacoes}. Em ${clima.diasSemDado} dias nenhuma delas mediu.`,
  );
}

export function preencherPassosDoMunicipio(raiz: HTMLElement, historia: HistoriaDoMunicipio): void {
  escrever(raiz, "[data-nome-do-escolhido]", historia.nome);
  raiz.querySelector("[data-link-do-escolhido]")?.setAttribute("href", `${raiz.dataset.enderecoDosMunicipios ?? "/municipio/"}${historia.endereco}/`);
  escrever(raiz, "[data-titulo-dos-conjuntos]", `DEC e FEC em ${historia.anoDeReferencia}`);
  raiz.querySelector("[data-conjuntos-do-escolhido]")?.replaceChildren(...historia.conjuntos.map(criarConjunto));
  raiz.querySelector("[data-anos-do-escolhido]")?.replaceChildren(
    ...historia.anos.map((linha) => {
      const item = criar("li", "", linha.formatoNovo ? "formato-novo" : "");
      item.append(criar("span", linha.ano, "ano"), criar("span", linha.valor, "valor"));
      return item;
    }),
  );
  preencherClima(raiz, historia);
}
