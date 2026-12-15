/**
 * Ações do mapa interativo: repintar, selecionar um item, voltar ao estado
 * inteiro, destacar a forma sob o ponteiro, trocar de camada e buscar. Cada
 * ação recebe o contexto e muda só o que lhe cabe.
 */
import { descreverBuscaSemEscolha, listarPorNome } from "../busca.ts";
import { formatarValorDoItem, montarMotivoDoSemDado, montarNotaDoIndicadorNoAno, montarRotuloDoAno } from "../descricao.ts";
import type { ChaveDaCamada } from "../indicadores.ts";
import type { FormaDoConjunto, ItemDoMapa } from "../tipos.ts";
import type { AreaLivre } from "./camera.ts";
import type { ContextoDoMapa, EstadoDoMapa } from "./contexto_do_mapa.ts";
import { buscarElemento } from "./contexto_do_mapa.ts";
import {
  atualizarBotoesDosIndicadores,
  atualizarLegenda,
  desenharFormasDosConjuntos,
  pintarFormas,
  preencherTabela,
  type Recorte,
} from "./pintura.ts";

const TELA_COM_PAINEL_LATERAL = "(min-width: 48rem)";
// No celular, se a gaveta cobrir quase todo o mapa, o enquadramento ignora a gaveta.
const MENOR_AREA_LIVRE_ACEITA = 0.3;

const NOME_DA_COLUNA_DE_CADA_CAMADA: Record<ChaveDaCamada, string> = {
  municipios: "Município",
  conjuntos: "Conjunto elétrico",
};
const TEXTO_DA_BUSCA_DE_CADA_CAMADA: Record<ChaveDaCamada, string> = {
  municipios: "Busque seu município",
  conjuntos: "Busque um conjunto elétrico",
};

async function baixarJson<Formato>(endereco: string): Promise<Formato> {
  const resposta = await fetch(endereco);
  if (!resposta.ok) throw new Error(`Falha ao baixar ${endereco}: ${resposta.status}`);
  return (await resposta.json()) as Formato;
}

export function montarRecorte(contexto: ContextoDoMapa): Recorte {
  const { dados, estado } = contexto;
  return {
    camada: dados.camadas[estado.camada],
    itemPorChave: contexto.itemPorChaveDeCadaCamada[estado.camada],
    posicaoDoIndicador: estado.posicaoDoIndicador,
    posicaoDoAno: estado.posicaoDoAno,
    ano: dados.anos[estado.posicaoDoAno],
    rotuloDoAno: montarRotuloDoAno(dados, estado.posicaoDoAno, estado.camada),
  };
}

function montarConteudoDoPainel(contexto: ContextoDoMapa, item: ItemDoMapa, recorte: Recorte) {
  const { dados } = contexto;
  const aviso = contexto.estado.camada === "municipios" ? dados.avisoDeAnoIncompleto : dados.avisoDoAnoParcialDosConjuntos;
  const indicador = recorte.camada.indicadores[recorte.posicaoDoIndicador];
  const notaDaSerie = dados.anosIncompletos
    .map((ano) => {
      const notaDoIndicador = montarNotaDoIndicadorNoAno(indicador, ano);
      return ` (${ano}: ${notaDoIndicador === null ? aviso : `${aviso}; ${notaDoIndicador}`})`;
    })
    .join("");
  return { ...recorte, item, anos: dados.anos, anosSeparados: dados.anosIncompletos, notaDaSerie };
}

export function buscarForma(contexto: ContextoDoMapa, chave: string): SVGElement | null {
  return contexto.elementos.grupoDeCadaCamada[contexto.estado.camada].querySelector<SVGElement>(
    `[data-chave="${CSS.escape(chave)}"]`,
  );
}

/** Repinta tudo o que depende do estado. */
export function atualizar(contexto: ContextoDoMapa): void {
  const { elementos, estado } = contexto;
  const recorte = montarRecorte(contexto);
  pintarFormas(elementos.grupoDeCadaCamada[estado.camada], recorte);
  preencherTabela(elementos.tabela, recorte, NOME_DA_COLUNA_DE_CADA_CAMADA[estado.camada]);
  atualizarControles(contexto, recorte);
}

