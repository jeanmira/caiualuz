/**
 * Coreografia do mapa preso na tela. Cada passo do texto chama uma função que
 * leva o mapa a um estado completo: entrar num passo, rolando para baixo ou
 * para cima, sempre dá o mesmo resultado. O D3 desenhou o mapa na construção;
 * aqui só se decide o que aparece, quando e com que transição.
 */
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import { type Caixa, calcularEnquadramento, type Enquadramento } from "../geometria";
import { escolherPosicaoDoAno, lerFaixasDeCadaAno } from "../linha_do_tempo";
import { DURACAO_DE_TRANSICAO, type Ritmo } from "../../movimento/ritmo";

type NomeDoPasso = "estado" | "acima-do-limite" | "municipio" | "linha-do-tempo";

// Enquadramentos do zoom: perto do município, e um pouco mais aberto na linha
// do tempo, para os vizinhos aparecerem pintados.
const ZOOM_NO_MUNICIPIO = { margem: 0.32, escalaMaxima: 7 };
const ZOOM_NA_LINHA_DO_TEMPO = { margem: 0.1, escalaMaxima: 2.6 };
const SEM_ZOOM: Enquadramento = { escala: 1, deslocamentoHorizontal: 0, deslocamentoVertical: 0 };
// A onda de entrada dos municípios leva até este tempo para cruzar o estado.
const DURACAO_DA_ONDA = 1.1;
const OPACIDADE_DOS_MUNICIPIOS_AO_FUNDO = 0.45;

interface ElementosDoMapa {
  desenho: SVGSVGElement;
  camera: SVGGElement;
  grupoDosMunicipios: SVGGElement;
  municipios: SVGPathElement[];
  conjuntosAcimaDoLimite: SVGGElement;
  contornoDoMunicipio: SVGPathElement;
  anoEmDestaque: HTMLElement;
  valoresDeCadaAno: HTMLElement[];
}

