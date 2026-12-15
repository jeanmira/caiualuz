/**
 * As barras do gráfico de clima se desenham (DrawSVG) quando a figura chega à
 * tela, e o número de cada barra aparece quando ela termina. Toca uma vez e
 * termina sempre com as barras e os números completos.
 */
import { gsap } from "gsap";

import { tocarNaEntrada } from "../../movimento/entrada_unica";

export function desenharGraficoDoClima(figura: HTMLElement): () => void {
  return tocarNaEntrada(figura, () => {
    const numeros = figura.querySelectorAll<SVGTextElement>("[data-numero-da-barra]");
    const linhaDoTempo = gsap.timeline();
    figura.querySelectorAll<SVGLineElement>("[data-barra-desenhada]").forEach((barra, posicao) => {
      linhaDoTempo
        .from(barra, { drawSVG: "0%", duration: 0.5, ease: "power2.out" }, posicao * 0.2)
        .from(numeros[posicao], { opacity: 0, duration: 0.25 }, posicao * 0.2 + 0.4);
    });
    return linhaDoTempo;
  });
}
