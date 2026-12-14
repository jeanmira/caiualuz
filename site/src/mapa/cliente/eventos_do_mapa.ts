/**
 * Liga os eventos da página às ações do mapa interativo: ponteiro e teclado no
 * desenho, botões de indicador e de camada, busca e tecla Esc.
 */
import type { ChaveDaCamada } from "../indicadores.ts";
import {
  buscar,
  buscarSeForUmaSugestao,
  destacar,
  mudarEstado,
  preencherSugestoes,
  selecionar,
  trazerParaAVista,
  trocarCamada,
  voltarAoEstadoInteiro,
} from "./acoes_do_mapa.ts";
import type { ContextoDoMapa } from "./contexto_do_mapa.ts";

function ehChaveDaCamada(texto: string | undefined): texto is ChaveDaCamada {
  return texto === "municipios" || texto === "conjuntos";
}

/** Forma do mapa em que o evento aconteceu, ou ``null`` se foi fora de qualquer forma. */
function buscarFormaDoEvento(evento: Event): SVGElement | null {
  return evento.target instanceof Element ? evento.target.closest<SVGElement>("[data-chave]") : null;
}

function ligarEventosDoDesenho(contexto: ContextoDoMapa): void {
  const { svg } = contexto.elementos;
  svg.addEventListener("click", (evento) => {
    const forma = buscarFormaDoEvento(evento);
    if (!forma) {
      voltarAoEstadoInteiro(contexto);
      return;
    }
    // Com Ctrl, Shift ou Command a pessoa quer abrir a página em outra aba: o link segue normal.
    if (evento.ctrlKey || evento.metaKey || evento.shiftKey) return;
    evento.preventDefault();
    selecionar(contexto, forma.dataset.chave ?? "");
  });
  svg.addEventListener("keydown", (evento) => {
    const forma = buscarFormaDoEvento(evento);
    // As formas sem link não disparam clique com Enter por conta própria.
    if (forma && evento.key === "Enter" && !forma.hasAttribute("href")) selecionar(contexto, forma.dataset.chave ?? "");
  });
  svg.addEventListener("pointermove", (evento) => {
    if (evento.pointerType !== "mouse") return;
    destacar(contexto, buscarFormaDoEvento(evento), { x: evento.clientX, y: evento.clientY });
  });
  svg.addEventListener("pointerleave", () => destacar(contexto, null));
  svg.addEventListener("focusin", (evento) => {
    const forma = buscarFormaDoEvento(evento);
    if (forma) trazerParaAVista(contexto, forma);
    destacar(contexto, forma);
  });
  svg.addEventListener("focusout", () => destacar(contexto, null));
}

function ligarTeclaEsc(contexto: ContextoDoMapa): void {
  contexto.elementos.raiz.addEventListener("keydown", (evento) => {
    // No campo de busca, Esc pertence à lista de sugestões do navegador.
    if (evento.key !== "Escape" || evento.target === contexto.elementos.campoDeBusca) return;
    destacar(contexto, null);
    if (contexto.estado.chaveSelecionada !== null) voltarAoEstadoInteiro(contexto);
  });
}

function ligarBotoes(contexto: ContextoDoMapa): void {
  const { botaoDeVoltar, grupoDosIndicadores, raiz } = contexto.elementos;
  botaoDeVoltar.addEventListener("click", () => voltarAoEstadoInteiro(contexto));
  grupoDosIndicadores.addEventListener("click", (evento) => {
    const botao = evento.target instanceof Element ? evento.target.closest<HTMLElement>("[data-indicador]") : null;
    const posicaoDoIndicador = Number(botao?.dataset.indicador);
    const existe = posicaoDoIndicador in contexto.dados.camadas[contexto.estado.camada].indicadores;
    if (botao && existe) mudarEstado(contexto, { posicaoDoIndicador });
  });
  for (const botao of raiz.querySelectorAll<HTMLButtonElement>("[data-camada]")) {
    const camada = botao.dataset.camada;
    if (ehChaveDaCamada(camada)) botao.addEventListener("click", () => void trocarCamada(contexto, camada));
  }
}

function ligarBusca(contexto: ContextoDoMapa): void {
  const { formularioDeBusca, campoDeBusca } = contexto.elementos;
  formularioDeBusca.addEventListener("submit", (evento) => {
    evento.preventDefault();
    buscar(contexto);
  });
  campoDeBusca.addEventListener("focus", () => preencherSugestoes(contexto));
  campoDeBusca.addEventListener("input", () => buscarSeForUmaSugestao(contexto));
}

export function ligarEventosDoMapa(contexto: ContextoDoMapa): void {
  ligarEventosDoDesenho(contexto);
  ligarTeclaEsc(contexto);
  ligarBotoes(contexto);
  ligarBusca(contexto);
}