export function ligarMapaDaHistoria(raiz: HTMLElement, ritmo: Ritmo): void {
  const elementos = buscarElementos(raiz);
  if (!elementos) return;
  const anos = elementos.valoresDeCadaAno.map((item) => item.dataset.anoDaLista ?? "");
  const faixasDeCadaMunicipio = new Map(
    elementos.municipios.map((forma) => [forma, lerFaixasDeCadaAno(forma.dataset.faixas ?? "")]),
  );
  const caixaDoMunicipio = JSON.parse(elementos.desenho.dataset.caixaDoMunicipio ?? "null") as Caixa | null;
  const tela = {
    largura: Number(elementos.desenho.dataset.largura),
    altura: Number(elementos.desenho.dataset.altura),
  };
  // A onda de entrada só faz sentido se a pessoa ainda não passou pelo mapa.
  let ondaPendente = raiz.getBoundingClientRect().top > 0 && ritmo.movimentoPermitido;
  let posicaoDoAnoMostrado = -1;

  function mudarEstado(nome: NomeDoPasso): void {
    elementos.desenho.dataset.estado = nome;
  }

  function moverCamera(enquadramento: Enquadramento): void {
    gsap.to(elementos.camera, {
      x: enquadramento.deslocamentoHorizontal,
      y: enquadramento.deslocamentoVertical,
      scale: enquadramento.escala,
      svgOrigin: "0 0",
      duration: ritmo.duracao(0.9),
      ease: "power2.inOut",
      overwrite: "auto",
    });
  }

  function mostrarCamada(alvo: Element, opacidade: number): void {
    gsap.to(alvo, { opacity: opacidade, duration: ritmo.duracao(DURACAO_DE_TRANSICAO), overwrite: "auto" });
  }

  function enquadrarMunicipio(opcoes: { margem: number; escalaMaxima: number }): Enquadramento {
    return caixaDoMunicipio ? calcularEnquadramento(caixaDoMunicipio, tela, opcoes) : SEM_ZOOM;
  }

  /** Passo 1: o estado inteiro, com os municípios acendendo em onda a partir do município da história. */
  function mostrarEstado(): void {
    mudarEstado("estado");
    moverCamera(SEM_ZOOM);
    mostrarCamada(elementos.grupoDosMunicipios, 1);
    mostrarCamada(elementos.conjuntosAcimaDoLimite, 0);
    mostrarCamada(elementos.contornoDoMunicipio, 0);
    if (!ondaPendente) return;
    ondaPendente = false;
    gsap.fromTo(
      elementos.municipios,
      { opacity: 0 },
      {
        opacity: 1,
        duration: 0.35,
        ease: "power1.out",
        delay: (_posicao, forma: SVGPathElement) => Number(forma.dataset.atraso) * DURACAO_DA_ONDA,
      },
    );
  }

  /** Passo 2: os conjuntos com DEC acima do limite acendem, com hachura e contorno. */
  function destacarConjuntosAcimaDoLimite(): void {
    mudarEstado("acima-do-limite");
    moverCamera(SEM_ZOOM);
    mostrarCamada(elementos.grupoDosMunicipios, OPACIDADE_DOS_MUNICIPIOS_AO_FUNDO);
    mostrarCamada(elementos.conjuntosAcimaDoLimite, 1);
    mostrarCamada(elementos.contornoDoMunicipio, 0);
  }

  /** Passo 3: o mapa aproxima até o município da história e destaca o contorno dele. */
  function aproximarMunicipio(): void {
    mudarEstado("municipio");
    moverCamera(enquadrarMunicipio(ZOOM_NO_MUNICIPIO));
    mostrarCamada(elementos.grupoDosMunicipios, 1);
    mostrarCamada(elementos.conjuntosAcimaDoLimite, 0.2);
    mostrarCamada(elementos.contornoDoMunicipio, 1);
  }

  /** Passo 4: a rolagem passa pelos anos; o mapa pinta cada ano e o ano aparece grande. */
  function animarLinhaDoTempo(progresso: number): void {
    const posicaoDoAno = escolherPosicaoDoAno(progresso, anos.length);
    if (elementos.desenho.dataset.estado !== "linha-do-tempo") {
      mudarEstado("linha-do-tempo");
      moverCamera(enquadrarMunicipio(ZOOM_NA_LINHA_DO_TEMPO));
      mostrarCamada(elementos.grupoDosMunicipios, 1);
      mostrarCamada(elementos.conjuntosAcimaDoLimite, 0);
      mostrarCamada(elementos.contornoDoMunicipio, 1);
      posicaoDoAnoMostrado = -1;
    }
    if (posicaoDoAno === posicaoDoAnoMostrado) return;
    posicaoDoAnoMostrado = posicaoDoAno;
    pintarAno(posicaoDoAno);
  }

  function pintarAno(posicaoDoAno: number): void {
    for (const [forma, faixas] of faixasDeCadaMunicipio) {
      const faixa = faixas[posicaoDoAno];
      forma.setAttribute("class", `municipio-da-historia ${faixa === null ? "sem-dado" : `faixa-${faixa}`}`);
    }
    elementos.anoEmDestaque.textContent = anos[posicaoDoAno];
    gsap.fromTo(
      elementos.anoEmDestaque,
      { opacity: 0.4, y: 8 },
      { opacity: 1, y: 0, duration: ritmo.duracao(0.25), overwrite: "auto", clearProps: "opacity" },
    );
    elementos.valoresDeCadaAno.forEach((item, posicao) =>
      item.classList.toggle("ano-atual", posicao === posicaoDoAno),
    );
  }

  const acaoDeCadaPasso: Record<NomeDoPasso, () => void> = {
    estado: mostrarEstado,
    "acima-do-limite": destacarConjuntosAcimaDoLimite,
    municipio: aproximarMunicipio,
    "linha-do-tempo": () => animarLinhaDoTempo(1),
  };

  for (const passo of raiz.querySelectorAll<HTMLElement>("[data-passo]")) {
    const nome = passo.dataset.passo as NomeDoPasso;
    const entrarNoPasso = acaoDeCadaPasso[nome];
    if (!entrarNoPasso) continue;
    if (nome === "linha-do-tempo") {
      // A rolagem escolhe o ano. Ao sair por baixo fica o último ano, mesmo que
      // a rolagem tenha sido rápida demais para passar por todos.
      ScrollTrigger.create({
        trigger: passo,
        start: "top 55%",
        end: "bottom 55%",
        onEnter: (gatilho) => animarLinhaDoTempo(gatilho.progress),
        onEnterBack: (gatilho) => animarLinhaDoTempo(gatilho.progress),
        onUpdate: (gatilho) => gatilho.isActive && animarLinhaDoTempo(gatilho.progress),
        onLeave: () => animarLinhaDoTempo(1),
      });
      continue;
    }
    ScrollTrigger.create({
      trigger: passo,
      start: "top 55%",
      end: "bottom 55%",
      onEnter: entrarNoPasso,
      onEnterBack: entrarNoPasso,
    });
  }
}

function buscarElementos(raiz: HTMLElement): ElementosDoMapa | null {
  const desenho = raiz.querySelector<SVGSVGElement>("[data-desenho-da-historia]");
  const camera = raiz.querySelector<SVGGElement>("[data-camera-da-historia]");
  const grupoDosMunicipios = raiz.querySelector<SVGGElement>("[data-municipios-da-historia]");
  const conjuntosAcimaDoLimite = raiz.querySelector<SVGGElement>("[data-conjuntos-acima-do-limite]");
  const contornoDoMunicipio = raiz.querySelector<SVGPathElement>("[data-contorno-do-municipio]");
  const anoEmDestaque = raiz.querySelector<HTMLElement>("[data-ano-em-destaque]");
  if (!desenho || !camera || !grupoDosMunicipios || !conjuntosAcimaDoLimite || !contornoDoMunicipio || !anoEmDestaque) {
    return null;
  }
  return {
    desenho,
    camera,
    grupoDosMunicipios,
    municipios: [...grupoDosMunicipios.querySelectorAll<SVGPathElement>("path")],
    conjuntosAcimaDoLimite,
    contornoDoMunicipio,
    anoEmDestaque,
    valoresDeCadaAno: [...raiz.querySelectorAll<HTMLElement>("[data-valores-de-cada-ano] li")],
  };
}
