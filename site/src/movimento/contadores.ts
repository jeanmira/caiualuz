/**
 * Números que sobem de zero até o valor final quando entram na tela. O valor
 * final está no HTML; aqui ele é trocado por zero só quando o movimento é
 * permitido, e devolvido intacto quando o movimento deixa de ser permitido.
 */
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import { escreverValorDoContador, separarNumeroDoTexto } from "./numero_do_contador";

const DURACAO_DA_CONTAGEM = 1.8;

/** Liga os contadores e devolve a função que restaura os textos originais. */
export function ligarContadores(elementos: Iterable<HTMLElement>): () => void {
  const textosOriginais = new Map<HTMLElement, string>();
  for (const elemento of elementos) {
    const textoFinal = elemento.textContent?.trim() ?? "";
    const partes = separarNumeroDoTexto(textoFinal);
    if (!partes) continue;
    textosOriginais.set(elemento, textoFinal);
    const contagem = { valor: 0 };
    elemento.textContent = escreverValorDoContador(partes, 0);
    ScrollTrigger.create({
      trigger: elemento,
      start: "top 95%",
      once: true,
      onEnter: () =>
        gsap.to(contagem, {
          valor: partes.numero,
          duration: DURACAO_DA_CONTAGEM,
          ease: "power2.out",
          onUpdate: () => {
            elemento.textContent = escreverValorDoContador(partes, contagem.valor);
          },
          onComplete: () => {
            elemento.textContent = textoFinal;
          },
        }),
    });
  }
  return () => {
    for (const [elemento, textoFinal] of textosOriginais) elemento.textContent = textoFinal;
  };
}