/**
 * Atualiza legenda, botões, linha do tempo e painel, sem tocar nas formas nem
 * na tabela. É o que basta ao ligar o mapa: as 399 formas e as 399 linhas da
 * tabela já vêm do HTML no estado inicial, e refazê-las travava a abertura da
 * página por centenas de milissegundos num celular.
 */
export function atualizarControles(contexto: ContextoDoMapa, recorte = montarRecorte(contexto)): void {
  const { elementos, estado, pecas } = contexto;
  const indicador = recorte.camada.indicadores[recorte.posicaoDoIndicador];
  atualizarBotoesDosIndicadores(elementos.grupoDosIndicadores, recorte.camada.indicadores, recorte.posicaoDoIndicador);
  atualizarLegenda(elementos.legenda, indicador, recorte.ano, recorte.rotuloDoAno);
  pecas.linhaDoTempo.mostrar(estado.posicaoDoAno, recorte.rotuloDoAno);
  for (const botao of elementos.raiz.querySelectorAll<HTMLButtonElement>("[data-camada]")) {
    botao.setAttribute("aria-pressed", String(botao.dataset.camada === estado.camada));
  }
  const itemSelecionado = recorte.itemPorChave.get(estado.chaveSelecionada ?? "");
  if (itemSelecionado) pecas.painel.atualizar(montarConteudoDoPainel(contexto, itemSelecionado, recorte));
}

export function mudarEstado(contexto: ContextoDoMapa, mudanca: Partial<EstadoDoMapa>): void {
  contexto.estado = { ...contexto.estado, ...mudanca };
  atualizar(contexto);
}

function calcularAreaLivre(contexto: ContextoDoMapa): AreaLivre {
  const { svg } = contexto.elementos;
  const painel = contexto.pecas.painel.elemento;
  if (window.matchMedia(TELA_COM_PAINEL_LATERAL).matches) {
    return { largura: 1 - painel.offsetWidth / svg.clientWidth, altura: 1 };
  }
  const topoDoMapa = svg.getBoundingClientRect().top;
  const topoDaGaveta = window.innerHeight - painel.offsetHeight;
  const alturaLivre = (topoDaGaveta - topoDoMapa) / svg.clientHeight;
  return { largura: 1, altura: alturaLivre >= MENOR_AREA_LIVRE_ACEITA ? Math.min(1, alturaLivre) : 1 };
}

export function selecionar(contexto: ContextoDoMapa, chave: string): void {
  const recorte = montarRecorte(contexto);
  const item = recorte.itemPorChave.get(chave);
  const forma = buscarForma(contexto, chave);
  const contorno = forma?.querySelector<SVGPathElement>("path");
  if (!item || !forma || !contorno) return;
  const { elementos, pecas } = contexto;
  contexto.estado = { ...contexto.estado, chaveSelecionada: chave };
  contexto.formaQueAbriuOPainel = forma;
  elementos.contornoSelecionado.setAttribute("d", contorno.getAttribute("d") ?? "");
  elementos.botaoDeVoltar.hidden = false;
  pecas.dica.esconder();
  pecas.painel.abrir(montarConteudoDoPainel(contexto, item, recorte));
  pecas.camera.enquadrar(contorno.getBBox(), calcularAreaLivre(contexto));
  buscarElemento<HTMLElement>(pecas.painel.elemento, "[data-nome]").focus({ preventScroll: true });
}

export function voltarAoEstadoInteiro(contexto: ContextoDoMapa, devolverFoco = true): void {
  const { elementos, pecas } = contexto;
  const haviaSelecao = contexto.estado.chaveSelecionada !== null;
  contexto.estado = { ...contexto.estado, chaveSelecionada: null };
  elementos.contornoSelecionado.setAttribute("d", "");
  pecas.painel.fechar();
  pecas.camera.mostrarTudo();
  // Com o mapa ampliado, o botão some quando a câmera termina de voltar.
  elementos.botaoDeVoltar.hidden = !elementos.svg.classList.contains("ampliado");
  if (haviaSelecao && devolverFoco) contexto.formaQueAbriuOPainel?.focus({ preventScroll: true });
  contexto.formaQueAbriuOPainel = null;
}

