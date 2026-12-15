/**
 * Coreografia do mapa preso na tela, nos dois modos:
 *
 * - com movimento: cada cena acompanha a rolagem (ScrollTrigger com scrub).
 *   Rolou um pouco, a cena avança um pouco; rolou para cima, ela volta. Os
 *   blocos de texto entram e saem, a hachura dos conjuntos acima do limite
 *   cresce, a linha do tempo interpola a cor ano a ano, e o zoom no município
 *   escolhido aproxima conforme a rolagem. Um snap suave acomoda cada passo
 *   no centro, sem prender a rolagem.
 * - com movimento reduzido: cada passo leva o mapa direto ao estado final,
 *   sem nada se mover.
 *
 * O mapa nunca perde a cor: as cenas mudam o destaque (hachura, contorno e
 * opacidade, no mínimo 55%), o zoom e a cor de cada ano.
 */
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import { type Caixa, calcularCaixaDoDesenho, calcularEnquadramento, type Enquadramento } from "../geometria";
import { escolherPosicaoDoAno } from "../linha_do_tempo";
import { tocarNaEntrada } from "../../movimento/entrada_unica";
import { criarPintorDoMapa, type PintorDoMapa } from "./pintor_do_mapa";

const OPACIDADE_FORA_DO_DESTAQUE = 0.55;
const SUAVIZACAO_DA_ROLAGEM = 0.6;
const ZOOM_NO_MUNICIPIO = { margem: 0.3, escalaMaxima: 6 };
const SEM_ZOOM: Enquadramento = { escala: 1, deslocamentoHorizontal: 0, deslocamentoVertical: 0 };
const ESTADO_SEM_SCRIPT = "resumo";
// O snap só acomoda o passo quando a pessoa para a menos de 12% de uma tela do centro dele.
const DISTANCIA_MAXIMA_DO_SNAP_EM_TELAS = 0.12;

interface ElementosDoMapa {
  desenho: SVGSVGElement;
  camera: SVGGElement;
  grupoDosMunicipios: SVGGElement;
  municipios: SVGPathElement[];
  conjuntosAcimaDoLimite: SVGGElement;
  contornoDoEscolhido: SVGPathElement;
  anoEmDestaque: HTMLElement;
  numeroDoAno: HTMLElement;
  avisoDoAno: HTMLElement;
}

interface Cena {
  elementos: ElementosDoMapa;
  pintor: PintorDoMapa;
  anos: string[];
  zoomNoEscolhido: Enquadramento;
}

export function ligarMapaDaHistoria(raiz: HTMLElement, movimentoPermitido: boolean, chaveDoEscolhido: string | null): () => void {
  const elementos = buscarElementos(raiz);
  const anos = (elementos?.desenho.dataset.anos ?? "").split(" ").filter(Boolean);
  if (!elementos || anos.length === 0) return () => {};
  const cena = montarCena(raiz, { elementos, anos, chaveDoEscolhido, movimentoPermitido });
  // Com movimento, o estado "cena" deixa todo o destaque por conta das
  // animações; sem movimento, cada passo troca o estado (ver o CSS).
  elementos.desenho.dataset.estado = movimentoPermitido ? "cena" : "estado";
  const desligarDados = movimentoPermitido ? montarCenas(raiz, cena) : () => {};
  if (!movimentoPermitido) montarEstadosInstantaneos(raiz, cena);
  return () => {
    desligarDados();
    desfazerCena(cena);
  };
}

interface PedidoDeCena {
  elementos: ElementosDoMapa;
  anos: string[];
  chaveDoEscolhido: string | null;
  movimentoPermitido: boolean;
}

