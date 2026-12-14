/**
 * As barras do gráfico de clima se desenham conforme a rolagem (DrawSVG) e o
 * número de cada barra aparece quando ela termina. A rolagem controla o
 * desenho nos dois sentidos: voltar a página apaga as barras de novo.
 */
import { gsap } from "gsap";

export function desenharGraficoDoClima(figura: HTMLElement): void {
  const barras = figura.querySelectorAll<SVGLineElement>("[data-barra-desenhada]");
  const numeros = figura.querySelectorAll<SVGTextElement>("[data-numero-da-barra]");
  const linhaDoTempo = gsap.timeline({
    scrollTrigger: { trigger: figura, start: "top 80%", end: "bottom 50%", scrub: 0.5 },
  });
  barras.forEach((barra, posicao) => {
    linhaDoTempo
      .fromTo(barra, { drawSVG: "0%" }, { drawSVG: "100%", duration: 1, ease: "none" })
      .fromTo(numeros[posicao], { opacity: 0 }, { opacity: 1, duration: 0.25 });
  });
}
