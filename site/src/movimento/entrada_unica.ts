/**
 * Animação de entrada de um dado: toca uma vez, por tempo, quando o elemento
 * chega à tela, e sempre termina no valor verdadeiro.
 *
 * Números e gráficos não podem ficar presos à posição da rolagem: quem para no
 * meio do caminho leria um valor errado como se fosse o dado. Até a entrada, o
 * elemento mostra o valor final, como veio no HTML; ao imprimir, toda animação
 * em curso vai direto para o fim.
 */
import { ScrollTrigger } from "gsap/ScrollTrigger";

const PONTO_DE_ENTRADA = "top 95%";

/** Liga a entrada e devolve a função que a desfaz, deixando o elemento no estado final. */
export function tocarNaEntrada(elemento: HTMLElement, criarAnimacao: () => gsap.core.Animation): () => void {
  let animacao: gsap.core.Animation | null = null;
  const terminar = () => animacao?.progress(1);
  const gatilho = ScrollTrigger.create({
    trigger: elemento,
    start: PONTO_DE_ENTRADA,
    once: true,
    onEnter: () => {
      animacao = criarAnimacao();
    },
  });
  window.addEventListener("beforeprint", terminar);
  return () => {
    window.removeEventListener("beforeprint", terminar);
    gatilho.kill();
    terminar();
    animacao?.kill();
  };
}
