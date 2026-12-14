/**
 * O mapa da história já responde à pessoa: passar o mouse (ou tocar) mostra
 * a dica com o nome e o valor do ano mostrado, com o contorno em destaque, e
 * clicar escolhe o município: a história passa a contar a história dele.
 */
import { obterDadosDoMapa } from "../../mapa/dados_no_navegador";
import { pedirEscolhaDeMunicipio } from "../../mapa/eventos";
import { formatarValorDoIndicador } from "../../mapa/indicadores";
import type { ItemDoMapa } from "../../mapa/tipos";

// Indicador da história: o primeiro da camada de municípios (interrupções por mil unidades).
const POSICAO_DO_INDICADOR_DA_HISTORIA = 0;

const DISTANCIA_DA_DICA_AO_PONTEIRO = 14;

interface ElementosDaInteracao {
  palco: HTMLElement;
  desenho: SVGSVGElement;
  dica: HTMLElement;
  contorno: SVGPathElement;
  convite: HTMLElement;
}

export function ligarInteracaoDaHistoria(raiz: HTMLElement, anos: string[]): () => void {
  const elementosEncontrados = buscarElementos(raiz);
  if (!elementosEncontrados) return () => {};
  // Constante com tipo não nulo: as funções declaradas abaixo não herdam o estreitamento do if.
  const elementos: ElementosDaInteracao = elementosEncontrados;
  elementos.convite.hidden = false;
  const numeroDoAno = raiz.querySelector<HTMLElement>("[data-numero-do-ano]");
  const buscarItem = carregarItensDoMapa();
  const lerAnoMostrado = () => lerPosicaoDoAnoMostrado(numeroDoAno, anos);

  function destacar(forma: SVGPathElement, evento: PointerEvent): void {
    const posicaoDoAno = lerAnoMostrado();
    const item = buscarItem(forma.dataset.chave ?? "");
    elementos.contorno.setAttribute("d", forma.getAttribute("d") ?? "");
    if (!item) return;
    const valor = formatarValorDoIndicador("inteiro", item.valores[POSICAO_DO_INDICADOR_DA_HISTORIA][posicaoDoAno] ?? null);
    escreverDica(elementos.dica, item.nome, `${valor} em ${anos[posicaoDoAno] ?? ""}`);
    posicionarDica(elementos, evento);
  }

  function apagarDestaque(): void {
    elementos.contorno.setAttribute("d", "");
    elementos.dica.hidden = true;
  }

  function aoMoverPonteiro(evento: PointerEvent): void {
    const forma = evento.target instanceof SVGPathElement && evento.target.dataset.chave ? evento.target : null;
    if (forma) destacar(forma, evento);
    else apagarDestaque();
  }

  const aoClicar = (evento: MouseEvent) => escolherMunicipioClicado(evento, buscarItem);

  // Um único sinal desliga todos os ouvintes quando a história deixa de ser interativa.
  const controleDosOuvintes = new AbortController();
  const { signal } = controleDosOuvintes;
  elementos.desenho.addEventListener("pointermove", aoMoverPonteiro, { signal });
  elementos.desenho.addEventListener("pointerdown", aoMoverPonteiro, { signal });
  elementos.desenho.addEventListener("pointerleave", apagarDestaque, { signal });
  elementos.desenho.addEventListener("click", aoClicar, { signal });
  return () => {
    controleDosOuvintes.abort();
    apagarDestaque();
    elementos.convite.hidden = true;
  };
}

/** Clicar num município do mapa da história escolhe esse município. */
function escolherMunicipioClicado(evento: MouseEvent, buscarItem: (chave: string) => ItemDoMapa | undefined): void {
  const forma = evento.target instanceof SVGPathElement ? evento.target : null;
  const item = buscarItem(forma?.dataset.chave ?? "");
  if (item && forma?.closest("[data-municipios-da-historia]")) pedirEscolhaDeMunicipio(extrairNomeDoEndereco(item.endereco));
}

/**
 * Nomes, endereços e valores vêm do arquivo de dados do mapa, baixado uma vez.
 * Até ele chegar, a busca não encontra nada e a dica simplesmente não aparece.
 */
function carregarItensDoMapa(): (chave: string) => ItemDoMapa | undefined {
  let itemPorChave = new Map<string, ItemDoMapa>();
  obterDadosDoMapa()
    .then((dados) => {
      itemPorChave = new Map(dados.camadas.municipios.itens.map((item) => [item.chave, item]));
    })
    .catch((erro: unknown) => console.error("Sem dados para a dica do mapa da história.", erro));
  return (chave) => itemPorChave.get(chave);
}

/** Posição do ano que o mapa mostra agora; o ano está escrito no destaque ao lado do mapa. */
function lerPosicaoDoAnoMostrado(numeroDoAno: HTMLElement | null, anos: string[]): number {
  return Math.max(0, anos.indexOf(numeroDoAno?.textContent ?? ""));
}

/** "/municipio/toledo/" vira "toledo": é o que vai no endereço da página inicial. */
export function extrairNomeDoEndereco(endereco: string | null): string {
  return (endereco ?? "").split("/").filter(Boolean).at(-1) ?? "";
}

function escreverDica(dica: HTMLElement, nome: string, valor: string): void {
  const titulo = document.createElement("strong");
  titulo.textContent = nome;
  const linha = document.createElement("span");
  linha.textContent = valor;
  linha.style.display = "block";
  dica.replaceChildren(titulo, linha);
  dica.hidden = false;
}

function posicionarDica(elementos: ElementosDaInteracao, evento: PointerEvent): void {
  const caixaDoPalco = elementos.palco.getBoundingClientRect();
  const larguraDaDica = elementos.dica.offsetWidth;
  const horizontal = evento.clientX - caixaDoPalco.left + DISTANCIA_DA_DICA_AO_PONTEIRO;
  // Perto da borda direita, a dica passa para o outro lado do ponteiro.
  const cabe = horizontal + larguraDaDica < caixaDoPalco.width;
  elementos.dica.style.left = `${cabe ? horizontal : horizontal - larguraDaDica - 2 * DISTANCIA_DA_DICA_AO_PONTEIRO}px`;
  elementos.dica.style.top = `${evento.clientY - caixaDoPalco.top + DISTANCIA_DA_DICA_AO_PONTEIRO}px`;
}

function buscarElementos(raiz: HTMLElement): ElementosDaInteracao | null {
  const palco = raiz.querySelector<HTMLElement>("[data-palco-da-historia]");
  const desenho = raiz.querySelector<SVGSVGElement>("[data-desenho-da-historia]");
  const dica = raiz.querySelector<HTMLElement>("[data-dica-da-historia]");
  const contorno = raiz.querySelector<SVGPathElement>("[data-contorno-em-destaque]");
  const convite = raiz.querySelector<HTMLElement>("[data-convite-para-tocar]");
  if (!palco || !desenho || !dica || !contorno || !convite) return null;
  return { palco, desenho, dica, contorno, convite };
}