/** Contorno claro e dica sobre a forma sob o ponteiro (ou com o foco do teclado). */
export function destacar(contexto: ContextoDoMapa, forma: SVGElement | null, posicaoNaTela?: { x: number; y: number }): void {
  // O ponteiro dispara dezenas de eventos por segundo sobre a mesma forma.
  if (forma === null && contexto.formaEmDestaque === null) return;
  contexto.formaEmDestaque = forma;
  copiarParaODestaque(contexto.elementos.contornoEmDestaque, forma);
  const item = forma ? contexto.itemPorChaveDeCadaCamada[contexto.estado.camada].get(forma.dataset.chave ?? "") : undefined;
  if (!forma || !item) {
    contexto.pecas.dica.esconder();
    return;
  }
  mostrarDica(contexto, forma, item, posicaoNaTela);
}

/**
 * Desenha a cópia em destaque sobre a forma, ou a esconde quando não há forma.
 * A cópia leva a mesma classe de cor da forma, para "subir" pintada igual.
 */
function copiarParaODestaque(contornoEmDestaque: SVGPathElement, forma: SVGElement | null): void {
  const contorno = forma?.querySelector<SVGPathElement>("path");
  if (!forma || !contorno) {
    contornoEmDestaque.setAttribute("d", "");
    contornoEmDestaque.setAttribute("class", "contorno-em-destaque");
    return;
  }
  const classesDeCor = [...forma.classList].filter((classe) => classe !== "forma");
  contornoEmDestaque.setAttribute("d", contorno.getAttribute("d") ?? "");
  contornoEmDestaque.setAttribute("class", ["contorno-em-destaque", "visivel", ...classesDeCor].join(" "));
}

function mostrarDica(contexto: ContextoDoMapa, forma: SVGElement, item: ItemDoMapa, posicaoNaTela?: { x: number; y: number }): void {
  const recorte = montarRecorte(contexto);
  const indicador = recorte.camada.indicadores[recorte.posicaoDoIndicador];
  const caixa = forma.getBoundingClientRect();
  const valor = formatarValorDoItem(item, indicador, recorte.posicaoDoIndicador, recorte.posicaoDoAno);
  const nota = montarNotaDoIndicadorNoAno(indicador, recorte.ano);
  const motivo = montarMotivoDoSemDado(indicador, item.valores[recorte.posicaoDoIndicador][recorte.posicaoDoAno]);
  contexto.pecas.dica.mostrar(
    item.nome,
    `${indicador.titulo}: ${valor}${motivo}${nota === null ? "" : ` (${nota})`}`,
    posicaoNaTela ?? { x: caixa.left + caixa.width / 2, y: caixa.top + caixa.height / 2 },
  );
}

function carregarConjuntos(contexto: ContextoDoMapa): Promise<void> {
  contexto.carregamentoDosConjuntos ??= baixarJson<FormaDoConjunto[]>(
    contexto.elementos.raiz.dataset.enderecoDosConjuntos ?? "",
  ).then((formas) => {
    desenharFormasDosConjuntos(contexto.elementos.grupoDeCadaCamada.conjuntos, formas, contexto.itemPorChaveDeCadaCamada.conjuntos);
  });
  return contexto.carregamentoDosConjuntos;
}