function montarCena(raiz: HTMLElement, { elementos, anos, chaveDoEscolhido, movimentoPermitido }: PedidoDeCena): Cena {
  const formaDoEscolhido = elementos.municipios.find((forma) => forma.dataset.chave === chaveDoEscolhido);
  elementos.contornoDoEscolhido.setAttribute("d", formaDoEscolhido?.getAttribute("d") ?? "");
  const itensDosAnos = [...raiz.querySelectorAll<HTMLElement>("[data-anos-do-escolhido] li")];
  return {
    elementos,
    anos,
    pintor: criarPintorDoMapa({ ...elementos, itensDosAnos }, anos, movimentoPermitido ? 0.2 : 0),
    zoomNoEscolhido: formaDoEscolhido ? enquadrar(formaDoEscolhido, elementos.desenho) : SEM_ZOOM,
  };
}

function desfazerCena({ elementos, pintor }: Cena): void {
  pintor.limpar();
  // Os estados aplicados dentro de gatilhos da rolagem ficam fora do
  // registro do gsap.context: são apagados aqui, um a um.
  gsap.set([elementos.grupoDosMunicipios, elementos.conjuntosAcimaDoLimite, elementos.contornoDoEscolhido, elementos.anoEmDestaque], {
    clearProps: "opacity",
  });
  gsap.set(elementos.camera, { clearProps: "transform" });
  elementos.desenho.dataset.estado = ESTADO_SEM_SCRIPT;
  elementos.contornoDoEscolhido.setAttribute("d", "");
}

function enquadrar(forma: SVGPathElement, desenho: SVGSVGElement): Enquadramento {
  const caixa: Caixa = calcularCaixaDoDesenho(forma.getAttribute("d") ?? "");
  const tela = { largura: Number(desenho.dataset.largura), altura: Number(desenho.dataset.altura) };
  if (!(tela.largura > 0 && tela.altura > 0 && caixa.largura > 0)) return SEM_ZOOM;
  return calcularEnquadramento(caixa, tela, ZOOM_NO_MUNICIPIO);
}

function propriedadesDoZoom(enquadramento: Enquadramento): gsap.TweenVars {
  return {
    x: enquadramento.deslocamentoHorizontal,
    y: enquadramento.deslocamentoVertical,
    scale: enquadramento.escala,
    svgOrigin: "0 0",
  };
}

function passosVisiveis(raiz: HTMLElement): HTMLElement[] {
  return [...raiz.querySelectorAll<HTMLElement>("[data-passo]")].filter((passo) => !passo.hidden);
}

function buscarPasso(raiz: HTMLElement, nome: string): HTMLElement | null {
  const passo = raiz.querySelector<HTMLElement>(`[data-passo="${nome}"]`);
  return passo && !passo.hidden ? passo : null;
}

/* ---------- Com movimento: cenas presas à rolagem ---------- */

/** Monta as cenas e devolve a função que desliga a entrada das barras e dos números. */
function montarCenas(raiz: HTMLElement, cena: Cena): () => void {
  const { elementos } = cena;
  gsap.fromTo(
    elementos.desenho,
    { opacity: 0, scale: 0.94, transformOrigin: "50% 50%" },
    {
      opacity: 1,
      scale: 1,
      ease: "none",
      scrollTrigger: { trigger: raiz, start: "top 90%", end: "top 20%", scrub: SUAVIZACAO_DA_ROLAGEM },
    },
  );
  for (const passo of passosVisiveis(raiz)) animarTextoDoPasso(passo);
  animarConjuntosAcimaDoLimite(raiz, elementos);
  animarLinhaDoTempo(buscarPasso(raiz, "linha-do-tempo"), cena);
  animarZoomNoEscolhido(raiz, cena);
  animarLinhaDoTempo(buscarPasso(raiz, "municipio-linha-do-tempo"), cena);
  ligarSnapDosPassos(raiz);
  const desligarMedidas = animarMedidasDoEscolhido(buscarPasso(raiz, "municipio-conjuntos"));
  const desligarClima = animarClimaDoEscolhido(buscarPasso(raiz, "municipio-clima"));
  return () => {
    desligarMedidas();
    desligarClima();
  };
}

