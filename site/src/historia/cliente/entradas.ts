/**
 * Entradas das seções da página inicial: títulos que sobem palavra por
 * palavra e o mapa livre, cujos municípios aparecem em levas de oeste para
 * leste quando a seção chega à tela.
 */
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";

export function revelarTitulos(titulos: Iterable<HTMLElement>): void {
  for (const titulo of titulos) {
    const divisao = SplitText.create(titulo, { type: "words", aria: "auto" });
    gsap.from(divisao.words, {
      opacity: 0,
      yPercent: 45,
      duration: 0.6,
      stagger: 0.05,
      ease: "power3.out",
      scrollTrigger: { trigger: titulo, start: "top 85%", once: true },
    });
  }
}

export function revelarMapaLivre(secao: HTMLElement): void {
  const levas = secao.querySelectorAll(".leva");
  if (levas.length === 0) return;
  gsap.set(levas, { opacity: 0 });
  ScrollTrigger.create({
    trigger: secao.querySelector("[data-mapa]") ?? secao,
    start: "top 75%",
    once: true,
    onEnter: () => gsap.to(levas, { opacity: 1, duration: 0.3, stagger: 0.035, ease: "power1.out" }),
  });
}
