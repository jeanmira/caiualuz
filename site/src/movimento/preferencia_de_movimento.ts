/**
 * Preferência de movimento da página inicial.
 *
 * Quem pede menos movimento no sistema vê uma nota explicando por que nada se
 * move, com um botão que liga as animações só nesta visita (nada é guardado).
 * A coreografia é montada dentro de um gsap.context: quando a preferência
 * muda, tudo é desfeito e montado de novo com a preferência nova.
 */
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import { CONDICOES_DE_MOVIMENTO } from "./ritmo";

// Classe que libera as transições do CSS que o movimento reduzido desliga.
const CLASSE_DE_ANIMACOES_ATIVADAS = "animacoes-ativadas";

export interface ControleDoMovimento {
  /** Desfaz e monta de novo a coreografia (por exemplo, depois de escolher um município). */
  remontar(): void;
}

export function ligarComPreferenciaDeMovimento(
  montar: (movimentoPermitido: boolean) => (() => void) | void,
  aviso: HTMLElement | null,
): ControleDoMovimento {
  const pedeMenosMovimento = window.matchMedia(CONDICOES_DE_MOVIMENTO.movimentoReduzido);
  let animacoesAtivadasNestaVisita = false;
  let contexto: gsap.Context | undefined;
  let limpeza: (() => void) | void;

  function movimentoPermitido(): boolean {
    return !pedeMenosMovimento.matches || animacoesAtivadasNestaVisita;
  }

  /** Devolve a página ao estado do HTML, com tudo visível. */
  function desmontar(): void {
    limpeza?.();
    limpeza = undefined;
    contexto?.revert();
    contexto = undefined;
  }

  function remontar(): void {
    desmontar();
    const permitido = movimentoPermitido();
    document.documentElement.classList.toggle(CLASSE_DE_ANIMACOES_ATIVADAS, animacoesAtivadasNestaVisita);
    if (aviso) aviso.hidden = permitido;
    contexto = gsap.context(() => {
      limpeza = montar(permitido);
    });
    ScrollTrigger.refresh();
  }

  aviso?.querySelector("[data-ativar-animacoes]")?.addEventListener("click", () => {
    animacoesAtivadasNestaVisita = true;
    remontar();
  });
  pedeMenosMovimento.addEventListener("change", remontar);
  // Na impressão não há rolagem: sem isto, o que ainda não entrou na tela sairia em branco.
  window.addEventListener("beforeprint", desmontar);
  window.addEventListener("afterprint", remontar);
  // As posições dos gatilhos dependem da altura do texto: depois que as fontes
  // e o restante da página carregam, elas são recalculadas.
  document.fonts?.ready.then(() => ScrollTrigger.refresh());
  if (document.readyState === "complete") ScrollTrigger.refresh();
  else window.addEventListener("load", () => ScrollTrigger.refresh());
  remontar();
  return { remontar };
}