/** O bloco de texto entra subindo, fica no centro e sai subindo, preso à rolagem. */
function animarTextoDoPasso(passo: HTMLElement): void {
  const conteudo = passo.querySelector(".conteudo-do-passo");
  if (!conteudo) return;
  gsap
    .timeline({ scrollTrigger: { trigger: passo, start: "top bottom", end: "bottom top", scrub: SUAVIZACAO_DA_ROLAGEM } })
    .fromTo(conteudo, { opacity: 0, y: 60 }, { opacity: 1, y: 0, ease: "power1.out", duration: 1 })
    .to(conteudo, { opacity: 1, duration: 1 })
    .to(conteudo, { opacity: 0, y: -60, ease: "power1.in", duration: 1 });
}

/** A hachura dos conjuntos acima do limite cresce conjunto a conjunto e some ao sair do passo. */
function animarConjuntosAcimaDoLimite(raiz: HTMLElement, elementos: ElementosDoMapa): void {
  const passo = buscarPasso(raiz, "acima-do-limite");
  if (!passo) return;
  const conjuntos = elementos.conjuntosAcimaDoLimite.querySelectorAll("path");
  gsap.set(elementos.conjuntosAcimaDoLimite, { opacity: 1 });
  gsap.set(conjuntos, { opacity: 0 });
  gsap
    .timeline({ scrollTrigger: { trigger: passo, start: "top 80%", end: "bottom 20%", scrub: SUAVIZACAO_DA_ROLAGEM } })
    .to(conjuntos, { opacity: 1, stagger: { amount: 0.8 }, duration: 0.2 }, 0)
    .to(elementos.grupoDosMunicipios, { opacity: OPACIDADE_FORA_DO_DESTAQUE, duration: 1 }, 0)
    .to({}, { duration: 1 })
    .to(conjuntos, { opacity: 0, duration: 1 }, ">")
    .to(elementos.grupoDosMunicipios, { opacity: 1, duration: 1 }, "<");
}

/**
 * A linha do tempo avança ano a ano com a rolagem: um objeto intermediário
 * recebe o progresso já suavizado pelo scrub, e o pintor interpola as cores.
 */
function animarLinhaDoTempo(passo: HTMLElement | null, cena: Cena): void {
  if (!passo) return;
  const progresso = { valor: 0 };
  const ultimo = cena.anos.length - 1;
  // Depois que o passo termina, a suavização do scrub ainda anda alguns
  // quadros: o pintor só obedece enquanto o passo está ativo.
  // O ScrollTrigger já chama onUpdate ao criar a animação, antes de a variável existir.
  let tween: gsap.core.Tween | undefined;
  tween = gsap.to(progresso, {
    valor: ultimo,
    ease: "none",
    scrollTrigger: {
      trigger: passo,
      start: "top 60%",
      end: "bottom 40%",
      scrub: SUAVIZACAO_DA_ROLAGEM,
      onLeaveBack: () => cena.pintor.voltarAoAnoDeReferencia(),
      onLeave: () => cena.pintor.voltarAoAnoDeReferencia(),
      // Quem já está neste passo quando a coreografia é montada não gera
      // rolagem nova: sem isto, o mapa ficaria no ano de referência.
      onRefresh: (gatilho) => {
        if (gatilho.isActive) cena.pintor.pintarProgresso(gatilho.progress * ultimo);
      },
    },
    onUpdate: () => {
      if (tween?.scrollTrigger?.isActive) cena.pintor.pintarProgresso(progresso.valor);
    },
  });
  gsap
    .timeline({ scrollTrigger: { trigger: passo, start: "top 70%", end: "bottom 30%", scrub: SUAVIZACAO_DA_ROLAGEM } })
    .fromTo(cena.elementos.anoEmDestaque, { opacity: 0 }, { opacity: 1, duration: 1 })
    .to(cena.elementos.anoEmDestaque, { opacity: 1, duration: 3 })
    .to(cena.elementos.anoEmDestaque, { opacity: 0, duration: 1 });
}

