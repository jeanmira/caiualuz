/** Zoom e arraste do mapa, com o d3-zoom. */
import { select } from "d3-selection";
import "d3-transition";
import { zoom, zoomIdentity, type ZoomTransform, zoomTransform } from "d3-zoom";

const AMPLIACAO_MAXIMA = 8;
// Ao enquadrar um município pequeno, o mapa não chega tão perto: os vizinhos continuam à vista.
const AMPLIACAO_MAXIMA_AO_ENQUADRAR = 5;
// Parte da área livre que a forma enquadrada ocupa; o resto é respiro.
const OCUPACAO_AO_ENQUADRAR = 0.7;
// Abaixo disto o mapa é considerado "inteiro" (a roda do mouse deixa resíduos como 1,0003).
const AMPLIACAO_MINIMA_PARA_CONSIDERAR_AMPLIADO = 1.02;

export interface Retangulo {
  x: number;
  y: number;
  width: number;
  height: number;
}

/** Fração da largura e da altura do mapa que não está coberta pelo painel. */
export interface AreaLivre {
  largura: number;
  altura: number;
}

export interface Camera {
  enquadrar(caixa: Retangulo, areaLivre: AreaLivre): void;
  /** Leva a forma para o centro sem mudar a ampliação (usado quando o foco do teclado sai da vista). */
  centralizar(caixa: Retangulo): void;
  mostrarTudo(): void;
}

/**
 * Liga o zoom ao SVG e aplica a transformação ao grupo que contém as formas.
 *
 * Com o mapa inteiro na tela, um dedo só continua rolando a página; o arraste
 * com um dedo passa a mover o mapa depois de ampliado. Dois dedos sempre
 * ampliam. No computador, a roda do mouse rola a página: o zoom só acontece
 * com Ctrl ou ⌘ pressionado (a pinça do touchpad chega assim também), para o
 * mapa não prender quem só quer descer a página.
 */
export function criarCamera(
  svg: SVGSVGElement,
  grupoDasFormas: SVGGElement,
  duracaoEmMilissegundos: number,
  aoMudarAmpliacao: (ampliado: boolean) => void,
  aoRolarSemTecla: () => void,
): Camera {
  const { width: largura, height: altura } = svg.viewBox.baseVal;
  const estaAmpliado = () => zoomTransform(svg).k >= AMPLIACAO_MINIMA_PARA_CONSIDERAR_AMPLIADO;

  const comportamento = zoom<SVGSVGElement, unknown>()
    .scaleExtent([1, AMPLIACAO_MAXIMA])
    .translateExtent([
      [0, 0],
      [largura, altura],
    ])
    .filter(criarFiltroDosGestos(estaAmpliado, aoRolarSemTecla))
    .on("zoom", (evento) => {
      grupoDasFormas.setAttribute("transform", evento.transform.toString());
      aoMudarAmpliacao(estaAmpliado());
    });

  const selecao = select(svg);
  // O duplo clique fica livre: ele já seleciona o município.
  selecao.call(comportamento).on("dblclick.zoom", null);
  const levarPara = (transformacao: ZoomTransform) =>
    selecao.transition().duration(duracaoEmMilissegundos).call(comportamento.transform, transformacao);

  return {
    enquadrar(caixa, areaLivre) {
      const area = { largura: largura * areaLivre.largura, altura: altura * areaLivre.altura };
      levarPara(centralizarCaixa(caixa, area, calcularAmpliacaoParaEnquadrar(caixa, area)));
    },
    centralizar(caixa) {
      levarPara(centralizarCaixa(caixa, { largura, altura }, zoomTransform(svg).k));
    },
    mostrarTudo() {
      levarPara(zoomIdentity);
    },
  };
}

/** A forma ocupa a parte OCUPACAO_AO_ENQUADRAR da área livre, sem passar da ampliação máxima ao enquadrar. */
function calcularAmpliacaoParaEnquadrar(caixa: Retangulo, area: { largura: number; altura: number }): number {
  return Math.min(AMPLIACAO_MAXIMA_AO_ENQUADRAR, OCUPACAO_AO_ENQUADRAR / Math.max(caixa.width / area.largura, caixa.height / area.altura));
}

/** Transformação que põe o centro da caixa no centro da área, com a ampliação pedida. */
function centralizarCaixa(caixa: Retangulo, area: { largura: number; altura: number }, ampliacao: number): ZoomTransform {
  return zoomIdentity
    .translate(area.largura / 2 - ampliacao * (caixa.x + caixa.width / 2), area.altura / 2 - ampliacao * (caixa.y + caixa.height / 2))
    .scale(ampliacao);
}

/**
 * Decide quais gestos movem o mapa: com o mapa inteiro, um dedo rola a
 * página (só dois dedos ampliam); a roda do mouse só amplia com Ctrl ou ⌘,
 * para não prender quem só quer descer a página; o arraste com o mouse usa o
 * botão principal sem Ctrl. Os testes usam o tipo do evento, e não "instanceof TouchEvent": essa
 * classe não existe em navegadores de computador sem tela de toque.
 */
function criarFiltroDosGestos(estaAmpliado: () => boolean, aoRolarSemTecla: () => void): (evento: Event) => boolean {
  return (evento) => {
    if (evento.type === "touchstart") {
      return (evento as TouchEvent).touches.length > 1 || estaAmpliado();
    }
    if (evento.type === "wheel") {
      const rolagem = evento as WheelEvent;
      const pediuZoom = rolagem.ctrlKey || rolagem.metaKey;
      if (!pediuZoom) aoRolarSemTecla();
      return pediuZoom;
    }
    if (evento.type === "mousedown") {
      const eventoDoMouse = evento as MouseEvent;
      return !eventoDoMouse.ctrlKey && eventoDoMouse.button === 0;
    }
    return true;
  };
}
