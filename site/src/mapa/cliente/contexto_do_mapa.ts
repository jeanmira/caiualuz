/**
 * Contexto do mapa interativo: os elementos da página, os dados, o estado da
 * tela e as peças (câmera, painel, dica e linha do tempo). As ações e os
 * eventos recebem este contexto em vez de depender de variáveis soltas.
 */
import type { ChaveDaCamada } from "../indicadores.ts";
import type { DadosDoMapa, ItemDoMapa } from "../tipos.ts";
import type { Camera } from "./camera.ts";
import type { Dica } from "./dica.ts";
import type { LinhaDoTempo } from "./linha_do_tempo.ts";
import type { Painel } from "./painel.ts";

export interface EstadoDoMapa {
  camada: ChaveDaCamada;
  posicaoDoIndicador: number;
  posicaoDoAno: number;
  chaveSelecionada: string | null;
}

export interface ElementosDoMapa {
  raiz: HTMLElement;
  svg: SVGSVGElement;
  palco: HTMLElement;
  grupoDaCamera: SVGGElement;
  grupoDeCadaCamada: Record<ChaveDaCamada, SVGGElement>;
  contornoEmDestaque: SVGPathElement;
  contornoSelecionado: SVGPathElement;
  botaoDeVoltar: HTMLButtonElement;
  grupoDosIndicadores: HTMLElement;
  legenda: HTMLElement;
  tabela: HTMLTableElement;
  formularioDeBusca: HTMLFormElement;
  campoDeBusca: HTMLInputElement;
  rotuloDaBusca: HTMLElement;
  sugestoesDaBusca: HTMLDataListElement;
  avisoDaBusca: HTMLElement;
  avisoDeZoom: HTMLElement;
  dica: HTMLElement;
  painel: HTMLElement;
  linhaDoTempo: HTMLElement;
}

export interface PecasDoMapa {
  camera: Camera;
  dica: Dica;
  painel: Painel;
  linhaDoTempo: LinhaDoTempo;
}

export interface ContextoDoMapa {
  elementos: ElementosDoMapa;
  dados: DadosDoMapa;
  itemPorChaveDeCadaCamada: Record<ChaveDaCamada, Map<string, ItemDoMapa>>;
  duracao: number;
  estado: EstadoDoMapa;
  pecas: PecasDoMapa;
  /** Guardar a promessa evita baixar e desenhar os conjuntos duas vezes em cliques seguidos. */
  carregamentoDosConjuntos?: Promise<void>;
  /** Último pedido de troca de camada: uma resposta atrasada não desfaz um clique mais novo. */
  camadaPedida: ChaveDaCamada;
  formaEmDestaque: SVGElement | null;
  /** Para devolver o foco do teclado à forma quando o painel fecha. */
  formaQueAbriuOPainel: SVGElement | null;
}

export function buscarElemento<Tipo extends Element>(raiz: ParentNode, seletor: string): Tipo {
  const elemento = raiz.querySelector<Tipo>(seletor);
  if (!elemento) throw new Error(`O mapa não tem o elemento ${seletor}.`);
  return elemento;
}

export function buscarElementosDoMapa(raiz: HTMLElement): ElementosDoMapa {
  const buscar = <Tipo extends Element>(seletor: string) => buscarElemento<Tipo>(raiz, seletor);
  return {
    raiz,
    svg: buscar<SVGSVGElement>("[data-desenho]"),
    palco: buscar<HTMLElement>("[data-palco]"),
    grupoDaCamera: buscar<SVGGElement>("[data-camera]"),
    grupoDeCadaCamada: {
      municipios: buscar<SVGGElement>("[data-formas='municipios']"),
      conjuntos: buscar<SVGGElement>("[data-formas='conjuntos']"),
    },
    contornoEmDestaque: buscar<SVGPathElement>("[data-destaque]"),
    contornoSelecionado: buscar<SVGPathElement>("[data-selecionado]"),
    botaoDeVoltar: buscar<HTMLButtonElement>("[data-voltar]"),
    grupoDosIndicadores: buscar<HTMLElement>("[data-indicadores]"),
    legenda: buscar<HTMLElement>("[data-legenda]"),
    tabela: buscar<HTMLTableElement>("[data-tabela]"),
    formularioDeBusca: buscar<HTMLFormElement>("[data-busca]"),
    campoDeBusca: buscar<HTMLInputElement>("[data-campo-de-busca]"),
    rotuloDaBusca: buscar<HTMLElement>("[data-rotulo-da-busca]"),
    sugestoesDaBusca: buscar<HTMLDataListElement>("[data-sugestoes]"),
    avisoDaBusca: buscar<HTMLElement>("[data-aviso-da-busca]"),
    avisoDeZoom: buscar<HTMLElement>("[data-aviso-de-zoom]"),
    dica: buscar<HTMLElement>("[data-dica]"),
    painel: buscar<HTMLElement>("[data-painel]"),
    linhaDoTempo: buscar<HTMLElement>("[data-linha-do-tempo]"),
  };
}

export function indexarPorChave(itens: ItemDoMapa[]): Map<string, ItemDoMapa> {
  return new Map(itens.map((item) => [item.chave, item]));
}
