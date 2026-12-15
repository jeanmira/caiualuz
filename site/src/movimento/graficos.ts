/**
 * Gráficos que se desenham quando chegam à tela: as colunas crescem da base, as
 * barras enchem da esquerda, as linhas de referência se traçam e os valores
 * aparecem. Tocam uma vez e terminam sempre no desenho completo. Usado na
 * página inicial e nas páginas de município.
 */
import { gsap } from "gsap";

import { tocarNaEntrada } from "./entrada_unica";

/** Liga a entrada de cada figura com colunas ou barras e devolve a função que a desfaz. */
export function animarGraficos(figuras: Iterable<HTMLElement>): () => void {
  const desligamentos = [...figuras]
    .filter((figura) => figura.querySelector(".coluna, .barras .barra"))
    .map((figura) => tocarNaEntrada(figura, () => desenhar(figura)));
  return () => desligamentos.forEach((desligar) => desligar());
}

function desenhar(figura: HTMLElement): gsap.core.Timeline {
  const colunas = figura.querySelectorAll(".coluna");
  const referencias = figura.querySelectorAll(".referencia");
  const valores = figura.querySelectorAll(".valor-da-coluna");
  const barras = figura.querySelectorAll(".barras .barra");
  const linhaDoTempo = gsap.timeline();
  if (colunas.length > 0) {
    linhaDoTempo.from(colunas, { scaleY: 0, transformOrigin: "50% 100%", duration: 0.5, stagger: 0.03, ease: "power2.out" });
  }
  if (barras.length > 0) {
    linhaDoTempo.from(barras, { scaleX: 0, transformOrigin: "0% 50%", duration: 0.5, stagger: 0.02, ease: "power2.out" });
  }
  if (referencias.length > 0) {
    linhaDoTempo.from(referencias, { drawSVG: "0%", duration: 0.3, stagger: 0.02 }, "-=0.3");
  }
  if (valores.length > 0) linhaDoTempo.from(valores, { opacity: 0, duration: 0.25, stagger: 0.02 }, "-=0.3");
  return linhaDoTempo;
}
