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

const NOMES_DOS_PASSOS = ["estado", "acima-do-limite", "municipio", "linha-do-tempo"] as const;
type NomeDoPasso = (typeof NOMES_DOS_PASSOS)[number];
const ESTADO_SEM_SCRIPT = "resumo";
// Classes que o script troca nos municípios; as demais ficam intactas.
const CLASSE_DE_COR = /^(faixa-\d+|sem-dado)$/;

function ehNomeDoPasso(nome: string | undefined): nome is NomeDoPasso {
  return NOMES_DOS_PASSOS.includes(nome as NomeDoPasso);
}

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

/**
 * Liga a coreografia e devolve a função que desfaz tudo o que não é tween:
 * o estado do mapa, as cores dos municípios e o ano mostrado. Ela roda quando
 * a preferência de movimento muda com a página aberta, antes de ligar de novo.
 */
export function ligarMapaDaHistoria(raiz: HTMLElement, ritmo: Ritmo): () => void {
  const elementos = buscarElementos(raiz);
  if (!elementos) return () => {};
  const anos = elementos.valoresDeCadaAno.map((item) => item.dataset.anoDaLista ?? "");
  const faixasDeCadaMunicipio = new Map(
    elementos.municipios.map((forma) => [forma, lerFaixasDeCadaAno(forma.dataset.faixas ?? "")]),
  );
  const caixaDoMunicipio = lerCaixaDoMunicipio(elementos.desenho.dataset.caixaDoMunicipio);
  const tela = {
    largura: Number(elementos.desenho.dataset.largura),
    altura: Number(elementos.desenho.dataset.altura),
  };
  const enquadramentoPossivel = caixaDoMunicipio !== null && tela.largura > 0 && tela.altura > 0;
  const classesOriginais = new Map(elementos.municipios.map((forma) => [forma, forma.getAttribute("class")]));
  const anoOriginal = elementos.anoEmDestaque.textContent;
  // A onda de entrada só faz sentido se a pessoa ainda não passou pelo mapa.
  // Os municípios começam apagados e acendem no primeiro passo; se a pessoa
  // pular direto para outro passo, eles aparecem de uma vez.
  let ondaPendente = raiz.getBoundingClientRect().top > 0 && ritmo.movimentoPermitido;
  if (ondaPendente) gsap.set(elementos.municipios, { opacity: 0 });
  let posicaoDoAnoMostrado = -1;

  function acenderMunicipiosSemOnda(): void {
    if (!ondaPendente) return;
    ondaPendente = false;
    gsap.set(elementos.municipios, { opacity: 1 });
  }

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
    return enquadramentoPossivel && caixaDoMunicipio
      ? calcularEnquadramento(caixaDoMunicipio, tela, opcoes)
      : SEM_ZOOM;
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
    acenderMunicipiosSemOnda();
    mudarEstado("acima-do-limite");
    moverCamera(SEM_ZOOM);
    mostrarCamada(elementos.grupoDosMunicipios, OPACIDADE_DOS_MUNICIPIOS_AO_FUNDO);
    mostrarCamada(elementos.conjuntosAcimaDoLimite, 1);
    mostrarCamada(elementos.contornoDoMunicipio, 0);
  }

  /** Passo 3: o mapa aproxima até o município da história e destaca o contorno dele. */
  function aproximarMunicipio(): void {
    acenderMunicipiosSemOnda();
    mudarEstado("municipio");
    moverCamera(enquadrarMunicipio(ZOOM_NO_MUNICIPIO));
    mostrarCamada(elementos.grupoDosMunicipios, 1);
    mostrarCamada(elementos.conjuntosAcimaDoLimite, 0.2);
    mostrarCamada(elementos.contornoDoMunicipio, 1);
  }

  /** Passo 4: a rolagem passa pelos anos; o mapa pinta cada ano e o ano aparece grande. */
  function animarLinhaDoTempo(progresso: number): void {
    if (anos.length === 0) return;
    acenderMunicipiosSemOnda();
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
      trocarClasseDeCor(forma, faixa === null || faixa === undefined ? "sem-dado" : `faixa-${faixa}`);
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
    const nome = passo.dataset.passo;
    if (!ehNomeDoPasso(nome)) continue;
    const entrarNoPasso = acaoDeCadaPasso[nome];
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

  return () => {
    elementos.desenho.dataset.estado = ESTADO_SEM_SCRIPT;
    for (const [forma, classe] of classesOriginais) {
      if (classe !== null) forma.setAttribute("class", classe);
    }
    elementos.anoEmDestaque.textContent = anoOriginal;
    for (const item of elementos.valoresDeCadaAno) item.classList.remove("ano-atual");
  };
}

function trocarClasseDeCor(forma: SVGPathElement, novaClasse: string): void {
  for (const classe of [...forma.classList]) {
    if (CLASSE_DE_COR.test(classe)) forma.classList.remove(classe);
  }
  forma.classList.add(novaClasse);
}

/** Lê a caixa gravada no HTML; se ela vier quebrada, o mapa segue sem o zoom. */
function lerCaixaDoMunicipio(texto: string | undefined): Caixa | null {
  try {
    const caixa: unknown = JSON.parse(texto ?? "null");
    const campos = ["x", "y", "largura", "altura"] as const;
    const valida =
      typeof caixa === "object" &&
      caixa !== null &&
      campos.every((campo) => Number.isFinite((caixa as Record<string, unknown>)[campo]));
    return valida ? (caixa as Caixa) : null;
  } catch {
    return null;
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
