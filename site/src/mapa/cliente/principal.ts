/**
 * Liga a interação do mapa por cima do SVG que já veio pronto no HTML.
 *
 * Sem este arquivo a página continua funcionando: o mapa aparece pintado e
 * cada município é um link para a sua página.
 */
import { encontrarPorNome } from "../busca.ts";
import { formatarValorDoItem, montarRotuloDoAno } from "../descricao.ts";
import { type ChaveDaCamada } from "../indicadores.ts";
import type { DadosDoMapa, FormaDoConjunto, ItemDoMapa } from "../tipos.ts";
import { type AreaLivre, criarCamera } from "./camera.ts";
import { criarDica } from "./dica.ts";
import { criarLinhaDoTempo } from "./linha_do_tempo.ts";
import { criarPainel } from "./painel.ts";
import {
  atualizarBotoesDosIndicadores,
  atualizarLegenda,
  desenharFormasDosConjuntos,
  pintarFormas,
  preencherTabela,
  type Recorte,
} from "./pintura.ts";

const DURACAO_DAS_TRANSICOES_EM_MILISSEGUNDOS = 300;
const TELA_COM_PAINEL_LATERAL = "(min-width: 48rem)";
// No celular, se a gaveta cobrir quase todo o mapa, o enquadramento ignora a gaveta.
const MENOR_AREA_LIVRE_ACEITA = 0.3;

const NOME_DA_COLUNA_DE_CADA_CAMADA: Record<ChaveDaCamada, string> = {
  municipios: "Município",
  conjuntos: "Conjunto elétrico",
};
const TEXTO_DA_BUSCA_DE_CADA_CAMADA: Record<ChaveDaCamada, string> = {
  municipios: "Buscar município",
  conjuntos: "Buscar conjunto elétrico",
};

interface Estado {
  camada: ChaveDaCamada;
  posicaoDoIndicador: number;
  posicaoDoAno: number;
  chaveSelecionada: string | null;
}

function buscarElemento<Tipo extends Element>(raiz: ParentNode, seletor: string): Tipo {
  const elemento = raiz.querySelector<Tipo>(seletor);
  if (!elemento) throw new Error(`O mapa não tem o elemento ${seletor}.`);
  return elemento;
}

async function baixarJson<Formato>(endereco: string): Promise<Formato> {
  const resposta = await fetch(endereco);
  if (!resposta.ok) throw new Error(`Falha ao baixar ${endereco}: ${resposta.status}`);
  return (await resposta.json()) as Formato;
}

function indexarPorChave(itens: ItemDoMapa[]): Map<string, ItemDoMapa> {
  return new Map(itens.map((item) => [item.chave, item]));
}