/** O mapa aproxima do município escolhido conforme a rolagem e se afasta ao voltar. */
function animarZoomNoEscolhido(raiz: HTMLElement, cena: Cena): void {
  const passo = buscarPasso(raiz, "municipio-zoom");
  if (!passo) return;
  gsap
    .timeline({ scrollTrigger: { trigger: passo, start: "top bottom", end: "center center", scrub: SUAVIZACAO_DA_ROLAGEM } })
    .fromTo(cena.elementos.camera, propriedadesDoZoom(SEM_ZOOM), { ...propriedadesDoZoom(cena.zoomNoEscolhido), ease: "power1.inOut" }, 0)
    .fromTo(cena.elementos.contornoDoEscolhido, { opacity: 0 }, { opacity: 1 }, 0.5);
}

/**
 * Barras e números são dados: entram uma vez, por tempo, e terminam sempre no
 * valor, em vez de ficarem no meio do caminho com a página parada.
 */
function animarMedidasDoEscolhido(passo: HTMLElement | null): () => void {
  const medidas = passo?.querySelector<HTMLElement>("[data-conjuntos-do-escolhido]");
  if (!medidas) return () => {};
  return tocarNaEntrada(medidas, () =>
    gsap.from(medidas.querySelectorAll(".preenchimento-da-medida"), { scaleX: 0, duration: 0.5, stagger: 0.08, ease: "power2.out" }),
  );
}

function animarClimaDoEscolhido(passo: HTMLElement | null): () => void {
  const grafico = passo?.querySelector<HTMLElement>("[data-barras-do-clima-do-escolhido]");
  if (!grafico) return () => {};
  return tocarNaEntrada(grafico, () => {
    const linhaDoTempo = gsap.timeline();
    ["severo", "tempo-bom"].forEach((nome, posicao) => {
      linhaDoTempo
        .from(grafico.querySelector(`[data-barra-do-${nome}]`), { drawSVG: "0%", duration: 0.5, ease: "power2.out" }, posicao * 0.2)
        .from(grafico.querySelector(`[data-numero-do-${nome}]`), { opacity: 0, duration: 0.25 }, posicao * 0.2 + 0.4);
    });
    return linhaDoTempo;
  });
}

/**
 * Snap suave: ao parar de rolar perto do centro de um passo, a página acomoda
 * o passo no centro. Longe dos centros não há snap, para a pessoa poder parar
 * no meio da linha do tempo, em qualquer ano.
 */
function ligarSnapDosPassos(raiz: HTMLElement): void {
  const passos = passosVisiveis(raiz);
  const container = raiz.querySelector<HTMLElement>(".passos-da-historia");
  if (!container || passos.length === 0) return;
  ScrollTrigger.create({
    trigger: container,
    start: "top top",
    end: "bottom bottom",
    snap: {
      snapTo: (valor: number) => {
        const altura = container.offsetHeight - window.innerHeight;
        const centros = passos.map((passo) => (passo.offsetTop + passo.offsetHeight / 2 - window.innerHeight / 2) / altura);
        const maisPerto = centros.reduce((escolhido, centro) =>
          Math.abs(centro - valor) < Math.abs(escolhido - valor) ? centro : escolhido,
        );
        const distanciaEmTelas = (Math.abs(maisPerto - valor) * altura) / window.innerHeight;
        return distanciaEmTelas <= DISTANCIA_MAXIMA_DO_SNAP_EM_TELAS ? maisPerto : valor;
      },
      duration: { min: 0.2, max: 0.6 },
      delay: 0.2,
      ease: "power1.inOut",
    },
  });
}

/* ---------- Com movimento reduzido: estados finais, sem transição ---------- */

