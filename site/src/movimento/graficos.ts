/**
 * Gráficos que se desenham conforme a rolagem: as colunas crescem da base, as
 * barras enchem da esquerda, as linhas de referência se traçam e os valores
 * aparecem. Rolando para cima, tudo se desfaz (scrub). Usado na página inicial
 * e nas páginas de município e de ranking.
 */
import { gsap } from "gsap";

const SUAVIZACAO_DA_ROLAGEM = 0.6;

/** Colunas, barras e linhas de referência se desenham conforme a figura atravessa a tela. */
export function animarGraficos(figuras: Iterable<HTMLElement>): void {
  for (const figura of figuras) {
    const colunas = figura.querySelectorAll(".coluna");
    const referencias = figura.querySelectorAll(".referencia");
    const valores = figura.querySelectorAll(".valor-da-coluna");
    const barras = figura.querySelectorAll(".barras .barra");
    if (colunas.length + barras.length === 0) continue;
    const linhaDoTempo = gsap.timeline({
      scrollTrigger: { trigger: figura, start: "top 90%", end: "center 55%", scrub: SUAVIZACAO_DA_ROLAGEM },
    });
    if (colunas.length > 0) {
      linhaDoTempo.from(colunas, {
        scaleY: 0,
        transformOrigin: "50% 100%",
        duration: 0.55,
        stagger: 0.04,
        ease: "power2.out",
      });
    }
    if (barras.length > 0) {
      linhaDoTempo.from(barras, { scaleX: 0, transformOrigin: "0% 50%", duration: 0.55, stagger: 0.02, ease: "power2.out" });
    }
    if (referencias.length > 0) {
      linhaDoTempo.from(referencias, { drawSVG: "0%", duration: 0.3, stagger: 0.03 }, "-=0.3");
    }
    if (valores.length > 0) linhaDoTempo.from(valores, { opacity: 0, duration: 0.25, stagger: 0.03 }, "-=0.2");
  }
}