function ligarMapa(raiz: HTMLElement, dados: DadosDoMapa): void {
  const svg = buscarElemento<SVGSVGElement>(raiz, "[data-desenho]");
  const palco = buscarElemento<HTMLElement>(raiz, "[data-palco]");
  const grupoDaCamera = buscarElemento<SVGGElement>(raiz, "[data-camera]");
  const grupoDeCadaCamada: Record<ChaveDaCamada, SVGGElement> = {
    municipios: buscarElemento<SVGGElement>(raiz, "[data-formas='municipios']"),
    conjuntos: buscarElemento<SVGGElement>(raiz, "[data-formas='conjuntos']"),
  };
  const contornoEmDestaque = buscarElemento<SVGPathElement>(raiz, "[data-destaque]");
  const contornoSelecionado = buscarElemento<SVGPathElement>(raiz, "[data-selecionado]");
  const botaoDeVoltar = buscarElemento<HTMLButtonElement>(raiz, "[data-voltar]");
  const grupoDosIndicadores = buscarElemento<HTMLElement>(raiz, "[data-indicadores]");
  const legenda = buscarElemento<HTMLElement>(raiz, "[data-legenda]");
  const tabela = buscarElemento<HTMLTableElement>(raiz, "[data-tabela]");
  const campoDeBusca = buscarElemento<HTMLInputElement>(raiz, "[data-campo-de-busca]");
  const rotuloDaBusca = buscarElemento<HTMLElement>(raiz, "[data-rotulo-da-busca]");
  const sugestoesDaBusca = buscarElemento<HTMLDataListElement>(raiz, "[data-sugestoes]");
  const avisoDaBusca = buscarElemento<HTMLElement>(raiz, "[data-aviso-da-busca]");

  const semAnimacao = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const duracao = semAnimacao ? 0 : DURACAO_DAS_TRANSICOES_EM_MILISSEGUNDOS;
  const itemPorChaveDeCadaCamada: Record<ChaveDaCamada, Map<string, ItemDoMapa>> = {
    municipios: indexarPorChave(dados.camadas.municipios.itens),
    conjuntos: indexarPorChave(dados.camadas.conjuntos.itens),
  };

  let estado: Estado = {
    camada: "municipios",
    posicaoDoIndicador: 0,
    posicaoDoAno: dados.posicaoDoAnoInicial,
    chaveSelecionada: null,
  };
  let formasDosConjuntosForamDesenhadas = false;
  // Para devolver o foco do teclado à forma quando o painel fecha.
  let formaQueAbriuOPainel: SVGElement | null = null;

  const camera = criarCamera(svg, grupoDaCamera, duracao, (ampliado) => {
    svg.classList.toggle("ampliado", ampliado);
    botaoDeVoltar.hidden = !ampliado && estado.chaveSelecionada === null;
  });
  const dica = criarDica(buscarElemento<HTMLElement>(raiz, "[data-dica]"), palco);
  const painel = criarPainel(buscarElemento<HTMLElement>(raiz, "[data-painel]"), duracao, voltarAoEstadoInteiro);
  const linhaDoTempo = criarLinhaDoTempo(
    buscarElemento<HTMLElement>(raiz, "[data-linha-do-tempo]"),
    dados.anos.length,
    (posicaoDoAno) => mudarEstado({ posicaoDoAno }),
  );

  function montarRecorte(): Recorte {
    return {
      camada: dados.camadas[estado.camada],
      itemPorChave: itemPorChaveDeCadaCamada[estado.camada],
      posicaoDoIndicador: estado.posicaoDoIndicador,
      posicaoDoAno: estado.posicaoDoAno,
      rotuloDoAno: montarRotuloDoAno(dados, estado.posicaoDoAno),
    };
  }

  function montarConteudoDoPainel(item: ItemDoMapa, recorte: Recorte) {
    const notaDaSerie = dados.anosIncompletos
      .map((ano) => ` (${ano}: ${dados.avisoDeAnoIncompleto})`)
      .join("");
    return { ...recorte, item, anos: dados.anos, notaDaSerie };
  }

  function buscarForma(chave: string): SVGElement | null {
    return grupoDeCadaCamada[estado.camada].querySelector<SVGElement>(`[data-chave="${CSS.escape(chave)}"]`);
  }

  /** Repinta tudo o que depende do estado. */
  function atualizar(): void {
    const recorte = montarRecorte();
    const indicador = recorte.camada.indicadores[recorte.posicaoDoIndicador];
    pintarFormas(grupoDeCadaCamada[estado.camada], recorte);
    atualizarBotoesDosIndicadores(grupoDosIndicadores, recorte.camada.indicadores, recorte.posicaoDoIndicador);
    atualizarLegenda(legenda, indicador, recorte.rotuloDoAno);
    preencherTabela(tabela, recorte, NOME_DA_COLUNA_DE_CADA_CAMADA[estado.camada]);
    linhaDoTempo.mostrar(estado.posicaoDoAno, recorte.rotuloDoAno);
    for (const botao of raiz.querySelectorAll<HTMLButtonElement>("[data-camada]")) {
      botao.setAttribute("aria-pressed", String(botao.dataset.camada === estado.camada));
    }
    const itemSelecionado = recorte.itemPorChave.get(estado.chaveSelecionada ?? "");
    if (itemSelecionado) painel.atualizar(montarConteudoDoPainel(itemSelecionado, recorte));
  }

  function mudarEstado(mudanca: Partial<Estado>): void {
    estado = { ...estado, ...mudanca };
    atualizar();
  }

  function calcularAreaLivre(): AreaLivre {
    if (window.matchMedia(TELA_COM_PAINEL_LATERAL).matches) {
      return { largura: 1 - painel.elemento.offsetWidth / svg.clientWidth, altura: 1 };
    }
    const topoDoMapa = svg.getBoundingClientRect().top;
    const topoDaGaveta = window.innerHeight - painel.elemento.offsetHeight;
    const alturaLivre = (topoDaGaveta - topoDoMapa) / svg.clientHeight;
    return { largura: 1, altura: alturaLivre >= MENOR_AREA_LIVRE_ACEITA ? Math.min(1, alturaLivre) : 1 };
  }

  function selecionar(chave: string): void {
    const recorte = montarRecorte();
    const item = recorte.itemPorChave.get(chave);
    const forma = buscarForma(chave);
    const contorno = forma?.querySelector<SVGPathElement>("path");
    if (!item || !forma || !contorno) return;
    estado = { ...estado, chaveSelecionada: chave };
    formaQueAbriuOPainel = forma;
    contornoSelecionado.setAttribute("d", contorno.getAttribute("d") ?? "");
    botaoDeVoltar.hidden = false;
    dica.esconder();
    painel.abrir(montarConteudoDoPainel(item, recorte));
    camera.enquadrar(contorno.getBBox(), calcularAreaLivre());
    buscarElemento<HTMLElement>(painel.elemento, "[data-nome]").focus({ preventScroll: true });
  }

  function voltarAoEstadoInteiro(): void {
    const haviaSelecao = estado.chaveSelecionada !== null;
    estado = { ...estado, chaveSelecionada: null };
    contornoSelecionado.setAttribute("d", "");
    painel.fechar();
    camera.mostrarTudo();
    botaoDeVoltar.hidden = true;
    if (haviaSelecao) formaQueAbriuOPainel?.focus({ preventScroll: true });
  }

  function destacar(forma: SVGElement | null, posicaoNaTela?: { x: number; y: number }): void {
    const contorno = forma?.querySelector<SVGPathElement>("path");
    const item = itemPorChaveDeCadaCamada[estado.camada].get(forma?.dataset.chave ?? "");
    contornoEmDestaque.setAttribute("d", contorno?.getAttribute("d") ?? "");
    // A cópia em destaque leva a mesma classe de cor da forma, para "subir" pintada igual.
    const classesDeCor = [...(forma?.classList ?? [])].filter((classe) => classe !== "forma");
    contornoEmDestaque.setAttribute(
      "class",
      ["contorno-em-destaque", ...(contorno ? ["visivel", ...classesDeCor] : [])].join(" "),
    );
    if (!forma || !item) {
      dica.esconder();
      return;
    }
    const recorte = montarRecorte();
    const indicador = recorte.camada.indicadores[recorte.posicaoDoIndicador];
    const caixa = forma.getBoundingClientRect();
    const valor = formatarValorDoItem(item, indicador, recorte.posicaoDoIndicador, recorte.posicaoDoAno);
    dica.mostrar(
      item.nome,
      `${indicador.titulo}: ${valor}`,
      posicaoNaTela ?? { x: caixa.left + caixa.width / 2, y: caixa.top + caixa.height / 2 },
    );
  }

  async function trocarCamada(camada: ChaveDaCamada): Promise<void> {
    if (camada === estado.camada) return;
    if (camada === "conjuntos" && !formasDosConjuntosForamDesenhadas) {
      const formas = await baixarJson<FormaDoConjunto[]>(raiz.dataset.enderecoDosConjuntos ?? "");
      desenharFormasDosConjuntos(grupoDeCadaCamada.conjuntos, formas, itemPorChaveDeCadaCamada.conjuntos);
      formasDosConjuntosForamDesenhadas = true;
    }
    voltarAoEstadoInteiro();
    grupoDeCadaCamada.municipios.classList.toggle("oculta", camada !== "municipios");
    grupoDeCadaCamada.conjuntos.classList.toggle("oculta", camada !== "conjuntos");
    mudarEstado({ camada, posicaoDoIndicador: 0 });
    prepararBusca();
  }

  /** As sugestões da busca trazem só o que está desenhado na camada em uso. */
  function prepararBusca(): void {
    rotuloDaBusca.textContent = TEXTO_DA_BUSCA_DE_CADA_CAMADA[estado.camada];
    campoDeBusca.placeholder = TEXTO_DA_BUSCA_DE_CADA_CAMADA[estado.camada];
    campoDeBusca.value = "";
    avisoDaBusca.textContent = "";
    sugestoesDaBusca.replaceChildren(
      ...listarItensDesenhados().map((item) => new Option(item.nome, item.nome)),
    );
  }

  function listarItensDesenhados(): ItemDoMapa[] {
    return dados.camadas[estado.camada].itens.filter((item) => buscarForma(item.chave) !== null);
  }

  function buscar(): void {
    if (campoDeBusca.value.trim() === "") return;
    const encontrado = encontrarPorNome(campoDeBusca.value, listarItensDesenhados());
    avisoDaBusca.textContent = encontrado ? "" : "Nenhum nome encontrado.";
    // Apertar Enter dispara "change" e "submit": a segunda chamada não repete a seleção.
    if (encontrado && encontrado.chave !== estado.chaveSelecionada) selecionar(encontrado.chave);
  }

  svg.addEventListener("click", (evento) => {
    const forma = (evento.target as Element).closest<SVGElement>("[data-chave]");
    if (!forma) {
      voltarAoEstadoInteiro();
      return;
    }
    // Com Ctrl, Shift ou Command a pessoa quer abrir a página em outra aba: o link segue normal.
    if (evento.ctrlKey || evento.metaKey || evento.shiftKey) return;
    evento.preventDefault();
    selecionar(forma.dataset.chave ?? "");
  });
  svg.addEventListener("keydown", (evento) => {
    const forma = (evento.target as Element).closest<SVGElement>("[data-chave]");
    // As formas sem link não disparam clique com Enter por conta própria.
    if (forma && evento.key === "Enter" && !forma.hasAttribute("href")) selecionar(forma.dataset.chave ?? "");
  });
  svg.addEventListener("pointermove", (evento) => {
    if (evento.pointerType !== "mouse") return;
    const forma = (evento.target as Element).closest<SVGElement>("[data-chave]");
    destacar(forma, { x: evento.clientX, y: evento.clientY });
  });
  svg.addEventListener("pointerleave", () => destacar(null));
  svg.addEventListener("focusin", (evento) => {
    destacar((evento.target as Element).closest<SVGElement>("[data-chave]"));
  });
  svg.addEventListener("focusout", () => destacar(null));

  raiz.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape" && estado.chaveSelecionada !== null) voltarAoEstadoInteiro();
  });
  botaoDeVoltar.addEventListener("click", voltarAoEstadoInteiro);
  grupoDosIndicadores.addEventListener("click", (evento) => {
    const botao = (evento.target as Element).closest<HTMLButtonElement>("[data-indicador]");
    if (botao) mudarEstado({ posicaoDoIndicador: Number(botao.dataset.indicador) });
  });
  for (const botao of raiz.querySelectorAll<HTMLButtonElement>("[data-camada]")) {
    botao.addEventListener("click", () => void trocarCamada(botao.dataset.camada as ChaveDaCamada));
  }
  buscarElemento<HTMLFormElement>(raiz, "[data-busca]").addEventListener("submit", (evento) => {
    evento.preventDefault();
    buscar();
  });
  // Escolher uma sugestão da lista já leva ao lugar, sem precisar apertar o botão.
  campoDeBusca.addEventListener("change", buscar);

  prepararBusca();
  atualizar();
  raiz.dataset.pronto = "";
}

const raizDoMapa = document.querySelector<HTMLElement>("[data-mapa]");
if (raizDoMapa) {
  baixarJson<DadosDoMapa>(raizDoMapa.dataset.enderecoDosDados ?? "")
    .then((dados) => ligarMapa(raizDoMapa, dados))
    .catch((erro: unknown) => {
      // O mapa continua utilizável como veio no HTML; o erro fica registrado para diagnóstico.
      console.error("Não foi possível ligar a interação do mapa.", erro);
      raizDoMapa.dataset.semInteracao = "";
    });
}