export async function trocarCamada(contexto: ContextoDoMapa, camada: ChaveDaCamada): Promise<void> {
  contexto.camadaPedida = camada;
  if (camada === "conjuntos") {
    try {
      await carregarConjuntos(contexto);
    } catch (erro: unknown) {
      // Sem a camada, o mapa continua por município; a próxima tentativa baixa de novo.
      contexto.carregamentoDosConjuntos = undefined;
      contexto.elementos.avisoDaBusca.textContent = "Não foi possível carregar os conjuntos elétricos. Tente de novo.";
      console.error("Falha ao carregar a camada de conjuntos.", erro);
      return;
    }
  }
  // Enquanto os conjuntos baixavam, a pessoa pode ter pedido outra camada.
  if (camada !== contexto.camadaPedida || camada === contexto.estado.camada) return;
  // O foco fica no botão da camada: a forma que abriu o painel vai sumir.
  voltarAoEstadoInteiro(contexto, false);
  const { grupoDeCadaCamada } = contexto.elementos;
  grupoDeCadaCamada.municipios.classList.toggle("oculta", camada !== "municipios");
  grupoDeCadaCamada.conjuntos.classList.toggle("oculta", camada !== "conjuntos");
  mudarEstado(contexto, { camada, posicaoDoIndicador: 0 });
  prepararBusca(contexto);
}

/** Com o mapa ampliado, uma forma focada pelo teclado pode estar fora da vista: a câmera vai até ela. */
export function trazerParaAVista(contexto: ContextoDoMapa, forma: SVGElement): void {
  const caixaDaForma = forma.getBoundingClientRect();
  const caixaDoMapa = contexto.elementos.svg.getBoundingClientRect();
  const estaForaDaVista =
    caixaDaForma.right < caixaDoMapa.left ||
    caixaDaForma.left > caixaDoMapa.right ||
    caixaDaForma.bottom < caixaDoMapa.top ||
    caixaDaForma.top > caixaDoMapa.bottom;
  const contorno = forma.querySelector<SVGPathElement>("path");
  if (estaForaDaVista && contorno) contexto.pecas.camera.centralizar(contorno.getBBox());
}

/** As sugestões da busca trazem só o que está desenhado na camada em uso. */
export function prepararBusca(contexto: ContextoDoMapa): void {
  const { rotuloDaBusca, campoDeBusca, avisoDaBusca, sugestoesDaBusca } = contexto.elementos;
  rotuloDaBusca.textContent = TEXTO_DA_BUSCA_DE_CADA_CAMADA[contexto.estado.camada];
  campoDeBusca.placeholder = TEXTO_DA_BUSCA_DE_CADA_CAMADA[contexto.estado.camada];
  campoDeBusca.value = "";
  avisoDaBusca.textContent = "";
  // As sugestões da camada só são criadas quando a pessoa chega ao campo
  // (preencherSugestoes): são centenas de opções que pesariam na abertura da página.
  sugestoesDaBusca.replaceChildren();
}

export function preencherSugestoes(contexto: ContextoDoMapa): void {
  const { sugestoesDaBusca } = contexto.elementos;
  if (sugestoesDaBusca.options.length > 0) return;
  sugestoesDaBusca.replaceChildren(...listarItensDesenhados(contexto).map((item) => new Option(item.nome, item.nome)));
}

function listarItensDesenhados(contexto: ContextoDoMapa): ItemDoMapa[] {
  return contexto.dados.camadas[contexto.estado.camada].itens.filter((item) => buscarForma(contexto, item.chave) !== null);
}

export function buscar(contexto: ContextoDoMapa): void {
  const { campoDeBusca, avisoDaBusca } = contexto.elementos;
  if (campoDeBusca.value.trim() === "") return;
  const encontrados = listarPorNome(campoDeBusca.value, listarItensDesenhados(contexto));
  const encontrado = encontrados.length === 1 ? encontrados[0] : null;
  avisoDaBusca.textContent = encontrado ? "" : descreverBuscaSemEscolha(encontrados);
  if (encontrado && encontrado.chave !== contexto.estado.chaveSelecionada) selecionar(contexto, encontrado.chave);
}

/** Escolher uma sugestão da lista preenche o campo com o nome exato: aí o mapa já vai até ele. */
export function buscarSeForUmaSugestao(contexto: ContextoDoMapa): void {
  const { campoDeBusca, sugestoesDaBusca } = contexto.elementos;
  const ehUmaSugestao = [...sugestoesDaBusca.options].some((opcao) => opcao.value === campoDeBusca.value);
  if (ehUmaSugestao) buscar(contexto);
}