/**
 * Estado final de cada passo sem movimento: se a câmera fica no Paraná inteiro
 * ou no município escolhido, e o que acontece com as cores (voltam ao ano de
 * referência ou acompanham a rolagem ano a ano).
 */
const ESTADOS_SEM_MOVIMENTO: Record<string, { zoom: "estado" | "escolhido"; cores: "referencia" | "ano-a-ano" }> = {
  estado: { zoom: "estado", cores: "referencia" },
  "acima-do-limite": { zoom: "estado", cores: "referencia" },
  "linha-do-tempo": { zoom: "estado", cores: "ano-a-ano" },
  "municipio-zoom": { zoom: "escolhido", cores: "referencia" },
  "municipio-conjuntos": { zoom: "escolhido", cores: "referencia" },
  "municipio-linha-do-tempo": { zoom: "escolhido", cores: "ano-a-ano" },
  "municipio-clima": { zoom: "escolhido", cores: "referencia" },
};

function montarEstadosInstantaneos(raiz: HTMLElement, cena: Cena): void {
  for (const passo of passosVisiveis(raiz)) {
    const nome = passo.dataset.passo ?? "";
    // hasOwn, e não "in": um data-passo como "constructor" não pode virar estado.
    if (!Object.hasOwn(ESTADOS_SEM_MOVIMENTO, nome)) continue;
    const acao = (progresso: number) => aplicarEstadoSemMovimento(cena, nome, progresso);
    ScrollTrigger.create({
      trigger: passo,
      start: "top 55%",
      end: "bottom 55%",
      onEnter: (gatilho) => acao(gatilho.progress),
      onEnterBack: (gatilho) => acao(gatilho.progress),
      onUpdate: (gatilho) => gatilho.isActive && acao(gatilho.progress),
    });
  }
}

// Sem movimento, cada passo só troca o atributo data-estado: o CSS aplica a
// opacidade e o destaque finais. Só o zoom e as cores do ano são do script.
function aplicarEstadoSemMovimento({ elementos, pintor, anos, zoomNoEscolhido }: Cena, nome: string, progresso: number): void {
  const { zoom, cores } = ESTADOS_SEM_MOVIMENTO[nome];
  elementos.desenho.dataset.estado = nome;
  gsap.set(elementos.camera, propriedadesDoZoom(zoom === "escolhido" ? zoomNoEscolhido : SEM_ZOOM));
  if (cores === "referencia") pintor.voltarAoAnoDeReferencia();
  if (cores === "ano-a-ano") pintor.pintarProgresso(escolherPosicaoDoAno(progresso, anos.length));
}

const SELETORES_DO_MAPA = {
  desenho: "[data-desenho-da-historia]",
  camera: "[data-camera-da-historia]",
  grupoDosMunicipios: "[data-municipios-da-historia]",
  conjuntosAcimaDoLimite: "[data-conjuntos-acima-do-limite]",
  contornoDoEscolhido: "[data-contorno-do-escolhido]",
  anoEmDestaque: "[data-ano-em-destaque]",
  numeroDoAno: "[data-numero-do-ano]",
  avisoDoAno: "[data-aviso-do-ano]",
} as const satisfies Record<keyof Omit<ElementosDoMapa, "municipios">, string>;

/** Sem qualquer um dos elementos, a página fica no estado sem script, que já é completo. */
function buscarElementos(raiz: HTMLElement): ElementosDoMapa | null {
  const encontrados = Object.entries(SELETORES_DO_MAPA).map(([nome, seletor]) => [nome, raiz.querySelector(seletor)] as const);
  if (encontrados.some(([, elemento]) => elemento === null)) return null;
  const elementos = Object.fromEntries(encontrados) as unknown as Omit<ElementosDoMapa, "municipios">;
  return { ...elementos, municipios: [...elementos.grupoDosMunicipios.querySelectorAll<SVGPathElement>("path")] };
}
